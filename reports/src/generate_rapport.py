"""
Génération du rapport complet — Détection d'Anomalies dans des Transactions Bancaires
Master Intelligence Artificielle et Modélisation des Données — Université de Djibouti

Le texte part du rapport d'origine (PROJET TP/generate_rapport.py), mis à jour avec le cours
« Déploiement des modèles d'IA » (MLOps). La mise en forme reprend l'identité du site Djib Express :
violet nuit et turquoise, photos de Djibouti, vrais styles Word (Titre 1 à 3, Légende, Corps de texte).
Les fonds de la couverture et des pages de partie viennent de rapport_fonds.py.

Utilisation (depuis la racine du dépôt) :
    python reports/src/build_rapport.py      # docx + PDF, sommaire avec vrais numéros de page
    python reports/src/generate_rapport.py   # docx seul (numéros de page pris dans pages.json)
"""
import json
import os
from pathlib import Path

from docx import Document
from docx.enum.section import WD_SECTION
from docx.enum.style import WD_STYLE_TYPE
from docx.enum.table import WD_TABLE_ALIGNMENT
from docx.enum.text import WD_ALIGN_PARAGRAPH, WD_LINE_SPACING, WD_TAB_ALIGNMENT, WD_TAB_LEADER
from docx.oxml import OxmlElement
from docx.oxml.ns import qn
from docx.shared import Cm, Inches, Pt, RGBColor

# ─── Chemins ────────────────────────────────────────────────────────────────
ROOT    = Path(__file__).resolve().parents[2]
ASSETS  = ROOT / "reports" / "assets"
FIGS    = ROOT / "ml" / "reports" / "figures"
ORIGINE = ASSETS / "origine"            # captures Streamlit du projet d'origine
OUTPUT  = ROOT / "reports" / "Rapport_Detection_Fraude_Bancaire_MLOps.docx"
PAGES   = ROOT / "reports" / "src" / "build" / "pages.json"


def a(name):  return str(ASSETS / name)
def fg(name): return str(FIGS / name)
def og(name): return str(ORIGINE / name)


# ─── Page de garde ──────────────────────────────────────────────────────────
MEMBRES = [
    'Kenedid Yacin Boulaleh',
    'Abdoulrazak Houssein Mahamoud',
]
ENCADRANT = 'Pr. Mephu'
ANNEE = '2025 – 2026'

# ─── Palette (celle du site Djib Express) et polices ────────────────────────
NUIT, VIOLET, TURQUOISE = '15113A', '5B2BE0', '14A38F'
ENCRE, GRIS, FILET = '2A2740', '6F6B85', 'DDD8EE'
LAVANDE, ZEBRE = 'F3F0FD', 'FAF9FE'
TURQ_CLAIR, LILAS = '5FE0CE', 'CFC6F5'      # textes sur fond nuit
TITRES, TEXTE = 'Cambria', 'Calibri'

# Encadrés : (fond, filet de gauche, couleur du titre, couleur du texte)
ENCADRES = {
    'info':      (LAVANDE,  VIOLET,    VIOLET,     ENCRE),
    'cours':     (NUIT,     TURQUOISE, TURQ_CLAIR, 'FFFFFF'),
    'resultat':  ('E9F7F4', TURQUOISE, '0B6F61',   ENCRE),
    'attention': ('FFF5E3', 'E09A1A',  '8A5A00',   ENCRE),
    'danger':    ('FDECEE', 'D9364F',  'A81F37',   ENCRE),
}

# Photo de chaque page de partie (fonds créés par rapport_fonds.py)
FONDS = ['palace', 'assal', 'abbe', 'aerial', 'abbe_tukul', 'assal', 'menelik', 'palace', 'abbe', 'aerial', 'abbe_tukul']

# Numéros de page calculés par build_rapport.py (sinon « – »)
PAGE_OF = json.loads(PAGES.read_text(encoding='utf-8')) if PAGES.exists() else {}
TOC = []        # (numéro, titre, est_une_partie)
FIGURES = []    # légendes


# ─── Outils Word ────────────────────────────────────────────────────────────
def rgb(h):
    return RGBColor.from_string(h)


def xml(tag, **attrs):
    el = OxmlElement(f'w:{tag}')
    for k, v in attrs.items():
        el.set(qn(f'w:{k}'), str(v))
    return el


def write(p, text, size=None, color=None, bold=None, italic=None, font=None):
    """Ajoute du texte ; ce qui n'est pas précisé vient du style du paragraphe."""
    r = p.add_run(text)
    if size:
        r.font.size = Pt(size)
    if color:
        r.font.color.rgb = rgb(color)
    if font:
        set_font(r.font, r._r.get_or_add_rPr(), font)
    r.bold, r.italic = bold, italic
    return r


def set_font(font, rPr, name):
    font.name = name
    rFonts = rPr.find(qn('w:rFonts'))
    for att in list(rFonts.attrib):
        if att.endswith('Theme'):
            del rFonts.attrib[att]
    for att in ('ascii', 'hAnsi', 'cs', 'eastAsia'):
        rFonts.set(qn(f'w:{att}'), name)


def spacing(p, before=0, after=0, line=None):
    f = p.paragraph_format
    f.space_before, f.space_after = Pt(before), Pt(after)
    if line:
        f.line_spacing = line
    return p


def tiny(p):
    """Réduit un paragraphe technique (saut, séparateur) à presque rien."""
    p.paragraph_format.line_spacing_rule = WD_LINE_SPACING.EXACTLY
    return spacing(p, 0, 0, Pt(1))


def cell_style(cell, fill=None, borders=None, margins=None, valign=None):
    """Fond, filets {côté: (couleur, épaisseur)} et marges (cm) d'une cellule, dans l'ordre du schéma Word."""
    tcPr = cell._tc.get_or_add_tcPr()
    if borders:
        b = xml('tcBorders')
        for side in ('top', 'left', 'bottom', 'right'):
            if side in borders:
                color, size = borders[side]
                b.append(xml(side, val='single', sz=size, space=0, color=color))
        tcPr.append(b)
    if fill:
        tcPr.append(xml('shd', val='clear', color='auto', fill=fill))
    if margins:
        m = xml('tcMar')
        for side, cm in zip(('top', 'left', 'bottom', 'right'), margins):
            m.append(xml(side, w=int(cm * 567), type='dxa'))
        tcPr.append(m)
    if valign:
        tcPr.append(xml('vAlign', val=valign))


def table(doc, rows, widths):
    """Tableau sans bordure, à largeurs fixes, dont les lignes ne sont pas coupées entre deux pages."""
    tbl = doc.add_table(rows=rows, cols=len(widths))
    tbl.alignment = WD_TABLE_ALIGNMENT.CENTER
    tbl.autofit = False
    for col, w in zip(tbl.columns, widths):    # LibreOffice lit la grille, Word lit les cellules
        col.width = Cm(w)
    for row in tbl.rows:
        row._tr.get_or_add_trPr().append(xml('cantSplit'))
        for c, w in zip(row.cells, widths):
            c.width = Cm(w)
    return tbl


# ─── Styles Word : modifiables d'un coup dans Word, et volet de navigation ──
def setup_styles(doc):
    st = doc.styles

    def style(name, font, size, color, bold=False, italic=False, before=0, after=0, line=None, keep=False):
        s = st[name] if name in [x.name for x in st] else st.add_style(name, WD_STYLE_TYPE.PARAGRAPH)
        set_font(s.font, s.element.get_or_add_rPr(), font)
        s.font.size, s.font.bold, s.font.italic = Pt(size), bold, italic
        s.font.color.rgb = rgb(color)
        f = s.paragraph_format
        f.space_before, f.space_after, f.keep_with_next = Pt(before), Pt(after), keep
        if line:
            f.line_spacing = line
        return s

    style('Normal', TEXTE, 11, ENCRE)
    s = style('Body Text', TEXTE, 11, ENCRE, before=0, after=7, line=1.12)
    s.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.JUSTIFY
    s.paragraph_format.widow_control = True
    h1 = style('Heading 1', TITRES, 26, NUIT, True, before=0, after=18, keep=True)
    bdr = xml('pBdr')
    bdr.append(xml('bottom', val='single', sz=18, space=8, color=TURQUOISE))
    h1.element.get_or_add_pPr().insert_element_before(
        bdr, 'w:shd', 'w:tabs', 'w:suppressAutoHyphens', 'w:spacing', 'w:ind', 'w:jc', 'w:outlineLvl')
    style('Heading 2', TITRES, 16, NUIT, True, before=16, after=7, keep=True)
    style('Heading 3', TITRES, 12.5, VIOLET, True, before=10, after=5, keep=True)
    s = style('Caption', TEXTE, 9.5, GRIS, italic=True, before=0, after=12)
    s.paragraph_format.alignment = WD_ALIGN_PARAGRAPH.CENTER
    s = style('List Bullet', TEXTE, 11, ENCRE, after=3, line=1.08)
    s.paragraph_format.left_indent, s.paragraph_format.first_line_indent = Cm(0.635), Cm(-0.635)
    s = style('Référence', TEXTE, 10, ENCRE, after=3)
    s.paragraph_format.left_indent, s.paragraph_format.first_line_indent = Cm(0.35), Cm(-0.35)


# ─── Éléments du rapport ────────────────────────────────────────────────────
def heading(doc, text, level=1, toc=None):
    """Titre. Les niveaux 2 entrent dans la table des matières."""
    p = doc.add_paragraph(style=f'Heading {level}')
    num, _, titre = text.partition(' ')
    if level == 2 and num[:1].isdigit():
        write(p, num, color=VIOLET)
        write(p, ' ' + titre)
    else:
        num, titre = '', text
        write(p, text)
    if toc is not None:
        TOC.append(toc)
    elif level == 2:
        TOC.append((num, titre, False))
    return p


def body(doc, text):
    return doc.add_paragraph(text, style='Body Text')


def bullet(doc, text):
    return doc.add_paragraph(text, style='List Bullet')


def add_img(doc, path, width=5.8, caption=None):
    """Image centrée à filet fin, et légende numérotée automatiquement (Figure N — …)."""
    if not os.path.exists(path):
        body(doc, f'[Image non disponible: {os.path.basename(path)}]')
        return
    p = spacing(doc.add_paragraph(), 6, 5)
    p.alignment = WD_ALIGN_PARAGRAPH.CENTER
    p.paragraph_format.keep_with_next = True
    pic = p.add_run().add_picture(path, width=Inches(width * 0.95))
    spPr = pic._inline.graphic.graphicData.pic.spPr
    ln = OxmlElement('a:ln'); ln.set('w', '9525')
    fill = OxmlElement('a:solidFill'); clr = OxmlElement('a:srgbClr'); clr.set('val', FILET)
    fill.append(clr); ln.append(fill); spPr.append(ln)
    if caption:
        FIGURES.append(caption)
        cp = doc.add_paragraph(style='Caption')
        write(cp, f'Figure {len(FIGURES)}', color=VIOLET, bold=True, italic=False)
        write(cp, f' — {caption}')


def page_break(doc):
    tiny(doc.add_paragraph()).paragraph_format.page_break_before = True


def colored_box(doc, title, text, kind=None):
    """Encadré : fond teinté et filet de couleur à gauche (voir ENCADRES)."""
    kind = kind or ('cours' if title.startswith('Ce que demande le cours') else 'info')
    fond, filet, c_titre, c_texte = ENCADRES[kind]
    cell = table(doc, 1, [16]).rows[0].cells[0]
    cell_style(cell, fond, {'left': (filet, 36)}, (0.3, 0.5, 0.3, 0.5))
    tp = spacing(cell.paragraphs[0], 0, 3)
    tp.paragraph_format.keep_with_next = True
    write(tp, title, 11.5, c_titre, bold=True)
    write(spacing(cell.add_paragraph(), 0, 0, 1.12), text, 10.5, c_texte)
    spacing(doc.add_paragraph(), 0, 0, Pt(11))


def data_table(doc, headers, rows, left_cols=(1,), size=10, total_cm=16.0, weights=None):
    """Tableau : en-tête nuit répété à chaque page, filets horizontaux, lignes alternées.
    Les colonnes de texte (left_cols) sont alignées à gauche et plus larges."""
    weights = weights or [2.6 if i in left_cols else (1.6 if i == 0 else 1.0) for i in range(len(headers))]
    tbl = table(doc, len(rows) + 1, [total_cm * w / sum(weights) for w in weights])
    tbl.rows[0]._tr.get_or_add_trPr().append(xml('tblHeader'))
    align = [WD_ALIGN_PARAGRAPH.LEFT if i == 0 or i in left_cols else WD_ALIGN_PARAGRAPH.CENTER
             for i in range(len(headers))]
    pad = (0.05, 0.2, 0.05, 0.2) if size >= 10 else (0.02, 0.2, 0.02, 0.2)
    for i, h in enumerate(headers):
        c = tbl.rows[0].cells[i]
        cell_style(c, NUIT, {'bottom': (TURQUOISE, 12)}, (0.09, 0.2, 0.09, 0.2), 'center')
        p = spacing(c.paragraphs[0])
        p.alignment, p.paragraph_format.keep_with_next = align[i], True
        write(p, h, size, 'FFFFFF', bold=True)
    for ri, values in enumerate(rows):
        for ci, val in enumerate(values):
            c = tbl.rows[ri + 1].cells[ci]
            cell_style(c, ZEBRE if ri % 2 else 'FFFFFF', {'bottom': (FILET, 4)}, pad, 'center')
            p = spacing(c.paragraphs[0])
            p.alignment = align[ci]
            p.paragraph_format.keep_with_next = ri < min(2, len(rows) - 1)
            write(p, str(val), size, NUIT if ci == 0 else None, bold=(ci == 0))
    spacing(doc.add_paragraph(), 0, 0, Pt(11))
    return tbl


# ─── Pages pleine image et sections ─────────────────────────────────────────
def page_image(p, path, x=-0.1, y=-0.1, w=21.2, h=29.9, ordre=0):
    """Place une image derrière le texte, à une position fixe de la page (cm) ; par défaut, toute la page A4."""
    inline = p.add_run().add_picture(path, width=Cm(w), height=Cm(h))._inline
    anchor = OxmlElement('wp:anchor')
    for k, v in dict(distT=0, distB=0, distL=0, distR=0, simplePos=0, relativeHeight=ordre, behindDoc=1,
                     locked=0, layoutInCell=1, allowOverlap=1).items():
        anchor.set(k, str(v))
    pos = OxmlElement('wp:simplePos'); pos.set('x', '0'); pos.set('y', '0')
    anchor.append(pos)
    for axis, cm in (('H', x), ('V', y)):
        el = OxmlElement(f'wp:position{axis}'); el.set('relativeFrom', 'page')
        off = OxmlElement('wp:posOffset'); off.text = str(Cm(cm))
        el.append(off); anchor.append(el)
    children = list(inline)
    anchor.append(children[0])                       # wp:extent
    anchor.append(OxmlElement('wp:wrapNone'))
    for el in children[1:]:
        anchor.append(el)
    inline.getparent().replace(inline, anchor)


