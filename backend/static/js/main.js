/* ========== DJIB EXPRESS - MAIN JS ========== */

// Particle system
function createParticles() {
  const container = document.getElementById('particles');
  if (!container) return;

  const count = 50;
  for (let i = 0; i < count; i++) {
    const particle = document.createElement('div');
    particle.style.cssText = `
      position: absolute;
      width: ${Math.random() * 3 + 1}px;
      height: ${Math.random() * 3 + 1}px;
      background: rgba(0, 212, 255, ${Math.random() * 0.5 + 0.1});
      border-radius: 50%;
      left: ${Math.random() * 100}%;
      top: ${Math.random() * 100}%;
      animation: particleFloat ${Math.random() * 15 + 10}s linear infinite;
      animation-delay: ${Math.random() * -20}s;
    `;
    container.appendChild(particle);
  }
}

// Add particle CSS
const particleStyle = document.createElement('style');
particleStyle.textContent = `
  @keyframes particleFloat {
    0% { transform: translateY(100vh) translateX(0); opacity: 0; }
    10% { opacity: 1; }
    90% { opacity: 1; }
    100% { transform: translateY(-100vh) translateX(${Math.random() * 100 - 50}px); opacity: 0; }
  }
`;
document.head.appendChild(particleStyle);

// Toast notification
function showToast(message, type = 'info') {
  const existing = document.querySelector('.toast-notification');
  if (existing) existing.remove();

  const toast = document.createElement('div');
  toast.className = 'toast-notification';
  toast.textContent = message;
  document.body.appendChild(toast);

  setTimeout(() => {
    toast.style.animation = 'fadeOut 0.3s ease forwards';
    setTimeout(() => toast.remove(), 300);
  }, 3000);
}

// Auto-dismiss alerts
function setupAlertAutoDismiss() {
  const alerts = document.querySelectorAll('.alert');
  alerts.forEach(alert => {
    setTimeout(() => {
      if (alert.parentElement) {
        alert.style.animation = 'slideOutRight 0.3s ease forwards';
        setTimeout(() => alert.remove(), 300);
      }
    }, 5000);
  });
}

// Add animation
const extraStyle = document.createElement('style');
extraStyle.textContent = `
  @keyframes slideOutRight {
    to { transform: translateX(100%); opacity: 0; }
  }
  @keyframes fadeOut {
    to { opacity: 0; transform: translateY(10px); }
  }
`;
document.head.appendChild(extraStyle);

// Smooth number animation
function animateNumbers() {
  const elements = document.querySelectorAll('.stat-value, .kpi-value');
  elements.forEach(el => {
    const text = el.textContent.trim();
    const num = parseFloat(text.replace(/[^0-9.]/g, ''));
    if (isNaN(num) || num === 0) return;

    const suffix = text.replace(/[0-9.,]/g, '').trim();
    let start = 0;
    const duration = 1500;
    const step = num / (duration / 16);

    const timer = setInterval(() => {
      start += step;
      if (start >= num) {
        start = num;
        clearInterval(timer);
      }
      const displayNum = num < 1000 ? Math.floor(start) : Math.floor(start).toLocaleString('fr-FR');
      el.textContent = displayNum + (suffix ? ' ' + suffix : '');
    }, 16);
  });
}

// Intersection observer for animations
function setupScrollAnimations() {
  const observer = new IntersectionObserver((entries) => {
    entries.forEach(entry => {
      if (entry.isIntersecting) {
        entry.target.classList.add('animated');
        observer.unobserve(entry.target);
      }
    });
  }, { threshold: 0.1 });

  document.querySelectorAll('.feature-card, .kpi-card, .stat-card, .action-btn').forEach(el => {
    el.style.opacity = '0';
    el.style.transform = 'translateY(20px)';
    el.style.transition = 'opacity 0.5s ease, transform 0.5s ease';
    observer.observe(el);
  });

  // Add animated class styles
  const animStyle = document.createElement('style');
  animStyle.textContent = '.animated { opacity: 1 !important; transform: translateY(0) !important; }';
  document.head.appendChild(animStyle);
}

// Highlight active nav based on scroll position
function updateActiveNav() {
  const path = window.location.pathname;
  document.querySelectorAll('.nav-link').forEach(link => {
    if (link.href.includes(path) && path !== '/') {
      link.classList.add('active');
    }
  });
}

// Balance counter animation
function animateBalance() {
  const balanceEl = document.querySelector('.balance-num');
  if (!balanceEl) return;

  const text = balanceEl.textContent;
  const num = parseFloat(text.replace(/[^0-9]/g, ''));
  if (isNaN(num)) return;

  let current = 0;
  const step = num / 60;
  const timer = setInterval(() => {
    current += step;
    if (current >= num) {
      current = num;
      clearInterval(timer);
    }
    const formatted = Math.floor(current).toLocaleString('fr-FR');
    balanceEl.innerHTML = formatted + ' <span class="currency">Fdj</span>';
  }, 20);
}

// Initialize on DOM ready
document.addEventListener('DOMContentLoaded', () => {
  createParticles();
  setupAlertAutoDismiss();
  animateBalance();
  setTimeout(setupScrollAnimations, 100);
  setTimeout(animateNumbers, 200);
  updateActiveNav();

  // Add ripple effect to buttons
  document.querySelectorAll('.btn-submit, .btn-approve, .btn-action').forEach(btn => {
    btn.addEventListener('click', function(e) {
      const ripple = document.createElement('span');
      const rect = this.getBoundingClientRect();
      const size = Math.max(rect.width, rect.height);
      const x = e.clientX - rect.left - size / 2;
      const y = e.clientY - rect.top - size / 2;

      ripple.style.cssText = `
        position: absolute;
        width: ${size}px;
        height: ${size}px;
        left: ${x}px;
        top: ${y}px;
        background: rgba(255,255,255,0.2);
        border-radius: 50%;
        transform: scale(0);
        animation: rippleEffect 0.6s ease-out;
        pointer-events: none;
      `;

      this.style.position = 'relative';
      this.style.overflow = 'hidden';
      this.appendChild(ripple);
      setTimeout(() => ripple.remove(), 600);
    });
  });

  // Ripple style
  const rippleStyle = document.createElement('style');
  rippleStyle.textContent = '@keyframes rippleEffect { to { transform: scale(2); opacity: 0; } }';
  document.head.appendChild(rippleStyle);

  // File upload styling
  const fileInput = document.querySelector('input[type="file"]');
  if (fileInput) {
    fileInput.addEventListener('change', function() {
      const area = document.getElementById('fileArea');
      if (area && this.files[0]) {
        const fileName = this.files[0].name;
        const preview = area.querySelector('p');
        if (preview) {
          preview.innerHTML = `<i class="fas fa-check-circle" style="color:var(--accent)"></i> ${fileName}`;
        }
      }
    });
  }
});
