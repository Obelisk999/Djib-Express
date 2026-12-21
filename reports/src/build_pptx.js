// Présentation de soutenance (PPTX) — Djib Express, Projet 5.
// Lancer depuis reports/src : `node build_pptx.js` → ../presentation_projet5.pptx
// Les chiffres viennent des notebooks exécutés (ml/notebooks) et de docs/04 ; les figures de ml/reports/figures.
const path = require("path");
const fs = require("fs");
const pptxgen = require("pptxgenjs");
const { applyTheme } = require("./apply_theme.js");

const ROOT = path.resolve(__dirname, "..", "..");
const FIG = (f) => path.join(ROOT, "ml/reports/figures", f);
const SHOT = (f) => path.join(ROOT, "reports/assets", f);
const OUT = path.join(ROOT, "reports/presentation_projet5.pptx");

// Palette du site Djib Expresse d'origine : noir chaud, or beige, bruns (mêmes couleurs que le site et l'app).
// Les clés gardent leur rôle : basalt = fond sombre, ghoubbet = accent, lagon = accent sur fond sombre, etc.
const HEX = { basalt: "0F0A05", ink2: "6B4226", salt: "FAF3EA", ghoubbet: "8B5E3C", acacia: "3F7D20",
  amber: "B8742A", etoile: "B83A2E", lagon: "D4A76A", mist: "F5E6D5", line: "E5C89F" };
const THEME = {
  name: "Djib Express", headFontFace: "Cambria", bodyFontFace: "Calibri",
  colors: { dk1: HEX.basalt, lt1: "FFFFFF", dk2: HEX.ink2, lt2: HEX.salt,
    accent1: HEX.ghoubbet, accent2: HEX.acacia, accent3: HEX.amber, accent4: HEX.etoile,
    accent5: HEX.lagon, accent6: HEX.mist, hlink: HEX.ghoubbet, folHlink: HEX.ink2 },
};

const pres = new pptxgen();
pres.layout = "LAYOUT_WIDE"; // 13,33 × 7,5 in
pres.theme = { headFontFace: THEME.headFontFace, bodyFontFace: THEME.bodyFontFace };
pres.title = "Djib Express — détection de fraude et MLOps";
pres.author = "Abdoulrazak Houssein Mahamoud";
const C = pres.SchemeColor;
const W = 13.333, H = 7.5, M = 0.6;

// ---------------------------------------------------------------- layouts
pres.defineSlideMaster({
  title: "DARK", background: { color: HEX.basalt },
  objects: [
    { placeholder: { options: { name: "title", type: "title", x: M, y: 2.2, w: 9.2, h: 2.0, fontSize: 40, bold: true, align: "left", color: C.background1, valign: "bottom" }, text: "" } },
    { placeholder: { options: { name: "body", type: "body", x: M, y: 4.35, w: 9.2, h: 1.2, fontSize: 18, align: "left", color: C.accent6, valign: "top" }, text: "" } },
  ],
});
pres.defineSlideMaster({
  title: "CONTENT", background: { color: "FFFFFF" },
  margin: [0.5, 0.6, 0.6, 0.6],
  objects: [
    { placeholder: { options: { name: "title", type: "title", x: M, y: 0.35, w: W - 2 * M, h: 0.9, fontSize: 32, bold: true, color: C.text1, valign: "middle", align: "left", margin: 0 }, text: "" } },
    { text: { text: "Djib Express · Projet 5 · M2 MLOps", options: { x: M, y: H - 0.45, w: 6, h: 0.3, fontSize: 10, color: C.text2, margin: 0 } } },
  ],
  slideNumber: { x: W - M - 0.6, y: H - 0.45, w: 0.6, h: 0.3, fontSize: 10, color: HEX.ink2, align: "right" },
});