def spacer(p, height):
    p.paragraph_format.line_spacing_rule = WD_LINE_SPACING.EXACTLY
    return spacing(p, 0, 0, Pt(height))


def new_section(doc, titre=None):
    """Nouvelle section. Sans titre : pleine page, sans en-tête ni pied. Avec titre : il s'affiche en en-tête."""
    s = doc.add_section(WD_SECTION.NEW_PAGE)
    tiny(doc.paragraphs[-1])
    s.different_first_page_header_footer = False
    s.header.is_linked_to_previous = s.footer.is_linked_to_previous = False
    if titre:
        header(s, titre)
        footer(s)
    return s


def header(section, titre):
    p = section.header.paragraphs[0]
    p.style = 'Normal'
    p.paragraph_format.tab_stops.add_tab_stop(Cm(16), WD_TAB_ALIGNMENT.RIGHT)
    write(p, titre, 8.5, VIOLET, bold=True)
    write(p, "\tDétection d'anomalies bancaires & MLOps", 8.5, GRIS)
    bdr = xml('pBdr'); bdr.append(xml('bottom', val='single', sz=4, space=6, color=FILET))
    p._p.get_or_add_pPr().insert_element_before(bdr, 'w:shd', 'w:tabs', 'w:spacing', 'w:ind', 'w:jc')


def footer(section):
    p = section.footer.paragraphs[0]
    p.style = 'Normal'
    p.paragraph_format.tab_stops.add_tab_stop(Cm(16), WD_TAB_ALIGNMENT.RIGHT)
    write(p, 'Djib Express · Université de Djibouti\t', 8.5, GRIS)
    r = write(p, '', 10, VIOLET, bold=True)
    for kind, text in (('begin', None), (None, ' PAGE '), ('end', None)):
        if kind:
            el = xml('fldChar', fldCharType=kind)
        else:
            el = xml('instrText'); el.set(qn('xml:space'), 'preserve'); el.text = text
        r._r.append(el)


def section_title_page(doc, numero, titre, sous_titre=''):
    """Page de partie : photo de Djibouti pleine page, grand numéro et titre."""
    TOC.append((numero, titre, True))
    n = sum(1 for t in TOC if t[2])
    new_section(doc)
    p = doc.add_paragraph()
    page_image(p, a(f'rapport/partie_{FONDS[n - 1]}.jpg'))
    spacer(p, 350)
    write(spacing(doc.add_paragraph()), f'{n:02d}', 80, TURQ_CLAIR, bold=True, font=TITRES)
    write(spacing(doc.add_paragraph(), 0, 8), numero, 13, LILAS, bold=True)
    write(spacing(doc.add_paragraph(), 0, 12), titre, 30, 'FFFFFF', bold=True, font=TITRES)
    if sous_titre:
        write(spacing(doc.add_paragraph(), 0, 0, 1.15), sous_titre, 13, LILAS)
    new_section(doc, f'{numero.capitalize().replace(numero.split()[1].lower(), numero.split()[1])} · {titre.split(" · ")[-1]}')


def page_no(key):
    return str(PAGE_OF.get(key, '–'))


# ============================================================================
# DOCUMENT
# ============================================================================
doc = Document()
setup_styles(doc)
sec = doc.sections[0]
sec.page_width = Cm(21); sec.page_height = Cm(29.7)
sec.left_margin = sec.right_margin = Cm(2.5)
sec.top_margin = Cm(2.6); sec.bottom_margin = Cm(2.2)
sec.header_distance = Cm(1.2); sec.footer_distance = Cm(1.0)

# ============================================================================
# PAGE DE GARDE
# ============================================================================
p = doc.add_paragraph()
page_image(p, a('rapport/couverture.jpg'))
page_image(p, a('logo_mark.png'), 2.5, 2.65, 1.8, 1.8, ordre=1)
spacer(p, 5)
for texte, taille, police in (('Université de Djibouti', 17, TITRES), ('Faculté des Sciences et Techniques', 11.5, None)):
    p = spacing(doc.add_paragraph())
    p.paragraph_format.left_indent = Cm(2.25)
    write(p, texte, taille, 'FFFFFF', bold=police is not None, font=police)

spacer(doc.add_paragraph(), 300)
write(spacing(doc.add_paragraph(), 0, 8), "Module : Déploiement des Modèles d'IA (MLOps)", 12, TURQ_CLAIR, bold=True)
write(spacing(doc.add_paragraph(), 0, 12, 0.98), "Détection d'Anomalies dans des Transactions Bancaires", 37, 'FFFFFF',
      bold=True, font=TITRES)
write(spacing(doc.add_paragraph(), 0, 4), 'Apprentissage Non Supervisé, Règles Robustes et MLOps', 14, 'FFFFFF')
write(spacing(doc.add_paragraph(), 0, 26, 1.1), "De l'analyse de données au déploiement de Djib Express : site, API, "
      'mobile et agent IA de veille', 11.5, LILAS)

tbl = table(doc, 1, [6.8, 3.6, 5.6])
for cell, titre, lignes in zip(tbl.rows[0].cells, ('Binôme', 'Encadrant', 'Année académique'),
                               (MEMBRES, [ENCADRANT], [ANNEE])):
    cell_style(cell, borders={'top': (TURQUOISE, 12)}, margins=(0.3, 0, 0, 0.3))
    write(spacing(cell.paragraphs[0], 0, 3), titre, 9.5, TURQ_CLAIR, bold=True)
    for ligne in lignes:
        write(spacing(cell.add_paragraph(), 0, 2), ligne, 12, 'FFFFFF')
write(spacing(doc.add_paragraph(), 14, 0), 'Master en Intelligence Artificielle et Modélisation des Données', 10.5, LILAS)

new_section(doc, "Avant-propos")

# ============================================================================
# DÉDICACES & REMERCIEMENTS (texte d'origine)
# ============================================================================
heading(doc, 'Dédicaces', 1)
TOC.append(('', 'Dédicaces & Remerciements', False))

colored_box(doc, '🤲 Au nom d\'Allah, le Tout Miséricordieux, le Très Miséricordieux',
    'Nous dédions ce modeste travail à Allah, notre Créateur et notre Guide. Tout savoir '
    'vient de Lui, et c\'est par Sa grâce que nous avons pu accomplir ce projet. '
    'Qu\'Il nous accorde la droiture dans la science et le bienfait dans l\'action.',
    kind='resultat')
colored_box(doc, 'À nos parents bien-aimés',
    'À nos pères et mères, dont les sacrifices, les prières et l\'amour inconditionnel '
    'ont été notre force tout au long de ce parcours académique. Votre soutien nous a '
    'permis de gravir chaque étape avec confiance et détermination. Ce travail est le '
    'fruit de votre dévouement. Puisse Allah vous accorder longue vie, bonne santé et '
    'vous récompenser du paradis pour tout ce que vous avez fait pour nous.',
    kind='info')
colored_box(doc, 'À nos familles et proches',
    'À tous nos frères, sœurs, amis et camarades qui nous ont encouragés et soutenus '
    'durant cette formation. Votre présence, vos encouragements et votre foi en nous '
    'ont été une source de motivation constante.',
    kind='resultat')
page_break(doc)

heading(doc, 'Remerciements', 1)
body(doc, 'Avant tout propos, nous tenons à exprimer notre profonde gratitude à toutes les '
     'personnes qui ont contribué, de près ou de loin, à la réalisation de ce projet. Ce '
     'travail est le résultat d\'un effort collectif, nourri par des échanges enrichissants '
     'et un encadrement de qualité.')
colored_box(doc, f'{ENCADRANT} — Encadrant',
    f'Nous adressons nos plus sincères remerciements à notre encadrant, le {ENCADRANT}, '
    'pour sa disponibilité, ses conseils éclairés, et sa rigueur scientifique '
    'qui ont guidé chacune de nos étapes. Sa passion pour l\'intelligence artificielle et sa '
    'pédagogie bienveillante ont été une source d\'inspiration tout au long de ce parcours. '
    'Qu\'il trouve ici l\'expression de notre respect et de notre reconnaissance.',
    kind='info')
body(doc, 'Nous remercions également l\'ensemble du corps enseignant de la Faculté des Sciences '
     'et Techniques de l\'Université de Djibouti pour la qualité de leur enseignement tout '
     'au long de notre formation en Master d\'Intelligence Artificielle et Modélisation des Données, '
     'et en particulier les intervenants du module « Déploiement des modèles d\'IA », dont le '
     'cours a guidé la refonte présentée dans ce rapport.')
body(doc, 'Nos remerciements vont aussi à tous nos camarades de promotion, pour les échanges '
     'intellectuels, les séances de travail collaboratives, et l\'esprit d\'entraide qui a '
     'caractérisé notre binôme.')
body(doc, 'Enfin, nous remercions Allah le Tout-Puissant de nous avoir accordé la santé, la '
     'volonté et l\'intelligence nécessaires pour mener ce projet à son terme.')
page_break(doc)

# ============================================================================
# RÉSUMÉ
# ============================================================================
heading(doc, 'Résumé', 1)
TOC.append(('', 'Résumé / Abstract', False))
colored_box(doc, 'Résumé',
    'Ce projet détecte les fraudes dans des transactions bancaires par apprentissage non '
    'supervisé (Isolation Forest, One-Class SVM, Local Outlier Factor), puis le déploie selon '
    'les principes MLOps du cours « Déploiement des modèles d\'IA ». Sur le jeu Credit Card Fraud '
    'Detection complet (283 726 transactions après retrait des doublons, 0,167 % de fraudes), '
    'l\'Isolation Forest atteint un ROC-AUC de 0,960 et retrouve 38 % des fraudes en ne revoyant '
    'que 0,2 % des transactions. L\'application bancaire Djib Express, conservée et modernisée, '
    'combine désormais 21 règles métier versionnées et un modèle comportemental : 86 % des fraudes '
    'simulées sont interceptées avant le débit, pour 0,4 % de clients légitimes gênés. Registre de '
    'modèles, quality gates, CI/CT, monitoring de dérive, service FastAPI, application Flutter et '
    'un agent IA qui lit les nouvelles méthodes de fraude complètent la chaîne. Une fraude confirmée par '
    'un analyste gèle désormais les fonds et le compte, et le site est déployé en ligne sur Render.',
    kind='info')
colored_box(doc, 'Abstract',
    'This project detects banking fraud with unsupervised learning (Isolation Forest, One-Class '
    'SVM, Local Outlier Factor) and deploys it following the MLOps principles of the "AI model '
    'deployment" course. On the full Credit Card Fraud Detection dataset (283,726 transactions '
    'after de-duplication, 0.167% fraud), Isolation Forest reaches a ROC-AUC of 0.960 and finds 38% '
    'of frauds while reviewing only 0.2% of transactions. The Djib Express banking application, kept '
    'and modernised, now combines 21 versioned business rules with a behavioural model: 86% of '
    'simulated frauds are stopped before the debit, while 0.4% of legitimate customers are affected. '
    'A model registry, quality gates, CI/CT, drift monitoring, a FastAPI service, a Flutter app and an '
    'AI agent that reads new fraud techniques complete the pipeline. A fraud confirmed by an analyst now '
    'freezes both the funds and the account, and the website is deployed online on Render.',
    kind='resultat')
colored_box(doc, 'Mots-clés',
    'Détection d\'anomalies • Apprentissage non supervisé • Isolation Forest • One-Class SVM • '
    'Local Outlier Factor • Fraude bancaire • Règles métier • MLOps • CI/CD • Monitoring • '
    'Agent IA • Gel de compte • Djib Express • Django • Render • FastAPI • Flutter • Streamlit • Djibouti',
    kind='resultat')
page_break(doc)

# ============================================================================
# TABLE DES MATIÈRES et LISTE DES FIGURES (remplies à la fin)
# ============================================================================
heading(doc, 'Table des Matières', 1)
TOC_SLOT = doc.add_paragraph()
page_break(doc)

heading(doc, 'Liste des Figures', 1)
TOC.append(('', 'Liste des Figures', False))
FIG_SLOT = doc.add_paragraph()
page_break(doc)

# ============================================================================
# INTRODUCTION GÉNÉRALE
# ============================================================================
heading(doc, 'Introduction Générale', 1)
TOC.append(('', 'Introduction Générale', False))

body(doc, 'À l\'ère du numérique, les transactions financières se multiplient à une vitesse '
     'sans précédent. Chaque seconde, des millions de paiements électroniques sont effectués '
     'à travers le monde, générant un volume colossal de données. Si cette révolution '
     'numérique a facilité la vie quotidienne des citoyens et boosté les économies, elle a '
     'également ouvert la porte à de nouvelles formes de criminalité financière, au premier '
     'rang desquelles la fraude bancaire.')
body(doc, 'Notre premier projet, réalisé en Master 1, a montré qu\'un modèle non supervisé peut '
     'repérer une partie des fraudes sans jamais voir d\'étiquette, et nous avons construit autour '
     'de lui une banque digitale de démonstration, Djib Express. Mais un modèle qui fonctionne dans '
     'un notebook n\'est pas un modèle en production. Le cours « Déploiement des modèles d\'IA » parle '
     'de « deployment gap » : notre modèle Isolation Forest n\'était en réalité jamais branché sur '
     'l\'application, le moteur du site était un code à part, rien n\'était versionné ni surveillé, '
     'et la méthode d\'évaluation mélangeait données d\'entraînement et de test.')
body(doc, 'Ce rapport présente la refonte du projet avec les outils du cours. Nous avons gardé notre '
     'site, notre application Streamlit, notre identité visuelle et notre plan, et nous avons repris '
     'chaque étape : évaluation honnête des modèles, règles de détection robustes, branchement réel '
     'du modèle, versionnement, tests, intégration et ré-entraînement continus, surveillance de la '
     'dérive, et un agent IA qui suit en temps réel les nouvelles méthodes de fraude pour mettre à '
     'jour les règles et les modèles.')

