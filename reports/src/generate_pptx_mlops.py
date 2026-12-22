"""
Présentation de soutenance Djib Express, construite étape par étape du cycle MLOps.

    python reports/src/generate_pptx_mlops.py
    -> reports/Presentation_MLOps_Djib_Express.pptx   (ou DJIB_PPTX_OUT=chemin)

15 diapositives, palette « Violet » de l'application web. Toutes les valeurs viennent
des rapports d'entraînement (ml/reports/*.json), du registre et de l'audit du cours
(docs/09_audit_cours_etape_par_etape.md).
"""
from __future__ import annotations

import json
import os
from pathlib import Path

from PIL import Image
from pptx import Presentation
from pptx.chart.data import CategoryChartData
from pptx.dml.color import RGBColor
from pptx.enum.chart import XL_CHART_TYPE, XL_LABEL_POSITION
from pptx.enum.shapes import MSO_CONNECTOR, MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.util import Inches, Pt

ROOT = Path(__file__).resolve().parents[2]
ASSETS = ROOT / "reports" / "assets"
REPORTS = ROOT / "ml" / "reports"
OUTPUT = Path(os.environ.get("DJIB_PPTX_OUT") or ROOT / "reports" / "Presentation_MLOps_Djib_Express.pptx")

# ---------------------------------------------------------------- palette « Violet » du site
VIOLET = RGBColor(0x5B, 0x2B, 0xE0)
DEEP = RGBColor(0x2A, 0x0B, 0x86)
BAND = RGBColor(0x3A, 0x0F, 0xA8)
LILAC = RGBColor(0xC4, 0xB5, 0xFD)
TINT = RGBColor(0xEF, 0xEB, 0xFF)        # fond des cartes
SOFT = RGBColor(0xF7, 0xF6, 0xFD)
INK = RGBColor(0x15, 0x12, 0x3A)
TEXT2 = RGBColor(0x4B, 0x48, 0x70)
MUTED = RGBColor(0x7E, 0x7A, 0xA0)
LINE = RGBColor(0xDD, 0xD8, 0xF2)
WHITE = RGBColor(0xFF, 0xFF, 0xFF)
OK = RGBColor(0x16, 0xA3, 0x4A)
WARN = RGBColor(0xC2, 0x6D, 0x05)
BAD = RGBColor(0xDC, 0x26, 0x26)
GREY = RGBColor(0xB8, 0xB3, 0xD6)
FONT = "Segoe UI"
FONT_B = "Segoe UI Semibold"

W, H = 13.333, 7.5
STEPS = ["Cadrage", "Données", "Préparation", "Modèles", "Évaluation", "Registre", "Serving", "CI/CD", "Monitoring"]


def load(name: str) -> dict:
    return json.loads((REPORTS / name).read_text(encoding="utf-8"))


K = load("metrics_kaggle.json")
MD = load("manifest_djib.json")
DJ = load("metrics_djib.json")


# ---------------------------------------------------------------- briques
def text(slide, x, y, w, h, parts, size=14, color=INK, bold=False, align=PP_ALIGN.LEFT,
         anchor=MSO_ANCHOR.TOP, font=FONT, spacing=1.1, name=None):
    """parts : str, ou liste de paragraphes ; chaque paragraphe est str ou liste de (texte, options)."""
    tb = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    if name:
        tb.name = name
    tf = tb.text_frame
    tf.word_wrap = True
    tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0
    tf.vertical_anchor = anchor
    paras = parts if isinstance(parts, list) else [parts]
    for i, para in enumerate(paras):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.alignment = align
        p.line_spacing = spacing
        runs = para if isinstance(para, list) else [(para, {})]
        for t, o in runs:
            r = p.add_run()
            r.text = t.replace(" %", "\u00a0%").replace(" :", "\u00a0:")
            f = r.font
            f.name = o.get("font", FONT_B if o.get("bold", bold) else font)
            f.size = Pt(o.get("size", size))
            f.bold = False
            f.color.rgb = o.get("color", color)
        if isinstance(para, list) and para and para[0][1].get("space"):
            p.space_before = Pt(para[0][1]["space"])
    return tb


def box(slide, x, y, w, h, fill=TINT, line=None, radius=0.12, shape=MSO_SHAPE.ROUNDED_RECTANGLE, name=None):
    s = slide.shapes.add_shape(shape, Inches(x), Inches(y), Inches(w), Inches(h))
    if name:
        s.name = name
    if shape == MSO_SHAPE.ROUNDED_RECTANGLE:
        s.adjustments[0] = radius
    if fill is None:
        s.fill.background()
    else:
        s.fill.solid()
        s.fill.fore_color.rgb = fill
    if line is None:
        s.line.fill.background()
    else:
        s.line.color.rgb = line
        s.line.width = Pt(1)
    s.shadow.inherit = False
    s.text_frame.text = ""
    return s


def picture(slide, path: Path, x, y, w, h, border=True):
    """Image ajustée dans la boîte (x, y, w, h), centrée, sans déformation."""
    iw, ih = Image.open(path).size
    r = min(w / iw, h / ih)
    pw, ph = iw * r, ih * r
    px, py = x + (w - pw) / 2, y + (h - ph) / 2
    pic = slide.shapes.add_picture(str(path), Inches(px), Inches(py), Inches(pw), Inches(ph))
    if border:
        pic.line.color.rgb = LINE
        pic.line.width = Pt(0.75)
    return pic


