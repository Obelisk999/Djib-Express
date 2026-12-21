# -*- coding: utf-8 -*-
"""
Présentation PowerPoint — Détection d'Anomalies Bancaires / Djib Express
Couleurs de l'application web Djib Express : brun foncé + or + crème

Reprend le générateur du projet d'origine (PROJET TP/generate_pptx.py) : même page de
titre, même plan numéroté, mêmes séparateurs « PARTIE », mêmes mises en page (barre de
titre, texte + image encadrée d'or, cartes de chiffres). Le contenu est mis à jour pour
le projet refait avec le cours « Déploiement des modèles d'IA » (MLOps).

    python reports/src/generate_pptx.py         (depuis la racine du dépôt)
    python reports/src/generate_pptx.py --pdf   (exporte aussi le PDF, PowerPoint requis)
"""
import os
import sys
from pathlib import Path

from PIL import Image
from pptx import Presentation
from pptx.dml.color import RGBColor
from pptx.enum.text import PP_ALIGN
from pptx.util import Inches, Pt

# ─── Chemins ────────────────────────────────────────────────────────────────
ROOT    = Path(__file__).resolve().parents[2]
ASSETS  = ROOT / "reports" / "assets"
FIGS    = ROOT / "ml" / "reports" / "figures"
ORIGINE = ASSETS / "origine"
# DJIB_PPTX_OUT permet d'écrire ailleurs (par exemple quand le fichier est ouvert dans PowerPoint)
OUTPUT  = Path(os.environ.get("DJIB_PPTX_OUT") or ROOT / "reports" / "Presentation_Detection_Fraude_Djib_Express_MLOps.pptx")


def a(n):  return str(ASSETS / n)
def fg(n): return str(FIGS / n)
def og(n): return str(ORIGINE / n)


MEMBRES = ["Kenedid Yacin Boulaleh", "Abdoulrazak Houssein Mahamoud"]
ENCADRANT = "Pr. Mephu"

# ─── Couleurs Djib Express ───────────────────────────────────────────────────
C_DARK   = RGBColor(0x18, 0x10, 0x08)   # Fond très sombre
C_BROWN  = RGBColor(0x2C, 0x1F, 0x14)   # Brun principal
C_MID    = RGBColor(0x3A, 0x28, 0x18)   # Brun moyen
C_GOLD   = RGBColor(0xC8, 0xA0, 0x20)   # Or accent
C_LGOLD  = RGBColor(0xF4, 0xE0, 0x88)   # Or clair
C_CREAM  = RGBColor(0xF5, 0xF0, 0xE8)   # Crème (texte clair)
C_MUTED  = RGBColor(0xC9, 0xB4, 0x9A)   # Crème atténué
C_WHITE  = RGBColor(0xFF, 0xFF, 0xFF)
C_RED    = RGBColor(0xC0, 0x3A, 0x2B)
C_GREEN  = RGBColor(0x3F, 0x9D, 0x5A)

prs = Presentation()
prs.slide_width = Inches(13.33)
prs.slide_height = Inches(7.5)
blank = prs.slide_layouts[6]


# ─── Helpers (repris du projet d'origine) ────────────────────────────────────
def add_rect(slide, x, y, w, h, fill_color):
    shp = slide.shapes.add_shape(1, Inches(x), Inches(y), Inches(w), Inches(h))
    shp.line.fill.background()
    shp.fill.solid()
    shp.fill.fore_color.rgb = fill_color
    return shp


def add_txt(slide, text, x, y, w, h, size=18, bold=False, color=C_CREAM,
            align=PP_ALIGN.LEFT, italic=False, wrap=True, font="Calibri"):
    txb = slide.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    tf = txb.text_frame
    tf.word_wrap = wrap
    p = tf.paragraphs[0]
    p.alignment = align
    run = p.add_run()
    run.text = text
    run.font.bold = bold
    run.font.italic = italic
    run.font.size = Pt(size)
    run.font.color.rgb = color
    run.font.name = font
    return txb


def add_img_safe(slide, path, x, y, w, h, frame=False):
    """Image ajustée dans la zone (proportions gardées, centrée). Renvoie sa position."""
    if not Path(path).exists():
        add_rect(slide, x, y, w, h, RGBColor(0x33, 0x22, 0x11))
        add_txt(slide, f"[Image: {Path(path).name}]", x + 0.1, y + h / 2 - 0.2, w - 0.2, 0.4, size=9, color=C_MUTED)
        return x, y, w, h
    iw, ih = Image.open(path).size
    scale = min(w / iw, h / ih)
    pw, ph = iw * scale, ih * scale
    px, py = x + (w - pw) / 2, y + (h - ph) / 2
    if frame:
        add_rect(slide, px - 0.06, py - 0.06, pw + 0.12, ph + 0.12, C_GOLD)
    slide.shapes.add_picture(path, Inches(px), Inches(py), Inches(pw), Inches(ph))
    return px, py, pw, ph


def bg(slide):
    add_rect(slide, 0, 0, 13.33, 7.5, C_DARK)


def title_bar(slide, text, sub=""):
    add_rect(slide, 0, 0, 13.33, 1.25, C_BROWN)
    add_rect(slide, 0, 1.2, 13.33, 0.05, C_GOLD)
    add_txt(slide, text, 0.4, 0.1, 12.5, 0.75, size=28, bold=True, color=C_GOLD, font="Georgia")
    if sub:
        add_txt(slide, sub, 0.4, 0.78, 12.5, 0.4, size=14, italic=True, color=C_MUTED)


def new_slide(titre, sub=""):
    slide = prs.slides.add_slide(blank)
    bg(slide)
    title_bar(slide, titre, sub)
    return slide


def notes(slide, text):
    slide.notes_slide.notes_text_frame.text = text


def section_divider(numero, titre, sous=""):
    slide = prs.slides.add_slide(blank)
    bg(slide)
    add_rect(slide, 0, 0, 0.18, 7.5, C_GOLD)
    add_txt(slide, numero, 0.6, 1.8, 12, 0.7, size=16, color=C_GOLD, bold=True)
    add_txt(slide, titre, 0.6, 2.4, 12, 1.5, size=44, bold=True, color=C_CREAM, font="Georgia")
    if sous:
        add_rect(slide, 0.6, 4.05, 8, 0.04, C_GOLD)
        add_txt(slide, sous, 0.6, 4.2, 12, 0.8, size=18, italic=True, color=C_MUTED)
    return slide


def bullets_block(slide, lines, x=0.45, y=1.45, w=6.7, ymax=7.0):
    """Lignes « ## titre », « • puce », « **gras** » ou texte, comme dans l'original."""
    for line in lines:
        is_bullet = line.startswith("•")
        is_bold = line.startswith("**") and line.endswith("**")
        is_heading = line.startswith("##")
        txt = line.lstrip("•- *#").strip().rstrip("*")
        if is_heading:
            add_txt(slide, txt, x, y, w, 0.45, size=14, bold=True, color=C_GOLD)
            add_rect(slide, x, y + 0.38, w - 1.2, 0.03, C_GOLD)
            y += 0.52
        elif is_bold:
            add_txt(slide, txt, x, y, w, 0.4, size=13, bold=True, color=C_LGOLD)
            y += 0.42
        elif is_bullet:
            add_rect(slide, x, y + 0.14, 0.12, 0.12, C_GOLD)
            add_txt(slide, txt, x + 0.23, y, w - 0.2, 0.5, size=12.5, color=C_CREAM)
            y += 0.44 if len(txt) < w * 9.5 else 0.66
        else:
            add_txt(slide, txt, x, y, w, 0.45, size=12, color=C_MUTED, italic=True)
            y += 0.42
        if y > ymax:
            break
    return y