heading(doc, 'Objectifs du Projet', 2, toc=('', 'Objectifs du Projet', False))
for obj in [
    'Corriger et compléter l\'étude des modèles non supervisés (Isolation Forest, One-Class SVM, LOF) avec un protocole sans fuite de données et des métriques adaptées à la fraude.',
    'Ajouter à Djib Express un moteur de 21 règles robustes, versionnées et testées, combiné au modèle comportemental dans un score hybride appliqué avant le débit.',
    'Industrialiser le modèle selon le cours : registre, quality gates, intégration continue, ré-entraînement continu, monitoring de dérive, service de scoring et conteneurs.',
    'Mettre en place un agent IA de veille qui lit les nouvelles techniques de fraude, propose des règles, mesure leur coût et déclenche le ré-entraînement.',
    'Rendre la même protection disponible sur mobile, avec une application Flutter identique au site.',
    'Documenter et tester l\'ensemble : notebooks commentés, 93 tests automatisés, rapport et présentation.',
]:
    bullet(doc, obj)

page_break(doc)
heading(doc, 'Structure du Rapport', 3)
data_table(doc, ['Partie', 'Contenu'], [
    ('Partie I', 'Étape 1 : contexte, besoin métier et cadre théorique'),
    ('Partie II', 'Étape 2 : données et analyse exploratoire'),
    ('Partie III', 'Étape 3 : modélisation et évaluation'),
    ('Partie IV', 'Étape 4 : moteur hybride, porte de qualité, registre et CI/CD'),
    ('Partie V', 'Étape 5 : serving, conteneurs et cluster HDFS'),
    ('Partie VI', 'Étape 6 : monitoring, gouvernance et reproductibilité'),
    ('Partie VII', 'Application web Djib Express'),
    ('Partie VIII', 'Application interactive Streamlit'),
    ('Partie IX', 'Agent IA de veille sur les fraudes'),
    ('Partie X', 'Application mobile Flutter'),
    ('Partie XI', 'Audit du cours, étape par étape'),
], weights=[1, 5])

# ============================================================================
# PARTIE I — ÉTAPE 1 · CONTEXTE, BESOIN MÉTIER ET CADRE THÉORIQUE
# ============================================================================
section_title_page(doc, 'PARTIE I', 'Étape 1 · Contexte, Besoin Métier et Cadre Théorique',
                   "Le problème, les critères fixés avant l'entraînement, les modèles non supervisés et le jeu de données")
colored_box(doc, 'Ce que demande le cours — Séance 1 · Fondements et cycle de vie', 'Cadrer avant de coder : un objectif métier, un critère ML et un critère métier mesurables, les contraintes (système à haut risque) et un niveau de maturité visé. Le cycle suit les étapes cadrage, données, entraînement, validation, déploiement, exploitation.')

heading(doc, '1.1 La Fraude Bancaire : État des Lieux Mondial', 2)
body(doc, 'La fraude bancaire est l\'une des formes de criminalité financière les plus '
     'répandues et les plus coûteuses au monde. Selon le rapport de Nilson 2024, les pertes '
     'mondiales liées à la fraude par carte de crédit ont dépassé 35 milliards de dollars '
     'en 2023, un chiffre en constante augmentation avec la généralisation du commerce '
     'électronique et des paiements mobiles.')
colored_box(doc, 'Chiffres Clés',
    '• 35 milliards USD de pertes mondiales annuelles dues à la fraude par carte\n'
    '• 1 transaction sur 600 est frauduleuse dans notre jeu de données (0,167 %)\n'
    '• Les fraudeurs changent de méthode plus vite qu\'on ne réentraîne un modèle\n'
    '• En mobile money, les attaques visent surtout la personne : SIM-swap, arnaques, comptes mules',
    kind='attention')
body(doc, 'Les techniques de fraude sont variées et évoluent continuellement : clonage de '
     'cartes, hameçonnage (phishing), prise de contrôle de compte, fraude au virement '
     'bancaire, blanchiment d\'argent par fractionnement (smurfing), etc. Dans le contexte '
     'africain et djiboutien, le développement rapide des services de mobile money (Waafi, '
     'D-Money, Saba, CAC Bank) crée de nouveaux vecteurs de risque qu\'il est essentiel '
     'd\'adresser avec des outils adaptés.')

heading(doc, '1.2 Les Enjeux de la Détection Automatique de Fraudes', 2)
for enjeu in [
    'Rapidité : la décision doit être prise avant le débit, en quelques dizaines de millisecondes.',
    'Scalabilité : le même service doit traiter chaque transaction du site et de l\'application mobile.',
    'Adaptabilité : règles et modèles doivent évoluer quand les méthodes de fraude changent.',
    'Réduction des faux positifs : geler l\'argent d\'un client honnête a un coût réel.',
    'Traçabilité : chaque décision doit être expliquée et rattachée à une version de règles et de modèle.',
]:
    bullet(doc, enjeu)
body(doc, 'Le principal défi technique est le déséquilibre extrême des données. Avec 0,167 % de '
     'fraudes, un modèle qui répond toujours « normal » a une accuracy de 99,83 % et ne sert à rien. '
     'Nous évaluons donc avec la précision et le rappel des alertes, la PR-AUC (aire sous la courbe '
     'précision-rappel) et surtout le rappel obtenu pour un budget d\'alertes donné : la part des '
     'fraudes trouvées quand l\'équipe peut revoir, par exemple, 0,2 % des transactions.')

heading(doc, '1.3 L\'Apprentissage Non Supervisé : Principes et Justification', 2)
colored_box(doc, 'Pourquoi l\'apprentissage non supervisé ?',
    'Dans un contexte de détection de fraude en temps réel, les transactions frauduleuses '
    'ne sont pas toujours étiquetées immédiatement. L\'apprentissage non supervisé apprend la '
    'structure des transactions « normales » et signale toute déviation significative, même '
    'pour des types de fraudes inédits. Un modèle supervisé (XGBoost) sert seulement de plafond '
    'de comparaison.',
    kind='info')
heading(doc, 'Isolation Forest', 3)
body(doc, 'L\'Isolation Forest (Liu et al., 2008) construit des arbres de partition aléatoires. '
     'Un point anormal est isolé en peu de coupures : la profondeur moyenne à laquelle il est isolé '
     'donne son score d\'anomalie. Complexité linéaire, robuste au bruit, pas de distance à calculer.')
heading(doc, 'One-Class SVM', 3)
body(doc, 'Le One-Class SVM (Schölkopf et al., 2001) cherche une frontière qui entoure les '
     'transactions normales dans un espace à noyau. Comme le SVM exact est trop lent sur 200 000 '
     'lignes, nous utilisons une approximation du noyau RBF (Nystroem, 300 composantes) suivie d\'un '
     'SVM linéaire à une classe entraîné par descente de gradient.')
heading(doc, 'Local Outlier Factor (LOF)', 3)
body(doc, 'Le LOF (Breunig et al., 2000) compare la densité locale d\'un point à celle de ses k '
     'voisins. Nous l\'utilisons en mode novelty : il apprend sur le train et score des données '
     'nouvelles, ce qui permet de l\'évaluer sur le même jeu de test que les autres modèles.')

heading(doc, '1.4 Présentation du Jeu de Données', 2)
colored_box(doc, 'Credit Card Fraud Detection — Kaggle Dataset',
    'Transactions de porteurs de cartes européens sur deux jours de septembre 2013. Les variables '
    'd\'origine ont été remplacées par 28 composantes ACP (V1 à V28) ; Time, Amount et Class sont '
    'conservées.\n\n'
    '• 284 807 transactions, dont 1 081 doublons exacts retirés : 283 726 transactions utilisées\n'
    '• 473 fraudes, soit 0,167 % (une fraude pour 600 transactions)\n'
    '• 30 variables explicatives : V1-V28, Time, Amount\n'
    '• Variable cible : Class (0 = normal, 1 = fraude), jamais utilisée pour entraîner les modèles non supervisés',
    kind='info')
body(doc, 'La version Master 1 travaillait sur un sous-échantillon de 100 000 lignes. Nous utilisons '
     'désormais le jeu complet, dont l\'empreinte SHA-256 est enregistrée avec chaque modèle. Pour '
     'l\'application Djib Express, un second jeu est généré : 82 557 opérations de mobile money sur '
     'environ deux mois (1er septembre – 3 novembre 2026) pour 1 500 clients, avec 220 campagnes de fraude réparties en 12 scénarios (SIM-swap, '
     'comptes mules, smurfing, arnaques au virement…).')

heading(doc, '1.5 Du Projet d\'IA au MLOps : Lien avec le Cours', 2)
body(doc, 'Chaque notion du cours « Déploiement des modèles d\'IA » a été appliquée à un élément '
     'concret du projet. Le tableau ci-dessous résume les correspondances principales ; le détail '
     'est dans docs/02_lien_cours_projet.md.')
data_table(doc, ['Notion du cours', 'Application dans le projet'], [
    ('Deployment gap', 'Le modèle est réellement branché sur chaque transaction du site, de l\'API et du mobile'),
    ('CACE (Changing Anything Changes Everything)', 'Chaque décision enregistre la version des règles et la version du modèle'),
    ('Version everything', 'Code (git), données (SHA-256), modèles (registre), règles (versions en base)'),
    ('Continuous Integration', 'GitHub Actions : ruff et 93 tests à chaque push'),
    ('Continuous Training', 'Ré-entraînement hebdomadaire planifié, ou lancé à la demande'),
    ('Continuous Monitoring', 'PSI par variable, taux d\'alertes, latence, précision des alertes'),
    ('Quality gates', 'Un modèle n\'est promu que s\'il bat le champion et franchit des seuils'),
    ('Model-in-service / model-as-a-service', 'Moteur intégré à Django et service FastAPI séparé'),
    ('Shadow deployment', 'Le challenger score chaque opération sans décider'),
    ('Rollback', 'Retour à la version précédente du modèle ou des règles en un clic'),
    ('IA à haut risque', 'Aucun gel de compte automatique ; décision humaine, explications, tests d\'équité'),
], left_cols=(1,))
body(doc, 'Le comparatif des logiciels de data mining étudié en cours conclut qu\'une chaîne réelle '
     'combine collecte, préparation, modélisation et déploiement. Notre projet suit cette chaîne : '
     'l\'agent de veille joue le rôle de la collecte, le paquet fraudml celui de la préparation et '
     'de la modélisation, et le registre, Docker et le monitoring celui du déploiement. Weka et '
     'Orange, vus en TP, servent à prototyper ; la production demande du code versionné et testé.')

# ============================================================================
# PARTIE II — ÉTAPE 2 · DONNÉES ET ANALYSE EXPLORATOIRE
# ============================================================================
section_title_page(doc, 'PARTIE II', 'Étape 2 · Données et Analyse Exploratoire',
                   'Exploration, contrat de données, préparation, partitions et versionnement')
colored_box(doc, 'Ce que demande le cours — Séance 2 · Données et reproductibilité', "Décrire et explorer les données, appliquer un contrat de données qui bloque le pipeline, contrôler la qualité (complétude, validité, cohérence), choisir des partitions adaptées sans fuite, prendre l'empreinte SHA-256 des données et les versionner avec Git et DVC.")

heading(doc, '2.1 Chargement et Validation du Dataset', 2)
body(doc, 'Le chargement accepte les deux séparateurs rencontrés (virgule du fichier Kaggle, '
     'point-virgule de la version Master 1). Il est suivi de 12 tests de données, l\'équivalent des '
     'expectations de Great Expectations présentées en cours : colonnes présentes, types numériques, '
     'aucune valeur manquante, montants positifs, Class binaire, taux de fraude plausible, etc. Si un '
     'test critique échoue, l\'entraînement s\'arrête.')
colored_box(doc, 'Résultats de l\'inspection',
    '• 284 807 lignes × 31 colonnes ; 1 081 doublons exacts retirés → 283 726 lignes\n'
    '• Aucune valeur manquante, toutes les variables sont numériques\n'
    '• Time : 0 à 172 792 secondes (deux jours) ; Amount : 0 à 25 691,16\n'
    '• 12 tests de données sur 12 réussis\n'
    '• Manifeste enregistré : empreintes SHA-256 du CSV et du Parquet, date, résultats des tests',
    kind='resultat')

heading(doc, '2.2 Distribution des Classes, des Montants et des Heures', 2)
add_img(doc, fg('kaggle_eda.png'), width=6.2,
        caption='Distribution des classes (échelle log), des montants et des heures de la journée (notebook 01)')
body(doc, 'Les fraudes ne représentent que 0,167 % des transactions. Les montants frauduleux sont '
     'concentrés sur de petites valeurs, avec un pic net autour de 1 €, typique des tests de carte '
     'avant un achat plus important. Les fraudes sont aussi sur-représentées la nuit (0 h – 6 h), '
     'quand l\'activité normale est faible. Ces observations justifient les tranches « nuit » et '
     '« montant » des tests d\'équité de la partie III.')

heading(doc, '2.3 Matrice de Corrélation', 2)
add_img(doc, a('fig_correlation.png'), width=5.2,
        caption='Matrice de corrélation entre V1-V10, V12, V14, V17, Amount et Class')
body(doc, 'Les composantes ACP sont, par construction, presque décorrélées entre elles. Les '
     'corrélations avec Class sont faibles en valeur absolue (à cause du déséquilibre) mais '
     'nettement négatives pour V17, V14, V12, V10 et V3, positives pour V4 et V11. Amount est surtout '
     'lié à V2, V5 et V7.')

heading(doc, '2.4 Visualisation par ACP', 2)
add_img(doc, fg('kaggle_pca.png'), width=6.2,
        caption='Projection ACP 2D : vérité terrain (gauche) et alertes de l\'Isolation Forest (droite)')
body(doc, 'Les fraudes se situent surtout aux bords du nuage des transactions normales, là où '
     'l\'Isolation Forest place ses alertes. Une partie des fraudes reste cependant au cœur du nuage : '
     'aucun modèle non supervisé ne peut les repérer à partir de ces seules variables, ce qui explique '
     'le rappel limité et justifie l\'ajout de règles métier dans Djib Express.')

heading(doc, '2.5 Préparation et Normalisation des Données', 2)
for step in [
    'Séparation features / labels : Class est mise de côté et ne sert qu\'à l\'évaluation.',
    'Découpage d\'abord, normalisation ensuite : le StandardScaler est ajusté sur le train seulement, puis appliqué à la validation et au test. Dans la version d\'origine, il était ajusté sur tout le jeu, ce qui laissait fuiter de l\'information du test.',
    'Une seule définition des variables (paquet fraudml.features) partagée par l\'entraînement, le site, le service FastAPI et les notebooks : le calcul hors ligne est identique au calcul en ligne, ce qui évite le training/serving skew décrit en cours.',
]:
    bullet(doc, step)