def arrow(slide, x1, y1, x2, y2, color=MUTED, width=1.5):
    c = slide.shapes.add_connector(MSO_CONNECTOR.STRAIGHT, Inches(x1), Inches(y1), Inches(x2), Inches(y2))
    c.line.color.rgb = color
    c.line.width = Pt(width)
    ln = c.line._get_or_add_ln()
    tail = ln.makeelement("{http://schemas.openxmlformats.org/drawingml/2006/main}tailEnd",
                          {"type": "triangle", "w": "med", "len": "med"})
    ln.append(tail)
    return c


def chip(slide, x, y, label, fill=TINT, color=VIOLET, size=11, h=0.32):
    w = 0.22 + 0.083 * len(label) * size / 11
    s = box(slide, x, y, w, h, fill=fill, radius=0.5)
    tf = s.text_frame
    tf.margin_left = tf.margin_right = Inches(0.1)
    tf.margin_top = tf.margin_bottom = 0
    tf.vertical_anchor = MSO_ANCHOR.MIDDLE
    p = tf.paragraphs[0]
    p.alignment = PP_ALIGN.CENTER
    r = p.add_run()
    r.text = label
    r.font.name, r.font.size, r.font.color.rgb = FONT_B, Pt(size), color
    return w


def stat(slide, x, y, w, value, label, color=VIOLET, vsize=34, lsize=12, h=1.25, fill=SOFT):
    box(slide, x, y, w, h, fill=fill)
    text(slide, x + 0.22, y + 0.14, w - 0.44, 0.6, value, size=vsize, color=color, font=FONT_B)
    text(slide, x + 0.22, y + 0.14 + vsize / 72 + 0.12, w - 0.44, h - 0.5, label, size=lsize, color=TEXT2)


def numbered(slide, x, y, n, d=0.36, fill=VIOLET, color=WHITE, size=12):
    s = box(slide, x, y, d, d, fill=fill, shape=MSO_SHAPE.OVAL)
    tf = s.text_frame
    tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0
    tf.vertical_anchor = MSO_ANCHOR.MIDDLE
    p = tf.paragraphs[0]
    p.alignment = PP_ALIGN.CENTER
    r = p.add_run()
    r.text = str(n)
    r.font.name, r.font.size, r.font.color.rgb = FONT_B, Pt(size), color


def content_slide(prs, step: int | None, title: str, n: int, notes: str, label: str | None = None):
    s = prs.slides.add_slide(prs.slide_layouts[6])
    s.background.fill.solid()
    s.background.fill.fore_color.rgb = WHITE
    if step is not None or label:
        chip(s, 0.6, 0.42, label or f"Étape {step} · {STEPS[step]}")
    text(s, 0.6, 0.82, 12.1, 0.8, title, size=28, font=FONT_B, name="Titre")
    # pied de page : avancement dans le cycle (9 pastilles) + numéro
    for i in range(len(STEPS)):
        on = step is not None and i <= step
        box(s, 0.6 + i * 0.3, 7.03, 0.2, 0.07, fill=VIOLET if on else LINE, radius=0.5)
    text(s, 3.45, 6.97, 6, 0.25, "Djib Express · MLOps · Kenedid & Abdoulrazak", size=10, color=MUTED)
    text(s, 11.9, 6.97, 0.85, 0.25, str(n), size=10, color=MUTED, align=PP_ALIGN.RIGHT)
    s.notes_slide.notes_text_frame.text = notes
    return s


def style_chart(chart, colors, number_format="0.000", label_size=11, horizontal=True):
    chart.has_legend = False
    chart.has_title = False
    chart.font.name = FONT
    chart.font.size = Pt(11)
    chart.font.color.rgb = TEXT2
    plot = chart.plots[0]
    plot.gap_width = 55
    plot.vary_by_categories = False
    plot.has_data_labels = True
    dl = plot.data_labels
    dl.number_format = number_format
    dl.number_format_is_linked = False
    dl.font.size = Pt(label_size)
    dl.font.color.rgb = INK
    dl.position = XL_LABEL_POSITION.OUTSIDE_END
    ser = plot.series[0]
    for i, c in enumerate(colors):
        pt = ser.points[i]
        pt.format.fill.solid()
        pt.format.fill.fore_color.rgb = c
    va, ca = chart.value_axis, chart.category_axis
    va.has_major_gridlines = False
    va.visible = False
    ca.format.line.color.rgb = LINE
    ca.tick_labels.font.size = Pt(12)
    ca.tick_labels.font.color.rgb = INK
    if horizontal:
        ca.reverse_order = True


# ---------------------------------------------------------------- diapositives
def s01_title(prs):
    s = prs.slides.add_slide(prs.slide_layouts[6])
    s.background.fill.solid()
    s.background.fill.fore_color.rgb = DEEP
    # cercles décoratifs, comme le bandeau du site
    for (cx, cy, d, c) in [(10.6, -1.6, 6.2, BAND), (11.6, 3.9, 4.2, BAND), (9.0, 5.6, 2.4, VIOLET)]:
        box(s, cx, cy, d, d, fill=c, shape=MSO_SHAPE.OVAL)
    s.shapes.add_picture(str(ASSETS / "logo_mark.png"), Inches(0.8), Inches(0.8), Inches(0.9), Inches(0.9))
    text(s, 1.9, 0.98, 6, 0.6, "Djib Express", size=24, color=WHITE, font=FONT_B)
    text(s, 0.8, 2.35, 9.0, 0.4, "Master 2 · Déploiement des modèles d'IA · Projet 5", size=15, color=LILAC)
    text(s, 0.8, 2.85, 9.4, 2.0, "Détection de fraude mobile money : du besoin métier au modèle en production",
         size=40, color=WHITE, font=FONT_B, spacing=1.0)
    text(s, 0.8, 5.25, 9, 0.9, [[("Kenedid Yacin Boulaleh  ·  Abdoulrazak Houssein Mahamoud", {"bold": True})],
                                 [("Encadrement : Pr. Mephu  ·  Décembre 2026", {"color": LILAC, "space": 6})]],
         size=16, color=WHITE)
    s.notes_slide.notes_text_frame.text = (
        "Présentation en 15 diapositives qui suivent le cycle MLOps vu en cours : cadrage, données, préparation, "
        "modèles, évaluation, registre, serving, CI/CD, monitoring. Puis l'application web, l'application mobile "
        "et le bilan.")