def content_image_slide(titre, sub, bullets, img_path):
    """Slide texte + image encadrée d'or. La place de l'image dépend de son format :
    image haute → texte à gauche, image à droite ; capture d'écran → image plus large ;
    figure très large → texte sur deux colonnes en haut, image en bas."""
    slide = new_slide(titre, sub)
    iw, ih = Image.open(img_path).size if Path(img_path).exists() else (4, 3)
    ratio = iw / ih
    if ratio > 2.2:
        heads = [i for i, line in enumerate(bullets) if line.startswith("##")]
        cut = min(heads, key=lambda i: abs(i - len(bullets) / 2)) if len(heads) > 1 else len(bullets)
        bullets_block(slide, bullets[:cut], x=0.45, y=1.4, w=6.1, ymax=4.0)
        bullets_block(slide, bullets[cut:], x=6.9, y=1.4, w=6.0, ymax=4.0)
        add_img_safe(slide, img_path, 0.5, 4.35, 12.33, 2.95, frame=True)
    elif ratio > 1.2:
        bullets_block(slide, bullets, x=0.45, y=1.45, w=5.1)
        add_img_safe(slide, img_path, 5.85, 1.6, 7.1, 5.6, frame=True)
    else:
        bullets_block(slide, bullets)
        add_img_safe(slide, img_path, 7.45, 1.5, 5.5, 5.6, frame=True)
    return slide


def full_image_slide(titre, sub, img_path, caption=""):
    slide = new_slide(titre, sub)
    add_img_safe(slide, img_path, 0.5, 1.45, 12.33, 5.25)
    if caption:
        add_rect(slide, 0, 6.8, 13.33, 0.7, C_BROWN)
        add_txt(slide, caption, 0.5, 6.85, 12.3, 0.55, size=12, italic=True, color=C_MUTED, align=PP_ALIGN.CENTER)
    return slide


def two_images_slide(titre, sub, img1, caption1, img2, caption2):
    slide = new_slide(titre, sub)
    add_img_safe(slide, img1, 0.35, 1.55, 6.1, 4.6, frame=True)
    add_txt(slide, caption1, 0.3, 6.35, 6.15, 0.5, size=12, italic=True, color=C_MUTED, align=PP_ALIGN.CENTER)
    add_img_safe(slide, img2, 6.88, 1.55, 6.1, 4.6, frame=True)
    add_txt(slide, caption2, 6.88, 6.35, 6.15, 0.5, size=12, italic=True, color=C_MUTED, align=PP_ALIGN.CENTER)
    return slide


def stat_box(slide, x, y, w, h, number, label, color=C_GOLD):
    add_rect(slide, x, y, w, h, C_BROWN)
    add_rect(slide, x, y, w, 0.04, color)
    add_txt(slide, number, x + 0.1, y + 0.1, w - 0.2, h * 0.55, size=32, bold=True, color=color,
            align=PP_ALIGN.CENTER, font="Georgia")
    add_txt(slide, label, x + 0.1, y + h * 0.55, w - 0.2, h * 0.4, size=12, color=C_MUTED, align=PP_ALIGN.CENTER)


def table(slide, rows, x, y, widths, row_h=0.5, size=12, left=False):
    """Tableau en bandes brunes, en-tête or (même style que la comparaison IF / LOF d'origine)."""
    for i, row in enumerate(rows):
        yc = y + i * row_h
        add_rect(slide, x, yc, sum(widths), row_h - 0.03, C_MID if i == 0 else C_BROWN)
        xc = x
        for j, (val, w) in enumerate(zip(row, widths)):
            add_txt(slide, val, xc + 0.08, yc + 0.06, w - 0.16, row_h - 0.1, size=size,
                    bold=(i == 0 or j == 0), color=C_GOLD if i == 0 else (C_LGOLD if j == 0 else C_CREAM),
                    align=PP_ALIGN.LEFT if (j == 0 or left) else PP_ALIGN.CENTER)
            xc += w


def card(slide, x, y, w, h, titre, texte, size=12):
    add_rect(slide, x, y, w, h, C_BROWN)
    add_rect(slide, x, y, 0.08, h, C_GOLD)
    add_txt(slide, titre, x + 0.25, y + 0.1, w - 0.4, 0.45, size=14, bold=True, color=C_GOLD, font="Georgia")
    add_txt(slide, texte, x + 0.25, y + 0.55, w - 0.4, h - 0.6, size=size, color=C_CREAM)


# ============================================================================
# SLIDE 1 — PAGE DE TITRE
# ============================================================================
slide = prs.slides.add_slide(blank)
add_rect(slide, 0, 0, 13.33, 7.5, C_BROWN)
add_rect(slide, 0, 0, 0.25, 7.5, C_GOLD)
add_rect(slide, 0.25, 2.55, 13.08, 0.05, C_GOLD)
add_rect(slide, 0.25, 5.7, 13.08, 0.05, C_GOLD)
add_txt(slide, "UNIVERSITÉ DE DJIBOUTI", 0.55, 0.18, 12.5, 0.55, size=15, bold=True, color=C_GOLD, font="Georgia")
add_txt(slide, "Master en Intelligence Artificielle et Modélisation des Données  ·  Module Déploiement des Modèles d'IA (MLOps)",
        0.55, 0.68, 12.5, 0.45, size=13, color=C_MUTED, italic=True)
add_txt(slide, "Détection d'Anomalies\ndans des Transactions Bancaires", 0.55, 1.1, 12.5, 1.6,
        size=40, bold=True, color=C_CREAM, font="Georgia")
add_txt(slide, "Apprentissage Non Supervisé, Règles Robustes et MLOps", 0.55, 2.7, 12.5, 0.55,
        size=17, italic=True, color=C_GOLD)
add_txt(slide, "De l'analyse de données au déploiement de Djib Express : site, API, mobile et agent IA de veille",
        0.55, 3.22, 12.5, 0.5, size=14, italic=True, color=C_MUTED)
add_txt(slide, "BINÔME", 0.55, 3.85, 3.5, 0.35, size=11, bold=True, color=C_GOLD)
for i, m in enumerate(MEMBRES):
    add_rect(slide, 0.55, 4.26 + i * 0.38, 0.1, 0.1, C_GOLD)
    add_txt(slide, m, 0.75, 4.18 + i * 0.38, 5.5, 0.38, size=12.5, color=C_CREAM)
add_txt(slide, "ENCADRANT", 7.0, 3.85, 5.5, 0.35, size=11, bold=True, color=C_GOLD)
add_txt(slide, ENCADRANT, 7.0, 4.22, 6.0, 0.45, size=16, bold=True, color=C_CREAM, font="Georgia")
add_txt(slide, "Année Académique 2025 – 2026", 7.0, 4.72, 6.0, 0.4, size=13, italic=True, color=C_MUTED)
add_txt(slide, "Refonte du projet de Master 1 avec les outils du cours MLOps", 0.55, 5.95, 12.5, 0.5,
        size=14, italic=True, color=C_MUTED)

