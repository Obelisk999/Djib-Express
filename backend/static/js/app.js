/* Djib Express — interactions (sans framework).
 * 1. Jauge de risque EN DIRECT sur la page « Envoyer » : à chaque saisie, appel
 *    à /api/v1/risk/preview/ (aucun argent ne bouge) → score, décision, règles.
 * 2. Vérification du nom du destinataire (/api/v1/lookup/).
 * 3. Démo de la page d'accueil : version pédagogique, 100 % locale, de 5 règles.
 */
(() => {
  "use strict";
  const $ = (s, r = document) => r.querySelector(s);
  const ARC = 282.7;
  const fmt = (n) => new Intl.NumberFormat("fr-FR").format(Math.round(n));
  const csrf = () => (document.cookie.match(/csrftoken=([^;]+)/) || [])[1] || "";
  const VERDICTS = {
    allow: "Autorisée : rien d'inhabituel",
    review: "Autorisée, avec vérification de routine",
    hold: "Fonds réservés le temps d'un contrôle",
    block: "Refusée par la protection anti-fraude",
  };

  function debounce(fn, ms) {
    let t;
    return (...a) => { clearTimeout(t); t = setTimeout(() => fn(...a), ms); };
  }

  function paintMeter(meter, data) {
    const score = Math.max(0, Math.min(1, data.score || 0));
    meter.dataset.decision = data.decision || "allow";
    $(".fill", meter).style.strokeDashoffset = String(ARC * (1 - score));
    $(".needle-val", meter).textContent = Math.round(score * 100);
    $(".verdict", meter).textContent = VERDICTS[data.decision] || "";
    const list = $(".rules", meter);
    list.innerHTML = "";
    (data.hits || []).forEach((h) => {
      const li = document.createElement("li");
      li.innerHTML = `<span class="dot"></span><span><b></b><br><small></small></span>`;
      li.querySelector("b").textContent = h.name;
      li.querySelector("small").textContent = h.description || "";
      list.appendChild(li);
    });
    if (!(data.hits || []).length) {
      const li = document.createElement("li");
      li.innerHTML = `<span class="dot" style="background:#1F9D5C"></span><span>Aucune règle déclenchée</span>`;
      list.appendChild(li);
    }
    const r = $("[data-k=rules]", meter), m = $("[data-k=ml]", meter);
    if (r) r.textContent = Math.round((data.rule_score || 0) * 100);
    if (m) m.textContent = Math.round((data.ml_score || 0) * 100);
    const v = $("[data-k=version]", meter);
    if (v && data.rules_version) v.textContent = `Règles ${data.rules_version} · modèle ${data.model_version} · ${Math.round(data.latency_ms)} ms`;
  }

  // ------------------------------------------------------------------ page Envoyer
  const form = $("#transfer-form");
  if (form) {
    const meter = $("#risk-meter");
    const amount = form.querySelector("[name=amount]");
    const rid = form.querySelector("[name=recipient_id]");
    const desc = form.querySelector("[name=description]");
    const who = $("#recipient-name");

    const preview = debounce(async () => {
      if (!amount.value || Number(amount.value) <= 0) return;
      try {
        const res = await fetch("/api/v1/risk/preview/", {
          method: "POST", credentials: "same-origin",
          headers: { "Content-Type": "application/json", "X-CSRFToken": csrf() },
          body: JSON.stringify({ amount: amount.value, recipient_id: rid.value, description: desc.value }),
        });
        if (res.ok) paintMeter(meter, await res.json());
      } catch (_) { /* la jauge est un confort : jamais bloquante */ }
    }, 450);

    const lookup = debounce(async () => {
      who.textContent = ""; who.classList.remove("bad");
      if (!/^djib\d{5}$/i.test(rid.value.trim())) return;
      const res = await fetch(`/api/v1/lookup/?id=${encodeURIComponent(rid.value.trim())}`, { credentials: "same-origin" });
      if (res.ok) { const d = await res.json(); who.textContent = `✓ ${d.name}`; }
      else { who.textContent = "Aucun compte avec cet identifiant"; who.classList.add("bad"); }
    }, 350);

    [amount, rid, desc].forEach((el) => el.addEventListener("input", preview));
    rid.addEventListener("input", lookup);
    document.querySelectorAll("[data-fill]").forEach((b) => b.addEventListener("click", () => {
      rid.value = b.dataset.fill; lookup(); preview(); amount.focus();
    }));
    if (rid.value) lookup();
  }

  // ------------------------------------------------------------------ démo landing
  const demo = $("#demo");
  if (demo) {
    const meter = $(".meter", demo);
    const get = (n) => demo.querySelector(`[name=${n}]`);
    const RULES = [
      { id: "drain", name: "Vidage du compte", description: "Plus de 90 % du solde vers un destinataire jamais payé.", s: 0.45,
        when: (x) => x.amount / x.balance > 0.9 && x.newRecipient },
      { id: "ato", name: "Prise de contrôle de compte", description: "Nouvel appareil, identifiants changés, nouveau destinataire.", s: 0.75,
        when: (x) => x.newDevice && x.pwd && x.newRecipient },
      { id: "sim", name: "SIM-swap récent", description: "La carte SIM a changé il y a moins de 72 h.", s: 0.8, when: (x) => x.sim },
      { id: "scam", name: "Arnaque au virement", description: "Motif typique d'arnaque vers un nouveau destinataire.", s: 0.5,
        when: (x) => /invest|gagnant|douane|crypto|urgent|code/i.test(x.desc) && x.newRecipient },
      { id: "night", name: "Nuit inhabituelle", description: "Opération entre 0 h et 5 h, jamais vue chez ce client.", s: 0.35,
        when: (x) => x.night && x.newDevice },
    ];
    const run = () => {
      const x = {
        amount: Number(get("amount").value || 0), balance: 120000, desc: get("desc").value,
        newRecipient: get("newRecipient").checked, newDevice: get("newDevice").checked,
        pwd: get("pwd").checked, sim: get("sim").checked, night: get("night").checked,
      };
      const hits = RULES.filter((r) => r.when(x));
      const score = 1 - hits.reduce((p, h) => p * (1 - h.s), 1);
      const decision = score >= 0.9 ? "block" : score >= 0.7 ? "hold" : score >= 0.5 ? "review" : "allow";
      paintMeter(meter, { score, decision, hits, rule_score: score, ml_score: 0 });
      $("#demo-amount").textContent = fmt(x.amount);
    };
    demo.addEventListener("input", run);
    run();
  }

  // ------------------------------------------------------------------ graphiques (centre de risque)
  document.querySelectorAll("canvas[data-chart]").forEach((c) => {
    if (!window.Chart) return;
    const d = JSON.parse(c.dataset.chart);
    Chart.defaults.color = "#8798A8";
    Chart.defaults.font.family = "Atkinson Hyperlegible";
    Chart.defaults.borderColor = "rgba(255,255,255,.06)";
    new Chart(c, d);
  });
})();
