/* ========== DJIB EXPRESS - LANDING JS ========== */

// Navbar scroll effect
window.addEventListener('scroll', () => {
  const nav = document.getElementById('landingNav');
  if (nav) {
    nav.classList.toggle('scrolled', window.scrollY > 50);
  }
});

// Counter animation for stats
function animateCounters() {
  const counters = document.querySelectorAll('.stat-number[data-target]');
  counters.forEach(counter => {
    const target = parseInt(counter.dataset.target);
    const duration = 2000;
    const step = target / (duration / 16);
    let current = 0;

    const suffix = counter.nextElementSibling?.classList.contains('stat-suffix')
      ? counter.nextElementSibling.textContent : '';

    const timer = setInterval(() => {
      current += step;
      if (current >= target) {
        current = target;
        clearInterval(timer);
      }
      counter.textContent = Math.floor(current).toLocaleString('fr-FR');
    }, 16);
  });
}

// Feature cards stagger animation
function animateFeatureCards() {
  const cards = document.querySelectorAll('.feature-card');
  cards.forEach((card, i) => {
    card.style.opacity = '0';
    card.style.transform = 'translateY(40px)';
    card.style.transition = `all 0.6s ease ${i * 0.1}s`;
  });

  const observer = new IntersectionObserver((entries) => {
    entries.forEach(entry => {
      if (entry.isIntersecting) {
        entry.target.style.opacity = '1';
        entry.target.style.transform = 'translateY(0)';
      }
    });
  }, { threshold: 0.1 });

  cards.forEach(card => observer.observe(card));
}

// Wallet badges animation
function animateWallets() {
  const badges = document.querySelectorAll('.wallet-badge');
  badges.forEach((badge, i) => {
    badge.style.opacity = '0';
    badge.style.transform = 'scale(0.8)';
    badge.style.transition = `all 0.4s ease ${i * 0.15}s`;
  });

  const observer = new IntersectionObserver((entries) => {
    entries.forEach(entry => {
      if (entry.isIntersecting) {
        const badges = entry.target.querySelectorAll('.wallet-badge');
        badges.forEach(b => {
          b.style.opacity = '1';
          b.style.transform = 'scale(1)';
        });
      }
    });
  }, { threshold: 0.2 });

  const section = document.querySelector('.wallets-section');
  if (section) observer.observe(section);
}

// Stats counter trigger on scroll
function setupStatsObserver() {
  const statsSection = document.querySelector('.hero-stats');
  if (!statsSection) return;

  const observer = new IntersectionObserver((entries) => {
    entries.forEach(entry => {
      if (entry.isIntersecting) {
        animateCounters();
        observer.disconnect();
      }
    });
  }, { threshold: 0.5 });

  observer.observe(statsSection);
}

// Floating card tilt effect
function setupCardTilt() {
  const card = document.querySelector('.card-3d');
  if (!card) return;

  card.addEventListener('mousemove', (e) => {
    const rect = card.getBoundingClientRect();
    const x = e.clientX - rect.left;
    const y = e.clientY - rect.top;
    const centerX = rect.width / 2;
    const centerY = rect.height / 2;
    const tiltX = (y - centerY) / centerY * -10;
    const tiltY = (x - centerX) / centerX * 10;

    card.style.transform = `rotateX(${tiltX}deg) rotateY(${tiltY}deg) scale(1.02)`;
  });

  card.addEventListener('mouseleave', () => {
    card.style.transform = '';
    card.style.transition = 'transform 0.5s ease';
  });
}

// Parallax background orbs
function setupParallax() {
  document.addEventListener('mousemove', (e) => {
    const orbs = document.querySelectorAll('.glow-orb');
    const x = (e.clientX / window.innerWidth - 0.5) * 30;
    const y = (e.clientY / window.innerHeight - 0.5) * 30;

    orbs.forEach((orb, i) => {
      const factor = (i + 1) * 0.3;
      orb.style.transform = `translate(${x * factor}px, ${y * factor}px)`;
    });
  });
}

// Text typing effect for hero subtitle
function setupTypingEffect() {
  const subtitle = document.querySelector('.hero-subtitle');
  if (!subtitle) return;
}

// Dynamic balance card update
function updateCardBalance() {
  const balanceEl = document.querySelector('.balance-display');
  if (balanceEl) {
    let count = 0;
    const target = 25000;
    const timer = setInterval(() => {
      count += 500;
      if (count >= target) { count = target; clearInterval(timer); }
      balanceEl.textContent = count.toLocaleString('fr-FR') + ' Fdj';
    }, 50);
  }
}

// Initialize
document.addEventListener('DOMContentLoaded', () => {
  animateFeatureCards();
  animateWallets();
  setupStatsObserver();
  setupCardTilt();
  setupParallax();
  updateCardBalance();

  // Trigger counters immediately if visible
  if (document.querySelector('.stat-number[data-target]')) {
    setTimeout(animateCounters, 500);
  }
});