# ============================================================================
# SLIDE 2 — PLAN
# ============================================================================
slide = new_slide("Plan de la Présentation")
plans = [
    ("I",    "Contexte & Problématique — La fraude bancaire, l'approche IA et le lien avec le cours MLOps"),
    ("II",   "Dataset & Analyse Exploratoire — Données complètes, validées et versionnées"),
    ("III",  "Modélisation & Résultats — Isolation Forest, One-Class SVM, LOF, protocole corrigé"),
    ("IV",   "Application Streamlit — Notre application d'analyse, corrigée"),
    ("V",    "Application Web Djib Express — Notre site, conservé et modernisé"),
    ("VI",   "Moteur Antifraude Hybride & MLOps — 21 règles, registre, CI/CT, monitoring"),
    ("VII",  "Agent IA de Veille — Les nouvelles méthodes de fraude en temps réel"),
    ("VIII", "Application Mobile Flutter — La même protection sur téléphone"),
    ("IX",   "Application du Cours MLOps — Séances, TD et TP appliqués au projet"),
    ("X",    "Conclusion & Perspectives"),
]
for i, (num, text) in enumerate(plans):
    yp = 1.45 + i * 0.57
    add_rect(slide, 0.5, yp, 0.75, 0.46, C_GOLD)
    add_txt(slide, num, 0.5, yp + 0.04, 0.75, 0.4, size=13, bold=True, color=C_DARK, align=PP_ALIGN.CENTER)
    add_txt(slide, text, 1.45, yp + 0.04, 11.4, 0.42, size=14, color=C_CREAM)
    add_rect(slide, 1.45, yp + 0.5, 11.0, 0.02, C_MID)

# ============================================================================
# PARTIE I — CONTEXTE
# ============================================================================
section_divider("PARTIE I", "Contexte & Problématique",
                "La fraude bancaire, l'apprentissage non supervisé et le passage au MLOps")

slide = new_slide("La Fraude Bancaire : Un Défi Mondial", "Pourquoi l'Intelligence Artificielle est indispensable")
stat_box(slide, 0.5, 1.55, 2.9, 2.0, "35 Mds$", "pertes mondiales / an")
stat_box(slide, 3.55, 1.55, 2.9, 2.0, "1/600", "transactions frauduleuses", C_LGOLD)
stat_box(slide, 6.6, 1.55, 2.9, 2.0, "99,83 %", "accuracy d'un modèle inutile", C_RED)
stat_box(slide, 9.65, 1.55, 2.9, 2.0, "< 50 ms", "décision avant le débit", C_GREEN)
add_txt(slide, "Pourquoi l'apprentissage NON SUPERVISÉ ?", 0.5, 3.8, 12.5, 0.5, size=16, bold=True, color=C_GOLD, font="Georgia")
add_rect(slide, 0.5, 4.28, 12.0, 0.04, C_GOLD)
for i, r in enumerate([
    "En production, les nouvelles fraudes ne sont pas étiquetées en temps réel",
    "Le modèle apprend la « normalité » et signale toute déviation, même inédite",
    "On mesure le rappel pour un budget d'alertes : combien de fraudes pour 0,2 % de transactions revues",
    "Un modèle supervisé (XGBoost) sert seulement de plafond de comparaison",
]):
    add_rect(slide, 0.5, 4.5 + i * 0.53, 0.12, 0.12, C_GOLD)
    add_txt(slide, r, 0.75, 4.38 + i * 0.53, 12.0, 0.5, size=14, color=C_CREAM)

slide = new_slide("Du Projet d'IA au MLOps : Lien avec le Cours", "Chaque notion du cours appliquée à un élément concret du projet")
table(slide, [
    ("Notion du cours", "Application dans le projet"),
    ("Deployment gap", "Le modèle est enfin branché sur chaque transaction (site, API, mobile)"),
    ("CACE", "Chaque décision enregistre la version des règles et du modèle"),
    ("Version everything", "Code (git), données (SHA-256), modèles (registre), règles (versions)"),
    ("CI / CT / CM", "88 tests à chaque push, ré-entraînement planifié, PSI et latence suivis"),
    ("Quality gates & shadow", "Porte de qualité, candidate en shadow, promotion approuvée"),
    ("Model-in / as-a-service", "Moteur intégré à Django et service FastAPI séparé"),
    ("Rollback", "Retour à la version précédente du modèle ou des règles en un clic"),
    ("IA à haut risque", "Pas de blocage de compte automatique, explications, tests d'équité"),
], 0.5, 1.5, [3.6, 8.7], row_h=0.6, size=13, left=True)
notes(slide, "Le détail des correspondances est dans docs/02_lien_cours_projet.md.")

# ============================================================================
# PARTIE II — DATASET & EDA
# ============================================================================
section_divider("PARTIE II", "Dataset & Analyse Exploratoire",
                "Credit Card Fraud Detection complet — validé, versionné, sans fuite")

content_image_slide("Le Dataset : Credit Card Fraud Detection", "Source : Kaggle — Transactions européennes 2013",
    [
        "## Caractéristiques",
        "• 284 807 transactions, 1 081 doublons retirés → 283 726",
        "• 30 features : V1-V28 (ACP), Time, Amount",
        "• 473 fraudes — taux : 0,167 %",
        "• 12 tests de données réussis, empreinte SHA-256",
        "## Observations",
        "• Fraudes concentrées sur les petits montants (≈ 1 €)",
        "• Fraudes sur-représentées la nuit (0 h – 6 h)",
        "## Données Djib Express",
        "• 82 557 opérations simulées, 12 scénarios de fraude",
    ],
    fg("kaggle_eda.png"))

content_image_slide("Matrice de Corrélation", "Identification des features les plus discriminantes",
    [
        "## Observations clés",
        "• Composantes ACP presque décorrélées entre elles",
        "• V17, V14, V12, V10, V3 : liées négativement à la fraude",
        "• V4, V11 : liées positivement",
        "• Amount surtout lié à V2, V5 et V7",
        "## Implications",
        "• Corrélations faibles à cause du déséquilibre",
        "• Le modèle doit combiner plusieurs variables",
    ],
    a("fig_correlation.png"))

content_image_slide("Visualisation ACP — Projection 2D", "Vérité terrain et alertes de l'Isolation Forest",
    [
        "## Observations",
        "• Les fraudes se situent aux bords du nuage normal",
        "• L'Isolation Forest place ses alertes au même endroit",
        "• Certaines fraudes restent au cœur du nuage",
        "## Conséquence",
        "• Aucun modèle non supervisé ne les trouve toutes",
        "• D'où les règles métier dans Djib Express",
    ],
    fg("kaggle_pca.png"))

slide = new_slide("Préparation & Division des Données", "Découpage d'abord, normalisation ensuite — split stratifié 70 % / 20 % / 10 %")
for label, info, color, xp in [
    ("TRAIN SET\n70 %", "198 608 transactions\n331 fraudes", C_GOLD, 1.0),
    ("VALIDATION\n20 %", "56 745 transactions\n95 fraudes", C_LGOLD, 4.9),
    ("TEST SET\n10 %", "28 373 transactions\n47 fraudes", C_MUTED, 8.8),
]:
    add_rect(slide, xp, 1.6, 3.5, 2.5, C_BROWN)
    add_rect(slide, xp, 1.6, 3.5, 0.07, color)
    add_txt(slide, label, xp, 1.7, 3.5, 1.0, size=20, bold=True, color=color, align=PP_ALIGN.CENTER, font="Georgia")
    add_txt(slide, info, xp, 2.8, 3.5, 0.9, size=14, color=C_CREAM, align=PP_ALIGN.CENTER)