heading(doc, '2.6 Stratégie de Découpage Train / Validation / Test', 2)
colored_box(doc, 'Division stratifiée 70 % / 20 % / 10 % (graine 42)',
    '• Train (70 %) : 198 608 transactions — 331 fraudes → apprendre la structure normale\n'
    '• Validation (20 %) : 56 745 transactions — 95 fraudes → choisir les hyperparamètres et le seuil\n'
    '• Test (10 %) : 28 373 transactions — 47 fraudes → évaluation finale, jamais vue avant\n\n'
    'Un second découpage, chronologique (passé → futur), sert à mesurer l\'effet de la dérive temporelle.',
    kind='info')
body(doc, 'Toutes les valeurs (proportions, graine, hyperparamètres) sont lues dans ml/params.yaml, '
     'source unique de configuration. Les trois notebooks (exploration, modèles, pipeline MLOps) sont '
     'générés par un script et exécutés de bout en bout, ce qui garantit qu\'ils restent à jour.')

# ============================================================================
# PARTIE III — ÉTAPE 3 · MODÉLISATION ET ÉVALUATION
# ============================================================================
section_title_page(doc, 'PARTIE III', 'Étape 3 · Modélisation et Évaluation',
                   'Isolation Forest, One-Class SVM, LOF : résultats, lignes de base et comparaison')
colored_box(doc, 'Ce que demande le cours — Séance 3 · Pipelines, tests et évaluation', "Encapsuler le prétraitement et le modèle dans un pipeline, comparer à une ligne de base, choisir des métriques adaptées au déséquilibre (PR-AUC, MCC, rappel au budget), sélectionner sur la validation, mesurer l'incertitude et la robustesse.")

heading(doc, '3.1 Isolation Forest : Mise en Œuvre et Résultats', 2)
colored_box(doc, 'Configuration Isolation Forest',
    '• n_estimators = 300 arbres\n'
    '• max_samples = 4 096 transactions par arbre\n'
    '• max_features = 1.0, random_state = 42\n'
    '• Seuil : fixé pour que 0,2 % des transactions soient mises en alerte (budget de revue), '
    'et non à partir du taux réel de fraude, qui est inconnu en production',
    kind='resultat')
add_img(doc, fg('kaggle_confusion.png'), width=6.2,
        caption='Matrices de confusion sur le jeu de test au budget de 0,2 % d\'alertes')
colored_box(doc, 'Métriques Isolation Forest — Jeu de test (28 373 transactions, 47 fraudes)',
    '• ROC-AUC : 0,960 → très bonne capacité à classer les fraudes au-dessus des normales\n'
    '• PR-AUC : 0,279 (le hasard ferait 0,0017)\n'
    '• Au budget de 0,2 % : 71 alertes, dont 18 fraudes → précision 0,25, rappel 0,38\n'
    '• Au budget de 1 % : rappel 0,64\n'
    '• Robustesse : avec 1 % de bruit sur les variables, corrélation des scores 0,999',
    kind='info')
add_img(doc, fg('kaggle_score_dist.png'), width=5.0,
        caption='Distribution des scores d\'anomalie par classe et seuil du budget de 0,2 %')
body(doc, 'Les transactions normales sont concentrées sur les scores bas, les fraudes s\'étalent '
     'vers les scores élevés. Le seuil du budget de 0,2 % coupe la distribution des fraudes en deux : '
     'monter le budget augmente le rappel mais aussi le nombre d\'alertes à traiter.')

heading(doc, '3.2 One-Class SVM et LOF : Mise en Œuvre et Résultats', 2)
data_table(doc, ['Modèle', 'Configuration', 'ROC-AUC', 'PR-AUC', 'Rappel à 0,2 %'], [
    ('One-Class SVM', 'Nystroem 300 composantes, γ = 0,02, ν = 0,01, ajusté sur 60 000 lignes', '0,929', '0,100', '0,26'),
    ('LOF novelty', 'k = 35 voisins, ajusté sur 30 000 lignes du train', '0,879', '0,036', '0,13'),
], left_cols=(1,))
body(doc, 'Les deux modèles détectent moins bien que l\'Isolation Forest, pour un temps de calcul '
     'plus élevé. Le LOF souffre de la grande dimension (30 variables) où la notion de voisinage '
     'devient moins informative. Leur moyenne avec l\'Isolation Forest (ensemble) n\'améliore pas '
     'le résultat : l\'Isolation Forest seul est retenu.')

heading(doc, '3.3 Courbes Précision-Rappel et Budget d\'Alertes', 2)
add_img(doc, fg('kaggle_pr_roc.png'), width=6.2,
        caption='Courbes précision-rappel et ROC des modèles non supervisés et du plafond supervisé XGBoost')
add_img(doc, fg('kaggle_budget_recall.png'), width=5.0,
        caption='Part des fraudes trouvées selon le budget d\'alertes (pourcentage de transactions revues)')
body(doc, 'La courbe du budget est la plus utile pour une banque : elle dit combien de fraudes '
     'l\'équipe trouvera pour un volume de revue donné. Le modèle supervisé XGBoost (PR-AUC 0,762) '
     'montre le plafond atteignable quand on dispose d\'étiquettes : l\'écart justifie de réinjecter '
     'les décisions des administrateurs comme étiquettes, ce que fait le Centre de Contrôle.')

heading(doc, '3.4 Analyse du Profil des Anomalies', 2)
add_img(doc, fg('kaggle_anomaly_profile.png'), width=5.0,
        caption='Écart moyen standardisé entre transactions en alerte et transactions normales')
for obs in [
    'V1, V3, V17, V5, V14 et V12 sont nettement plus basses dans les transactions en alerte.',
    'V4 et V28 sont plus élevées : V4 est aussi la variable la plus positivement corrélée à la fraude.',
    'Ces variables sont celles que la matrice de corrélation désignait : le modèle isole bien les zones où se trouvent les fraudes, sans avoir vu une seule étiquette.',
]:
    bullet(doc, obs)

heading(doc, '3.5 Robustesse, Tranches et Dérive Temporelle', 2)
add_img(doc, fg('kaggle_slices.png'), width=4.8,
        caption='ROC-AUC de l\'Isolation Forest par tranche de montant et par moment de la journée (slices & edges)')
body(doc, 'Le cours recommande de tester un modèle par tranche et pas seulement en moyenne. Le '
     'modèle reste bon la nuit et pour les petits montants, mais perd en qualité pour les montants '
     'supérieurs à 500 € (ROC-AUC 0,68) : ces transactions sont rares et variées. Dans Djib Express, '
     'les gros montants sont donc couverts en priorité par des règles relatives au profil du client.')
colored_box(doc, 'Dérive temporelle',
    'Entraîné sur le premier jour et testé sur le second, le même modèle tombe à une PR-AUC de 0,033 '
    'contre 0,279 avec un découpage stratifié. Les fraudes du second jour ne ressemblent pas à celles '
    'du premier : c\'est la dérive de concept décrite en cours. D\'où le monitoring et le '
    'ré-entraînement continu de la partie IV, et l\'agent de veille de la partie IX.',
    kind='danger')

heading(doc, '3.6 Comparaison des Méthodes et Corrections', 2)
data_table(doc, ['Métrique (test)', 'Isolation Forest', 'One-Class SVM', 'LOF', 'XGBoost (plafond)'], [
    ('ROC-AUC', '0,960', '0,929', '0,879', '0,957'),
    ('PR-AUC', '0,279', '0,100', '0,036', '0,762'),
    ('Précision à 0,2 %', '0,25', '0,14', '0,09', '—'),
    ('Rappel à 0,2 %', '0,38', '0,26', '0,13', '0,79'),
    ('Étiquettes utilisées', 'aucune', 'aucune', 'aucune', 'oui'),
], left_cols=())
colored_box(doc, 'Pourquoi ces chiffres diffèrent de la version Master 1',
    'La version d\'origine annonçait un ROC-AUC de 0,701. Ce chiffre était calculé sur la prédiction '
    '0/1 et non sur le score continu, sur tout le jeu (train compris), avec une contamination fixée '
    'grâce aux étiquettes et un scaler ajusté avant le découpage. Le protocole corrigé est plus '
    'strict et donne un ROC-AUC de 0,960, mais une précision honnête de 25 % au budget de 0,2 % : '
    'un modèle non supervisé seul ne suffit pas, il faut des règles métier à côté.',
    kind='info')

# ============================================================================
# PARTIE IV — ÉTAPE 4 · MOTEUR HYBRIDE, PORTE DE QUALITÉ, REGISTRE ET CI/CD
# ============================================================================
section_title_page(doc, 'PARTIE IV', 'Étape 4 · Moteur Hybride, Porte de Qualité, Registre et CI/CD',
                   '21 règles, score hybride, quality gates, MLflow, registre v1 à v4, CI/CT')
colored_box(doc, 'Ce que demande le cours — Séances 3, 4 et 6 · Porte de qualité, registre, CI/CD', "Une porte de qualité bloquante avec non-régression ; le suivi des expériences (MLflow) ; un registre avec versions et alias champion / candidate ; une promotion approuvée et un rollback ; l'intégration, la livraison et l'entraînement continus.")

heading(doc, '4.1 Des 7 Règles d\'Origine aux 21 Règles Robustes', 2)
body(doc, 'Le moteur d\'origine combinait 7 règles par une moyenne pondérée, avec un seuil de '
     'signalement à 0,45 et un blocage automatique du compte à 0,70. Ce moteur avait trois limites : '
     'une règle forte était diluée par la moyenne, le compte entier était bloqué sans décision '
     'humaine, et l\'Isolation Forest étudié dans le notebook n\'était pas utilisé. Le nouveau moteur '
     'garde l\'esprit des règles d\'origine (rafale, fréquence, vidage, smurfing, structuring) et '
     'les rend robustes.')
for pr in [
    'Déclaratives et versionnées : les règles sont un fichier YAML, pas du code. Chaque modification crée une version (2026.12.20-1) stockée avec son auteur ; le retour arrière se fait en un clic.',
    'Langage sûr : seuls des opérateurs listés sont acceptés, sans eval. Une règle proposée par l\'agent IA ne peut pas exécuter de code.',
    'Combinaison en OU bruité : score = 1 − Π(1 − sᵢ). Une règle forte n\'est plus diluée, et les signaux faibles se renforcent.',
    'Seuils relatifs au client : montants jugés par rapport à son historique (médiane et écart robuste), pas en valeur absolue.',
    'Action minimale par règle : flag, review, hold (fonds réservés avant débit), block. Seule la liste de surveillance, alimentée par des fraudes confirmées par un humain, bloque.',
    'Testées : chaque règle a un test qui vérifie qu\'elle se déclenche sur son scénario et pas sur un client normal.',
]:
    bullet(doc, pr)
data_table(doc, ['ID', 'Règle', 'Catégorie', 'Poids', 'Action'], [
    ('R01', 'Rafale : ≥ 5 transferts en 10 min', 'vélocité', '0,55', 'hold'),
    ('R02', 'Fréquence : ≥ 8 transferts dans l\'heure', 'vélocité', '0,40', 'review'),
    ('R03', '> 90 % des fonds envoyés en 24 h', 'vélocité', '0,25', 'flag'),
    ('R04', 'Montant hors profil (> 10 écarts robustes)', 'montant', '0,30', 'flag'),
    ('R05', 'Vidage du compte vers un nouveau destinataire', 'montant', '0,45', 'review'),
    ('R06', 'Structuring sous le seuil de 100 000 Fdj', 'blanchiment', '0,60', 'hold'),
    ('R07', 'Smurfing : montants identiques répétés', 'blanchiment', '0,55', 'hold'),
    ('R08', 'Fan-out vers de nouveaux comptes', 'réseau', '0,50', 'hold'),
    ('R09', 'Compte collecteur (fan-in, mule)', 'réseau', '0,55', 'hold'),
    ('R10', 'Transit rapide des fonds (mule)', 'réseau', '0,50', 'hold'),
    ('R11', 'Aller-retour en 24 h', 'blanchiment', '0,40', 'review'),
    ('R12', 'Destinataire de moins de 3 jours, montant élevé', 'réseau', '0,40', 'review'),
    ('R13', 'Destinataire sur liste de surveillance', 'réseau', '0,90', 'block'),
    ('R14', 'Prise de contrôle : nouvel appareil + identifiants modifiés', 'compte', '0,75', 'hold'),
    ('R15', 'SIM-swap de moins de 72 h', 'compte', '0,80', 'hold'),
    ('R16', '≥ 5 échecs de connexion dans l\'heure', 'compte', '0,45', 'review'),
    ('R17', 'Appareil partagé par ≥ 3 comptes', 'identité', '0,55', 'hold'),
    ('R18', 'Mots-clés d\'arnaque dans le motif', 'ingénierie sociale', '0,50', 'hold'),
    ('R19', 'Nuit inhabituelle + compte récent', 'comportement', '0,35', 'review'),
    ('R20', 'Retrait éclair après dépôt', 'blanchiment', '0,55', 'hold'),
    ('R21', 'IP étrangère + nouvel appareil', 'compte', '0,50', 'hold'),
], left_cols=(1,), size=8.5, weights=[0.7, 4.2, 1.7, 0.8, 0.9])
add_img(doc, a('admin_rules.png'), width=5.8,
        caption='Centre de Contrôle, MLOps : règles actives, conditions, déclenchements sur 7 jours, activation')

heading(doc, '4.2 Score Hybride et Pré-autorisation', 2)
formula_p = doc.add_paragraph()
formula_p.alignment = WD_ALIGN_PARAGRAPH.CENTER
spacing(formula_p, 4, 12)
write(formula_p, 'risque = 1 − (1 − score_règles) × (1 − 0,5 × score_ML)', 14, VIOLET, bold=True, font=TITRES)
data_table(doc, ['Risque', 'Décision', 'Effet'], [
    ('< 0,50', 'allow', 'L\'opération passe'),
    ('0,50 – 0,70', 'review', 'L\'opération passe, une alerte est ouverte pour revue'),
    ('0,70 – 0,90', 'hold', 'Les fonds sont réservés avant le débit, en attente de décision'),
    ('≥ 0,90', 'block', 'L\'opération est refusée'),
], left_cols=(2,))
body(doc, 'La décision finale est le maximum entre la décision par seuil et l\'action minimale des '
     'règles déclenchées. Le modèle comportemental peut faire monter un score jusqu\'à la revue, '
     'jamais jusqu\'au gel : on ne réserve pas l\'argent d\'un client sans raison lisible. Les seuils '
     'ont été calibrés pour que moins de 1 % des clients légitimes voient leur argent réservé.')
add_img(doc, fg('djib_recall_by_scenario.png'), width=6.0,
        caption='Part des fraudes détectées par scénario : règles seules, ML seul et hybride')