def s02_context(prs):
    s = content_slide(prs, 0, "Arrêter le vol avant le débit, sans geler les clients honnêtes", 2,
                      "Le besoin métier et sa traduction en critères testables, fixés avant tout entraînement "
                      "dans ml/params.yaml.")
    text(s, 0.6, 1.85, 5.9, 3.2, [
        [("Le contexte", {"bold": True, "size": 16})],
        [("Les portefeuilles mobile money de Djibouti (Waafi, D-Money, CAC Pay, Saba) sont visés par la prise de "
          "compte, l'échange de carte SIM, les comptes mules et le fractionnement des montants.", {"space": 6})],
        [("Le besoin", {"bold": True, "size": 16, "space": 14})],
        [("Noter chaque transfert avant qu'il ne soit débité. Une fraude vue après coup est de l'argent perdu ; "
          "un client honnête bloqué est un client perdu.", {"space": 6})],
        [("La contrainte", {"bold": True, "size": 16, "space": 14})],
        [("Système à haut risque : aucun compte bloqué sans revue humaine, chaque décision expliquée et "
          "journalisée.", {"space": 6})],
    ], size=14, color=TEXT2, spacing=1.15)
    text(s, 7.0, 1.85, 5.7, 0.4, "Trois critères fixés avant l'entraînement", size=16, font=FONT_B)
    stat(s, 7.0, 2.35, 5.7, "PR-AUC ≥ 0,25", "Seuil du benchmark Kaggle imposé par le sujet", vsize=28)
    stat(s, 7.0, 3.75, 5.7, "Rappel ≥ 60 %", "Part des fraudes arrêtées avec le budget d'alertes de l'équipe", vsize=28)
    stat(s, 7.0, 5.15, 5.7, "Gel < 1 %", "Part maximale de clients honnêtes dont une opération est retenue", vsize=28)


def s03_data(prs):
    s = content_slide(prs, 1, "Deux jeux de données, protégés par un contrat bloquant", 3,
                      "Kaggle est le benchmark du sujet. Le jeu Djib est synthétique, généré par fraudml/synthetic.py "
                      "avec des scénarios étiquetés, car aucune donnée réelle d'opérateur n'est disponible.")
    sp = K["split"]
    n_k = sp["train"] + sp["val"] + sp["test"]
    f_k = sp["fraud_train"] + sp["fraud_val"] + sp["fraud_test"]
    box(s, 0.6, 1.85, 5.9, 2.35, fill=SOFT)
    text(s, 0.85, 2.0, 5.4, 2.1, [
        [("Kaggle Credit Card Fraud", {"bold": True, "size": 17})],
        [(f"{n_k:,} transactions".replace(",", " "), {"size": 26, "bold": True, "color": VIOLET, "space": 6})],
        [(f"{f_k} fraudes, soit {f_k / n_k * 100:.3f} %".replace(".", ","), {"space": 4})],
        [("V1 à V28 (ACP, anonymisées), montant, heure", {"space": 2})],
    ], size=13, color=TEXT2)
    box(s, 0.6, 4.4, 5.9, 2.35, fill=SOFT)
    text(s, 0.85, 4.55, 5.4, 2.1, [
        [("Djib Express (synthétique)", {"bold": True, "size": 17})],
        [("82 557 opérations", {"size": 26, "bold": True, "color": VIOLET, "space": 6})],
        [("1 500 clients sur 60 jours ; 909 fraudes (1,1 %)", {"space": 4})],
        [("Contrat : 12 attentes Kaggle, 8 Djib. Une attente critique échoue → le pipeline s'arrête.",
          {"space": 2})],
    ], size=13, color=TEXT2)
    text(s, 7.0, 1.85, 5.7, 0.4, "Fraudes du jeu Djib par scénario", size=16, font=FONT_B)
    scen = [("Robot de vélocité", 224), ("Fractionnement", 136), ("Mules (collecte)", 133), ("Dispersion", 113),
            ("Identité synthétique", 95), ("Structuration", 61), ("Prise de compte", 48), ("Autres (5 scénarios)", 99)]
    cd = CategoryChartData()
    cd.categories = [a for a, _ in scen]
    cd.add_series("Fraudes", [b for _, b in scen])
    ch = s.shapes.add_chart(XL_CHART_TYPE.BAR_CLUSTERED, Inches(7.0), Inches(2.3), Inches(5.7), Inches(4.45), cd).chart
    style_chart(ch, [VIOLET] * 7 + [GREY], number_format="0")