add_rect(slide, 4.55, 2.8, 0.3, 0.08, C_GOLD)
add_rect(slide, 8.45, 2.8, 0.3, 0.08, C_GOLD)
add_txt(slide, "Étapes de préparation :", 0.5, 4.35, 12.5, 0.45, size=15, bold=True, color=C_GOLD)
for i, s in enumerate([
    "1. Class mise de côté : elle ne sert qu'à l'évaluation, jamais à l'entraînement",
    "2. StandardScaler ajusté sur le train seulement (l'original l'ajustait sur tout le jeu)",
    "3. Une seule définition des features partagée par l'entraînement, le site, l'API et le mobile",
    "4. Paramètres et graine (42) dans ml/params.yaml ; empreinte des données dans chaque modèle",
]):
    add_rect(slide, 0.5, 4.97 + i * 0.52, 0.12, 0.12, C_GOLD)
    add_txt(slide, s, 0.75, 4.85 + i * 0.52, 12.0, 0.5, size=14, color=C_CREAM)

# ============================================================================
# PARTIE III — MODÉLISATION
# ============================================================================
section_divider("PARTIE III", "Modélisation & Résultats",
                "Isolation Forest, One-Class SVM, LOF — évalués sur le même jeu de test")

content_image_slide("Isolation Forest — Principe & Résultats", "Liu et al. (2008) — modèle retenu pour la production",
    [
        "## Principe",
        "• Isoler une anomalie demande peu de coupures aléatoires",
        "## Configuration",
        "• 300 arbres, 4 096 transactions par arbre, graine 42",
        "• Seuil = budget de revue de 0,2 % (pas le vrai taux)",
        "## Résultats sur le test (47 fraudes)",
        "• ROC-AUC 0,960 — PR-AUC 0,279",
        "• 0,2 % d'alertes : 18 fraudes sur 71 (P 0,25, R 0,38)",
        "• 1 % d'alertes : rappel 0,64",
        "• Robustesse au bruit : corrélation 0,999",
    ],
    fg("kaggle_score_dist.png"))

slide = new_slide("One-Class SVM et LOF — Comparaison", "Les trois modèles évalués sur le même jeu de test")
for i, (t, txt) in enumerate([
    ("One-Class SVM", "Frontière autour des transactions normales. Noyau RBF approché (Nystroem, 300 composantes) pour tenir sur 200 000 lignes."),
    ("LOF novelty", "Compare la densité locale aux k = 35 voisins. Mode novelty : il apprend sur le train et score le test."),
    ("Verdict", "L'Isolation Forest est meilleur et plus rapide. L'ensemble des trois n'apporte rien : l'IF seul est retenu."),
]):
    card(slide, 0.5, 1.55 + i * 1.75, 6.3, 1.55, t, txt, size=13)
table(slide, [
    ("Métrique", "IF", "OCSVM", "LOF", "XGB*"),
    ("ROC-AUC", "0,960", "0,929", "0,879", "0,957"),
    ("PR-AUC", "0,279", "0,100", "0,036", "0,762"),
    ("Précision 0,2 %", "0,25", "0,14", "0,09", "—"),
    ("Rappel 0,2 %", "0,38", "0,26", "0,13", "0,79"),
    ("Étiquettes", "non", "non", "non", "oui"),
], 7.1, 1.55, [2.0, 1.0, 1.05, 0.95, 0.95], row_h=0.62, size=13)
add_txt(slide, "* XGBoost supervisé : plafond atteignable avec des étiquettes", 7.1, 5.4, 6.0, 0.4,
        size=12, italic=True, color=C_MUTED)

full_image_slide("Matrices de Confusion — Jeu de Test", "Au budget de 0,2 % d'alertes",
    fg("kaggle_confusion.png"),
    "Isolation Forest : 18 vrais positifs, 53 fausses alertes, 29 fraudes manquées sur 28 373 transactions")

full_image_slide("Courbes Précision-Rappel et ROC", "Modèles non supervisés et plafond supervisé",
    fg("kaggle_pr_roc.png"),
    "La PR-AUC est la métrique adaptée au déséquilibre : le hasard ferait 0,0017")

content_image_slide("Fraudes Trouvées selon le Budget d'Alertes", "La métrique qui parle à une banque",
    [
        "## Lecture",
        "• Axe horizontal : part des transactions revues",
        "• Axe vertical : part des fraudes trouvées",
        "## Isolation Forest",
        "• 0,2 % revues → 38 % des fraudes",
        "• 1 % revues → 64 % des fraudes",
        "## Écart avec le supervisé",
        "• XGBoost atteint 79 % dès 0,2 %",
        "• D'où l'intérêt de réinjecter les décisions des administrateurs comme étiquettes",
    ],
    fg("kaggle_budget_recall.png"))

two_images_slide("Profil des Anomalies & Tests par Tranche", "Ce que le modèle repère, et où il faiblit",
    fg("kaggle_anomaly_profile.png"), "V1, V3, V17, V14 plus basses ; V4 plus haute dans les alertes",
    fg("kaggle_slices.png"), "ROC-AUC par tranche : faiblesse au-delà de 500 € (0,68)")

slide = new_slide("Pourquoi les Chiffres ont Changé", "Version Master 1 (ROC-AUC 0,701) → protocole corrigé (ROC-AUC 0,960)")
table(slide, [
    ("Version Master 1", "Protocole corrigé"),
    ("ROC-AUC calculé sur la prédiction 0/1", "ROC-AUC calculé sur le score continu"),
    ("Évaluation sur tout le jeu, train compris", "Évaluation sur le jeu de test seulement"),
    ("Contamination fixée grâce aux étiquettes", "Seuil = budget d'alertes, sans étiquettes"),
    ("Scaler ajusté avant le découpage", "Découpage d'abord, scaler sur le train"),
    ("Sous-échantillon de 100 000 lignes", "Jeu complet, doublons retirés, versionné"),
], 0.5, 1.55, [6.15, 6.15], row_h=0.62, size=14, left=True)
add_rect(slide, 0.5, 5.6, 12.3, 1.3, C_MID)
add_txt(slide, "Dérive temporelle : entraîné sur le jour 1 et testé sur le jour 2, le modèle tombe à une PR-AUC de 0,033. "
        "Les fraudes changent vite : il faut surveiller et réentraîner en continu.",
        0.7, 5.72, 11.9, 1.1, size=15, italic=True, color=C_LGOLD)

# ============================================================================
# PARTIE IV — STREAMLIT
# ============================================================================
section_divider("PARTIE IV", "Application Streamlit",
                "Notre application d'analyse — même interface, protocole corrigé, One-Class SVM ajouté")

content_image_slide("Application Streamlit — Présentation", "6 onglets interactifs, thème « Luxury Brown »",
    [
        "## Conservé",
        "• Exploration, Modèles, Résultats, Analyse, Comparaison, Guide",
        "• Cartes d'interprétation automatique",
        "• Sidebar : dataset, méthode, paramètres",
        "## Ajouté",
        "• One-Class SVM comme troisième méthode",
        "• Toutes les méthodes évaluées sur le même test",
        "## Lancement",
        "• streamlit run streamlit/app.py",
    ],
    og("streamlit_1.png"))