// ---------------------------------------------------------------- helpers
function fit(file, box) { // image centrée dans une boîte, proportions gardées
  const b = fs.readFileSync(file), iw = b.readUInt32BE(16), ih = b.readUInt32BE(20);
  const s = Math.min(box.w / iw, box.h / ih), w = iw * s, h = ih * s;
  return { path: file, x: box.x + (box.w - w) / 2, y: box.y + (box.h - h) / 2, w, h };
}
function card(slide, x, y, w, h, fill, name) {
  slide.addShape(pres.shapes.ROUNDED_RECTANGLE, { x, y, w, h, rectRadius: 0.12, fill: { color: fill }, line: { color: fill }, objectName: name });
}
function text(slide, t, o) { slide.addText(t, { isTextBox: true, margin: 0, valign: "top", fontSize: 16, color: C.text1, ...o }); }
function content(title, section) {
  const s = pres.addSlide({ masterName: "CONTENT", sectionTitle: section });
  s.addText(title, { placeholder: "title" });
  return s;
}
const chartText = { catAxisLabelFontFace: "+mn-lt", valAxisLabelFontFace: "+mn-lt", dataLabelFontFace: "+mn-lt",
  legendFontFace: "+mn-lt", titleFontFace: "+mn-lt", catAxisLabelColor: HEX.ink2, valAxisLabelColor: HEX.ink2,
  catAxisLabelFontSize: 12, valAxisLabelFontSize: 11, dataLabelFontSize: 12, dataLabelColor: HEX.basalt };

// ================================================================ 1. Titre
pres.addSection({ title: "Ouverture" });
let s = pres.addSlide({ masterName: "DARK", sectionTitle: "Ouverture" });
text(s, "Projet 5 — Détection d'anomalies", { x: M, y: 1.55, w: 8, h: 0.5, fontSize: 18, bold: true, color: C.accent5 });
s.addText("Djib Express : de la détection de fraude non supervisée à un système MLOps", { placeholder: "title" });
s.addText("Abdoulrazak Houssein Mahamoud & co-auteur·e  ·  Master 2, Déploiement des modèles d'IA  ·  Décembre 2026", { placeholder: "body" });
// Jauge de risque : le motif signature de l'application
s.addShape(pres.shapes.BLOCK_ARC, { x: 10.2, y: 1.2, w: 2.6, h: 2.6, angleRange: [180, 0], arcThicknessRatio: 0.2, fill: { color: HEX.ink2 }, line: { color: HEX.ink2 }, objectName: "jauge fond" });
s.addShape(pres.shapes.BLOCK_ARC, { x: 10.2, y: 1.2, w: 2.6, h: 2.6, angleRange: [180, 340], arcThicknessRatio: 0.2, fill: { color: HEX.etoile }, line: { color: HEX.etoile }, objectName: "jauge valeur" });
text(s, "94", { x: 10.2, y: 2.05, w: 2.6, h: 0.8, fontSize: 40, bold: true, color: C.background1, align: "center" });
text(s, "Refusé par la protection", { x: 10.0, y: 2.85, w: 3.0, h: 0.4, fontSize: 13, color: C.accent6, align: "center" });
s.addNotes("Bonjour. Le sujet demandait de détecter des fraudes bancaires sans étiquettes, avec Isolation Forest et One-Class SVM ou LOF. Nous sommes partis de ce sujet et l'avons transformé en système complet : un modèle, un moteur de règles, un site, une application mobile et un agent IA de veille, en appliquant le cours MLOps. La jauge à droite est l'élément central de l'interface : elle montre au client, avant qu'il confirme, ce que le moteur va décider.");