def s04_eda(prs):
    s = content_slide(prs, 1, "Ce que l'analyse exploratoire nous a appris", 4,
                      "Figure produite par make_figures / train kaggle. Les trois constats orientent les choix : "
                      "métriques, features et mode non supervisé.")
    picture(s, ASSETS / "fig_kaggle_eda.png", 0.6, 1.8, 12.1, 3.2)
    cards = [
        ("1 fraude pour 600 opérations", "L'accuracy vaut 99,8 % en ne détectant rien : on mesure la PR-AUC, le "
                                         "rappel au budget et le MCC."),
        ("Des fraudes de petit montant", "Pic de fraudes sous 2 unités : des tests de carte avant le vrai vol. "
                                         "On utilise le logarithme du montant."),
        ("Plus de fraudes la nuit", "Les fraudes sont surreprésentées entre 1 h et 4 h : l'heure entre dans les "
                                    "features (sinus, cosinus)."),
    ]
    for i, (t, d) in enumerate(cards):
        x = 0.6 + i * 4.1
        box(s, x, 5.25, 3.9, 1.5, fill=SOFT)
        numbered(s, x + 0.2, 5.43, i + 1)
        text(s, x + 0.7, 5.42, 3.05, 0.4, t, size=14, font=FONT_B)
        text(s, x + 0.7, 5.8, 3.05, 0.95, d, size=12, color=TEXT2)


def s05_prep(prs):
    s = content_slide(prs, 2, "Préparer sans fuite, versionner pour rejouer", 5,
                      "Séance 2 et TP02 : partitions adaptées, scaler ajusté sur le train seul, DVC pour les données, "
                      "manifeste SHA-256 à chaque entraînement.")
    text(s, 0.6, 1.85, 6, 0.4, "Partitions", size=16, font=FONT_B)

    def split_bar(y, label, parts):
        text(s, 0.6, y, 6, 0.3, label, size=12, color=TEXT2)
        x = 0.6
        for (w, t, c) in parts:
            b = box(s, x, y + 0.35, w, 0.5, fill=c, radius=0.15)
            tf = b.text_frame
            tf.vertical_anchor = MSO_ANCHOR.MIDDLE
            p = tf.paragraphs[0]
            p.alignment = PP_ALIGN.CENTER
            r = p.add_run()
            r.text = t
            r.font.name, r.font.size = FONT_B, Pt(12)
            r.font.color.rgb = WHITE if c != LILAC else INK
            x += w + 0.05
    split_bar(2.3, "Kaggle : stratifiée 70 / 20 / 10 (sélection sur la validation)",
              [(3.9, "train 198 608", VIOLET), (1.1, "val 56 745", BAND), (0.55, "test", LILAC)])
    split_bar(3.4, "Djib : temporelle 70 / 30 (on prédit le futur, jamais l'inverse)",
              [(3.9, "passé : train 54 340", VIOLET), (1.7, "futur : test 23 289", LILAC)])
    text(s, 0.6, 4.6, 5.8, 2.2, [
        "Scaler ajusté sur le train seul ; features calculées sans regarder le futur (testé).",
        [("Empreinte SHA-256 des données dans chaque manifeste, avec le commit, la graine et l'environnement.",
          {"space": 8})],
        [("Environnement figé : ml/requirements.lock.txt.", {"space": 8})],
    ], size=13, color=TEXT2)
    text(s, 7.0, 1.85, 5.7, 0.4, "Pipeline DVC (dvc.yaml, figé dans dvc.lock)", size=16, font=FONT_B)
    nodes = {"raw": (7.0, 2.5, "creditcard.csv\n(dvc add)"), "prep": (7.0, 3.85, "prepare"),
             "tk": (7.0, 5.2, "train_kaggle"), "syn": (10.0, 2.5, "synthesize"), "td": (10.0, 5.2, "train_djib")}
    for k, (x, y, t) in nodes.items():
        b = box(s, x, y, 2.6, 0.85, fill=TINT if k in ("raw",) else SOFT, line=LILAC)
        tf = b.text_frame
        tf.vertical_anchor = MSO_ANCHOR.MIDDLE
        for i, line in enumerate(t.split("\n")):
            p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
            p.alignment = PP_ALIGN.CENTER
            r = p.add_run()
            r.text = line
            r.font.name = FONT_B if i == 0 else FONT
            r.font.size = Pt(13 if i == 0 else 11)
            r.font.color.rgb = INK if i == 0 else MUTED
    arrow(s, 8.3, 3.35, 8.3, 3.85)
    arrow(s, 8.3, 4.7, 8.3, 5.2)
    arrow(s, 11.3, 3.35, 11.3, 5.2)
    text(s, 7.0, 6.25, 5.7, 0.5, "dvc repro ne rejoue que les étapes dont une dépendance a changé ; "
                                 "dvc push / pull synchronise avec le remote.", size=12, color=MUTED)


def s06_models(prs):
    s = content_slide(prs, 3, "Cinq modèles comparés sur Kaggle : l'Isolation Forest est retenu", 6,
                      "PR-AUC sur le test, mesurée une seule fois. Le choix entre non supervisés est fait sur la "
                      "validation. XGBoost utilise les étiquettes : c'est un plafond, pas un candidat.")
    m = K["models"]
    rows = [("XGBoost (supervisé, plafond)", m["xgb"]["pr_auc"], GREY), ("Isolation Forest", m["if"]["pr_auc"], VIOLET),
            ("One-Class SVM", m["ocsvm"]["pr_auc"], LILAC), ("Ensemble des trois", m["ens"]["pr_auc"], LILAC),
            ("Local Outlier Factor", m["lof"]["pr_auc"], LILAC),
            ("Ligne de base : hasard", K["baselines"]["hasard"]["pr_auc"], LINE)]
    cd = CategoryChartData()
    cd.categories = [r[0] for r in rows]
    cd.add_series("PR-AUC", [round(r[1], 4) for r in rows])
    text(s, 0.6, 1.85, 7, 0.4, "PR-AUC sur le test (métrique principale)", size=16, font=FONT_B)
    ch = s.shapes.add_chart(XL_CHART_TYPE.BAR_CLUSTERED, Inches(0.6), Inches(2.3), Inches(7.3), Inches(4.4), cd).chart
    style_chart(ch, [r[2] for r in rows])
    b = m["if"]["budgets"]["0.002"]
    stat(s, 8.4, 1.85, 4.3, f"{m['if']['roc_auc']:.3f}".replace(".", ","), "ROC-AUC de l'Isolation Forest", vsize=28,
         h=1.15)
    stat(s, 8.4, 3.15, 4.3, f"{b['recall']:.0%}".replace("%", " %"),
         "des fraudes trouvées en ne revoyant que 0,2 % des opérations", vsize=28, h=1.15)
    box(s, 8.4, 4.45, 4.3, 2.25, fill=TINT)
    text(s, 8.62, 4.6, 3.9, 2.0, [
        [("Pourquoi lui ?", {"bold": True, "size": 14, "color": INK})],
        [("Meilleure PR-AUC des trois modèles imposés, sans étiquette. Exporté en ONNX pour le service.",
          {"space": 4})],
        [("Limite : en split temporel, la PR-AUC tombe à "
          f"{K['temporal_check']['pr_auc']:.3f}".replace(".", ",") + ". D'où le moteur hybride pour Djib.",
          {"space": 6})],
    ], size=12, color=TEXT2)


