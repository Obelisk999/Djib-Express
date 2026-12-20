/* Djib Express — interactions du site (sans framework).
 *
 * 1. Menu mobile et menu « MLOps » (fermeture au clic extérieur).
 * 2. Copier l'ID Djib.
 * 3. Jauge de risque EN DIRECT sur la page Transfert : chaque saisie appelle
 *    /api/v1/risk/preview/ (simulation, aucun argent ne bouge) et affiche le
 *    score, la décision et les règles déclenchées AVANT la confirmation.
 * 4. Vérification du nom du destinataire (/api/v1/lookup/).
 * 5. Graphiques Chart.js du Centre de Contrôle, aux couleurs de la marque.
 */
(() => {
  "use strict";
  const $ = (s, r = document) => r.querySelector(s);
  const ARC = 282.7;
  const csrf = () => (document.cookie.match(/csrftoken=([^;]+)/) || [])[1] || "";
  const VERDICTS = {
    allow: "Autorisée : rien d'inhabituel",
    review: "Autorisée, avec vérification de routine",
    hold: "Fonds réservés le temps d'un contrôle",
    block: "Refusée par la protection anti-fraude",
  };
  const debounce = (fn, ms) => { let t; return (...a) => { clearTimeout(t); t = setTimeout(() => fn(...a), ms); }; };

  // 1. navigation -----------------------------------------------------------
  const burger = $("#navBurger"), drawer = $("#navDrawer");
  if (burger && drawer) {
    burger.addEventListener("click", () => {
      const open = drawer.classList.toggle("open");
      burger.setAttribute("aria-expanded", String(open));
    });
  }
  document.addEventListener("click", (e) => {
    document.querySelectorAll(".nav-menu[open]").forEach((d) => { if (!d.contains(e.target)) d.removeAttribute("open"); });
  });

  // 2. copier l'ID ------------------------------------------------------------
  document.querySelectorAll("[data-copy]").forEach((b) => b.addEventListener("click", async () => {
    try { await navigator.clipboard.writeText(b.dataset.copy); } catch (_) { return; }
    const old = b.textContent; b.textContent = "Copié"; setTimeout(() => { b.textContent = old; }, 1600);
  }));

  // 3. jauge de risque --------------------------------------------------------
  function paintMeter(meter, d) {
    const score = Math.max(0, Math.min(1, d.score || 0));
    meter.dataset.decision = d.decision || "allow";
    $(".fill", meter).style.strokeDashoffset = String(ARC * (1 - score));
    $(".needle-val b", meter).textContent = Math.round(score * 100);
    $(".verdict", meter).textContent = VERDICTS[d.decision] || "";
    const list = $(".rules", meter);
    list.replaceChildren();
    const hits = d.hits || [];
    hits.forEach((h) => {
      const li = document.createElement("li");
      li.innerHTML = '<span class="dot"></span><span><b></b><br><small></small></span>';
      li.querySelector("b").textContent = h.name;
      li.querySelector("small").textContent = h.description || "";
      list.appendChild(li);
    });
    if (!hits.length) {
      const li = document.createElement("li");
      li.innerHTML = '<span class="dot text-ok"></span><span>Aucune règle déclenchée</span>';
      list.appendChild(li);
    }
    $("[data-k=rules]", meter).textContent = Math.round((d.rule_score || 0) * 100);
    $("[data-k=ml]", meter).textContent = Math.round((d.ml_score || 0) * 100);
    if (d.rules_version) {
      $("[data-k=version]", meter).textContent =
        `Règles ${d.rules_version} · modèle ${d.model_version || "—"} · ${Math.round(d.latency_ms || 0)} ms`;
    }
  }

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
          body: JSON.stringify({ amount: amount.value, recipient_id: rid.value, description: desc ? desc.value : "" }),
        });
        if (res.ok) paintMeter(meter, await res.json());
      } catch (_) { /* la jauge est un confort : elle ne bloque jamais l'envoi */ }
    }, 450);

    const lookup = debounce(async () => {
      who.textContent = ""; who.classList.remove("bad");
      const v = rid.value.trim();
      if (!/^djib\d{5}$/i.test(v)) return;
      try {
        const res = await fetch(`/api/v1/lookup/?id=${encodeURIComponent(v)}`, { credentials: "same-origin" });
        if (res.ok) { const d = await res.json(); who.textContent = `✓ ${d.name}`; }
        else { who.textContent = "Aucun compte avec cet identifiant"; who.classList.add("bad"); }
      } catch (_) { /* silencieux */ }
    }, 350);

    [amount, rid, desc].filter(Boolean).forEach((el) => el.addEventListener("input", preview));
    rid.addEventListener("input", lookup);
    if (rid.value) { lookup(); }
    if (amount.value) { preview(); }
  }

  // 5. graphiques ---------------------------------------------------------------
  const charts = document.querySelectorAll("canvas[data-chart]");
  if (charts.length && window.Chart) {
    Chart.defaults.color = "#C9A680";
    Chart.defaults.font.family = "Montserrat, sans-serif";
    Chart.defaults.borderColor = "rgba(212,167,106,.08)";
    charts.forEach((c) => new Chart(c, JSON.parse(c.dataset.chart)));
  }
})();