// ================================================================ 2. Le problème
pres.addSection({ title: "Problème et audit" });
s = content("La fraude est rare, coûteuse et change vite", "Problème et audit");
const stats = [["284 807", "transactions Kaggle (2 jours, cartes européennes)"], ["0,17 %", "de fraudes : 492 cas, 1 sur 578"], ["82 557", "opérations mobile money Djib simulées, 12 scénarios"]];
stats.forEach(([n, l], i) => {
  const x = M + i * 4.1;
  card(s, x, 1.6, 3.8, 2.4, HEX.salt, "stat " + i);
  text(s, n, { x: x + 0.3, y: 1.85, w: 3.2, h: 1.0, fontSize: 48, bold: true, color: i === 1 ? C.accent4 : C.accent1 });
  text(s, l, { x: x + 0.3, y: 2.95, w: 3.2, h: 0.9, fontSize: 15, color: C.text2 });
});
text(s, [
  { text: "Pourquoi le non supervisé ? ", options: { bold: true } },
  { text: "les nouvelles fraudes n'ont pas encore d'étiquette.", options: { breakLine: true } },
  { text: "Pourquoi l'accuracy ne sert à rien ? ", options: { bold: true } },
  { text: "un modèle qui dit toujours « légitime » obtient 99,83 %.", options: { breakLine: true } },
  { text: "Notre métrique : ", options: { bold: true } },
  { text: "PR-AUC et rappel pour un budget d'alertes que l'équipe de contrôle peut traiter." },
], { x: M, y: 4.6, w: W - 2 * M, h: 2.0, fontSize: 19, paraSpaceAfter: 12 });
s.addNotes("Le jeu Kaggle compte 284 807 transactions dont 492 fraudes. Avec ce déséquilibre, l'accuracy est trompeuse. Nous mesurons donc la PR-AUC et le rappel à budget d'alertes fixé. Pour relier le modèle à une vraie application, nous avons simulé 82 557 opérations mobile money djiboutiennes avec 12 scénarios de fraude.");

// ================================================================ 3. Audit
s = content("L'existant marchait dans Jupyter, pas en production", "Problème et audit");
const audit = [
  ["Fuite de données", "LOF entraîné avec toutes les fraudes : 6,4 % au lieu de 0,17 %. Résultats inexploitables.", HEX.etoile],
  ["Score après le débit", "L'argent quittait le compte avant le contrôle anti-fraude.", HEX.etoile],
  ["Rien de versionné", "Ni données, ni modèles, ni règles : impossible de dire quelle version a bloqué un client.", HEX.amber],
  ["Aucun test", "tests.py vide, secrets en clair, DEBUG=True, aucun lien entre le modèle et le site.", HEX.amber],
];
audit.forEach(([t, d, col], i) => {
  const x = M + (i % 2) * 6.15, y = 1.55 + Math.floor(i / 2) * 2.45;
  card(s, x, y, 5.9, 2.15, HEX.salt, "audit " + i);
  s.addShape(pres.shapes.OVAL, { x: x + 0.3, y: y + 0.32, w: 0.42, h: 0.42, fill: { color: col }, line: { color: col }, objectName: "pastille " + i });
  text(s, t, { x: x + 0.9, y: y + 0.3, w: 4.7, h: 0.5, fontSize: 20, bold: true });
  text(s, d, { x: x + 0.9, y: y + 0.85, w: 4.7, h: 1.2, fontSize: 15, color: C.text2 });
});
s.addNotes("L'audit du projet de départ a relevé seize défauts, dont quatre critiques. Le plus grave côté ML est une fuite : LOF était entraîné sur un échantillon contenant toutes les fraudes. Côté application, le score était calculé après le débit. Rien n'était versionné ni testé. Le projet s'arrêtait à l'étape Deployment de CRISP-DM.");

// ================================================================ 4. Cours → projet
pres.addSection({ title: "Cours et méthode" });
s = content("Chaque principe du cours a un fichier dans le dépôt", "Cours et méthode");
const hdr = (t) => ({ text: t, options: { bold: true, color: HEX.basalt, fill: { color: HEX.mist } } });
const rows = [
  [hdr("Notion du cours"), hdr("Mise en œuvre"), hdr("Où")],
  ["Continuous Integration", "ruff + 71 tests + build Docker à chaque push", "ci.yml"],
  ["Continuous Training", "ré-entraînement hebdomadaire ou demandé par l'agent", "ct.yml"],
  ["Continuous Monitoring", "PSI par variable, taux d'alertes, latence p50 / p95", "monitoring.py"],
  ["Version everything", "hash des données, registre de modèles, règles versionnées", "registry.json"],
  ["Model-in / as-a-service", "scoring dans Django ou via FastAPI, au choix", "serving/"],
  ["Shadow, champion / challenger", "la version staging score en silence avant promotion", "registry.py"],
  ["IA à haut risque", "jamais de gel par le ML seul, humain dans la boucle", "scoring.py"],
];
s.addTable(rows, { x: M, y: 1.5, w: W - 2 * M, colW: [3.4, 6.2, 2.53], fontSize: 15, color: HEX.basalt,
  border: { type: "solid", pt: 0.75, color: HEX.line }, rowH: 0.56, valign: "middle", margin: [0.05, 0.12, 0.05, 0.12] });