def s07_hybrid(prs):
    s = content_slide(prs, 3, "Pour Djib : 21 règles explicables + un modèle comportemental", 7,
                      "Score final = 1 − (1 − règles) × (1 − 0,6 × ML). Le ML seul ne peut jamais dépasser « revue » : "
                      "il ne gèle pas l'argent sans une règle déclenchée.")
    dm = MD["metrics"]
    cd = CategoryChartData()
    cd.categories = ["Règles seules", "Isolation Forest seul", "Hybride (livré)"]
    cd.add_series("PR-AUC", [round(dm["rules_pr_auc"], 3), round(dm["ml_pr_auc"], 3), round(dm["hybrid_pr_auc"], 3)])
    text(s, 0.6, 1.85, 7, 0.4, "PR-AUC sur les 23 289 opérations les plus récentes", size=16, font=FONT_B)
    ch = s.shapes.add_chart(XL_CHART_TYPE.COLUMN_CLUSTERED, Inches(0.6), Inches(2.35), Inches(6.6), Inches(3.4),
                            cd).chart
    style_chart(ch, [LILAC, LILAC, VIOLET], horizontal=False)
    ch.value_axis.minimum_scale = 0
    ch.value_axis.maximum_scale = 1
    box(s, 0.6, 5.95, 6.6, 0.8, fill=SOFT)
    text(s, 0.82, 6.05, 6.2, 0.65, "score = 1 − (1 − score des règles) × (1 − 0,6 × score ML)   →   autoriser · "
                                    "revue · retenir · refuser", size=12, color=TEXT2, anchor=MSO_ANCHOR.MIDDLE)
    mc = DJ["mcnemar_rules_vs_hybrid"]
    stat(s, 7.7, 1.85, 5.0, "81 % → 86 %", "Rappel : part des fraudes arrêtées, règles seules puis hybride", vsize=28,
         h=1.2)
    stat(s, 7.7, 3.2, 5.0, "0,4 %", "de clients honnêtes avec une opération retenue (seuil : 1 %)", vsize=28, h=1.2,
         color=OK)
    stat(s, 7.7, 4.55, 5.0, "p ≈ 8·10⁻⁷¹", f"McNemar : {mc['a_right_b_wrong']} cas où seules les règles ont raison, "
                                          f"{mc['a_wrong_b_right']} où seul l'hybride a raison", vsize=28, h=1.2)
    text(s, 7.7, 5.95, 5.0, 0.8, "Le prix : plus d'alertes envoyées en revue. C'est un arbitrage assumé : "
                                 "plus de fraudes arrêtées contre plus de travail de revue.", size=12, color=MUTED)


def s08_eval(prs):
    s = content_slide(prs, 4, "Une porte de qualité bloquante, des métriques adaptées", 8,
                      "fraudml/gates.py. On a vérifié que la porte échoue vraiment avec un seuil impossible (1,01). "
                      "Les 17 métriques sont expliquées sur la page Modèles et métriques du Centre de contrôle.")
    rows = [("Condition", "Kaggle", "Djib", ""),
            ("Contrat de données respecté", "oui", "oui", "✓"),
            ("Seuil de la métrique", "PR-AUC 0,279 ≥ 0,25", "rappel 0,858 ≥ 0,60", "✓"),
            ("Bat la ligne de base", "0,279 > 0,003", "0,824 > 0,756", "✓"),
            ("Pas de régression (Δ ≥ −0,02)", "Δ = 0,000", "Δ = 0,000", "✓"),
            ("Robuste au bruit (chute ≤ 0,05)", "0,0025", "—", "✓"),
            ("Clients honnêtes retenus < 1 %", "—", "0,40 %", "✓")]
    tbl = s.shapes.add_table(len(rows), 4, Inches(0.6), Inches(1.85), Inches(7.4), Inches(4.2)).table
    widths = [2.9, 2.05, 2.05, 0.4]
    for j, w in enumerate(widths):
        tbl.columns[j].width = Inches(w)
    for i, row in enumerate(rows):
        for j, v in enumerate(row):
            c = tbl.cell(i, j)
            c.fill.solid()
            c.fill.fore_color.rgb = VIOLET if i == 0 else (SOFT if i % 2 else WHITE)
            c.margin_left = c.margin_right = Inches(0.1)
            c.vertical_anchor = MSO_ANCHOR.MIDDLE
            p = c.text_frame.paragraphs[0]
            p.text = ""
            r = p.add_run()
            r.text = v
            r.font.name = FONT_B if (i == 0 or j == 0 or j == 3) else FONT
            r.font.size = Pt(12)
            r.font.color.rgb = WHITE if i == 0 else (OK if j == 3 else INK)
    text(s, 0.6, 6.2, 7.4, 0.5, "Variabilité : 5 graines, écart-type 0,003 ; IC bootstrap 95 % de la PR-AUC "
                                "hybride : [0,788 ; 0,858].", size=12, color=TEXT2)
    text(s, 8.5, 1.85, 4.2, 0.4, "Les métriques clés", size=16, font=FONT_B)
    gloss = [("PR-AUC", "qualité des alertes sur les fraudes seules ; le hasard vaut le taux de fraude"),
             ("Rappel au budget", "fraudes trouvées en ne revoyant qu'une part fixe des opérations"),
             ("MCC", "corrélation alerte-fraude, honnête sur des classes déséquilibrées"),
             ("Taux de gel légitime", "clients honnêtes retenus : contrainte métier"),
             ("IC bootstrap, McNemar", "incertitude du score et significativité d'une comparaison")]
    y = 2.35
    for t, d in gloss:
        text(s, 8.5, y, 4.2, 0.85, [[(t, {"bold": True, "size": 13, "color": VIOLET})], [(d, {"space": 2})]],
             size=12, color=TEXT2)
        y += 0.88