data_table(doc, ['Approche (période de test, 23 289 opérations)', 'Précision', 'Rappel', 'PR-AUC'], [
    ('Règles seules', '0,71', '0,81', '0,76'),
    ('Isolation Forest seul', '0,49', '0,77', '0,72'),
    ('Hybride règles + ML', '0,41', '0,86', '0,82'),
], left_cols=())
body(doc, 'Les règles couvrent parfaitement le SIM-swap, les arnaques et les retraits éclair ; le ML '
     'rattrape le smurfing et les identités synthétiques que les règles détectent mal. L\'hybride '
     'intercepte 86 % des fraudes, et seuls 0,4 % des clients légitimes voient une opération réservée.')
add_img(doc, fg('djib_decisions.png'), width=6.0,
        caption='Précision et rappel des alertes par approche, et répartition des décisions du moteur hybride')

heading(doc, '4.3 Registre de Modèles et Quality Gates', 2)
body(doc, 'Chaque entraînement enregistre une version du modèle avec ses métriques, ses '
     'hyperparamètres, l\'empreinte des données, le commit git et une model card. Une version doit '
     'franchir la porte de qualité : contrat de données respecté, PR-AUC ≥ 0,25 et ROC-AUC ≥ 0,90 '
     'sur Kaggle, rappel ≥ 0,60 au budget sur Djib, strictement meilleure que la ligne de base, '
     'non-régression (Δ ≥ −0,02 contre le champion) et perte de robustesse ≤ 0,05. Elle devient alors '
     'candidate : elle tourne en shadow, note chaque opération sans décider, et ne passe en production '
     'qu\'après une approbation justifiée (Partie XI).')
add_img(doc, a('admin_models.png'), width=5.8,
        caption='Centre de Contrôle, MLOps : registre des modèles, étapes, métriques, promotion et retour arrière')

data_table(doc, ['djib-behavior', 'État au 26/12/2026', 'Explication'], [
    ('v1', 'archivée', 'Première version'),
    ('v2', 'production', 'Champion : PR-AUC hybride 0,824'),
    ('v3', 'candidate (shadow)', 'Même PR-AUC que la v2 ; attend une approbation humaine'),
    ('v4', 'archivée, rejetée', 'Produite par le CT avec scikit-learn 1.10 : illisible par le site (1.8.0), retirée avant tout usage'),
], left_cols=(2,), weights=[1.1, 1.5, 3.4])

heading(doc, '4.4 Intégration, Entraînement et Livraison Continus', 2)
data_table(doc, ['Pipeline', 'Contenu'], [
    ('CI (ci.yml)', 'À chaque push : ruff, 55 tests ML, 29 tests du site, 4 tests du service, 5 tests de l\'agent, build des images Docker'),
    ('CT (ct.yml)', 'Chaque lundi, à la demande, ou quand les données, variables ou règles changent : données → validation → entraînement → quality gates → registre → pull request'),
    ('CD', 'Images Docker reproductibles (site Gunicorn, service FastAPI, agent), image de scoring publiée sur GHCR, site déployé sur Render'),
    ('Agent (agent.yml)', 'Exécution planifiée de la veille, conçue pour déclencher le CT ; secrets GitHub à configurer (voir 9.4)'),
], left_cols=(1,))
body(doc, 'Le service FastAPI expose le même moteur (model-as-a-service). Il recharge les règles '
     'actives toutes les 30 secondes et sert aussi le modèle Kaggle exporté en ONNX (écart maximal '
     'avec scikit-learn : 3·10⁻⁷). Latence mesurée en production simulée : 30 ms en médiane, 48 ms au '
     '95ᵉ centile.')

heading(doc, '4.5 Retour d\'Expérience : la Version 4 Retirée', 2)
body(doc, 'Le 22 décembre 2026, l\'entraînement continu lancé sur GitHub a produit une version 4 du moteur et '
     'ouvert sa pull request (PR n° 1), comme prévu. Ses métriques étaient identiques à celles du champion et '
     'la porte de qualité était franchie. Pourtant, le modèle était inutilisable.')
data_table(doc, ['Étape', 'Ce qui s\'est passé'], [
    ('Cause', 'Le CT installait les dernières versions des bibliothèques : scikit-learn 1.10.0 au lieu de 1.8.0. Un modèle joblib ne se recharge pas de façon fiable dans une autre version'),
    ('Détection', 'Aucun test ne s\'était exécuté sur la pull request. Après la fusion, 7 tests du site ont échoué (TypeError) et la CI a bloqué la publication de l\'image'),
    ('Risque évité', 'Le site et le service auraient planté au chargement du modèle en shadow'),
    ('Réaction', 'v4 archivée avec le statut rejected et sa raison dans l\'historique du registre ; v3 redevient candidate ; la production (v2) n\'a pas changé'),
    ('Prévention', 'ml/constraints.txt fige les versions de l\'entraînement ; la CI, le CT et l\'agent l\'utilisent. La CI est de nouveau verte depuis'),
], left_cols=(1,), weights=[1, 4])
body(doc, 'La leçon est utile : de bonnes métriques ne suffisent pas, il faut aussi vérifier que le modèle se '
     'charge dans l\'environnement qui le servira. Elle montre aussi une limite de notre processus, car la pull '
     'request a été fusionnée sans tests réussis. Une règle de protection de la branche principale '
     'empêcherait cette fusion.')

heading(doc, '4.6 Monitoring de la Dérive', 2)
add_img(doc, a('risk_monitoring.png'), width=5.8,
        caption='Centre de Contrôle, MLOps : PSI par variable, taux d\'alertes, latence et précision des alertes')
body(doc, 'Le PSI (Population Stability Index) compare la distribution récente de chaque variable '
     'à celle de l\'entraînement : au-delà de 0,10, avertissement ; au-delà de 0,25, alerte et '
     'recommandation de ré-entraînement. La data drift (par exemple les montants pendant la Tabaski) '
     'précède souvent la model drift, mesurée par la précision des alertes confirmées par les '
     'administrateurs. Les captures viennent d\'une base de démonstration : leurs PSI élevés reflètent un petit '
     'jeu d\'opérations simulées, pas une dérive réelle. Entre l\'entraînement et la période de test, une seule '
     'variable est en alerte : history_len_log (PSI 0,75), car l\'historique des comptes s\'allonge avec le temps.')

heading(doc, '4.7 IA à Haut Risque, Tests et Qualité', 2)
body(doc, 'Bloquer un portefeuille revient à priver quelqu\'un de son argent : le cours range ce type '
     'de système parmi les IA à haut risque. Nous en tirons quatre règles : aucun gel de compte '
     'automatique (le moteur retient ou refuse une opération, seul un humain gèle un compte), une explication pour chaque alerte, des tests '
     'par tranche pour vérifier qu\'aucun segment n\'est sur-alerté, et la traçabilité des versions '
     'dans chaque décision.')
data_table(doc, ['Suite de tests', 'Nombre', 'Ce qui est vérifié'], [
    ('ml/tests', '55', 'Données, features sans fuite, chaque règle, score hybride, PSI, registre, porte de qualité, non-régression, promotion approuvée, manifeste, parité ONNX'),
    ('backend (webtests, admin_panel)', '29', 'Pré-autorisation, idempotence, droits admin, Centre de Contrôle, pages de pilotage MLOps, API mobile, agent, gel complet et levée du gel, 10 comptes de démonstration gelés'),
    ('serving/tests', '4', 'Santé, scoring, SIM-swap en attente, ONNX, validation des entrées'),
    ('agent/tests', '5', 'Sortie de Claude filtrée, refus, pertinence, garde-fou de faux positifs, boucle complète'),
], left_cols=(2,))


SERVING_STATUS = ("L'image djib-serving a été construite puis testée sur le poste par scripts/smoke.sh, le même script que la CI : service prêt en 9 secondes avec le modèle v2 en production, la v3 en shadow et le modèle ONNX ; requête nominale acceptée ; montant négatif refusé avec une erreur 422. Ce test a d'abord échoué, et c'était utile : l'image installait scikit-learn 1.10 alors que le modèle a été écrit avec la version 1.8.0, et le service plantait au chargement. Les versions de l'entraînement, déjà notées dans les manifestes, sont maintenant figées dans les trois images. La pile docker compose complète (PostgreSQL, site, agent) n'a pas été démarrée sur ce poste.")
MLFLOW_STATUS = ('Le suivi MLflow passe aussi en mode serveur : le service mlflow du même fichier compose (image officielle ghcr.io/mlflow/mlflow v3.1.1, port 5000) a démarré sur le poste, et un run envoyé depuis la machine hôte y a été enregistré puis relu (22/12/2026). Les entraînements de référence restent dans la base locale ml/mlflow.db ; pointer MLFLOW_TRACKING_URI vers http://localhost:5000 suffit pour les partager.')
# ============================================================================
# PARTIE V — ÉTAPE 5 · SERVING, CONTENEURS ET CLUSTER HDFS
# ============================================================================
section_title_page(doc, 'PARTIE V', 'Étape 5 · Serving, Conteneurs et Cluster HDFS',
                   'Servir le modèle par API, l\'empaqueter dans Docker, distribuer les données sur HDFS')
colored_box(doc, 'Ce que demande le cours — Séance 5 · Serving et conteneurs',
            'Servir le pipeline par une API HTTP avec un contrat (FastAPI, Pydantic, /health, erreurs 422), charger '
            'le modèle une seule fois sans réentraîner, empaqueter dans une image Docker non-root avec '
            '.dockerignore et sonde de santé, composer les services et mesurer la latence p95.')

heading(doc, '5.1 Le Service de Scoring et son Contrat', 2)
body(doc, 'Le service FastAPI (serving/app.py) charge au démarrage le modèle en production et le modèle en shadow '
     'depuis le registre, puis expose /health, /v1/score (features Djib vers score, décision et règles '
     'déclenchées) et /v1/lab/kaggle (Isolation Forest exporté en ONNX). Le contrat Pydantic borne les valeurs '
     'et, depuis cette version, refuse tout champ inconnu (extra="forbid") : un corps invalide reçoit une '
     'erreur 422. Les tests vérifient la requête nominale, un montant négatif, un champ absent et un champ '
     'en trop.')
data_table(doc, ['Exigence du TP 5', 'Dans le projet'], [
    ['API FastAPI + Pydantic, /health', 'serving/app.py : /health, /v1/score, /v1/lab/kaggle, /admin/reload'],
    ['Valeurs bornées, extras interdits', 'Field(ge=0), V de 28 valeurs exactement, extra="forbid"'],
    ['Modèle chargé une fois', 'lifespan FastAPI ; aucun entraînement au démarrage'],
    ['Tests TestClient (200 / 422)', 'serving/tests/test_api.py : 4 tests'],
    ['Dockerfile non-root, .dockerignore', 'infra/docker/Dockerfile.serving (utilisateur djib, HEALTHCHECK)'],
    ['Composition', 'docker-compose.yml : PostgreSQL, scoring, site, agent'],
], left_cols=(0, 1), weights=[1.1, 1.9])
body(doc, SERVING_STATUS)

heading(doc, '5.2 Un Cluster HDFS pour les Données et les Modèles', 2)
body(doc, 'HDFS ne figure pas dans les six séances, mais il montre où vivraient les données d\'un opérateur '
     'mobile money qui dépassent un disque. Le fichier infra/hdfs/docker-compose.hdfs.yml démarre l\'image '
     'officielle apache/hadoop 3.4.1 : un NameNode, qui garde l\'arborescence et la carte des blocs, et deux '
     'DataNodes, qui stockent les blocs. Avec une réplication de 2, chaque bloc existe sur les deux DataNodes : '
     'la perte de l\'un ne perd aucune donnée. DVC reste la référence des versions ; HDFS en est une copie '
     'distribuée et contrôlée.')
body(doc, 'La tâche hdfs-load dépose les données brutes, préparées et synthétiques, les artefacts du registre '
     '(v1 à v3) et les rapports, puis relit chaque fichier depuis le cluster et compare son SHA-256 à '
     'l\'original et aux manifestes d\'entraînement.')
data_table(doc, ['Vérification sur le poste (22/12/2026)', 'Résultat'], [
    ['DataNodes vivants', '2 sur 2'],
    ['Fichiers chargés puis relus identiques', '26 sur 26, 0 en échec'],
    ['Données comparées aux manifestes', 'CSV brut, Parquet préparé, jeu Djib : SHA-256 identiques'],
    ['État du système de fichiers (fsck)', 'HEALTHY : 27 blocs, réplication moyenne 2,0, aucun bloc sous-répliqué'],
    ['Artefact djib-behavior v1, v2, v3', 'même SHA-256 : réentraînement identique octet pour octet'],
], left_cols=(0, 1), weights=[1.3, 1.7])

heading(doc, '5.3 Une Tâche Lancée sur les Données du Cluster', 2)
body(doc, 'La commande python -m fraudml.hdfs_io batch lit les transactions Djib depuis HDFS (WebHDFS), vérifie '
     'leur empreinte contre le manifeste, applique le contrat de données, note la fenêtre de test avec le '
     'modèle en production, puis réécrit les scores et un résumé dans /djib/scores/ sur le cluster. Le '
     'résultat reproduit exactement la PR-AUC mesurée à l\'entraînement.')
data_table(doc, ['Indicateur', 'Valeur'], [
    ['Source', '/djib/synthetic/djib_transactions.parquet (SHA-256 = manifeste)'],
    ['Opérations notées', '23 289 (30 % les plus récentes)'],
    ['Modèle et règles', 'djib-behavior v2 (production), règles 2026.12.20-1'],
    ['Décisions', 'autoriser 22 586 · revue 356 · retenir 261 · refuser 86'],
    ['PR-AUC obtenue / à l\'entraînement', '0,8242 / 0,8242 : reproduite'],
    ['Durée', '35,5 s'],
], left_cols=(0, 1), weights=[1.1, 1.9])
heading(doc, '5.4 Un Serveur MLflow Partagé', 2)
body(doc, MLFLOW_STATUS)

heading(doc, '5.5 Mise en Ligne du Site sur Render', 2)
body(doc, 'Le site est déployé à l\'adresse https://djib-express.onrender.com, à partir du même Dockerfile que '
     'celui testé par la CI (infra/docker/Dockerfile.backend). Le script backend/render_start.sh prépare la '
     'base, crée les données de démonstration, puis démarre Gunicorn.')