slide = new_slide("Corrections du Protocole", "Ce qui a changé dans streamlit/app.py")
table(slide, [
    ("Avant", "Maintenant"),
    ("Scaler ajusté sur tout le jeu, puis découpage", "Découpage d'abord, scaler ajusté sur le train"),
    ("Contamination calculée avec les étiquettes", "Contamination = valeur du curseur"),
    ("Métriques sur tout le jeu, train compris", "Métriques sur le jeu de test seulement"),
    ("LOF sur un échantillon, IF sur tout le jeu", "Les deux évalués sur le même test (novelty)"),
    ("ROC-AUC sur la prédiction 0/1", "ROC-AUC sur le score continu"),
    ("Étiquettes décalées après suppression de lignes vides", "Masque commun à X et y"),
], 0.5, 1.55, [6.15, 6.15], row_h=0.7, size=14, left=True)

content_image_slide("Onglet Résultats — Après Correction", "Métriques sur 1 501 transactions de test (échantillon de 20 000)",
    [
        "## Isolation Forest",
        "• Précision 0,60 — Rappel 0,50",
        "• ROC-AUC 0,992",
        "## One-Class SVM",
        "• ROC-AUC 0,971",
        "## À retenir",
        "• Seulement 6 fraudes dans ce test : les chiffres varient d'un échantillon à l'autre",
        "• Les chiffres de référence sont ceux de la partie III",
    ],
    a("streamlit_resultats.png"))

two_images_slide("Onglets Exploration & Guide", "Inchangés — captures de l'interface d'origine",
    og("streamlit_2.png"), "Exploration : distribution des classes et interprétation",
    og("streamlit_7.png"), "Guide du projet : contexte et dataset")

# ============================================================================
# PARTIE V — APPLICATION WEB DJIB EXPRESS
# ============================================================================
section_divider("PARTIE V", "Application Web Djib Express",
                "Notre banque digitale — conservée, modernisée, réellement protégée par l'IA")

slide = new_slide("Djib Express — Ce qui est Conservé, Ce qui est Ajouté", "Le site du projet d'origine n'a pas été réécrit")
card(slide, 0.5, 1.55, 6.0, 2.6, "Conservé",
     "Applications accounts, transactions, admin_panel · URL, pages, textes et images · wallets Waafi, Saba, CAC Bank, "
     "D-Money · identifiant DjibXXXXX. Une migration met à niveau une base existante sans perte.", 13)
card(slide, 6.83, 1.55, 6.0, 2.6, "Ajouté",
     "Contrôle de chaque opération avant le débit · récapitulatif avant envoi · alertes à trois issues · menu MLOps du Centre de "
     "Contrôle · API REST v1 pour le mobile · design refait en violet et blanc (Plus Jakarta Sans).", 13)
add_txt(slide, "Stack technologique", 0.5, 4.4, 12, 0.45, size=16, bold=True, color=C_GOLD, font="Georgia")
for i, (k, v) in enumerate([
    ("Web", "Django 6, Django REST Framework, Gunicorn"),
    ("Données", "SQLite en développement, PostgreSQL en production"),
    ("IA", "Paquet fraudml partagé : règles, features, modèle comportemental"),
    ("Scoring", "Service FastAPI optionnel, export ONNX, Docker"),
]):
    add_rect(slide, 0.5, 5.0 + i * 0.5, 0.12, 0.12, C_GOLD)
    add_txt(slide, k, 0.75, 4.88 + i * 0.5, 2.0, 0.45, size=14, bold=True, color=C_LGOLD)
    add_txt(slide, v, 2.6, 4.88 + i * 0.5, 10.0, 0.45, size=14, color=C_CREAM)

content_image_slide("Page d'Accueil — Votre argent circule, en toute sécurité", "Notre page d'origine, au nouveau design violet",
    [
        "## Identité visuelle",
        "• Fond blanc lavande, violet roi #5B2BE0, lilas",
        "• Bandeau violet, cartes blanches superposées",
        "• Police Plus Jakarta Sans, thème nuit",
        "## Sections conservées",
        "• Hero, wallets, services, chiffres",
        "• Pourquoi choisir DJIB, FAQ, appel à l'action",
        "## Accessibilité",
        "• Focus clavier visible, animations réduites si demandé",
    ],
    a("site_landing.png"))

two_images_slide("Wallets & Services", "Dépôts et retraits via les wallets djiboutiens",
    a("site_landing_wallets.png"), "Waafi, Saba Money, CAC Bank, D-Money",
    a("site_landing_services.png"), "Envoi par identifiant, wallets, reçus, notifications")

two_images_slide("Connexion & Création de Compte", "Chaque connexion enregistre l'appareil et le résultat",
    a("site_login.png"), "Connexion par email et mot de passe",
    a("site_register.png"), "Inscription : identifiant DjibXXXXX généré")

content_image_slide("Espace Client — Tableau de Bord", "Solde, opérations en cours, transactions récentes",
    [
        "## Affiché",
        "• Solde disponible en Fdj",
        "• Dépôts et retraits en attente",
        "• Transactions récentes avec leur contrôle",
        "• Alertes de sécurité du client",
        "## Nouveau",
        "• Fonds réservés visibles tant qu'une vérification est en cours",
    ],
    a("site_dashboard.png"))

content_image_slide("Transfert Sécurisé", "Le client voit la sécurité, le moteur travaille en coulisses",
    [
        "## Pendant la saisie",
        "• Nom du titulaire affiché pour vérifier",
        "• Récapitulatif : montant, frais, solde après",
        "## À la confirmation",
        "• Évaluation côté serveur, avant le débit",
        "• Autoriser, réserver les fonds ou refuser",
        "## Côté client",
        "• Aucun mot « fraude » ni score",
        "• « En cours de traitement, fonds à l'abri »",
    ],
    a("site_transfer.png"))

two_images_slide("Dépôt & Retrait", "Le processus d'origine, renforcé",
    a("site_deposit.png"), "Dépôt : wallet, numéro Djib, montant, capture obligatoire",
    a("site_withdraw.png"), "Retrait : montant mis de côté jusqu'à la décision")

two_images_slide("Historique & Sécurité", "Chaque opération avec son statut",
    a("site_history.png"), "Historique : envoyés, reçus, dépôts, retraits",
    a("site_alerts.png"), "Page Sécurité du client")

content_image_slide("Centre de Contrôle Administrateur", "Notre tableau de bord d'origine, étendu",
    [
        "## Indicateurs",
        "• Alertes ouvertes, dépôts et retraits en attente",
        "• Montant réservé en attente de décision",
        "• Règles proposées par l'agent de veille",
        "## Menus",
        "• Dépôts, retraits, utilisateurs, alertes, transactions",
        "• Nouveau menu MLOps : règles, modèles, monitoring, veille, simulateur",
    ],
    a("risk_overview.png"))

two_images_slide("Gestion des Dépôts & des Utilisateurs", "Les écrans d'origine, conservés",
    a("admin_deposits.png"), "Dépôts : capture comparée, crédit atomique",
    a("admin_users.png"), "Utilisateurs : recherche, soldes, blocage manuel")