def s09_registry(prs):
    s = content_slide(prs, 5, "Suivi MLflow et registre : qui est en production, qui attend", 9,
                      "Changer un alias ne déploie pas : la promotion exige un approbateur nommé et une justification. "
                      "Les candidates v3 et v2 attendent une décision humaine, nous ne les avons pas promues nous-mêmes.")

    def lane(y, name, versions):
        text(s, 0.6, y + 0.15, 2.6, 0.5, name, size=14, font=FONT_B)
        x = 3.2
        for i, (v, state, sub, c, tc) in enumerate(versions):
            box(s, x, y, 2.55, 0.95, fill=c, line=None if c != WHITE else LINE)
            text(s, x + 0.18, y + 0.1, 2.2, 0.4, [[(v + "  ", {"bold": True, "size": 15, "color": tc}),
                                                  (state, {"size": 12, "color": tc})]])
            text(s, x + 0.18, y + 0.5, 2.25, 0.4, sub, size=11, color=tc if c == VIOLET else MUTED)
            if i:
                arrow(s, x - 0.32, y + 0.47, x - 0.04, y + 0.47)
            x += 2.88
    lane(1.95, "djib-behavior", [("v1", "archivée", "PR-AUC 0,828 · 20/12", SOFT, INK),
                                 ("v2", "production", "PR-AUC 0,824 · champion", VIOLET, WHITE),
                                 ("v3", "candidate", "en attente d'approbation", WHITE, INK)])
    lane(3.2, "kaggle-isoforest", [("v1", "production", "PR-AUC 0,279 · champion", VIOLET, WHITE),
                                   ("v2", "candidate", "en attente d'approbation", WHITE, INK)])
    steps = [("Candidate", "porte franchie, enregistrée"), ("Shadow", "note les vraies opérations sans décider"),
             ("Approbation", "administrateur nommé + justification"), ("Production", "alias champion ; rollback en 1 clic")]
    for i, (t, d) in enumerate(steps):
        x = 0.6 + i * 3.06
        box(s, x, 4.55, 2.86, 1.2, fill=SOFT)
        numbered(s, x + 0.18, 4.72, i + 1)
        text(s, x + 0.66, 4.7, 2.1, 0.4, t, size=14, font=FONT_B)
        text(s, x + 0.66, 5.08, 2.1, 0.65, d, size=11, color=TEXT2)
    text(s, 0.6, 6.0, 12.1, 0.8, [
        [("MLflow : ", {"bold": True}), ("expérience djib-express-fraude ; modèles KaggleIsolationForest et "
                                         "DjibBehaviorModel (alias candidate), avec signature, manifeste et rapport de "
                                         "porte. Registre interne : ml/registry/registry.json, historique complet.", {})]],
         size=12, color=TEXT2)