data_table(doc, ['Choix', 'Raison'], [
    ('Un processus, 4 threads', 'L\'instance gratuite a 512 Mo de mémoire : le modèle n\'est chargé qu\'une fois'),
    ('Nom d\'hôte lu dans l\'environnement', 'RENDER_EXTERNAL_HOSTNAME : aucune adresse codée en dur, HTTPS reconnu derrière le proxy'),
    ('Mots de passe en variables', 'DJIB_ADMIN_PASSWORD et DJIB_DEMO_PASSWORD remplacent les valeurs de développement écrites dans le dépôt'),
    ('Fichiers statiques avec manifeste', 'WhiteNoise les sert en production, sans serveur supplémentaire'),
    ('Base SQLite temporaire', 'Recréée à chaque redéploiement : adapté à une démonstration, pas à de vrais clients'),
], left_cols=(1,), weights=[1.4, 2.6])
body(doc, 'L\'offre gratuite met le site en veille quand il n\'est pas utilisé : la première page peut alors '
     'prendre une trentaine de secondes. Une vraie exploitation demanderait PostgreSQL et une instance permanente.')

# ============================================================================
# PARTIE VI — ÉTAPE 6 · MONITORING, GOUVERNANCE ET REPRODUCTIBILITÉ
# ============================================================================
section_title_page(doc, 'PARTIE VI', 'Étape 6 · Monitoring, Gouvernance et Reproductibilité',
                   'Surveiller l\'application en temps réel, tracer les décisions, rejouer chaque résultat')
colored_box(doc, 'Ce que demande le cours — Séances 1, 4 et 6 · Exploitation',
            'Surveiller à quatre niveaux (service, données, modèle, métier), détecter la dérive, répondre aux '
            'incidents par un rollback, gouverner (accès, traçabilité, audit) et rendre chaque résultat '
            'reproductible. Ces exigences sont devenues quatre pages du Centre de contrôle, section « Pilotage MLOps ».')

heading(doc, '6.1 Surveillance en Temps Réel', 2)
body(doc, 'La page Temps réel se met à jour toutes les 3 secondes par un flux JSON. Elle montre les clients en '
     'ligne (vus depuis moins de 5 minutes, grâce à un champ de présence mis à jour par le middleware), les '
     'opérations et le volume de la dernière heure, les décisions du moteur (autoriser, revue, retenir, '
     'refuser), la latence p95 du scoring, les connexions échouées, les alertes ouvertes, un graphique des '
     'opérations par minute et un flux d\'événements (opérations, connexions, alertes). Le tableau des clients '
     'actifs donne leur canal (site ou application), leur page, leurs opérations et leur dernière décision.')
add_img(doc, a('admin_live.png'), 6.2, 'Page Temps réel : clients en ligne, décisions et flux d\'événements')
body(doc, 'Elle complète la page Monitoring, qui suit la dérive : PSI de chaque feature et des scores contre la '
     'référence du champion, précision des alertes confirmées, diagnostic d\'incident et rollback.')

heading(doc, '6.2 Modèles, Versions et Métriques Expliqués', 2)
body(doc, 'La page Modèles et métriques réunit le benchmark Kaggle (cinq modèles, avec le principe de chacun), le '
     'moteur Djib (règles seules, modèle seul, hybride), le test de McNemar, les versions du registre '
     'avec leur état, et la définition de 17 métriques : ce que chacune mesure et pourquoi nous l\'utilisons.')
add_img(doc, a('admin_metrics.png'), 6.2, 'Page Modèles et métriques : benchmark, moteur livré et registre')

heading(doc, '6.3 Gouvernance', 2)
body(doc, 'La page Gouvernance rend visibles la politique de promotion (candidate, shadow, approbation, '
     'production), les seuils de la porte de qualité, les comptes qui ont le droit de décider, le journal '
     'des événements du registre (avec approbateur et justification), les versions des règles, les verdicts '
     'sur les alertes et les fiches des modèles en production (usage prévu, limites). La promotion '
     'automatique est désactivée : aucun modèle ne passe en production sans décision humaine.')
add_img(doc, a('admin_governance.png'), 6.2, 'Page Gouvernance : politique, seuils, rôles et journal')

heading(doc, '6.4 Reproductibilité', 2)
body(doc, 'La page Reproductibilité affiche, pour chaque entraînement, le commit, les données (chemin et '
     'SHA-256), le contrat, le découpage, la graine, l\'environnement (versions des bibliothèques), les '
     'scores des 5 graines et l\'intervalle bootstrap. Elle liste aussi les artefacts du registre et les '
     'étapes de dvc.lock avec l\'empreinte de leurs entrées et sorties. Un bouton recalcule le SHA-256 de '
     'chaque artefact pour contrôler son intégrité.')
add_img(doc, a('admin_reproducibility.png'), 6.2, 'Page Reproductibilité : manifestes, graines et artefacts')
# ============================================================================
# PARTIE VII — APPLICATION WEB DJIB EXPRESS
# ============================================================================
section_title_page(doc, 'PARTIE VII', 'Application Web Djib Express',
                   'La banque digitale : espace client et centre de contrôle')

heading(doc, '7.1 Contexte et Motivation', 2)
body(doc, 'La République de Djibouti connaît une transformation numérique rapide, '
     'portée notamment par le développement des services de mobile money. Waafi, '
     'D-Money, Saba Money et CAC Bank ont démocratisé l\'accès aux transferts d\'argent, '
     'mais ces plateformes restent exposées à des risques de fraude croissants, en '
     'l\'absence de systèmes de détection intelligents adaptés au contexte local.')
colored_box(doc, 'Ce qui a été conservé, ce qui a été ajouté',
    'Conservé : les applications Django (accounts, transactions, admin_panel), les URL, les pages, '
    'les textes, les images, les wallets et l\'identifiant DjibXXXXX. Une '
    'migration de données met à niveau une base existante sans perte.\n\n'
    'Ajouté : la vérification de chaque opération avant le débit, le récapitulatif avant envoi, des alertes '
    'à trois issues, un menu MLOps dans le Centre de Contrôle, une API REST pour le mobile et un '
    'design entièrement refait (violet nuit, turquoise et photos de Djibouti) et le gel complet des comptes frauduleux.',
    kind='cours')

heading(doc, '7.2 Architecture Technique', 2)
colored_box(doc, 'Stack Technologique',
    'Framework : Django 6 (Python 3.13) et Django REST Framework (API v1 par jeton)\n'
    'Base de données : SQLite (développement et démonstration Render) / PostgreSQL (docker-compose)\n'
    'Frontend : gabarits Django, CSS sur mesure (titres Fraunces, texte Plus Jakarta Sans), Chart.js\n'
    'IA : paquet fraudml partagé (règles, features, modèle Isolation Forest comportemental)\n'
    'Scoring externe : service FastAPI optionnel, export ONNX\n'
    'Serveur : Gunicorn dans une image Docker',
    kind='info')
for app in [
    'accounts/ : utilisateurs, authentification, profils, appareils et historique de connexion',
    'transactions/ : transferts, dépôts, retraits, historique, reçus',
    'fraud/ : nouveau — évaluation des risques, versions des règles, registre, monitoring, veille',
    'admin_panel/ : Centre de Contrôle, alertes IA, menu MLOps',
    'api/ : API REST v1 utilisée par l\'application Flutter et l\'agent',
]:
    bullet(doc, app)

heading(doc, '7.3 Page d\'Accueil et Présentation de la Plateforme', 2)
add_img(doc, a('site_landing.png'), width=5.8,
        caption='Djib Express : page d\'accueil « Envoyez de l\'argent à vos proches, en toute confiance »')
body(doc, 'La page d\'accueil a été réécrite le 22 décembre. Elle s\'ouvre sur une vue aérienne de Djibouti en plein '
     'cadre et un transfert animé, puis présente les services, les trois étapes pour commencer, la sécurité, des '
     'lieux du pays (place Ménélik, marché des Caisses, lac Assal, lac Abbé) et une FAQ. Le design associe violet '
     'nuit et turquoise, des titres en Fraunces et un menu latéral sombre dans les espaces connectés. Les photos '
     'sont sous licence Creative Commons, avec leurs crédits en pied de page. Un thème nuit est proposé, et '
     'chaque page s\'adapte au téléphone.')
add_img(doc, a('soutenance/shots/sout_landing_mobile.png'), width=2.1,
        caption='Page d\'accueil sur téléphone')
add_img(doc, a('site_landing_wallets.png'), width=5.8,
        caption='Section compatibilité : dépôts et retraits via Waafi, Saba Money, CAC Bank et D-Money')
add_img(doc, a('site_landing_services.png'), width=5.8,
        caption='Section services : envoi par identifiant Djib, dépôts et retraits via les wallets, reçus, notifications')
add_img(doc, a('site_landing_security.png'), width=5.5,
        caption='Section sécurité : « Votre argent ne part que lorsque tout est en ordre »')
add_img(doc, a('site_landing_about.png'), width=5.5,
        caption='Section « Pensée à Djibouti, pour Djibouti »')
add_img(doc, a('site_landing_faq.png'), width=5.5,
        caption='Section FAQ')

heading(doc, '7.4 Système d\'Authentification et Gestion des Comptes', 2)
add_img(doc, a('site_login.png'), width=5.5, caption='Page de connexion')
add_img(doc, a('site_register.png'), width=5.5, caption='Page de création de compte')
body(doc, 'La connexion se fait par email et mot de passe. Chaque connexion enregistre l\'appareil '
     'et le résultat (succès ou échec) : ces informations alimentent les règles de prise de contrôle '
     'de compte (nouvel appareil, échecs répétés). À l\'inscription, l\'identifiant unique au format '
     'DjibXXXXX est généré automatiquement.')

heading(doc, '7.5 Espace Client : Tableau de Bord et Opérations', 2)
add_img(doc, a('site_dashboard.png'), width=5.8,
        caption='Tableau de bord client : solde, opérations en cours et transactions récentes')
heading(doc, 'Transfert : récapitulatif et contrôle invisible', 3)
add_img(doc, a('site_transfer.png'), width=5.8,
        caption='Transfert : identifiant, montant et récapitulatif (destinataire, frais, solde après envoi)')
body(doc, 'Côté client, l\'application parle de sécurité, jamais de fraude ni de score. Pendant la '
     'saisie, le nom du titulaire s\'affiche pour que le client vérifie le destinataire, et le '
     'récapitulatif donne le montant, les frais (gratuits) et le solde après envoi. À la confirmation, '
     'le moteur évalue l\'opération côté serveur, avant le débit : autoriser, réserver les fonds pour '
     'vérification ou refuser. Une opération réservée apparaît au client comme « en cours de traitement, '
     'fonds à l\'abri ».')
heading(doc, 'Dépôt et retrait', 3)
add_img(doc, a('site_deposit.png'), width=5.8,
        caption='Demande de dépôt : choix du wallet, numéro Djib à créditer, montant et capture du transfert')
add_img(doc, a('site_withdraw.png'), width=5.8,
        caption='Demande de retrait : le montant est mis de côté jusqu\'à la décision de l\'administrateur')
body(doc, 'Le processus de dépôt d\'origine est conservé et la capture d\'écran du transfert devient '
     'obligatoire. Les retraits passent aussi par le moteur de risque : un retrait éclair juste après '
     'un dépôt (encaissement de fonds volés) est mis en vérification.')
heading(doc, 'Historique et sécurité', 3)
add_img(doc, a('site_history.png'), width=5.8,
        caption='Historique des transactions : envoyés, reçus, dépôts, retraits et leur statut')
add_img(doc, a('site_alerts.png'), width=5.5,
        caption='Page Sécurité : opérations vérifiées et conseils au client')

heading(doc, '7.6 Espace Administrateur : Centre de Contrôle', 2)
add_img(doc, a('risk_overview.png'), width=5.8,
        caption='Centre de Contrôle : indicateurs, alertes ouvertes, opérations en attente, propositions de règles')
body(doc, 'Le Centre de Contrôle d\'origine (dépôts, retraits, utilisateurs, alertes, transactions) '
     'est conservé. Les indicateurs incluent maintenant le montant réservé en attente de décision et '
     'le nombre de règles proposées par l\'agent de veille.')
heading(doc, 'Gestion des dépôts, des retraits et des utilisateurs', 3)
add_img(doc, a('admin_deposits.png'), width=5.8,
        caption='Gestion des dépôts : comparaison de la capture au montant et au numéro, crédit atomique')
add_img(doc, a('admin_withdrawals.png'), width=5.5,
        caption='Gestion des retraits')
add_img(doc, a('admin_users.png'), width=5.8,
        caption='Gestion des utilisateurs : recherche, soldes, alertes, blocage manuel')
heading(doc, 'Alertes IA et décision de l\'administrateur', 3)
add_img(doc, a('admin_alerts.png'), width=5.8,
        caption='Alertes IA : priorité, client, opération, règles déclenchées, score et décision du moteur')
add_img(doc, a('risk_case.png'), width=5.8,
        caption='Détail d\'une alerte : explication du score et trois décisions possibles')
body(doc, 'Une alerte se tranche en trois issues : fraude confirmée (les fonds restent bloqués, le compte de '
     'l\'émetteur est gelé et le destinataire passe sur liste de surveillance), faux positif (le transfert est libéré) ou '
     'escalade (les fonds restent réservés). Chaque décision devient une étiquette pour le prochain '
     'entraînement : c\'est la boucle de retour du cours.')
add_img(doc, a('admin_transactions.png'), width=5.8,
        caption='Toutes les transactions avec leur statut et leur score de risque')

heading(doc, '7.7 Gel des Comptes après Fraude Confirmée', 2)
body(doc, 'Auparavant, confirmer une fraude rendait l\'argent retenu au compte émetteur. Or, dans une prise de '
     'contrôle ou un compte mule, ce compte est justement aux mains du fraudeur : l\'argent pouvait repartir. '
     'Depuis le 22 décembre, la confirmation applique une sécurité maximale.')
data_table(doc, ['Élément', 'Effet d\'une fraude confirmée'], [
    ('Transfert retenu', 'Reste bloqué (statut « frozen ») : ni rendu à l\'émetteur, ni envoyé au destinataire'),
    ('Solde du compte', 'Immobilisé en entier'),
    ('Opérations', 'Aucun envoi, aucune réception, aucun retrait, aucun dépôt crédité, sur le site comme par l\'API'),
    ('Destinataire', 'Placé sur la liste de surveillance : la règle R13 bloque les prochains envois vers lui'),
    ('Levée du gel', 'Par un administrateur, depuis la fiche du client : le solde redevient disponible, mais le transfert frauduleux reste saisi'),
], left_cols=(1,), weights=[1.1, 3.4])
add_img(doc, a('admin_user_frozen.png'), width=5.8,
        caption='Fiche d\'un compte gelé : montant immobilisé, transfert bloqué et levée du gel')