two_images_slide("Alertes IA & Décision de l'Administrateur", "Trois issues : fraude confirmée, faux positif, escalade",
    a("admin_alerts.png"), "Liste des alertes : priorité, règles, score",
    a("risk_case.png"), "Détail : explication du score et décision")

# ============================================================================
# PARTIE VI — MOTEUR ANTIFRAUDE & MLOPS
# ============================================================================
section_divider("PARTIE VI", "Moteur Antifraude Hybride & MLOps",
                "Des 7 règles d'origine à 21 règles robustes, combinées au modèle et industrialisées")

slide = new_slide("Les 21 Règles de Détection", "Déclaratives, versionnées, testées — combinées en « OU bruité »")
rules = [
    ("R01", "Rafale : ≥ 5 transferts en 10 min", "hold"), ("R02", "≥ 8 transferts dans l'heure", "review"),
    ("R03", "> 90 % des fonds envoyés en 24 h", "flag"), ("R04", "Montant hors profil du client", "flag"),
    ("R05", "Vidage du compte", "review"), ("R06", "Structuring sous 100 000 Fdj", "hold"),
    ("R07", "Smurfing : montants identiques", "hold"), ("R08", "Fan-out vers nouveaux comptes", "hold"),
    ("R09", "Compte collecteur (mule)", "hold"), ("R10", "Transit rapide des fonds", "hold"),
    ("R11", "Aller-retour en 24 h", "review"), ("R12", "Destinataire très récent", "review"),
    ("R13", "Liste de surveillance", "block"), ("R14", "Prise de contrôle de compte", "hold"),
    ("R15", "SIM-swap < 72 h", "hold"), ("R16", "Échecs de connexion en série", "review"),
    ("R17", "Appareil partagé (≥ 3 comptes)", "hold"), ("R18", "Mots-clés d'arnaque", "hold"),
    ("R19", "Nuit inhabituelle + compte récent", "review"), ("R20", "Retrait éclair après dépôt", "hold"),
    ("R21", "IP étrangère + nouvel appareil", "hold"),
]
act_col = {"hold": C_GOLD, "review": C_LGOLD, "flag": C_MUTED, "block": C_RED}
for i, (code, nom, act) in enumerate(rules):
    col, row = divmod(i, 11)
    x, y = 0.4 + col * 6.4, 1.45 + row * 0.52
    add_rect(slide, x, y, 0.75, 0.44, C_GOLD)
    add_txt(slide, code, x, y + 0.05, 0.75, 0.36, size=12, bold=True, color=C_DARK, align=PP_ALIGN.CENTER)
    add_rect(slide, x + 0.8, y, 4.45, 0.44, C_BROWN)
    add_txt(slide, nom, x + 0.88, y + 0.05, 4.35, 0.36, size=13, color=C_CREAM)
    add_rect(slide, x + 5.3, y, 0.95, 0.44, C_MID)
    add_txt(slide, act, x + 5.3, y + 0.05, 0.95, 0.36, size=12, bold=True, color=act_col[act], align=PP_ALIGN.CENTER)
add_txt(slide, "score_règles = 1 − Π (1 − sᵢ)   ·   seule la liste de surveillance (fraudes confirmées par un humain) bloque",
        6.8, 6.85, 6.3, 0.5, size=12, italic=True, color=C_GOLD)

content_image_slide("Score Hybride & Pré-autorisation", "risque = 1 − (1 − règles) × (1 − 0,5 × ML)",
    [
        "## Décisions",
        "• < 0,50 : allow",
        "• 0,50 – 0,70 : review (revue a posteriori)",
        "• 0,70 – 0,90 : hold (fonds réservés avant débit)",
        "• ≥ 0,90 : block",
        "## Garde-fou",
        "• Le ML seul ne peut pas geler l'argent d'un client",
        "## Complémentarité",
        "• Règles : SIM-swap, arnaques, retraits éclair",
        "• ML : smurfing, identités synthétiques",
    ],
    fg("djib_recall_by_scenario.png"))

slide = new_slide("Résultats du Moteur Hybride", "Période de test chronologique : 23 289 opérations Djib Express")
stat_box(slide, 0.5, 1.55, 2.9, 2.0, "86 %", "des fraudes interceptées", C_GREEN)
stat_box(slide, 3.55, 1.55, 2.9, 2.0, "0,82", "PR-AUC hybride", C_GOLD)
stat_box(slide, 6.6, 1.55, 2.9, 2.0, "0,4 %", "clients légitimes gênés", C_LGOLD)
stat_box(slide, 9.65, 1.55, 2.9, 2.0, "30 ms", "latence médiane", C_MUTED)
add_img_safe(slide, fg("djib_decisions.png"), 0.5, 3.8, 7.6, 3.4)
table(slide, [
    ("Approche", "P", "R", "PR-AUC"),
    ("Règles seules", "0,71", "0,81", "0,76"),
    ("IF seul", "0,49", "0,77", "0,72"),
    ("Hybride", "0,41", "0,86", "0,82"),
], 8.4, 3.9, [1.9, 0.85, 0.85, 1.2], row_h=0.62, size=13)

content_image_slide("Registre de Modèles & Quality Gates", "Un modèle n'entre en production que s'il le mérite",
    [
        "## Chaque version enregistre",
        "• Métriques, hyperparamètres, model card",
        "• Empreinte des données et commit git",
        "## Porte de qualité",
        "• Contrat de données, seuils, ligne de base",
        "• Non-régression Δ ≥ −0,02, robustesse",
        "## Déploiement",
        "• Candidate en shadow, promotion justifiée",
        "• Retour arrière en un clic",
    ],
    a("admin_models.png"))