def s10_serving(prs):
    s = content_slide(prs, 6, "Servir le modèle et distribuer les données : Docker et HDFS", 10,
                      "Pile applicative : docker-compose.yml (PostgreSQL, service de scoring, site, agent). Cluster de "
                      "données : infra/hdfs (NameNode + 2 DataNodes, MLflow). Cluster, serveur MLflow et image de scoring "
                      "ont été vérifiés sur le poste ; la pile complète n'a pas encore tourné en conteneurs.")
    text(s, 0.6, 1.85, 6.4, 0.4, "Pile applicative (docker-compose.yml)", size=16, font=FONT_B)

    def node(x, y, w, t, sub, fill=SOFT, tc=INK):
        box(s, x, y, w, 0.9, fill=fill, line=LILAC if fill == SOFT else None)
        text(s, x + 0.15, y + 0.1, w - 0.3, 0.35, t, size=13, font=FONT_B, color=tc, align=PP_ALIGN.CENTER)
        text(s, x + 0.15, y + 0.47, w - 0.3, 0.4, sub, size=10.5, color=MUTED if tc == INK else LILAC,
             align=PP_ALIGN.CENTER)
    node(0.6, 2.4, 2.0, "Site web", "Django · clients + admin")
    node(0.6, 3.6, 2.0, "App mobile", "Flutter · API REST")
    node(3.2, 3.0, 2.2, "Service de scoring", "FastAPI :8001 · ONNX", fill=VIOLET, tc=WHITE)
    node(3.2, 4.4, 2.2, "Registre", "champion + shadow")
    node(5.9, 2.4, 1.1, "Base", "PostgreSQL")
    node(5.9, 3.6, 1.1, "Agent", "veille")
    arrow(s, 2.6, 2.85, 3.2, 3.3)
    arrow(s, 2.6, 4.05, 3.2, 3.7)
    arrow(s, 4.3, 4.4, 4.3, 3.9)
    arrow(s, 5.4, 3.45, 5.9, 2.85)
    text(s, 0.6, 5.55, 6.4, 1.2, [
        "Contrat Pydantic : valeurs bornées, champs en trop refusés (422).",
        [("Images non-root avec sonde de santé ; le modèle est chargé une fois, sans réentraînement.", {"space": 4})],
    ], size=12, color=TEXT2)
    box(s, 7.4, 1.85, 5.3, 4.9, fill=SOFT)
    text(s, 7.65, 2.0, 4.9, 0.4, "Cluster HDFS (infra/hdfs)", size=16, font=FONT_B)
    box(s, 8.95, 2.55, 2.2, 0.75, fill=VIOLET)
    text(s, 8.95, 2.62, 2.2, 0.65, [[("NameNode", {"bold": True, "color": WHITE})],
                                    [("métadonnées · :9870", {"size": 10, "color": LILAC})]], size=13,
         align=PP_ALIGN.CENTER)
    for i, x in enumerate((7.85, 10.25)):
        box(s, x, 3.75, 2.2, 0.75, fill=WHITE, line=LILAC)
        text(s, x, 3.82, 2.2, 0.65, [[(f"DataNode {i + 1}", {"bold": True})],
                                     [("blocs · réplication 2", {"size": 10, "color": MUTED})]], size=13,
             align=PP_ALIGN.CENTER)
        arrow(s, 10.05, 3.3, x + 1.1, 3.75)
    for i, (v, l) in enumerate([("26 / 26", "fichiers relus identiques (SHA-256)"),
                                ("0,8242", "PR-AUC retrouvée par la tâche lancée sur HDFS")]):
        x = 7.65 + i * 2.45
        text(s, x, 4.8, 2.3, 0.5, v, size=24, font=FONT_B, color=VIOLET)
        text(s, x, 5.32, 2.25, 0.6, l, size=11, color=TEXT2)
    text(s, 7.65, 6.05, 4.85, 0.6, "fsck : HEALTHY, 27 blocs, aucun sous-répliqué. Données, modèles v1→v3 et "
                                   "rapports y sont rangés sous /djib.", size=11, color=MUTED)


def s11_cicd(prs):
    s = content_slide(prs, 7, "CI/CD : construire une fois, tester l'image, livrer la même", 11,
                      "Workflows GitHub Actions écrits dans .github/workflows (ci, ct, agent). Ils n'ont pas encore "
                      "tourné sur GitHub : le dépôt n'y est pas poussé. Le test de fumée passe en local ; il a d'abord "
                      "trouvé un écart de version de scikit-learn, corrigé.")
    stages = [("Lint", "ruff"), ("Tests", "ML, site, service"), ("Porte modèle", "seuils params.yaml"),
              ("Build", "image unique"), ("Smoke test", "health, predict, 422"), ("image.tar", "artefact du run"),
              ("Publication", "GHCR, tag SHA")]
    x = 0.6
    for i, (t, d) in enumerate(stages):
        last = i == len(stages) - 1
        shp = s.shapes.add_shape(MSO_SHAPE.CHEVRON if i else MSO_SHAPE.PENTAGON, Inches(x), Inches(2.0),
                                 Inches(1.85), Inches(1.15))
        shp.fill.solid()
        shp.fill.fore_color.rgb = BAND if last else (VIOLET if i < 3 else RGBColor(0x7B, 0x45, 0xF5))
        shp.line.fill.background()
        shp.shadow.inherit = False
        text(s, x + (0.45 if i else 0.12), 2.0, 1.2, 1.15, t, size=12.5, color=WHITE, font=FONT_B,
             align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE)
        text(s, x + 0.15, 3.3, 1.6, 0.5, d, size=11, color=TEXT2, align=PP_ALIGN.CENTER)
        x += 1.73
    text(s, 0.6, 3.85, 12, 0.35, "Pull request : tout jusqu'au test de fumée.  Push sur main : export de l'image "
                                 "testée puis publication. Une étape rouge bloque la suite.", size=12, color=MUTED)
    cards = [("Entraînement continu (CT)", "ct.yml chaque lundi à 3 h UTC ou à la demande : rejoue le pipeline et "
                                           "produit une candidate, jamais une mise en production."),
             ("Shadow plutôt que canary", "La candidate note toutes les opérations réelles sans décider. Si elle "
                                          "est meilleure, un administrateur la promeut ; sinon, rien ne change."),
             ("Indicateurs DORA", "Fréquence des mises en production, délai, taux d'échec (rollbacks) et temps de "
                                  "restauration, calculés depuis l'historique du registre.")]
    for i, (t, d) in enumerate(cards):
        x = 0.6 + i * 4.1
        box(s, x, 4.5, 3.9, 2.2, fill=SOFT)
        text(s, x + 0.25, 4.68, 3.4, 0.4, t, size=14, font=FONT_B)
        text(s, x + 0.25, 5.12, 3.45, 1.5, d, size=12, color=TEXT2)