add_img(doc, a('site_frozen.png'), width=5.8,
        caption='Le même compte vu par le client : solde immobilisé et numéro du service client')
body(doc, 'Le gel est toujours une décision humaine : le moteur peut retenir ou refuser une opération, jamais geler '
     'un compte. Côté client, le message parle de « mesure de sécurité » et renvoie vers le service client. Dix '
     'comptes fictifs, un par type d\'attaque (prise de contrôle, SIM-swap, smurfing, compte mule, hameçonnage…), '
     'sont créés par la commande seed_fraudsters pour la démonstration. Deux tests automatisés vérifient le gel, '
     'sa levée et ces dix comptes.')
body(doc, 'Il reste une limite : si le titulaire est lui-même victime, son argent est immobilisé jusqu\'à la levée '
     'du gel, et le montant du transfert saisi n\'a pas encore de procédure de restitution dans l\'application.')

# ============================================================================
# PARTIE VIII — APPLICATION INTERACTIVE STREAMLIT
# ============================================================================
section_title_page(doc, 'PARTIE VIII', 'Application Interactive Streamlit',
                   "Du notebook à l'application, protocole corrigé")

heading(doc, '8.1 Architecture et Conception de l\'Application', 2)
body(doc, 'L\'application Streamlit d\'origine est conservée dans le dossier streamlit/ du dépôt, '
     'avec ses six onglets (Exploration, Modèles, Résultats, Analyse, Comparaison, Guide), sa '
     'sidebar de configuration, ses cartes d\'interprétation automatique et son thème « Luxury '
     'Brown ». Seul son protocole d\'évaluation a été corrigé.')
colored_box(doc, 'Architecture de l\'Application',
    'Technologie : Streamlit 1.54 (Python)\n'
    'Librairies : scikit-learn, Pandas, NumPy, Matplotlib, Seaborn\n'
    'Structure : 6 onglets thématiques + sidebar de configuration\n'
    'Modèles : Isolation Forest, LOF et, nouveau, One-Class SVM\n'
    'Design : palette « Luxury Brown » — tons chocolat, crème et or',
    kind='info')
add_img(doc, og('streamlit_1.png'), width=5.8,
        caption='Application Streamlit — page d\'accueil et sidebar de configuration (interface d\'origine)')

heading(doc, '8.2 Corrections du Protocole d\'Évaluation', 2)
data_table(doc, ['Avant', 'Maintenant'], [
    ('Scaler ajusté sur tout le jeu, puis découpage', 'Découpage d\'abord, scaler ajusté sur le train'),
    ('Contamination calculée avec les étiquettes', 'Contamination = valeur du curseur'),
    ('Métriques sur tout le jeu, train compris', 'Métriques sur le jeu de test seulement'),
    ('LOF sur un échantillon, IF sur tout le jeu', 'Les deux évalués sur le même test (LOF novelty=True)'),
    ('ROC-AUC sur la prédiction 0/1', 'ROC-AUC sur le score continu'),
    ('Étiquettes décalées après suppression des lignes vides', 'Masque commun à X et y'),
], left_cols=(0, 1))

heading(doc, '8.3 Onglets Exploration et Analyse', 2)
add_img(doc, og('streamlit_2.png'), width=5.8,
        caption='Onglet Exploration : distribution des classes avec interprétation automatique')
add_img(doc, og('streamlit_5.png'), width=5.8,
        caption='Onglet Analyse : profil moyen des anomalies et importance des variables')
body(doc, 'Ces onglets ne dépendent pas du protocole d\'évaluation : ils sont inchangés. Les '
     'captures montrent l\'interface d\'origine.')

heading(doc, '8.4 Onglet Résultats — Métriques sur le Jeu de Test', 2)
add_img(doc, a('streamlit_resultats.png'), width=6.0,
        caption='Onglet Résultats après correction : métriques, matrice de confusion et scores sur le jeu de test')
body(doc, 'Vérifiée sur un échantillon de 20 000 transactions, l\'application calcule désormais ses '
     'métriques sur 1 501 transactions de test (6 fraudes) jamais vues à l\'entraînement : précision '
     '0,60, rappel 0,50 et ROC-AUC 0,992 pour l\'Isolation Forest, ROC-AUC 0,971 pour le One-Class '
     'SVM. Avec si peu de fraudes de test, ces chiffres varient d\'un échantillon à l\'autre : '
     'l\'application sert à explorer, les chiffres de référence sont ceux de la partie III.')

heading(doc, '8.5 Guide du Projet — Contexte Intégré', 2)
add_img(doc, og('streamlit_7.png'), width=5.8,
        caption='Onglet Guide du projet : contexte, problématique et dataset')
body(doc, 'L\'onglet Guide reste la documentation intégrée de l\'application. Le fichier '
     'streamlit/README.md liste les corrections et la commande de lancement (streamlit run '
     'streamlit/app.py).')

# ============================================================================
# PARTIE IX — AGENT IA DE VEILLE SUR LES FRAUDES
# ============================================================================
section_title_page(doc, 'PARTIE IX', 'Agent IA de Veille sur les Fraudes',
                   'Lire les nouvelles méthodes de fraude et mettre à jour règles et modèles')

heading(doc, '9.1 Principe et Boucle de l\'Agent', 2)
body(doc, 'Les fraudeurs changent de méthode plus vite qu\'on ne réentraîne un modèle. L\'agent '
     'ferme cette boucle. À chaque exécution, planifiée ou en continu, il suit sept étapes :')
for st in [
    'Collecter : flux RSS spécialisés (Krebs on Security, BleepingComputer, The Hacker News) et recherches Google News sur le mobile money, le SIM-swap et les arnaques en Afrique de l\'Est.',
    'Filtrer : score de pertinence et empreinte du titre, pour ne jamais analyser deux fois le même article.',
    'Analyser : Claude (claude-opus-5-5, sortie JSON contrainte par un schéma), ou un analyseur hors ligne quand aucune clé n\'est configurée.',
    'Traduire : une règle dans le langage du moteur, avec variables et opérateurs autorisés seulement, poids borné à 0,6, jamais d\'action block.',
    'Backtester : rejouer la règle sur 82 557 opérations étiquetées pour mesurer faux positifs et nouvelles détections.',
    'Publier : envoyer la proposition au Centre de Contrôle ; l\'administrateur approuve ou rejette.',
    'Ré-entraîner : si la technique n\'a aucun exemple dans les données, demander au pipeline CT d\'ajouter un scénario et de réentraîner.',
]:
    bullet(doc, st)

heading(doc, '9.2 Sécurité de l\'Agent', 2)
data_table(doc, ['Risque', 'Parade'], [
    ('Article piégé (prompt injection)', 'Le texte est traité comme une donnée ; la sortie est un JSON validé puis filtré champ par champ'),
    ('Règle qui exécute du code', 'Impossible : le langage des règles n\'a pas d\'eval'),
    ('Règle trop agressive', 'Poids ≤ 0,6, jamais block, faux positifs ≤ 0,2 % des clients normaux'),
    ('Publication sans contrôle', 'Validation humaine par défaut ; l\'auto-publication force l\'action review'),
    ('Coût de l\'API', '15 articles maximum par exécution, prompt caching du prompt système'),
    ('Pas de clé API', 'Repli automatique sur l\'analyseur heuristique : la veille ne s\'arrête jamais'),
], left_cols=(1,))

heading(doc, '9.3 Résultats et Mise à Jour des Applications', 2)
add_img(doc, a('risk_intel.png'), width=5.2,
        caption='Centre de Contrôle, MLOps : propositions de l\'agent avec le résultat de leur backtest')
data_table(doc, ['Technique (flux de démonstration)', 'Faux positifs', 'Résultat'], [
    ('SIM-swap', '0', '100 % du scénario détecté : publiable'),
    ('Vishing OTP', '1,45 %', 'Garde-fou dépassé : non publiable sans décision explicite'),
    ('Comptes mules', '0', 'Publiable'),
    ('Voix clonée par IA', '0', 'Publiable'),
    ('Logiciel malveillant bancaire', '0', 'Aucun exemple dans les données : demande de ré-entraînement'),
], left_cols=(2,))
body(doc, 'Le flux de démonstration contient des articles fictifs, clairement étiquetés, pour que '
     'l\'agent puisse tourner hors ligne. Quand une règle est approuvée, une nouvelle version des '
     'règles devient active : effet immédiat sur le site, rechargement en 30 secondes pour le service '
     'FastAPI, et bandeau « Protection mise à jour » dans l\'application mobile. Aucune publication '
     'sur les stores n\'est nécessaire, car le moteur tourne côté serveur.')

heading(doc, '9.4 État de l\'Exécution Planifiée', 2)
colored_box(doc, 'Ce qui fonctionne, ce qui reste à configurer',
    'L\'agent fonctionne en local : ses 5 tests passent et une exécution hors ligne envoie bien ses propositions '
    'au Centre de Contrôle. En revanche, son exécution planifiée sur GitHub (agent.yml) n\'a pas encore réussi : '
    'au 26 décembre 2026, ses 15 passages planifiés ont échoué, car les secrets DJIB_BACKEND_URL et FRAUD_AGENT_TOKEN ne '
    'sont pas définis dans le dépôt. L\'agent ne sait donc pas à quel site envoyer ses propositions. La veille '
    'automatique et le déclenchement du CT par l\'agent sont écrits, mais pas encore actifs en ligne.',
    kind='attention')

# ============================================================================
# PARTIE X — APPLICATION MOBILE FLUTTER
# ============================================================================
section_title_page(doc, 'PARTIE X', 'Application Mobile Flutter',
                   'Les mêmes fonctions et la même protection que le site')

heading(doc, '10.1 Conception', 2)
body(doc, 'L\'application Flutter reprend les écrans, les textes, les images et une palette violette '
     'proche de celle du site. Elle ne contient aucune logique de fraude : elle appelle l\'API REST v1 du site, avec '
     'un jeton et un identifiant d\'appareil. Le moteur reste unique, côté serveur.')
data_table(doc, ['Espace', 'Écrans'], [
    ('Accueil', 'Présentation, wallets, connexion, création de compte'),
    ('Client', 'Tableau de bord, transfert avec récapitulatif, dépôt en 3 étapes avec capture, retrait, historique, sécurité, reçu'),
    ('Administrateur', 'Vue d\'ensemble, alertes (confirmer, faux positif, escalader), dépôts et retraits, utilisateurs, veille IA'),
], left_cols=(1,))

heading(doc, '10.2 État et Vérification', 2)
colored_box(doc, 'Ce qui a été vérifié',
    'Les 20 points d\'entrée de l\'API utilisés par l\'application ont été appelés comme le fait '
    'l\'application (jeton et identifiant d\'appareil) : tous répondent correctement, un client reçoit '
    'un refus sur les points d\'entrée administrateur, et l\'aperçu de risque renvoie bien la décision '
    'du moteur. Le SDK Flutter n\'étant pas installé sur le poste de développement, l\'application n\'a '
    'pas encore été compilée : la commande flutter run reste à lancer.',
    kind='attention')

# ============================================================================
# PARTIE XI — AUDIT DU COURS, ÉTAPE PAR ÉTAPE
# ============================================================================
section_title_page(doc, 'PARTIE XI', 'Audit du Cours, Étape par Étape',
                   'Séances 1 à 6, TD et TP : ce qui est fait, vérifié, et ce qui reste')

heading(doc, '11.1 Problème Testable et Niveau de Maturité', 2)
body(doc, 'Le cours demande de définir le problème de façon testable avant toute expérience. Nos critères '
     'sont fixés à l\'avance dans params.yaml : critère ML (PR-AUC hybride sur un test temporel supérieure '
     'à celle des règles seules, rappel au budget ≥ 0,60), critère métier (moins de 1 % de clients '
     'légitimes gelés) et critère de service (latence p95 < 150 ms). La surveillance couvre les quatre '
     'niveaux du cours : service, données, modèle et métier. Le projet vise le niveau de maturité 1 : '
     'pipeline automatisé et rejouable, mise en production soumise à une décision humaine, ce qui est '
     'voulu pour un système à haut risque.')

heading(doc, '11.2 Données et Reproductibilité', 2)
data_table(doc, ['Exigence (séance 2, TP01, TP02)', 'Application'], [
    ('Contrat de données bloquant', 'Kaggle : 12 attentes ; Djib : 8 attentes ; l\'entraînement s\'arrête si une attente critique échoue'),
    ('Partition adaptée', 'Kaggle stratifiée 70/20/10 ; Djib temporelle 70/30 (on prédit le futur)'),
    ('Versionnement des données', 'DVC : CSV brut suivi par dvc add, pipeline dvc.yaml figé dans dvc.lock, remote local ; restauration vérifiée par SHA-256'),
    ('Environnement', 'requirements.lock.txt (versions exactes) et versions relevées à chaque run'),
    ('Manifeste de run', 'run_id, commit, SHA-256 des données, partitions, graine, paramètres, environnement, porte de qualité'),
    ('Répétabilité', 'Ré-entraînement à l\'identique : mêmes métriques à la 4ᵉ décimale (djib v3 = v2, kaggle v2 = v1)'),
    ('Limites d\'une graine', '5 graines : PR-AUC hybride 0,8225 ± 0,0031 ; Isolation Forest Kaggle 0,2636 ± 0,0189'),
], left_cols=(1,))

heading(doc, '11.3 Évaluation et Porte de Qualité', 2)
body(doc, 'Avec 0,17 % de fraudes, l\'accuracy trompe : celle de l\'Isolation Forest vaut 0,997, alors que '
     'son exactitude équilibrée est de 0,69 et son MCC de 0,31. Nous rapportons donc la PR-AUC, le MCC et '
     'l\'exactitude équilibrée, et nous comparons chaque modèle à une ligne de base évaluée sur le même test.')
data_table(doc, ['Jeu', 'Ligne de base', 'PR-AUC', 'Modèle', 'PR-AUC'], [
    ('Kaggle', 'hasard', '0,0019', 'Isolation Forest', '0,2789'),
    ('Kaggle', 'montant élevé', '0,0026', '', ''),
    ('Djib', 'hasard', '0,0144', 'hybride règles + ML', '0,8242'),
    ('Djib', 'règles seules', '0,7562', '', ''),
], left_cols=(1, 3), weights=[1.6, 3.4, 2.2, 4.6, 2.2])
body(doc, 'La porte de qualité (fraudml/gates.py) réunit toutes les conditions, chacune bloquante : contrat de '
     'données, seuils métier, victoire stricte sur la ligne de base, non-régression Δ ≥ −0,02 contre le '
     'champion, robustesse et garde-fou métier. Chaque condition est enregistrée avec sa valeur, son seuil et '
     'son verdict. Conformément au TP03, un test vérifie qu\'elle échoue réellement avec un seuil de 1,01.')