s.addNotes("Nous avons relié chaque notion du cours de M. Cergol à un élément concret. Les quatre boucles CI, CD, CT et CM existent sous forme de workflows GitHub Actions. Tout est versionné. Les deux modes de service présentés en cours sont implémentés et interchangeables par une variable d'environnement. Enfin, la détection de fraude touche l'accès à un service essentiel : le modèle seul ne peut jamais geler l'argent d'un client.");

// ================================================================ 5. Résultats Kaggle
pres.addSection({ title: "Résultats" });
s = content("Isolation Forest est le meilleur modèle sans étiquettes", "Résultats");
s.addChart(pres.charts.BAR, [{ name: "PR-AUC (test)", labels: ["Isolation Forest", "One-Class SVM", "LOF (novelty)", "XGBoost (supervisé, plafond)"], values: [0.279, 0.100, 0.036, 0.762] }], {
  x: M, y: 1.45, w: 6.6, h: 4.9, barDir: "bar", chartColors: [HEX.ghoubbet, HEX.lagon, HEX.lagon, HEX.ink2], varyColors: true,
  showValue: true, dataLabelPosition: "outEnd", dataLabelFormatCode: "0.000", valAxisMaxVal: 1, valAxisHidden: true,
  valGridLine: { style: "none" }, catGridLine: { style: "none" }, showLegend: false, catAxisOrientation: "maxMin",
  showTitle: true, title: "PR-AUC sur le jeu de test (hasard = 0,0017)", titleFontSize: 14, titleColor: HEX.basalt, ...chartText,
});
s.addImage({ ...fit(FIG("kaggle_budget_recall.png"), { x: 7.45, y: 1.5, w: 5.3, h: 3.4 }), altText: "Rappel selon le budget d'alertes" });
text(s, [
  { text: "En revoyant 1 % des transactions, Isolation Forest attrape 64 % des fraudes.", options: { breakLine: true } },
  { text: "Robuste au bruit (Spearman 0,999), mais la PR-AUC tombe à 0,033 en split chronologique : la fraude dérive." },
], { x: 7.45, y: 5.05, w: 5.3, h: 1.4, fontSize: 15, color: C.text2, paraSpaceAfter: 6 });
s.addNotes("Isolation Forest obtient une PR-AUC de 0,279, cent soixante fois mieux que le hasard. One-Class SVM et LOF font moins bien. XGBoost supervisé sert de plafond : 0,762. Le point le plus important pour un cours MLOps est le split chronologique : la PR-AUC s'effondre à 0,033. C'est une dérive de concept, et c'est ce qui justifie la surveillance et le ré-entraînement continus.");

