/* Djib Express — page d'accueil.
 *
 *  1. Navigation : verre clair au défilement, menu plein écran sur mobile,
 *     section active soulignée.
 *  2. Héros : un transfert se déroule sur la carte (montant, destinataire,
 *     trois vérifications, « Envoyé »), puis le suivant.
 *  3. Parallaxe douce de la photo du héros.
 *
 * Sans JavaScript la page reste entière et lisible ; avec « réduire les
 * animations », la carte affiche directement un transfert terminé.
 */
(() => {
  "use strict";
  const $ = (s, r = document) => r.querySelector(s);
  const $$ = (s, r = document) => Array.from(r.querySelectorAll(s));
  const reduced = matchMedia("(prefers-reduced-motion: reduce)").matches;
  const fmt = (n) => Math.round(n).toLocaleString("fr-FR").replace(/[\u202f\u00a0]/g, "\u00a0");
  const wait = (ms) => new Promise((r) => setTimeout(r, ms));

  /* 1. navigation ----------------------------------------------------------- */
  const nav = $("#lnav"), burger = $("#lburger");
  if (nav) {
    const onScroll = () => nav.classList.toggle("scrolled", window.scrollY > 40 && !nav.classList.contains("open"));
    addEventListener("scroll", onScroll, { passive: true }); onScroll();
    const setOpen = (open) => {
      nav.classList.toggle("open", open);
      document.body.style.overflow = open ? "hidden" : "";
      if (burger) { burger.setAttribute("aria-expanded", String(open)); burger.setAttribute("aria-label", open ? "Fermer le menu" : "Ouvrir le menu"); }
      onScroll();
    };
    if (burger) burger.addEventListener("click", () => setOpen(!nav.classList.contains("open")));
    $$("#lnavLinks a").forEach((a) => a.addEventListener("click", () => setOpen(false)));
    addEventListener("keydown", (e) => { if (e.key === "Escape") setOpen(false); });
    addEventListener("resize", () => { if (innerWidth > 960 && nav.classList.contains("open")) setOpen(false); });

    const links = new Map($$("#lnavLinks > a[href^='#']").map((a) => [a.getAttribute("href").slice(1), a]));
    if ("IntersectionObserver" in window) {
      const spy = new IntersectionObserver((entries) => entries.forEach((en) => {
        if (en.isIntersecting) links.forEach((a, id) => a.classList.toggle("active", id === en.target.id));
      }), { rootMargin: "-45% 0px -50% 0px" });
      links.forEach((_, id) => { const s = document.getElementById(id); if (s) spy.observe(s); });
    }
  }

  /* 2. transfert animé du héros -------------------------------------------- */
  const SCEN = [
    { amount: 5000, to: "Hodan A.", av: "H", note: "Nom vérifié" },
    { amount: 45000, to: "Ali M.", av: "A", note: "Loyer · nom vérifié" },
    { amount: 20000, to: "Amina O.", av: "A", note: "Famille · nom vérifié" },
    { amount: 12500, to: "Moussa D.", av: "M", note: "Commerçant · nom vérifié" },
  ];
  const demo = $("#demo");
  if (demo) {
    const el = { amount: $("#demoAmount"), to: $("#demoTo"), av: $("#demoAv"), note: $("#demoNote"), state: $("#demoState"), bar: $("#demoBar"), steps: $$("#demoSteps li") };
    const bal = $("#heroBal");
    let balance = 248500, inView = true;
    const tween = (node, from, to, dur) => new Promise((done) => {
      const t0 = performance.now();
      const tick = (t) => {
        const p = Math.min(1, (t - t0) / dur), e = 1 - Math.pow(1 - p, 3);
        node.textContent = fmt(from + (to - from) * e);
        if (p < 1) requestAnimationFrame(tick); else done();
      };
      requestAnimationFrame(tick);
    });
    const show = (s) => { el.to.textContent = s.to; el.av.textContent = s.av; el.note.textContent = s.note; };
    if (reduced) {
      show(SCEN[0]); el.amount.textContent = fmt(SCEN[0].amount);
      el.steps.forEach((li) => li.classList.add("on")); el.bar.style.width = "100%";
      demo.dataset.state = "done"; el.state.textContent = "Envoyé";
    } else {
      if ("IntersectionObserver" in window) new IntersectionObserver((en) => { inView = en[0].isIntersecting; }, { threshold: 0.1 }).observe(demo);
      (async function loop() {
        for (let i = 0; ; i = (i + 1) % SCEN.length) {
          while (!inView || document.hidden) await wait(400);
          const s = SCEN[i];
          demo.dataset.state = "typing"; el.state.textContent = "Saisie";
          el.steps.forEach((li) => li.classList.remove("on")); el.bar.style.width = "0";
          show(s);
          await tween(el.amount, 0, s.amount, 900);
          el.state.textContent = "Vérification";
          for (let k = 0; k < el.steps.length; k++) {
            await wait(520); el.steps[k].classList.add("on"); el.bar.style.width = `${((k + 1) / el.steps.length) * 100}%`;
          }
          await wait(300);
          demo.dataset.state = "done"; el.state.textContent = "Envoyé";
          if (bal) { const from = balance; balance = Math.max(60000, balance - s.amount); await tween(bal, from, balance, 700); }
          await wait(2400);
          if (balance < 90000) { balance = 248500; if (bal) bal.textContent = fmt(balance); }
        }
      })();
    }
  }

  /* 3. parallaxe du héros --------------------------------------------------- */
  const media = $(".hero-media");
  if (media && !reduced) {
    let ticking = false;
    addEventListener("scroll", () => {
      if (ticking) return; ticking = true;
      requestAnimationFrame(() => { const y = Math.min(window.scrollY, innerHeight); media.style.transform = `translate3d(0, ${y * 0.28}px, 0)`; ticking = false; });
    }, { passive: true });
  }
})();