heading(doc, '11.4 Suivi des Expériences, Registre et Promotion', 2)
body(doc, 'Chaque entraînement crée un run MLflow (serveur local SQLite) : paramètres, métriques, PR-AUC par '
     'graine, tags (commit, SHA-256, verdict de la porte), jeu d\'entraînement et manifeste. Le modèle est '
     'enregistré avec sa signature et un exemple d\'entrée dans le Model Registry. Si la porte passe, il '
     'reçoit l\'alias candidate et le tag validation_status = pending. Comme le dit le cours, changer un '
     'alias ne déploie pas : la mise en production exige une approbation justifiée (bouton Promouvoir avec '
     'justification, ou commande registry promote avec approbateur et note). L\'alias champion suit alors. '
     'Les deux versions issues du dernier entraînement (djib v3, kaggle v2) attendent cette approbation ; la v4 a été rejetée (section 4.5).')
body(doc, 'La page Registre calcule aussi les quatre indicateurs de livraison à partir de l\'historique : '
     'fréquence de mise en production, délai création → production, taux d\'échec des changements et temps '
     'de restauration.')

heading(doc, '11.5 Pièges du ML, Incident et PMML', 2)
data_table(doc, ['Piège (Lones)', 'Constat et correction'], [
    ('Choisir sur le test', 'Corrigé : le meilleur modèle non supervisé était choisi sur la PR-AUC de test ; il l\'est désormais sur la validation'),
    ('Un chiffre sans dispersion', 'IC 95 % bootstrap de la PR-AUC Kaggle : [0,170 ; 0,429], large car le test ne contient que 47 fraudes'),
    ('Ordre du temps ignoré', 'Contrôle temporel Kaggle : PR-AUC 0,279 en split stratifié contre 0,033 en split temporel'),
    ('Comparaison sans test', 'McNemar règles contre hybride : p ≈ 8·10⁻⁷¹'),
], left_cols=(1,))
body(doc, 'Le test de McNemar éclaire l\'arbitrage du moteur hybride : il intercepte 17 fraudes de plus que les '
     'règles seules (285 contre 268), au prix de 310 fausses alertes supplémentaires (418 contre 108). Ces '
     'alertes sont des revues a posteriori, pas des blocages : seuls 0,40 % des clients légitimes voient une '
     'opération gelée. Le MCC des règles seules (0,755) reste supérieur à celui de l\'hybride (0,582) ; le choix '
     'de l\'hybride est donc un arbitrage assumé entre fraudes stoppées et charge des analystes.')
body(doc, 'Le TD01 est appliqué par un tableau « Diagnostic d\'incident » sur la page Monitoring (intégrité des '
     'entrées, PSI des scores, taux d\'alerte, latence, précision des alertes) et par un runbook : rollback '
     'immédiat, ré-entraînement en candidate, conditions de remise en production, preuves à conserver. Enfin, '
     'le circuit PMML du cours (exporter, valider par parité, versionner, servir) est appliqué avec ONNX : '
     'écart de 2,8·10⁻⁷ avec scikit-learn. L\'export PMML lui-même n\'a pas été réalisé, faute de Java.')


page_break(doc)
heading(doc, '11.6 Bilan de l\'Audit, Étape par Étape', 2)
body(doc, 'Le document docs/09_audit_cours_etape_par_etape.md reprend chaque exigence des six séances. Le '
     'tableau ci-dessous en donne la synthèse ; « partiel » signifie que le travail est écrit mais n\'a pas été '
     'vérifié jusqu\'au bout sur le poste.')
data_table(doc, ['Étape du cycle', 'Fait et vérifié', 'Partiel ou non fait'], [
    ['0 · Cadrage', 'critères testables, maturité 1, ML Canvas', '—'],
    ['1 · Données', 'EDA, contrat bloquant (12 + 8 attentes)', '—'],
    ['2 · Préparation', 'partitions sans fuite, SHA-256, DVC, 5 graines, HDFS', 'remote DVC partagé'],
    ['3 · Modèles', '5 modèles, lignes de base, sélection sur validation', 'recherche d\'hyperparamètres'],
    ['4 · Évaluation', 'métriques, porte bloquante, tests automatisés, bootstrap, McNemar', '—'],
    ['5 · Registre', 'MLflow (local et serveur Docker), registre v1 à v4, promotion approuvée, rejet tracé de la v4, gouvernance', 'runs de référence pas encore poussés sur le serveur'],
    ['6 · Serving', 'FastAPI, contrat strict, image testée (smoke test), cluster HDFS, configuration de déploiement Render', 'pile docker compose complète'],
    ['7 · CI/CD', 'CI verte sur GitHub, smoke test, image publiée sur GHCR, PR ouverte par le CT', 'blocage d\'une PR rouge, agent planifié (secrets)'],
    ['8 · Monitoring', 'PSI, runbook, temps réel, reproductibilité', '—'],
], left_cols=(0, 1, 2), weights=[0.9, 1.6, 1.1])

# ============================================================================
# CONCLUSION GÉNÉRALE
# ============================================================================
new_section(doc, 'Conclusion et références')
heading(doc, 'Conclusion Générale', 1)
TOC.append(('', 'Conclusion Générale', False))
body(doc, 'Ce projet nous a fait traverser deux fois le cycle de vie d\'un projet d\'intelligence '
     'artificielle : une première fois en Master 1, du dataset à l\'application, et une seconde fois '
     'avec les outils du MLOps, de l\'application à un système qui se teste, se surveille et '
     's\'améliore.')
heading(doc, 'Bilan des Réalisations', 3)
for item in [
    'Un protocole d\'évaluation corrigé : Isolation Forest à 0,960 de ROC-AUC, 38 % des fraudes trouvées avec 0,2 % de transactions revues, comparé au One-Class SVM, au LOF et à un plafond supervisé.',
    'Un moteur hybride de 21 règles robustes et d\'un modèle comportemental, appliqué avant le débit : 86 % des fraudes simulées interceptées, 0,4 % de clients légitimes gênés.',
    'Notre site Djib Express et notre application Streamlit conservés, modernisés et corrigés ; le site est déployé en ligne sur Render.',
    'Un gel complet des fonds et du compte quand un analyste confirme une fraude, avec levée possible.',
    'Une chaîne MLOps complète : versionnement, registre, quality gates, CI, CT, monitoring, service FastAPI, ONNX, Docker, DVC, MLflow, 93 tests.',
    'Un agent IA de veille qui transforme les nouvelles méthodes de fraude en règles testées, soumises à validation humaine.',
    'Une application mobile Flutter branchée sur le même moteur.',
]:
    bullet(doc, item)
heading(doc, 'Limites', 3)
for lim in [
    'Les données Djib Express sont synthétiques : les chiffres du moteur hybride devront être mesurés à nouveau sur des données réelles.',
    'L\'application Flutter n\'a pas encore été compilée.',
    'L\'agent de veille planifié sur GitHub échoue tant que ses secrets ne sont pas configurés.',
    'Le site en ligne utilise une offre gratuite et une base temporaire : c\'est une démonstration, pas une exploitation réelle.',
    'La restitution à une victime d\'un transfert saisi n\'est pas encore prévue dans l\'application.',
    'Le modèle Kaggle se dégrade fortement d\'un jour à l\'autre : le ré-entraînement continu est indispensable.',
    'L\'export PMML du cours n\'a pas été réalisé (sklearn2pmml exige Java, absent du poste) : ONNX le remplace, avec un test de parité. Le remote DVC et le serveur MLflow sont locaux.',
]:
    bullet(doc, lim)
page_break(doc)
heading(doc, 'Perspectives', 3)
for persp in [
    'Intégration réelle avec les API de Waafi et D-Money, et signaux opérateur (SIM-swap) en temps réel.',
    'Modèles de graphes pour les réseaux de comptes mules.',
    'Apprentissage supervisé progressif à partir des décisions des administrateurs.',
    'Protection de la branche principale et test de chargement du modèle avant toute fusion.',
    'Publication de l\'application mobile et notifications push des alertes.',
]:
    bullet(doc, persp)
colored_box(doc, 'Message Final',
    'Ce projet illustre concrètement comment l\'intelligence artificielle peut transformer '
    'des problèmes complexes en solutions pratiques, à condition d\'être déployée avec rigueur. '
    'La détection de fraudes bancaires à Djibouti n\'est plus une utopie technologique. Nous espérons '
    'que ce travail inspirera d\'autres chercheurs et développeurs djiboutiens à appliquer l\'IA à des '
    'problèmes locaux concrets.\n\n'
    'Que ce projet soit une graine plantée dans le terreau fertile de l\'innovation '
    'djiboutienne, et qu\'Allah guide nos pas dans cette voie.',
    kind='info')

# ============================================================================
# BIBLIOGRAPHIE
# ============================================================================
page_break(doc)
heading(doc, 'Bibliographie & Références', 1)
TOC.append(('', 'Bibliographie & Références', False))


def refs(titre, items):
    heading(doc, titre, 3)
    for ref in items:
        doc.add_paragraph('•  ' + ref, style='Référence')


refs('Articles Scientifiques', [
    'Liu, F. T., Ting, K. M., & Zhou, Z. H. (2008). Isolation Forest. IEEE International Conference on Data Mining, 413-422.',
    'Breunig, M. M., Kriegel, H. P., Ng, R. T., & Sander, J. (2000). LOF: Identifying Density-Based Local Outliers. ACM SIGMOD Record, 29(2), 93-104.',
    'Schölkopf, B., Platt, J. C., Shawe-Taylor, J., Smola, A. J., & Williamson, R. C. (2001). Estimating the Support of a High-Dimensional Distribution. Neural Computation, 13(7).',
    'Dal Pozzolo, A., Caelen, O., Johnson, R. A., & Bontempi, G. (2015). Calibrating Probability with Undersampling for Unbalanced Classification. IEEE SSCI.',
    'Sculley, D. et al. (2015). Hidden Technical Debt in Machine Learning Systems. NeurIPS.',
    'Breck, E., Cai, S., Nielsen, E., Salib, M., & Sculley, D. (2017). The ML Test Score: A Rubric for ML Production Readiness. IEEE Big Data.',
    'Goldstein, M., & Uchida, S. (2016). A Comparative Evaluation of Unsupervised Anomaly Detection Algorithms for Multivariate Data. PLOS ONE, 11(4).',
])
refs('Cours', [
    'Cours « MLOps et déploiement des modèles d\'IA » et slides « Intro to MLOps », Master 2, Université de Djibouti, 2025-2026.',
    'Logiciels de Machine Learning et de Data Mining — Comparatif 2026.',
    'Révision Data Mining — examen corrigé ; TP Weka et Orange.',
])
refs('Dataset et Ressources en Ligne', [
    'Dal Pozzolo, A. (2018). Credit Card Fraud Detection Dataset. Kaggle.',
    'Documentation scikit-learn (Isolation Forest, One-Class SVM, LOF, Nystroem). scikit-learn.org.',
    'Documentation Django, Django REST Framework, FastAPI, Streamlit, Flutter.',
    'ONNX et skl2onnx. onnx.ai.',
    'Documentation Claude API (sorties structurées, prompt caching). docs.anthropic.com.',
])
refs('Ouvrages de Référence', [
    'Géron, A. (2019). Hands-On Machine Learning with Scikit-Learn, Keras & TensorFlow (2nd ed.). O\'Reilly Media.',
    'Huyen, C. (2022). Designing Machine Learning Systems. O\'Reilly Media.',
    'Aggarwal, C. C. (2017). Outlier Analysis (2nd ed.). Springer.',
    'Bishop, C. M. (2006). Pattern Recognition and Machine Learning. Springer.',
])

refs('Crédits Photographiques', [
    'Photos de la couverture et des pages de partie, recadrées et recolorées, sous licences Creative Commons : '
    'Djibouti-ville vue du ciel et Palais du Peuple (Skilla1st, CC BY-SA 4.0) ; lac Assal (Benlilkon93, CC BY-SA 4.0) ; '
    'lac Abbé (Rolf Cosar, CC BY 3.0) ; campement du lac Abbé (Andrinivo, CC BY-SA 4.0) ; '
    'place Ménélik (Francisco Anzola, CC BY 2.0).',
])

# ============================================================================
# TABLE DES MATIÈRES et LISTE DES FIGURES (insérées à leur place)
# ============================================================================
def index_line(slot, num, titre, page, size, is_part=False, retrait=0.0, before=0, after=1.5):
    """Ligne de sommaire : numéro violet, titre, points de conduite et page alignée à droite."""
    lp = spacing(slot.insert_paragraph_before(), before, after)
    lp.paragraph_format.left_indent = Cm(retrait)
    lp.paragraph_format.first_line_indent = Cm(-retrait)
    lp.paragraph_format.right_indent = Cm(0.9)
    if num and retrait:
        lp.paragraph_format.tab_stops.add_tab_stop(Cm(retrait))
    lp.paragraph_format.tab_stops.add_tab_stop(Cm(16), WD_TAB_ALIGNMENT.RIGHT,
                                               WD_TAB_LEADER.SPACES if is_part else WD_TAB_LEADER.DOTS)
    if num:
        write(lp, num + ('\t' if retrait else '  '), size, VIOLET, bold=True)
    write(lp, titre, size, NUIT if is_part else None, bold=is_part)
    write(lp, '\t' + page, size, VIOLET if is_part else GRIS, bold=is_part)


for (num, titre, is_part) in TOC:
    page = page_no(f'toc:{num} {titre}')
    if is_part:
        index_line(TOC_SLOT, num, titre, page, 11, True, before=6, after=2)
    else:
        index_line(TOC_SLOT, num, titre, page, 10.5, retrait=1.2 if num else 0.0)

for i, cap in enumerate(FIGURES, 1):
    index_line(FIG_SLOT, f'Figure {i}', cap, page_no(f'fig:{i}'), 10, retrait=1.9)

doc.save(OUTPUT)

# Index utilisé par build_rapport.py pour retrouver les numéros de page dans le PDF
index = {'toc': [[n, t, p] for (n, t, p) in TOC], 'figures': len(FIGURES)}
(PAGES.parent).mkdir(parents=True, exist_ok=True)
(PAGES.parent / 'index.json').write_text(json.dumps(index, ensure_ascii=False, indent=1), encoding='utf-8')
print(f'[DONE] Rapport généré : {OUTPUT}  ({len(FIGURES)} figures, {len(TOC)} entrées de sommaire)')