// ================================================================ 6. Moteur hybride
s = content("Règles + ML : 86 % des fraudes détectées, 0,4 % de clients gênés", "Résultats");
s.addChart(pres.charts.BAR, [
  { name: "Précision", labels: ["Règles seules", "Isolation Forest seul", "Hybride"], values: [0.71, 0.49, 0.41] },
  { name: "Rappel", labels: ["Règles seules", "Isolation Forest seul", "Hybride"], values: [0.81, 0.77, 0.86] },
], {
  x: M, y: 1.45, w: 6.9, h: 4.9, barDir: "col", barGrouping: "clustered", chartColors: [HEX.lagon, HEX.ghoubbet],
  showValue: true, dataLabelPosition: "outEnd", dataLabelFormatCode: "0.00", valAxisMaxVal: 1, valAxisHidden: true,
  valGridLine: { style: "none" }, catGridLine: { style: "none" }, showLegend: true, legendPos: "t", legendFontSize: 12,
  showTitle: true, title: "Période de test chronologique, 23 289 opérations Djib", titleFontSize: 14, titleColor: HEX.basalt, ...chartText,
});
card(s, 7.85, 1.5, 4.9, 1.45, HEX.basalt, "formule");
text(s, "risque = 1 − (1 − règles) × (1 − 0,5 × ML)", { x: 8.1, y: 1.65, w: 4.5, h: 0.5, fontSize: 16, bold: true, color: C.background1 });
text(s, "21 règles versionnées en YAML, combinées en « OU bruité »", { x: 8.1, y: 2.2, w: 4.5, h: 0.6, fontSize: 14, color: C.accent6 });
const dec = [["allow", "< 0,50", HEX.acacia], ["review", "0,50", HEX.lagon], ["hold", "0,70", HEX.amber], ["block", "0,90", HEX.etoile]];
dec.forEach(([n, v, col], i) => {
  const y = 3.2 + i * 0.62;
  s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x: 7.85, y, w: 1.4, h: 0.48, rectRadius: 0.24, fill: { color: col }, line: { color: col }, objectName: "décision " + n });
  text(s, n, { x: 7.85, y, w: 1.4, h: 0.48, fontSize: 15, bold: true, color: C.background1, align: "center", valign: "middle" });
  text(s, v, { x: 9.45, y, w: 3.3, h: 0.48, fontSize: 15, valign: "middle" });
});
text(s, "Le ML seul ne dépasse jamais « review » : un humain décide du gel.", { x: 7.85, y: 5.75, w: 4.9, h: 0.6, fontSize: 14, italic: true, color: C.text2 });
s.addNotes("Sur les données Djib, nous combinons 21 règles métier et le modèle comportemental. La formule est un OU bruité : chaque signal faible renforce les autres. L'hybride atteint 86 % de rappel avec une PR-AUC de 0,82, et seulement 0,4 % des clients légitimes voient leur argent mis en attente. Garde-fou : le score ML seul ne peut pas dépasser le niveau revue.");

// ================================================================ 7. Par scénario
s = content("Règles et ML se complètent selon le type de fraude", "Résultats");
s.addImage({ ...fit(FIG("djib_recall_by_scenario.png"), { x: M, y: 1.4, w: 8.4, h: 5.2 }), altText: "Rappel par scénario de fraude" });
const comp = [["Les règles excellent", "SIM-swap, arnaques au virement, retraits éclair : des schémas connus et explicables.", HEX.ghoubbet],
  ["Le ML rattrape", "smurfing, identités synthétiques, comportements nouveaux sans règle écrite.", HEX.acacia],
  ["Ensemble", "le meilleur rappel sur presque tous les scénarios.", HEX.basalt]];
comp.forEach(([t, d, col], i) => {
  const y = 1.55 + i * 1.65;
  card(s, 9.3, y, 3.43, 1.45, HEX.salt, "complément " + i);
  text(s, t, { x: 9.5, y: y + 0.15, w: 3.1, h: 0.4, fontSize: 16, bold: true, color: col });
  text(s, d, { x: 9.5, y: y + 0.55, w: 3.1, h: 0.85, fontSize: 13, color: C.text2 });
});
s.addNotes("Ce graphique montre le rappel par scénario. Les règles couvrent parfaitement les fraudes connues comme le SIM-swap. Le modèle rattrape le smurfing et les identités synthétiques. C'est l'argument pour un système hybride plutôt qu'un seul modèle.");

// ================================================================ 8. Architecture
pres.addSection({ title: "Système" });
s = content("Une boucle MLOps complète, du fichier brut à la décision", "Système");
const steps = [["Données", "validation, Parquet, hash SHA-256"], ["Features", "une seule définition, train = serving"],
  ["Entraînement", "IF · OCSVM · LOF, quality gates"], ["Registre", "staging → production, rollback"],
  ["Service", "Django ou FastAPI, ONNX"], ["Monitoring", "PSI, alertes, shadow"]];
