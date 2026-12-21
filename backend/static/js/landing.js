/* Djib Express — page d'accueil.
 *
 *  1. Navigation : fond au défilement, menu mobile, section active
 *  2. Démonstration du héros : un envoi sécurisé, étape par étape
 *
 * Aucune dépendance. Sans JavaScript, la page reste lisible (le héros affiche
 * simplement le téléphone vide) ; avec « réduire les animations », la démo
 * s'affiche dans son état final et ne tourne pas en boucle.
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
    const onScroll = () => nav.classList.toggle("scrolled", window.scrollY > 24);
    addEventListener("scroll", onScroll, { passive: true }); onScroll();
    const setOpen = (open) => {
      nav.classList.toggle("open", open);
      if (burger) { burger.setAttribute("aria-expanded", String(open)); burger.setAttribute("aria-label", open ? "Fermer le menu" : "Ouvrir le menu"); }
    };
    if (burger) burger.addEventListener("click", () => setOpen(!nav.classList.contains("open")));
    $$("#lnavLinks a").forEach((a) => a.addEventListener("click", () => setOpen(false)));
    addEventListener("keydown", (e) => { if (e.key === "Escape") setOpen(false); });
    addEventListener("resize", () => { if (innerWidth > 960) setOpen(false); });

    const links = new Map($$("#lnavLinks > a[href^='#']").map((a) => [a.getAttribute("href").slice(1), a]));
    if ("IntersectionObserver" in window) {
      const spy = new IntersectionObserver((entries) => entries.forEach((en) => {
        if (!en.isIntersecting) return;
        links.forEach((a, id) => a.classList.toggle("active", id === en.target.id));
      }), { rootMargin: "-45% 0px -50% 0px" });
      links.forEach((_, id) => { const s = document.getElementById(id); if (s) spy.observe(s); });
    }
  }

  /* 2. démonstration du héros ---------------------------------------------- */
  // Un envoi se déroule : montant, destinataire, étapes de sécurité, confirmation.
  const STEPS = ["Nom du destinataire vérifié", "Solde disponible confirmé", "Opération sécurisée"];
  const SCEN = [
    { amount: 5000, to: "Hodan A.", av: "H", note: "Nom vérifié", verdict: "Envoyé en 2 s", steps: STEPS },
    { amount: 45000, to: "Ali M.", av: "A", note: "Propriétaire · nom vérifié", verdict: "Loyer payé", steps: STEPS },
    { amount: 20000, to: "Amina O.", av: "A", note: "Famille · nom vérifié", verdict: "Envoyé en 2 s", steps: STEPS },
    { amount: 15000, to: "Waafi", av: "W", note: "Votre wallet", verdict: "Retrait validé",
      steps: ["Wallet de destination confirmé", "Montant réservé", "Opération sécurisée"] },
  ];

  const demo = $("#demo");
  if (demo) {
    const el = { amount: $("#demoAmount"), to: $("#demoTo"), av: $("#demoAv"), note: $("#demoNote"), arc: $("#demoArc"), score: $("#demoScore"),
      hits: $("#demoHits"), verdict: $("#demoVerdict"), status: $("#demoStatus") };
    const tabs = $$(".demo-tabs button");
    let token = 0, auto = true, inView = true;

    const tween = (node, from, to, dur, my) => new Promise((done) => {
      if (reduced) { node.textContent = fmt(to); return done(); }
      const t0 = performance.now();
      const tick = (t) => {
        if (my !== token) return done();
        const p = Math.min(1, (t - t0) / dur), e = 1 - Math.pow(1 - p, 3);
        node.textContent = fmt(from + (to - from) * e);
        p < 1 ? requestAnimationFrame(tick) : done();
      };
      requestAnimationFrame(tick);
    });
    const setVerdict = (text, icon) => {
      el.verdict.querySelector("span").textContent = text;
      el.verdict.querySelector("use").setAttribute("href", "#i-" + icon);
      el.verdict.classList.remove("pulse"); void el.verdict.offsetWidth; el.verdict.classList.add("pulse");
    };
    const addStep = (name) => {
      const li = document.createElement("li");
      const label = document.createElement("span"); label.textContent = name;
      const b = document.createElement("b"); b.textContent = "✓";
      li.append(label, b); el.hits.append(li);
    };
    const showTab = (i) => tabs.forEach((t, k) => t.setAttribute("aria-selected", String(k === i)));

    const render = (s) => { // état final, sans animation
      el.amount.textContent = fmt(s.amount); el.to.textContent = s.to; el.av.textContent = s.av; el.note.textContent = s.note;
      el.hits.innerHTML = ""; s.steps.forEach(addStep);
      demo.dataset.state = "allow"; demo.dataset.phase = "";
      el.arc.style.setProperty("--p", 100); el.score.textContent = "100";
      el.status.textContent = "Terminé"; setVerdict(s.verdict, "check");
    };

    async function play(i) {
      const my = ++token, s = SCEN[i];
      showTab(i);
      if (reduced) return render(s);
      demo.dataset.state = "idle"; demo.dataset.phase = "scan";
      el.status.textContent = "Envoi"; el.hits.innerHTML = ""; el.arc.style.setProperty("--p", 0.5); el.score.textContent = "0";
      el.to.textContent = s.to; el.av.textContent = s.av; el.note.textContent = s.note;
      setVerdict("Sécurisation en cours", "lock");
      tween(el.amount, 0, s.amount, 800, my);
      await wait(900); if (my !== token) return;
      let pct = 0;
      for (let k = 0; k < s.steps.length; k++) {
        addStep(s.steps[k]);
        const next = Math.round(((k + 1) / s.steps.length) * 100);
        el.arc.style.setProperty("--p", next); tween(el.score, pct, next, 450, my); pct = next;
        await wait(560); if (my !== token) return;
      }
      demo.dataset.state = "allow"; demo.dataset.phase = "";
      el.status.textContent = "Terminé"; setVerdict(s.verdict, "check");
      if (!auto) return;
      await wait(3600);
      while ((document.hidden || !inView) && my === token) await wait(500);
      if (my === token && auto) play((i + 1) % SCEN.length);
    }

    tabs.forEach((t) => t.addEventListener("click", () => { auto = false; play(parseInt(t.dataset.i, 10)); }));
    if ("IntersectionObserver" in window) {
      new IntersectionObserver((en) => { inView = en[0].isIntersecting; }, { threshold: 0.2 }).observe(demo);
    }
    if (reduced) { auto = false; play(0); } else setTimeout(() => play(0), 700);
  }

  /* 3. curseur de score ----------------------------------------------------- */
  const rng = $("#decRange");
  if (rng) {
    const box = $("#decider"), out = $("#decOut"), score = $("#decScore"), title = $("#decTitle"), text = $("#decText"), items = $$(".levels li");
    const LV = {
      allow: ["Autorisé", "L'argent part tout de suite, sans friction."],
      review: ["Revue de routine", "Le transfert part. Une vérification de routine est ouverte pour un analyste."],
      hold: ["Fonds réservés", "L'argent est mis de côté jusqu'à la décision d'un analyste."],
      block: ["Opération refusée", "L'opération n'est pas exécutée."],
    };
    const levelOf = (v) => (v < 50 ? "allow" : v < 70 ? "review" : v < 90 ? "hold" : "block");
    const update = () => {
      const v = parseInt(rng.value, 10), l = levelOf(v);
      score.textContent = v; out.dataset.level = l; box.dataset.level = l;
      title.textContent = LV[l][0]; text.textContent = LV[l][1];
      items.forEach((li) => li.classList.toggle("on", li.dataset.l === l));
      rng.setAttribute("aria-valuetext", v + " sur 100, " + LV[l][0]);
    };
    let touched = false;
    rng.addEventListener("input", () => { touched = true; update(); });
    update();
    if (!reduced && "IntersectionObserver" in window) {
      const io = new IntersectionObserver((en) => {
        if (!en[0].isIntersecting) return; io.disconnect();
        const t0 = performance.now(), from = 6, to = 62;
        const tick = (t) => {
          if (touched) return;
          const p = Math.min(1, (t - t0) / 1800), e = 1 - Math.pow(1 - p, 3);
          rng.value = Math.round(from + (to - from) * e); update();
          if (p < 1) requestAnimationFrame(tick);
        };
        requestAnimationFrame(tick);
      }, { threshold: 0.5 });
      io.observe(box);
    }
  }
})();
