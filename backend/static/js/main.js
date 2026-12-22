/* Djib Express — interactions du site (JavaScript natif, sans framework).
 *
 *  1. Thème Espresso / Ivoire (mémorisé)             8. Aperçu de la pièce justificative
 *  2. Tiroir de navigation (mobile) et pastille       9. Montants rapides
 *  3. Barre de progression entre les pages          10. Récapitulatif du transfert
 *  4. Boutons : reflet, ondulation, anti double-clic 11. Vérification du nom du destinataire
 *  5. Chiffres animés, apparition au défilement      12. Graphiques Chart.js aux couleurs du thème
 *  6. Inclinaison de la carte virtuelle              13. Notifications (toasts)
 *  7. Mot de passe : afficher / force                14. Copier l'ID Djib
 *
 * Tout est facultatif : sans JavaScript le site reste lisible et utilisable.
 * Le mouvement est coupé si l'utilisateur a demandé « réduire les animations ».
 */
(() => {
  "use strict";
  const $ = (s, r = document) => r.querySelector(s);
  const $$ = (s, r = document) => Array.from(r.querySelectorAll(s));
  const reduced = matchMedia("(prefers-reduced-motion: reduce)").matches;
  const csrf = () => (document.cookie.match(/csrftoken=([^;]+)/) || [])[1] || "";
  const debounce = (fn, ms) => { let t; return (...a) => { clearTimeout(t); t = setTimeout(() => fn(...a), ms); }; };
  const fmt = (n, dec = 0) => Number(n).toLocaleString("fr-FR", { minimumFractionDigits: dec, maximumFractionDigits: dec }).replace(/[\u202f\u00a0]/g, "\u00a0");
  const root = document.documentElement;
  const cssVar = (n) => getComputedStyle(root).getPropertyValue(n).trim();

  /* 1. thème ---------------------------------------------------------------- */
  const setTheme = (t) => {
    root.setAttribute("data-theme", t);
    try { localStorage.setItem("djib-theme-v2", t); } catch (_) { /* navigation privée */ }
    const meta = $('meta[name="theme-color"]'); if (meta) meta.content = t === "light" ? "#3a0fa8" : "#24096a";
    document.dispatchEvent(new CustomEvent("themechange", { detail: t }));
  };
  const calm = () => matchMedia("(prefers-reduced-motion: reduce)").matches;
  /* bascule de thème : le nouveau thème s'ouvre en cercle depuis le bouton */
  $$("#themeBtn, [data-theme-toggle]").forEach((b) => b.addEventListener("click", (e) => {
    const next = root.getAttribute("data-theme") === "light" ? "dark" : "light";
    if (!document.startViewTransition || calm()) { setTheme(next); return; }
    const r = b.getBoundingClientRect(), x = e.clientX || r.left + r.width / 2, y = e.clientY || r.top + r.height / 2;
    const end = Math.hypot(Math.max(x, innerWidth - x), Math.max(y, innerHeight - y));
    root.classList.add("vt-theme");
    const vt = document.startViewTransition(() => setTheme(next));
    vt.ready.then(() => root.animate(
      { clipPath: [`circle(0px at ${x}px ${y}px)`, `circle(${end}px at ${x}px ${y}px)`] },
      { duration: 560, easing: "cubic-bezier(.22,1,.36,1)", pseudoElement: "::view-transition-new(root)" }));
    vt.finished.finally(() => root.classList.remove("vt-theme"));
  }));

  /* 2. tiroir + pastille de navigation ---------------------------------------- */
  const drawer = (open) => {
    document.body.classList.toggle("drawer-open", open);
    const b = $("#burger"); if (b) b.setAttribute("aria-expanded", String(open));
  };
  $$("[data-drawer-open]").forEach((b) => b.addEventListener("click", () => drawer(true)));
  $$("[data-drawer-close]").forEach((b) => b.addEventListener("click", () => drawer(false)));
  const burger = $("#burger"); if (burger) burger.addEventListener("click", () => drawer(!document.body.classList.contains("drawer-open")));
  document.addEventListener("keydown", (e) => { if (e.key === "Escape") drawer(false); });

  const nav = $("#sideNav");
  if (nav) {
    const pill = $(".side-pill", nav);
    const move = (el) => {
      if (!el || !pill) return;
      pill.style.setProperty("--py", `${el.offsetTop}px`);
      pill.style.height = `${el.offsetHeight}px`; pill.style.opacity = "1";
    };
    const links = $$(".side-link", nav);
    const active = links.find((l) => l.classList.contains("active"));
    const home = () => (active ? move(active) : (pill.style.opacity = "0"));
    requestAnimationFrame(() => { if (pill) pill.style.transition = "none"; home(); requestAnimationFrame(() => { pill.style.transition = ""; }); });
    links.forEach((l) => { l.addEventListener("mouseenter", () => move(l)); l.addEventListener("focus", () => move(l)); });
    nav.addEventListener("mouseleave", home);
    addEventListener("resize", debounce(home, 150));
  }

  /* 2 bis. barre du haut : opaque dès que la page défile sous le bandeau violet */
  const onScrollTop = () => document.body.classList.toggle("scrolled", window.scrollY > 12);
  addEventListener("scroll", onScrollTop, { passive: true }); onScrollTop();

  /* 3. progression entre pages ------------------------------------------------ */
  const bar = $("#routeBar");
  const startBar = () => { if (!bar) return; bar.classList.add("on"); bar.style.width = "30%"; setTimeout(() => { bar.style.width = "72%"; }, 220); };
  document.addEventListener("click", (e) => {
    const a = e.target.closest("a[href]");
    if (!a || e.defaultPrevented || e.metaKey || e.ctrlKey || e.shiftKey || a.target === "_blank" || a.hasAttribute("download")) return;
    const u = new URL(a.href, location.href);
    if (u.origin === location.origin && (u.pathname !== location.pathname || u.search !== location.search) && !a.hash) startBar();
  });
  addEventListener("pageshow", () => { if (bar) { bar.style.width = "0"; bar.classList.remove("on"); } $$(".is-loading").forEach((b) => b.classList.remove("is-loading")); });

  /* 4. boutons ----------------------------------------------------------------- */
  document.addEventListener("pointerdown", (e) => {
    const b = e.target.closest(".btn"); if (!b || reduced || b.classList.contains("ghost")) return;
    const r = b.getBoundingClientRect(), s = Math.max(r.width, r.height);
    const sp = document.createElement("span"); sp.className = "ripple";
    sp.style.cssText = `width:${s}px;height:${s}px;left:${e.clientX - r.left - s / 2}px;top:${e.clientY - r.top - s / 2}px`;
    b.appendChild(sp); setTimeout(() => sp.remove(), 650);
  });
  // Anti double-soumission : un virement ne doit partir qu'une fois. On marque le bouton
  // sans le désactiver (un bouton désactivé n'enverrait plus sa valeur « action »).
  document.addEventListener("submit", (e) => {
    const f = e.target; if (!(f instanceof HTMLFormElement) || f.method.toLowerCase() !== "post") return;
    if (f.dataset.sending === "1") { e.preventDefault(); return; }
    f.dataset.sending = "1"; startBar();
    const b = e.submitter || $("button[type=submit], button:not([type])", f);
    if (b && b.classList.contains("btn")) b.classList.add("is-loading");
    setTimeout(() => { f.dataset.sending = ""; if (b) b.classList.remove("is-loading"); }, 9000);
  });

  /* 5. chiffres animés + apparition ------------------------------------------- */
  const countUp = (el) => {
    const to = parseFloat(el.dataset.count); if (Number.isNaN(to)) return;
    const dec = parseInt(el.dataset.decimals || "0", 10), dur = parseInt(el.dataset.dur || "1400", 10);
    if (reduced) { el.textContent = fmt(to, dec); return; }
    const t0 = performance.now();
    const tick = (t) => {
      const p = Math.min(1, (t - t0) / dur), e = 1 - Math.pow(1 - p, 4);
      el.textContent = fmt(to * e, dec);
      if (p < 1) requestAnimationFrame(tick); else el.textContent = fmt(to, dec);
    };
    requestAnimationFrame(tick);
  };
  const io = "IntersectionObserver" in window ? new IntersectionObserver((entries) => {
    entries.forEach((en) => {
      if (!en.isIntersecting) return;
      const el = en.target; io.unobserve(el);
      if (el.hasAttribute("data-reveal")) el.classList.add("in");
      if (el.hasAttribute("data-count")) countUp(el);
    });
  }, { threshold: 0.18, rootMargin: "0px 0px -6% 0px" }) : null;
  $$("[data-reveal], [data-count]").forEach((el) => {
    if (io) io.observe(el); else { el.classList.add("in"); if (el.dataset.count) countUp(el); }
  });
  window.DJIB = Object.assign(window.DJIB || {}, { countUp, fmt, observe: (el) => io && io.observe(el) });

  /* 6. inclinaison de la carte ------------------------------------------------- */
  if (!reduced && matchMedia("(hover: hover)").matches) {
    $$("[data-tilt]").forEach((c) => {
      const max = parseFloat(c.dataset.tilt) || 9;
      c.addEventListener("pointermove", (e) => {
        const r = c.getBoundingClientRect(), x = (e.clientX - r.left) / r.width, y = (e.clientY - r.top) / r.height;
        c.style.setProperty("--ry", `${(x - .5) * max * 2}deg`); c.style.setProperty("--rx", `${(.5 - y) * max * 2}deg`);
        c.style.setProperty("--mx", `${x * 100}%`); c.style.setProperty("--my", `${y * 100}%`);
      });
      c.addEventListener("pointerleave", () => { ["--rx", "--ry"].forEach((k) => c.style.setProperty(k, "0deg")); c.style.setProperty("--mx", "75%"); c.style.setProperty("--my", "5%"); });
    });
    // halo qui suit le curseur sur les tuiles marquées
    $$("[data-spot]").forEach((c) => c.addEventListener("pointermove", (e) => {
      const r = c.getBoundingClientRect(); c.style.setProperty("--sx", `${e.clientX - r.left}px`); c.style.setProperty("--sy", `${e.clientY - r.top}px`);
    }));
  }

  /* 6 bis. carte de connexion : nom du titulaire en direct, retournement au mot de passe */
  const authCard = $("#authCard");
  if (authCard) {
    const nameEl = $("[data-card-name]", authCard), secret = $("[data-card-secret]", authCard);
    const src = $("#id_full_name") || $("#id_username");
    const showName = () => {
      let v = src ? src.value.trim() : "";
      if (src && src.id === "id_username") v = v.split("@")[0].replace(/[._-]+/g, " ");
      v = v.slice(0, 24) || nameEl.dataset.default;
      if (nameEl.textContent === v) return;
      nameEl.textContent = v; nameEl.classList.toggle("tick", false); void nameEl.offsetWidth; nameEl.classList.toggle("tick", true);
    };
    if (src) { src.addEventListener("input", showName); showName(); }
    $$("input[type=password]").forEach((p) => {
      p.addEventListener("focus", () => authCard.classList.add("flipped"));
      p.addEventListener("blur", () => authCard.classList.toggle("flipped", false));
      /* seul le nombre de caractères est montré, jamais le mot de passe */
      p.addEventListener("input", () => { secret.textContent = "•".repeat(Math.min(p.value.length, 12)) || "••••••"; });
    });
  }

  /* 7. mot de passe ------------------------------------------------------------ */
  $$("[data-reveal-pw]").forEach((b) => b.addEventListener("click", () => {
    const i = b.parentElement.querySelector("input"); const show = i.type === "password";
    i.type = show ? "text" : "password"; b.setAttribute("aria-pressed", String(show));
  }));
  const meter = $("#pw-meter");
  if (meter) {
    const input = $("#id_password"), label = $("#pw-label");
    const words = ["", "Trop faible", "Moyen", "Bon", "Excellent"];
    input && input.addEventListener("input", () => {
      const v = input.value; let s = 0;
      if (v.length >= 8) s++; if (/[A-Z]/.test(v) && /[a-z]/.test(v)) s++; if (/\d/.test(v)) s++; if (/[^A-Za-z0-9]/.test(v) || v.length >= 14) s++;
      if (!v) s = 0; meter.dataset.s = s; if (label) label.textContent = v ? words[s] : "";
    });
  }

  /* 8. pièce justificative ------------------------------------------------------- */
  $$(".drop").forEach((d) => {
    const inp = $("input[type=file]", d), name = $(".drop-name", d), img = $("img.preview", d);
    ["dragenter", "dragover"].forEach((ev) => d.addEventListener(ev, () => d.classList.add("over")));
    ["dragleave", "drop"].forEach((ev) => d.addEventListener(ev, () => d.classList.remove("over")));
    inp.addEventListener("change", () => {
      const f = inp.files[0]; if (!f) { d.classList.remove("has-file"); return; }
      name.textContent = `${f.name} · ${Math.max(1, Math.round(f.size / 1024))} Ko`;
      d.classList.add("has-file");
      if (img && f.type.startsWith("image/")) { img.src = URL.createObjectURL(f); }
    });
  });

  /* 9. montants rapides ----------------------------------------------------------- */
  $$("[data-amounts]").forEach((box) => {
    const target = $(box.dataset.amounts); if (!target) return;
    $$("button", box).forEach((b) => b.addEventListener("click", () => {
      const v = parseFloat(b.dataset.v), cur = parseFloat(target.value) || 0;
      target.value = b.dataset.add ? cur + v : v; target.dispatchEvent(new Event("input", { bubbles: true })); target.focus();
    }));
  });

  /* 10. récapitulatif du transfert ---------------------------------------------- */
  const form = $("#transfer-form");
  if (form) {
    /* récapitulatif du transfert : calculé dans la page, rien n'est envoyé au serveur */
    const box = $("#recap"), amount = form.querySelector("[name=amount]"), rid = form.querySelector("[name=recipient_id]"), who = $("#recipient-name");
    const balance = Number(box ? box.dataset.balance : 0) || 0;
    const fmtN = (n) => Math.round(n).toLocaleString("fr-FR").replace(/[\u202f\u00a0]/g, "\u00a0");
    let name = "";
    const paint = () => {
      if (!box) return;
      const v = Math.max(0, Number(amount.value) || 0);
      /* une valeur qui change glisse brièvement pour montrer ce qui a bougé */
      const put = (k, t) => {
        const el = $(`[data-k=${k}]`, box); if (el.textContent === t) return;
        el.textContent = t; el.classList.toggle("tick", false); void el.offsetWidth; el.classList.toggle("tick", true);
      };
      put("to", name || (rid.value.trim() || "—"));
      put("amount", fmtN(v));
      put("after", fmtN(balance - v));
      const st = $("[data-k=state]", box), txt = st.querySelector("span");
      st.classList.remove("ok", "bad");
      if (v > balance) { txt.textContent = "Solde insuffisant pour ce montant"; st.classList.add("bad"); }
      else if (name && v > 0) { txt.textContent = "Prêt à envoyer, en toute sécurité"; st.classList.add("ok"); }
      else txt.textContent = "Saisissez l'identifiant et le montant";
    };
    /* 11. nom du destinataire */
    const lookup = debounce(async () => {
      who.textContent = ""; who.classList.remove("bad"); name = ""; paint();
      const v = rid.value.trim(); if (!/^djib\d{5}$/i.test(v)) return;
      try {
        const res = await fetch(`/api/v1/lookup/?id=${encodeURIComponent(v)}`, { credentials: "same-origin" });
        if (res.ok) { const d = await res.json(); name = d.name; who.textContent = `✓ ${d.name}`; } else { who.textContent = "Aucun compte avec cet identifiant"; who.classList.add("bad"); }
      } catch (_) { /* silencieux */ }
      paint();
    }, 350);
    amount.addEventListener("input", paint);
    rid.addEventListener("input", lookup);
    if (rid.value) lookup(); paint();
  }

  /* 12. graphiques --------------------------------------------------------------------- */
  const chartTheme = () => {
    if (!window.Chart) return;
    const C = Chart.defaults;
    C.color = cssVar("--text-2"); C.font.family = "'Plus Jakarta Sans', sans-serif"; C.font.weight = 600; C.borderColor = cssVar("--line");
    C.maintainAspectRatio = false; C.elements.arc.borderColor = cssVar("--surface"); C.elements.arc.borderWidth = 3;
    if (reduced) C.animation = false; else if (C.animation) { C.animation.duration = 1100; C.animation.easing = "easeOutQuart"; }
    C.plugins.tooltip.backgroundColor = cssVar("--surface-3"); C.plugins.tooltip.titleColor = cssVar("--text"); C.plugins.tooltip.bodyColor = cssVar("--text-2");
    C.plugins.tooltip.borderColor = cssVar("--line-2"); C.plugins.tooltip.borderWidth = 1; C.plugins.tooltip.padding = 10; C.plugins.tooltip.cornerRadius = 10;
  };
  window.DJIB.chartTheme = chartTheme;
  window.DJIB.palette = () => ({ gold: cssVar("--gold"), brown: cssVar("--brown"), ok: cssVar("--success"), warn: cssVar("--warning"), bad: cssVar("--danger") });
  document.addEventListener("themechange", () => {
    if (!window.Chart) return; chartTheme();
    Object.values(Chart.instances).forEach((c) => c.update("none"));
  });
  const charts = $$("canvas[data-chart]");
  if (charts.length && window.Chart) { chartTheme(); charts.forEach((c) => new Chart(c, JSON.parse(c.dataset.chart))); }

  /* 13. notifications ----------------------------------------------------------------------- */
  $$(".toast").forEach((t) => {
    const close = () => { t.classList.add("out"); setTimeout(() => t.remove(), 380); };
    $(".toast-x", t).addEventListener("click", close);
    let timer = setTimeout(close, 7000);
    t.addEventListener("mouseenter", () => { clearTimeout(timer); $(".toast-timer", t).style.animationPlayState = "paused"; });
    t.addEventListener("mouseleave", () => { $(".toast-timer", t).style.animationPlayState = "running"; timer = setTimeout(close, 2500); });
  });

  /* 14. copier -------------------------------------------------------------------------------- */
  $$("[data-copy]").forEach((b) => b.addEventListener("click", async () => {
    const src = b.dataset.copy.startsWith("#") ? document.querySelector(b.dataset.copy) : null;
    try { await navigator.clipboard.writeText(src ? src.textContent : b.dataset.copy); } catch (_) { return; }
    const old = b.innerHTML; b.classList.add("done");
    b.innerHTML = b.classList.contains("btn") ? '<svg class="i"><use href="#i-check"/></svg>Copié' : '<svg class="i"><use href="#i-check"/></svg>';
    setTimeout(() => { b.classList.remove("done"); b.innerHTML = old; }, 1600);
  }));
})();