const sw = 1.85, gap = 0.22;
steps.forEach(([t, d], i) => {
  const x = M + i * (sw + gap);
  card(s, x, 1.75, sw, 2.0, i % 2 ? HEX.salt : HEX.mist, "étape " + i);
  s.addShape(pres.shapes.OVAL, { x: x + 0.2, y: 1.95, w: 0.48, h: 0.48, fill: { color: HEX.ghoubbet }, line: { color: HEX.ghoubbet }, objectName: "numéro " + i });
  text(s, String(i + 1), { x: x + 0.2, y: 1.95, w: 0.48, h: 0.48, fontSize: 15, bold: true, color: C.background1, align: "center", valign: "middle" });
  text(s, t, { x: x + 0.2, y: 2.55, w: sw - 0.35, h: 0.4, fontSize: 16, bold: true });
  text(s, d, { x: x + 0.2, y: 2.95, w: sw - 0.35, h: 0.75, fontSize: 12, color: C.text2 });
  if (i < steps.length - 1) s.addShape(pres.shapes.ISOSCELES_TRIANGLE, { x: x + sw + 0.01, y: 2.66, w: 0.2, h: 0.16, rotate: 90, fill: { color: HEX.ink2 }, line: { color: HEX.ink2 }, objectName: "flèche " + i });
});
s.addShape(pres.shapes.ROUNDED_RECTANGLE, { x: M, y: 4.2, w: W - 2 * M, h: 1.0, rectRadius: 0.12, fill: { color: HEX.basalt }, line: { color: HEX.basalt }, objectName: "boucle agent" });
text(s, [{ text: "Agent IA de veille  ", options: { bold: true, color: HEX.lagon } },
  { text: "lit les nouvelles méthodes de fraude → propose une règle → la rejoue sur 82 557 opérations → l'administrateur valide → ré-entraînement si besoin", options: { color: "FFFFFF" } }],
{ x: M + 0.3, y: 4.2, w: W - 2 * M - 0.6, h: 1.0, fontSize: 15, valign: "middle" });
text(s, [
  { text: "CI à chaque push · CT chaque semaine ou à la demande de l'agent · CM en continu dans le Centre de Contrôle", options: { breakLine: true } },
  { text: "Docker : 4 services (PostgreSQL, Django, FastAPI, agent). Les images sont écrites mais n'ont pas été construites localement." },
], { x: M, y: 5.5, w: W - 2 * M, h: 1.0, fontSize: 14, color: C.text2, paraSpaceAfter: 6 });
s.addNotes("Voici la chaîne complète. Les données sont validées et hachées. Les features ont une seule définition pour l'entraînement et le service, ce qui évite le training/serving skew. Les modèles passent des quality gates avant d'entrer au registre. Le service charge la version production, la version staging tourne en shadow. Au-dessus, l'agent de veille ferme la boucle. Honnêtement : les Dockerfiles sont écrits mais Docker n'était pas lancé sur notre machine, le CI les construit.");

// ================================================================ 9. Site
s = content("Le site : la protection visible avant chaque envoi", "Système");
s.addImage({ ...fit(SHOT("site_transfer.png"), { x: M, y: 1.4, w: 5.95, h: 3.75 }), altText: "Espace client : envoi avec jauge de risque" });
s.addImage({ ...fit(SHOT("risk_case.png"), { x: 6.78, y: 1.4, w: 5.95, h: 3.75 }), altText: "Centre de Contrôle : alerte IA" });
text(s, [{ text: "Espace client", options: { bold: true, breakLine: true } }, { text: "La jauge et les raisons s'affichent pendant la saisie, avant la confirmation." }],
  { x: M, y: 5.35, w: 5.95, h: 1.1, fontSize: 15, color: C.text2 });
text(s, [{ text: "Centre de Contrôle (administrateurs)", options: { bold: true, breakLine: true } }, { text: "Signaux calculés, règles déclenchées, versions : chaque décision est traçable." }],
  { x: 6.78, y: 5.35, w: 5.95, h: 1.1, fontSize: 15, color: C.text2 });
s.addNotes("Nous sommes partis du site Djib Expresse livré avec le projet, sans le réécrire : mêmes pages, mêmes textes, mêmes wallets et la même identité noir et or, modernisée. À gauche, le client voit la jauge de risque en direct : ici 250 000 francs avec le motif frais de douane urgent, refusé avec un score de 94, et les raisons s'affichent avant la confirmation. À droite, l'administrateur voit dans le Centre de Contrôle pourquoi l'opération a été retenue, avec la version des règles et du modèle, et tranche : fraude, faux positif ou escalade.");