def s12_monitoring(prs):
    s = content_slide(prs, 8, "Surveiller en temps réel, gouverner, reproduire", 12,
                      "Quatre pages ajoutées au Centre de contrôle (section Pilotage MLOps) : Temps réel, Modèles et "
                      "métriques, Gouvernance, Reproductibilité. Elles lisent les vraies sources : base, registre, "
                      "rapports et dvc.lock.")
    picture(s, ASSETS / "admin_live.png", 0.6, 1.85, 7.4, 4.65)
    items = [("Temps réel", "Rafraîchie toutes les 3 s : clients en ligne, opérations par minute, décisions du "
                            "moteur, latence p95, connexions échouées, flux d'événements."),
             ("Gouvernance", "Politique de promotion, seuils, rôles, journal du registre, versions des règles, "
                             "verdicts des alertes, fiches des modèles."),
             ("Reproductibilité", "Données (SHA-256), commit, graine, environnement, 5 graines, étapes DVC et "
                                  "contrôle d'intégrité des artefacts à la demande."),
             ("Monitoring", "PSI des features et des scores, précision des alertes, diagnostic d'incident et "
                            "rollback.")]
    y = 1.85
    for t, d in items:
        text(s, 8.4, y, 4.3, 1.15, [[(t, {"bold": True, "size": 14, "color": VIOLET})], [(d, {"space": 3})]],
             size=12, color=TEXT2)
        y += 1.18
    text(s, 0.6, 6.6, 7.4, 0.3, "Page Temps réel du Centre de contrôle", size=10.5, color=MUTED)


def s13_web(prs):
    s = content_slide(prs, None, "Une banque pour les clients, un centre de contrôle pour l'équipe",
                      13, label="Application web", notes="Côté client, le vocabulaire est celui de la sécurité : jamais « fraude », « score » ni "
                          "« IA ». Côté administrateur, tout est visible : alertes, règles, modèles, monitoring.")
    picture(s, ASSETS / "site_dashboard.png", 0.6, 1.95, 5.95, 3.75)
    picture(s, ASSETS / "admin_dashboard.png", 6.75, 1.95, 5.95, 3.75)
    text(s, 0.6, 5.85, 5.95, 0.9, [[("Espace client", {"bold": True, "size": 14})],
                                   [("Dépôt, transfert, retrait et historique, protégés avant chaque débit.",
                                     {"space": 2})]], size=12, color=TEXT2)
    text(s, 6.75, 5.85, 5.95, 0.9, [[("Centre de contrôle", {"bold": True, "size": 14})],
                                    [("Alertes, règles, registre, monitoring et pilotage MLOps.", {"space": 2})]],
         size=12, color=TEXT2)


def s14_flutter(prs):
    s = content_slide(prs, None, "L'application mobile Flutter", 14, label="Application mobile",
                      notes="Diapositive laissée vide : les captures seront ajoutées après compilation de l'application "
                      "sur le poste équipé de Flutter.")
    f = box(s, 0.6, 1.85, 12.1, 4.9, fill=SOFT, line=LINE)
    f.line.dash_style = 4


def s15_end(prs):
    s = prs.slides.add_slide(prs.slide_layouts[6])
    s.background.fill.solid()
    s.background.fill.fore_color.rgb = DEEP
    box(s, 10.2, 4.3, 5.0, 5.0, fill=BAND, shape=MSO_SHAPE.OVAL)
    text(s, 0.8, 0.7, 11, 0.8, "Bilan", size=34, color=WHITE, font=FONT_B)
    text(s, 0.8, 1.6, 5.6, 0.4, "Ce qui est en place", size=17, color=LILAC, font=FONT_B)
    done = ["Critères fixés avant l'entraînement, contrat de données bloquant",
            "DVC, manifestes SHA-256, 5 graines, réentraînement identique",
            "5 modèles comparés ; hybride : PR-AUC 0,824, rappel 86 %",
            "Porte de qualité, MLflow, registre v1 → v3, promotion approuvée",
            "Image de scoring testée, cluster HDFS et serveur MLflow vérifiés",
            "Pilotage : temps réel, gouvernance, reproductibilité, métriques"]
    text(s, 0.8, 2.1, 5.8, 4.2, [[("✓  " + d, {"space": 8 if i else 0})] for i, d in enumerate(done)], size=14,
         color=WHITE)
    text(s, 7.0, 1.6, 5.5, 0.4, "Ce qui reste", size=17, color=LILAC, font=FONT_B)
    todo = ["Pousser sur GitHub : faire tourner CI et CT, publier l'image",
            "Lancer la pile Docker complète de bout en bout",
            "Remote DVC partagé, volumes persistants pour HDFS",
            "Compiler et tester l'application Flutter",
            "Valider sur des transactions réelles d'un opérateur"]
    text(s, 7.0, 2.1, 5.5, 4.2, [[("→  " + d, {"space": 8 if i else 0})] for i, d in enumerate(todo)], size=14,
         color=WHITE)
    text(s, 0.8, 6.55, 11, 0.5, "Merci. Questions ?", size=20, color=WHITE, font=FONT_B)
    s.notes_slide.notes_text_frame.text = ("Le niveau de maturité atteint est 1 : pipeline automatisé et rejouable, "
                                           "mise en production décidée par un humain, ce qui convient à un système à "
                                           "haut risque.")


def build() -> Path:
    prs = Presentation()
    prs.slide_width, prs.slide_height = Inches(W), Inches(H)
    for f in (s01_title, s02_context, s03_data, s04_eda, s05_prep, s06_models, s07_hybrid, s08_eval, s09_registry,
              s10_serving, s11_cicd, s12_monitoring, s13_web, s14_flutter, s15_end):
        f(prs)
    prs.core_properties.title = "Djib Express : détection de fraude mobile money et MLOps"
    prs.core_properties.author = "Kenedid Yacin Boulaleh, Abdoulrazak Houssein Mahamoud"
    OUTPUT.parent.mkdir(parents=True, exist_ok=True)
    prs.save(OUTPUT)
    return OUTPUT


if __name__ == "__main__":
    print(build())