slide = new_slide("Intégration, Entraînement et Livraison Continus", "GitHub Actions, Docker, service de scoring")
for i, (t, txt) in enumerate([
    ("CI — ci.yml", "À chaque push : ruff et 88 tests (55 ML, 24 site, 4 service, 5 agent), build des images Docker."),
    ("CT — ct.yml", "Chaque semaine ou à la demande de l'agent : données → validation → entraînement → quality gates → registre."),
    ("CD — Docker", "Images reproductibles : site (Gunicorn), service FastAPI, agent ; docker-compose avec PostgreSQL."),
    ("Serving", "FastAPI recharge les règles toutes les 30 s ; modèle Kaggle en ONNX (écart 3·10⁻⁷) ; p50 30 ms, p95 48 ms."),
]):
    card(slide, 0.5 + (i % 2) * 6.33, 1.55 + (i // 2) * 2.7, 6.0, 2.45, t, txt, size=14)

content_image_slide("Monitoring de la Dérive", "Continuous Monitoring — page MLOps du Centre de Contrôle",
    [
        "## Data drift",
        "• PSI par variable : > 0,10 avertissement, > 0,25 alerte",
        "• Exemple : montants pendant la Tabaski",
        "## Model drift",
        "• Précision des alertes confirmées par les administrateurs",
        "## Service",
        "• Taux d'alertes, distribution des scores, latence",
        "## Réponse",
        "• Ré-entraînement recommandé, rollback possible",
    ],
    a("risk_monitoring.png"))

# ============================================================================
# PARTIE VII — AGENT IA DE VEILLE
# ============================================================================
section_divider("PARTIE VII", "Agent IA de Veille sur les Fraudes",
                "Lire en temps réel les nouvelles méthodes de fraude et mettre à jour règles, modèles et applications")

slide = new_slide("La Boucle de l'Agent", "Les fraudeurs changent de méthode plus vite qu'on ne réentraîne un modèle")
steps = [
    ("1", "Collecter", "Flux RSS sécurité et Google News (mobile money, SIM-swap, arnaques)"),
    ("2", "Filtrer", "Score de pertinence ; un article n'est jamais analysé deux fois"),
    ("3", "Analyser", "Claude (sortie JSON contrainte) ou analyseur hors ligne"),
    ("4", "Traduire", "Règle dans le langage du moteur : poids ≤ 0,6, jamais block"),
    ("5", "Backtester", "Rejouée sur 82 557 opérations : faux positifs, nouvelles détections"),
    ("6", "Publier", "Proposée au Centre de Contrôle ; l'administrateur approuve"),
    ("7", "Ré-entraîner", "Technique sans exemple → demande au pipeline CT"),
]
for i, (n, t, d) in enumerate(steps):
    yp = 1.5 + i * 0.8
    add_rect(slide, 0.5, yp, 0.65, 0.65, C_GOLD)
    add_txt(slide, n, 0.5, yp + 0.1, 0.65, 0.45, size=18, bold=True, color=C_DARK, align=PP_ALIGN.CENTER)
    add_rect(slide, 1.25, yp, 2.6, 0.65, C_BROWN)
    add_txt(slide, t, 1.35, yp + 0.12, 2.4, 0.45, size=15, bold=True, color=C_LGOLD)
    add_rect(slide, 3.95, yp, 8.9, 0.65, C_MID)
    add_txt(slide, d, 4.08, yp + 0.13, 8.7, 0.45, size=14, color=C_CREAM)

content_image_slide("Résultats de l'Agent & Mise à Jour des Apps", "Flux de démonstration : 6 articles fictifs étiquetés",
    [
        "## Propositions",
        "• SIM-swap : 0 faux positif, 100 % du scénario",
        "• Vishing OTP : 1,45 % de faux positifs → bloqué",
        "• Mules, voix clonée : publiables",
        "• Malware bancaire : aucun exemple → ré-entraînement",
        "## Sécurité",
        "• Article traité comme donnée, sortie validée par schéma",
        "## Après approbation",
        "• Site immédiat, API en 30 s, mobile : bandeau « Protection mise à jour »",
    ],
    a("risk_intel.png"))

# ============================================================================
# PARTIE VIII — FLUTTER
# ============================================================================
section_divider("PARTIE VIII", "Application Mobile Flutter",
                "Les mêmes écrans et la même protection que le site, sur Android et iOS")

slide = new_slide("Application Mobile Flutter", "Un client de l'API REST v1 : le moteur reste unique, côté serveur")
card(slide, 0.5, 1.55, 4.0, 3.2, "Accueil", "Présentation, wallets, connexion, création de compte, avec les textes et images du site.", 14)
card(slide, 4.67, 1.55, 4.0, 3.2, "Client", "Tableau de bord, transfert avec récapitulatif, dépôt en 3 étapes avec capture, retrait, historique, sécurité.", 14)
card(slide, 8.83, 1.55, 4.0, 3.2, "Administrateur", "Vue d'ensemble, alertes (confirmer, faux positif, escalader), dépôts, retraits, utilisateurs, veille IA.", 14)
add_rect(slide, 0.5, 5.05, 12.33, 1.9, C_MID)
add_txt(slide, "État", 0.7, 5.15, 3, 0.45, size=15, bold=True, color=C_GOLD, font="Georgia")
add_txt(slide, "Les 20 points d'entrée de l'API utilisés par l'application répondent correctement, droits compris. "
        "Le SDK Flutter n'étant pas installé sur le poste, l'application n'a pas encore été compilée : "
        "la commande flutter run reste à lancer.", 0.7, 5.6, 11.9, 1.3, size=14, color=C_CREAM)

# ============================================================================
# PARTIE IX — APPLICATION DU COURS
# ============================================================================
section_divider("PARTIE IX", "Application du Cours MLOps",
                "Séances 1 à 4, pièges du ML, PMML, TD et TP appliqués à Djib Express")

slide = new_slide("Reproductibilité : Données, Environnement, Runs", "Séance 2 · TP01 · TP02")
for i, (t, txt) in enumerate([
    ("Contrat de données bloquant", "12 attentes Kaggle, 8 attentes Djib : l'entraînement s'arrête si une attente critique échoue."),
    ("DVC", "CSV brut suivi par dvc add, pipeline figé dans dvc.lock, remote local. Restauration vérifiée par SHA-256."),
    ("Manifeste de run", "Commit, SHA-256 des données, partitions, graine, paramètres, environnement et verdict de la porte."),
    ("Dispersion, pas un chiffre", "5 graines : PR-AUC hybride 0,8225 ± 0,0031. Ré-entraînement à l'identique à la 4ᵉ décimale."),
]):
    card(slide, 0.5 + (i % 2) * 6.33, 1.55 + (i // 2) * 2.7, 6.0, 2.45, t, txt, size=14)
notes(slide, "Détail : docs/07_application_cours.md, section 2.")

slide = new_slide("Évaluation & Porte de Qualité", "Séance 3 · TP03 : comparer à une ligne de base, bloquer toute régression")
stat_box(slide, 0.5, 1.55, 2.9, 1.8, "0,997", "accuracy de l'IF (trompeuse)", C_RED)
stat_box(slide, 3.55, 1.55, 2.9, 1.8, "0,31", "MCC de l'IF", C_LGOLD)
stat_box(slide, 6.6, 1.55, 2.9, 1.8, "0,824", "PR-AUC hybride", C_GREEN)
stat_box(slide, 9.65, 1.55, 2.9, 1.8, "0,756", "PR-AUC règles seules", C_MUTED)
table(slide, [
    ("Condition (toutes bloquantes)", "Kaggle v2", "Djib v3"),
    ("Contrat de données respecté", "✔", "✔"),
    ("Seuil métier", "PR-AUC 0,279 ≥ 0,25", "rappel 0,858 ≥ 0,60"),
    ("Strictement > ligne de base", "0,279 > 0,003", "0,824 > 0,756"),
    ("Non-régression Δ ≥ −0,02", "Δ = 0,000", "Δ = 0,000"),
    ("Garde-fou", "robustesse 0,003 ≤ 0,05", "0,40 % gelés < 1 %"),
], 0.5, 3.65, [4.6, 3.85, 3.85], row_h=0.58, size=13)

content_image_slide("Suivi MLflow & Promotion Approuvée", "Séance 4 · TD04 · TP04 : « changer un alias ne déploie pas »",
    [
        "## MLflow (SQLite local)",
        "• Paramètres, métriques, tags, manifeste",
        "• Modèle signé + exemple d'entrée",
        "## Registre et alias",
        "• Porte franchie → alias candidate",
        "• validation_status = pending",
        "## Promotion",
        "• Justification obligatoire",
        "• Alias champion déplacé, rollback tracé",
    ],
    a("admin_models.png"))

slide = new_slide("Pièges du ML : Audit du Projet", "Lones, « Éviter les pièges du ML »")
table(slide, [
    ("Piège", "Ce que nous avons trouvé et fait"),
    ("Choisir sur le test", "Le meilleur modèle était choisi sur le test : il l'est maintenant sur la validation"),
    ("Un chiffre sans dispersion", "IC 95 % de la PR-AUC Kaggle : [0,170 ; 0,429], seulement 47 fraudes au test"),
    ("Ordre du temps ignoré", "Split temporel Kaggle : PR-AUC 0,279 → 0,033, limite assumée"),
    ("Comparaison sans test", "McNemar règles vs hybride : p ≈ 8·10⁻⁷¹"),
], 0.5, 1.5, [3.4, 8.9], row_h=0.62, size=13, left=True)
add_rect(slide, 0.5, 4.75, 12.33, 2.2, C_MID)
add_txt(slide, "L'arbitrage révélé par McNemar", 0.7, 4.85, 11.9, 0.45, size=15, bold=True, color=C_GOLD, font="Georgia")
add_txt(slide, "L'hybride intercepte 17 fraudes de plus que les règles seules (285 contre 268), au prix de 310 "
        "fausses alertes de plus (418 contre 108). Ce sont des revues a posteriori : seuls 0,40 % des clients "
        "légitimes voient une opération gelée. Plus de fraudes stoppées, plus de travail pour les analystes.",
        0.7, 5.35, 11.9, 1.5, size=14, color=C_CREAM)

content_image_slide("Incident & Monitoring (TD01)", "Que faire quand la performance chute ?",
    [
        "## Diagnostic sur 4 niveaux",
        "• Intégrité des entrées, PSI des scores",
        "• Taux d'alerte, latence p95",
        "• Précision des alertes (analystes)",
        "## Runbook",
        "• Rollback immédiat vers le champion",
        "• Ré-entraînement → candidate en shadow",
        "• Remise en production approuvée",
        "## PMML",
        "• Circuit appliqué avec ONNX (écart 2,8·10⁻⁷)",
        "• Export PMML non fait : Java absent",
    ],
    a("monitoring_incident.png"))

# ============================================================================
# CONCLUSION
# ============================================================================
section_divider("PARTIE X", "Conclusion & Perspectives",
                "Du modèle dans un notebook à un système qui se teste, se surveille et s'améliore")

slide = new_slide("Ce que Nous Avons Réalisé", "Le même projet, refait avec les outils du cours MLOps")
bilans = [
    ("Modèles évalués honnêtement", "IF : ROC-AUC 0,960, 38 % des fraudes pour 0,2 % revues ; OCSVM et LOF comparés"),
    ("Moteur hybride", "21 règles + modèle comportemental avant le débit : 86 % des fraudes, 0,4 % de clients gênés"),
    ("Nos applications", "Site Djib Express et Streamlit conservés, modernisés et corrigés"),
    ("Chaîne MLOps", "Versionnement, registre, quality gates, CI/CT, monitoring, FastAPI, ONNX, DVC, MLflow, 88 tests"),
    ("Agent IA de veille", "Nouvelles méthodes de fraude → règles testées → ré-entraînement"),
    ("Mobile", "Application Flutter branchée sur le même moteur"),
]
for i, (t, txt) in enumerate(bilans):
    card(slide, 0.5 + (i % 2) * 6.33, 1.5 + (i // 2) * 1.85, 6.0, 1.65, "✓ " + t, txt, size=13)

slide = new_slide("Limites & Perspectives", "La prochaine étape : Djib Express sur des données réelles")
add_txt(slide, "Limites", 0.5, 1.5, 6, 0.45, size=16, bold=True, color=C_GOLD, font="Georgia")
for i, p in enumerate([
    "Données Djib synthétiques : chiffres à remesurer sur des données réelles",
    "Flutter non compilé et images Docker non construites sur le poste",
    "Modèle Kaggle très sensible à la dérive d'un jour à l'autre",
]):
    add_rect(slide, 0.5, 2.15 + i * 0.7, 0.12, 0.12, C_GOLD)
    add_txt(slide, p, 0.75, 2.02 + i * 0.7, 5.6, 0.65, size=14, color=C_CREAM)
add_txt(slide, "Perspectives", 6.9, 1.5, 6, 0.45, size=16, bold=True, color=C_GOLD, font="Georgia")
for i, p in enumerate([
    "API officielles Waafi et D-Money, signaux SIM-swap opérateur",
    "Modèles de graphes pour les réseaux de mules",
    "Apprentissage supervisé à partir des décisions des administrateurs",
    "Publication de l'application et notifications push",
]):
    add_rect(slide, 6.9, 2.15 + i * 0.7, 0.12, 0.12, C_GOLD)
    add_txt(slide, p, 7.15, 2.02 + i * 0.7, 5.7, 0.65, size=14, color=C_CREAM)
add_rect(slide, 0.5, 6.7, 12.33, 0.5, C_MID)
add_txt(slide, "Ce projet prouve que l'IA peut transformer des défis concrets djiboutiens en solutions réelles, à condition d'être déployée avec rigueur.",
        0.6, 6.76, 12.1, 0.4, size=13, italic=True, color=C_GOLD, align=PP_ALIGN.CENTER)

# SLIDE FINALE
slide = prs.slides.add_slide(blank)
add_rect(slide, 0, 0, 13.33, 7.5, C_DARK)
add_rect(slide, 0, 0, 0.25, 7.5, C_GOLD)
add_rect(slide, 0.25, 3.5, 13.08, 0.05, C_GOLD)
add_txt(slide, "Merci pour votre attention", 0.55, 1.2, 12.5, 1.5, size=44, bold=True, color=C_CREAM,
        align=PP_ALIGN.CENTER, font="Georgia")
add_txt(slide, "Questions & Discussion", 0.55, 2.7, 12.5, 0.7, size=24, italic=True, color=C_GOLD, align=PP_ALIGN.CENTER)
add_txt(slide, "Kenedid Yacin Boulaleh  ·  Abdoulrazak Houssein Mahamoud",
        0.55, 3.75, 12.5, 1.2, size=16, color=C_CREAM, align=PP_ALIGN.CENTER)
add_txt(slide, f"Encadrant : {ENCADRANT}", 0.55, 4.95, 12.5, 0.5, size=15, italic=True, color=C_GOLD, align=PP_ALIGN.CENTER)
add_txt(slide, "Université de Djibouti — Master IA & Modélisation des Données — 2025/2026", 0.55, 5.55, 12.5, 0.45,
        size=13, color=C_MUTED, align=PP_ALIGN.CENTER)
add_rect(slide, 3.0, 6.2, 7.33, 0.06, C_GOLD)
add_txt(slide, "DJIB EXPRESS — La Finance Digitale à Djibouti, Propulsée par l'IA", 0.55, 6.5, 12.5, 0.45,
        size=13, bold=True, color=C_GOLD, align=PP_ALIGN.CENTER, font="Georgia")

prs.save(OUTPUT)
print(f"[DONE] Présentation : {OUTPUT}  ({len(prs.slides)} slides)")

if "--pdf" in sys.argv:
    import win32com.client
    app = win32com.client.DispatchEx("PowerPoint.Application")
    deck = app.Presentations.Open(str(OUTPUT), WithWindow=False)
    deck.SaveAs(str(OUTPUT.with_suffix(".pdf")), 32)  # ppSaveAsPDF
    deck.Close()
    app.Quit()
    print(f"[DONE] PDF : {OUTPUT.with_suffix('.pdf')}")