// ================================================================ 10. Agent
s = content("L'agent de veille transforme un article en règle testée", "Système");
const loop = ["Collecter (RSS, actualités)", "Filtrer la pertinence", "Analyser (Claude ou heuristique)", "Traduire en DSL sûr", "Rejouer sur l'historique", "Validation humaine", "Ré-entraîner si besoin"];
loop.forEach((t, i) => {
  const y = 1.5 + i * 0.68;
  s.addShape(pres.shapes.OVAL, { x: M, y, w: 0.46, h: 0.46, fill: { color: i === 5 ? HEX.amber : HEX.ghoubbet }, line: { color: i === 5 ? HEX.amber : HEX.ghoubbet }, objectName: "pas " + i });
  text(s, String(i + 1), { x: M, y, w: 0.46, h: 0.46, fontSize: 14, bold: true, color: C.background1, align: "center", valign: "middle" });
  text(s, t, { x: M + 0.65, y, w: 4.4, h: 0.46, fontSize: 16, valign: "middle" });
});
const hdr2 = (t) => ({ text: t, options: { bold: true, fill: { color: HEX.mist } } });
s.addTable([
  [hdr2("Technique (flux de démo)"), hdr2("Faux positifs"), hdr2("Verdict")],
  ["SIM-swap", "0", { text: "publiable", options: { color: HEX.acacia, bold: true } }],
  ["Vishing OTP", "1,45 %", { text: "bloquée par le garde-fou", options: { color: HEX.etoile, bold: true } }],
  ["Mules", "0", { text: "publiable", options: { color: HEX.acacia, bold: true } }],
  ["Voix clonée par IA", "0", { text: "publiable", options: { color: HEX.acacia, bold: true } }],
  ["Logiciel malveillant", "0", { text: "rappel nul → ré-entraînement", options: { color: HEX.amber, bold: true } }],
], { x: 5.9, y: 1.5, w: 6.83, colW: [2.6, 1.5, 2.73], fontSize: 15, color: HEX.basalt, rowH: 0.55, valign: "middle",
  border: { type: "solid", pt: 0.75, color: HEX.line }, margin: [0.05, 0.12, 0.05, 0.12] });
text(s, "Sûr par construction : pas d'exécution de code, poids ≤ 0,6, jamais « block », publication après validation d'un administrateur.",
  { x: 5.9, y: 5.15, w: 6.83, h: 0.9, fontSize: 14, italic: true, color: C.text2 });
s.addNotes("L'agent répond à la consigne de suivre en temps réel les nouvelles méthodes de fraude. Il lit des flux de sécurité, extrait la technique, la traduit dans le langage de règles, puis mesure ses faux positifs sur 82 557 opérations avant de la proposer. Sur le flux de démonstration, la règle OTP est bloquée par le garde-fou de faux positifs, et le logiciel malveillant n'a aucun exemple : l'agent demande alors un ré-entraînement. Rien n'est publié sans validation humaine.");

// ================================================================ 11. Mobile
s = content("L'application Flutter : les mêmes écrans, la même API", "Système");
const groups = [["Public", "Accueil « jouez le fraudeur », connexion, inscription"], ["Client", "Tableau de bord, envoi avec jauge, reçu, dépôts et retraits, historique, alertes, sécurité"],
  ["Administrateur", "Centre de Contrôle : alertes IA, dépôts et retraits, utilisateurs, veille IA"]];
groups.forEach(([t, d], i) => {
  const x = M + i * 4.1;
  card(s, x, 1.55, 3.8, 2.5, i === 2 ? HEX.basalt : HEX.salt, "espace " + i);
  text(s, t, { x: x + 0.3, y: 1.8, w: 3.2, h: 0.5, fontSize: 22, bold: true, color: i === 2 ? C.accent5 : C.accent1 });
  text(s, d, { x: x + 0.3, y: 2.4, w: 3.2, h: 1.5, fontSize: 15, color: i === 2 ? C.background1 : C.text2 });
});
text(s, [
  { text: "Le moteur reste côté serveur : ", options: { bold: true } }, { text: "l'app reçoit les nouvelles règles de l'agent sans mise à jour du store (sondage de la version toutes les 30 s).", options: { breakLine: true } },
  { text: "Sécurité : ", options: { bold: true } }, { text: "jeton dans le stockage chiffré, identifiant d'appareil pour les règles de prise de contrôle de compte.", options: { breakLine: true } },
  { text: "État : ", options: { bold: true } }, { text: "code complet, API vérifiée (20 points d’entrée), mais app non compilée (SDK Flutter absent). Première étape : flutter analyze." },
], { x: M, y: 4.4, w: W - 2 * M, h: 2.2, fontSize: 16, paraSpaceAfter: 8 });
s.addNotes("L'application Flutter reprend les écrans du site et utilise la même API REST. Le point clé est que le moteur de décision reste côté serveur : quand l'agent publie une règle, l'application la reçoit sans nouvelle version sur le store. Pour être transparents : le SDK Flutter n'était pas installé, le code a été écrit et relu mais pas encore compilé.");

// ================================================================ 12. Limites
pres.addSection({ title: "Conclusion" });
s = content("Limites et suite", "Conclusion");
const lim = [["Données simulées", "Les 82 557 opérations Djib sont synthétiques : à recalibrer sur de vraies données d'opérateur."],
  ["Dérive de concept", "PR-AUC 0,033 en split chronologique : le ré-entraînement continu est indispensable."],
  ["Non vérifié ici", "Images Docker non construites localement, application Flutter non compilée."],
  ["Production réelle", "Registre dans git pour le projet ; en production, DVC ou MLflow avec stockage objet."]];
lim.forEach(([t, d], i) => {
  const x = M + (i % 2) * 6.15, y = 1.55 + Math.floor(i / 2) * 2.45;
  card(s, x, y, 5.9, 2.15, HEX.salt, "limite " + i);
  text(s, t, { x: x + 0.35, y: y + 0.3, w: 5.2, h: 0.5, fontSize: 20, bold: true, color: C.accent1 });
  text(s, d, { x: x + 0.35, y: y + 0.85, w: 5.2, h: 1.1, fontSize: 15, color: C.text2 });
});
s.addNotes("Nos limites. Les données Djib sont simulées. La dérive temporelle est forte. Deux éléments n'ont pas pu être vérifiés sur notre machine : la construction des images Docker et la compilation Flutter. Enfin, le registre est dans git pour faciliter la correction ; en production nous utiliserions DVC ou MLflow.");

// ================================================================ 13. Conclusion
s = pres.addSlide({ masterName: "DARK", sectionTitle: "Conclusion" });
s.addText("Du notebook au système : la fraude détectée avant que l'argent parte", { placeholder: "title" });
s.addText("Site Djib Expresse modernisé · app Flutter · app Streamlit · 3 notebooks · rapports · cette présentation", { placeholder: "body" });
const fin = [["0,86", "rappel hybride"], ["0,4 %", "clients légitimes retenus"], ["71", "tests automatisés"], ["21", "règles versionnées"]];
fin.forEach(([n, l], i) => {
  const x = M + i * 3.05;
  text(s, n, { x, y: 5.55, w: 2.8, h: 0.8, fontSize: 36, bold: true, color: C.accent5 });
  text(s, l, { x, y: 6.35, w: 2.8, h: 0.4, fontSize: 14, color: C.accent6 });
});
s.addNotes("Pour conclure : nous sommes passés d'un notebook et d'un site déconnectés à un système où la fraude est évaluée avant le débit, avec 86 % de rappel, 0,4 % de clients gênés, 71 tests et des règles qui évoluent grâce à l'agent sous contrôle humain. Merci, nous sommes prêts pour vos questions.");

(async () => {
  await pres.writeFile({ fileName: OUT });
  await applyTheme(OUT, THEME);
  console.log("écrit", OUT);
})();
