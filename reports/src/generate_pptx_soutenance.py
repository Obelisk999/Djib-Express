"""Deck de soutenance Djib Express (MLOps) : contexte, démarche, données, EDA,
pipeline, industrialisation, produit (site + QR, console, Flutter).

Toutes les valeurs viennent des fichiers du projet (métriques, registre, EDA).
Animations d'entrée et transitions écrites en XML PowerPoint natif.

    python reports/src/soutenance_figures.py      # figures EDA + stats
    python reports/src/generate_pptx_soutenance.py
"""
from __future__ import annotations

import json
from pathlib import Path

from lxml import etree
from PIL import Image
from pptx import Presentation
from pptx.chart.data import CategoryChartData
from pptx.dml.color import RGBColor
from pptx.enum.chart import XL_CHART_TYPE, XL_LABEL_POSITION, XL_LEGEND_POSITION
from pptx.enum.shapes import MSO_CONNECTOR, MSO_SHAPE
from pptx.enum.text import MSO_ANCHOR, PP_ALIGN
from pptx.oxml.ns import qn
from pptx.util import Emu, Inches, Pt

ROOT = Path(__file__).resolve().parents[2]
AS = ROOT / "reports" / "assets" / "soutenance"
OUT = ROOT / "reports" / "Presentation_Soutenance_Djib_Express_MLOps.pptx"

# ------------------------------------------------------------------ données
K = json.loads((ROOT / "ml/reports/metrics_kaggle.json").read_text(encoding="utf-8"))
DJ = json.loads((ROOT / "ml/reports/metrics_djib.json").read_text(encoding="utf-8"))
EDA = json.loads((AS / "eda_stats.json").read_text(encoding="utf-8"))
REG = json.loads((ROOT / "ml/registry/registry.json").read_text(encoding="utf-8"))
EK, ED = EDA["kaggle"], EDA["djib"]

# ------------------------------------------------------------------ palette
def C(h):
    return RGBColor.from_string(h)

NIGHT, NIGHT2, DEEP = C("15123A"), C("221A5C"), C("2A0E7A")
VIOLET, VIOLET_L, LILAC = C("5B2BE0"), C("7B54F2"), C("A78BFA")
TURQ, TURQ_D, TURQ_L = C("19C3B1"), C("0E9F91"), C("2FD4C2")
CORAL, AMBER, ORANGE, GREEN = C("E5484D"), C("C97A06"), C("D97A0B"), C("0F9D63")
INK, BODY, MUTED = C("15123A"), C("4B4870"), C("7E7AA0")
TINT, TINT2, LINE, WHITE = C("F5F3FD"), C("EDEAF8"), C("E2DDF5"), C("FFFFFF")
TURQ_T, CORAL_T, AMBER_T = C("E3F7F4"), C("FDECEC"), C("FBF1E2")
H, B, BS = "Georgia", "Segoe UI", "Segoe UI Semibold"

PARTS = ["Contexte", "Démarche MLOps", "Données & EDA", "Pipeline & modèles", "Industrialisation", "Produit"]


def fr(n, d=0):
    s = f"{n:,.{d}f}".replace(",", "\u202f").replace(".", ",")
    return s


def sci(x):
    m, e = f"{x:.1e}".split("e")
    sup = str.maketrans("-0123456789", "⁻⁰¹²³⁴⁵⁶⁷⁸⁹")
    return m.replace(".", ",") + " × 10" + str(int(e)).translate(sup)


def pct(x, d=1):
    return fr(x * 100, d) + "\u00a0%"


# ------------------------------------------------------------------ briques
def text(c, x, y, w, h, parts, size=15, color=INK, font=B, align=PP_ALIGN.LEFT, anchor=MSO_ANCHOR.TOP,
         spacing=1.12, after=0):
    """parts : str | liste de paragraphes ; paragraphe = str | liste de (texte, {font,size,color})."""
    tb = c.shapes.add_textbox(Inches(x), Inches(y), Inches(w), Inches(h))
    tf = tb.text_frame
    tf.word_wrap = True
    tf.margin_left = tf.margin_right = tf.margin_top = tf.margin_bottom = 0
    tf.vertical_anchor = anchor
    paras = parts if isinstance(parts, list) else [parts]
    for i, para in enumerate(paras):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.alignment = align
        p.line_spacing = spacing
        if after:
            p.space_after = Pt(after)
        runs = para if isinstance(para, list) else [(para, {})]
        for t, o in runs:
            r = p.add_run()
            r.text = t.replace(" %", "\u00a0%").replace(" :", "\u00a0:").replace(" ?", "\u00a0?")
            f = r.font
            f.name = o.get("font", font)
            f.size = Pt(o.get("size", size))
            f.bold = o.get("bold", False)
            f.italic = o.get("italic", False)
            f.color.rgb = o.get("color", color)
    return tb


def _alpha(fill_el, alpha):
    clr = fill_el.find(qn("a:srgbClr"))
    a = etree.SubElement(clr, qn("a:alpha"))
    a.set("val", str(int(alpha * 1000)))


def box(c, x, y, w, h, fill=TINT, line=None, radius=0.12, shape=MSO_SHAPE.ROUNDED_RECTANGLE, alpha=None,
        lw=1.0, shadow=False):
    s = c.shapes.add_shape(shape, Inches(x), Inches(y), Inches(w), Inches(h))
    if shape == MSO_SHAPE.ROUNDED_RECTANGLE:
        s.adjustments[0] = radius
    if fill is None:
        s.fill.background()
    else:
        s.fill.solid()
        s.fill.fore_color.rgb = fill
        if alpha is not None:
            _alpha(s._element.spPr.find(qn("a:solidFill")), alpha)
    if line is None:
        s.line.fill.background()
    else:
        s.line.color.rgb = line
        s.line.width = Pt(lw)
    if shadow:
        add_shadow(s)
    else:
        s.shadow.inherit = False
    s.text_frame.text = ""
    return s


def add_shadow(s, blur=16, dist=3, alpha=14):
    spPr = s._element.spPr
    for old in spPr.findall(qn("a:effectLst")):
        spPr.remove(old)
    eff = etree.SubElement(spPr, qn("a:effectLst"))
    sh = etree.SubElement(eff, qn("a:outerShdw"), blurRad=str(Pt(blur)), dist=str(Pt(dist)), dir="5400000",
                          algn="t", rotWithShape="0")
    clr = etree.SubElement(sh, qn("a:srgbClr"), val="2A0E7A")
    etree.SubElement(clr, qn("a:alpha"), val=str(alpha * 1000))


def label_in(s, parts, size=13, color=INK, font=B, align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE, margin=0.08):
    tf = s.text_frame
    tf.word_wrap = True
    tf.margin_left = tf.margin_right = Inches(margin)
    tf.margin_top = tf.margin_bottom = Inches(0.03)
    tf.vertical_anchor = anchor
    paras = parts if isinstance(parts, list) else [parts]
    for i, para in enumerate(paras):
        p = tf.paragraphs[0] if i == 0 else tf.add_paragraph()
        p.alignment = align
        runs = para if isinstance(para, list) else [(para, {})]
        for t, o in runs:
            r = p.add_run()
            r.text = t.replace(" %", "\u00a0%")
            r.font.name = o.get("font", font)
            r.font.size = Pt(o.get("size", size))
            r.font.bold = o.get("bold", False)
            r.font.color.rgb = o.get("color", color)
    return s


def grad(c, x, y, w, h, stops, ang=0):
    """Rectangle en dégradé ; stops = [(pos 0-100, 'hex', alpha 0-100)]."""
    s = c.shapes.add_shape(MSO_SHAPE.RECTANGLE, Inches(x), Inches(y), Inches(w), Inches(h))
    s.line.fill.background()
    s.shadow.inherit = False
    spPr = s._element.spPr
    for tag in ("a:solidFill", "a:noFill", "a:gradFill"):
        for el in spPr.findall(qn(tag)):
            spPr.remove(el)
    g = etree.Element(qn("a:gradFill"), rotWithShape="1")
    gs = etree.SubElement(g, qn("a:gsLst"))
    for pos, hx, al in stops:
        e = etree.SubElement(gs, qn("a:gs"), pos=str(pos * 1000))
        clr = etree.SubElement(e, qn("a:srgbClr"), val=hx)
        etree.SubElement(clr, qn("a:alpha"), val=str(al * 1000))
    etree.SubElement(g, qn("a:lin"), ang=str(ang * 60000), scaled="0")
    spPr.insert(list(spPr).index(spPr.find(qn("a:prstGeom"))) + 1, g)
    return s


def picture(c, path, x, y, w, h, mode="fit", radius=None, border=None):
    """mode fit : contenu dans la boîte ; cover : remplit la boîte (recadrage centré)."""
    iw, ih = Image.open(path).size
    if mode == "fit":
        r = min(w / iw, h / ih)
        pw, ph = iw * r, ih * r
        pic = c.shapes.add_picture(str(path), Inches(x + (w - pw) / 2), Inches(y + (h - ph) / 2), Inches(pw), Inches(ph))
    else:
        pic = c.shapes.add_picture(str(path), Inches(x), Inches(y), Inches(w), Inches(h))
        box_r, img_r = w / h, iw / ih
        if img_r > box_r:
            cut = (1 - box_r / img_r) / 2
            pic.crop_left = pic.crop_right = cut
        else:
            cut = (1 - img_r / box_r) / 2
            pic.crop_top = pic.crop_bottom = cut
    if radius:
        geom = pic._element.spPr.find(qn("a:prstGeom"))
        geom.set("prst", "roundRect")
        av = geom.find(qn("a:avLst"))
        if av is None:
            av = etree.SubElement(geom, qn("a:avLst"))
        etree.SubElement(av, qn("a:gd"), name="adj", fmla=f"val {int(radius * 100000)}")
    if border:
        pic.line.color.rgb = border
        pic.line.width = Pt(1)
    return pic


def arrow(c, x1, y1, x2, y2, color=MUTED, width=1.75, dash=False, head=True):
    ln_ = c.shapes.add_connector(MSO_CONNECTOR.STRAIGHT, Inches(x1), Inches(y1), Inches(x2), Inches(y2))
    ln_.line.color.rgb = color
    ln_.line.width = Pt(width)
    ln = ln_.line._get_or_add_ln()
    if dash:
        etree.SubElement(ln, qn("a:prstDash"), val="dash")
    if head:
        etree.SubElement(ln, qn("a:tailEnd"), type="triangle", w="med", len="med")
    return ln_


ICON_STYLES = {  # fond, glyphe
    "tint": ("EFEAFD", "5B2BE0"), "violet": ("5B2BE0", "FFFFFF"), "turq": ("0E9F91", "FFFFFF"),
    "coral": ("E5484D", "FFFFFF"), "amber": ("C97A06", "FFFFFF"), "green": ("0F9D63", "FFFFFF"),
    "night": ("2E2670", "2FD4C2"), "glass": ("FFFFFF", "5B2BE0"), "turqt": ("E3F7F4", "0E9F91"),
    "coralt": ("FDECEC", "E5484D"), "ambert": ("FBF1E2", "C97A06"),
}


def icon_png(name, style):
    out = AS / "icons_c" / f"{name}_{style}.png"
    if out.exists():
        return out
    out.parent.mkdir(exist_ok=True)
    bg, fg = ICON_STYLES[style]
    S = 256
    img = Image.new("RGBA", (S, S), (0, 0, 0, 0))
    from PIL import ImageDraw
    ImageDraw.Draw(img).ellipse((0, 0, S - 1, S - 1), fill="#" + bg)
    g = Image.open(AS / "icons" / f"i_{name}.png").convert("RGBA").resize((int(S * .56),) * 2, Image.LANCZOS)
    mask = g.split()[3]
    col = Image.new("RGBA", g.size, "#" + fg)
    off = (S - g.width) // 2
    img.paste(col, (off, off), mask)
    img.save(out)
    return out


def icon(c, name, x, y, d=0.6, style="tint"):
    return c.shapes.add_picture(str(icon_png(name, style)), Inches(x), Inches(y), Inches(d), Inches(d))


def group(s):
    return s.shapes.add_group_shape()


def chip(c, x, y, label, fill=TINT2, color=VIOLET, size=11.5, h=0.32, font=BS):
    w = 0.4 + 0.088 * len(label) * size / 11
    s = box(c, x, y, w, h, fill=fill, radius=0.5)
    label_in(s, [[(label, {"font": font, "size": size, "color": color})]], margin=0.1)
    s.text_frame.word_wrap = False
    return s


# ------------------------------------------------------------------ animations et transitions
class Anim:
    """Séquence d'entrées jouée automatiquement à l'arrivée sur la slide."""

    def __init__(self):
        self.groups = []

    def add(self, shape, eff="fade", dur=500, gap=None):
        self.groups.append({"items": [(shape, eff, dur)], "gap": gap})
        return shape

    def with_(self, shape, eff="fade", dur=500):
        if not self.groups:
            return self.add(shape, eff, dur)
        self.groups[-1]["items"].append((shape, eff, dur))
        return shape


def _timing_xml(groups):
    nid = iter(range(4, 10000))
    pv = 'xmlns:p="http://schemas.openxmlformats.org/presentationml/2006/main"'

    def anim(spid, attr, frm, to, dur):
        return (f'<p:anim calcmode="lin" valueType="num"><p:cBhvr additive="base"><p:cTn id="{next(nid)}" dur="{dur}" fill="hold"/>'
                f'<p:tgtEl><p:spTgt spid="{spid}"/></p:tgtEl><p:attrNameLst><p:attrName>{attr}</p:attrName></p:attrNameLst></p:cBhvr>'
                f'<p:tavLst><p:tav tm="0"><p:val><p:strVal val="{frm}"/></p:val></p:tav><p:tav tm="100000"><p:val><p:strVal val="{to}"/></p:val></p:tav></p:tavLst></p:anim>')

    def fade(spid, dur, flt="fade"):
        return (f'<p:animEffect transition="in" filter="{flt}"><p:cBhvr><p:cTn id="{next(nid)}" dur="{dur}"/>'
                f'<p:tgtEl><p:spTgt spid="{spid}"/></p:tgtEl></p:cBhvr></p:animEffect>')

    presets = {"fade": (10, 0), "rise": (42, 0), "zoom": (53, 16), "wipe_l": (22, 8), "wipe_u": (22, 4),
               "fly_l": (2, 8), "fly_b": (2, 4), "fly_r": (2, 2)}
    inner, t = [], 0
    for g in groups:
        effs = []
        for i, (spid, eff, dur) in enumerate(g["items"]):
            pid, sub = presets[eff]
            node = "afterEffect" if i == 0 else "withEffect"
            head = (f'<p:par><p:cTn id="{next(nid)}" presetID="{pid}" presetClass="entr" presetSubtype="{sub}" fill="hold" '
                    f'grpId="0" nodeType="{node}"><p:stCondLst><p:cond delay="0"/></p:stCondLst><p:childTnLst>')
            st = (f'<p:set><p:cBhvr><p:cTn id="{next(nid)}" dur="1" fill="hold"><p:stCondLst><p:cond delay="0"/></p:stCondLst></p:cTn>'
                  f'<p:tgtEl><p:spTgt spid="{spid}"/></p:tgtEl><p:attrNameLst><p:attrName>style.visibility</p:attrName></p:attrNameLst>'
                  f'</p:cBhvr><p:to><p:strVal val="visible"/></p:to></p:set>')
            if eff == "fade":
                body = fade(spid, dur)
            elif eff == "rise":
                body = fade(spid, dur) + anim(spid, "ppt_x", "#ppt_x", "#ppt_x", dur) + anim(spid, "ppt_y", "#ppt_y+.08", "#ppt_y", dur)
            elif eff == "zoom":
                body = anim(spid, "ppt_w", "0", "#ppt_w", dur) + anim(spid, "ppt_h", "0", "#ppt_h", dur) + fade(spid, dur)
            elif eff == "wipe_l":
                body = fade(spid, dur, "wipe(left)")
            elif eff == "wipe_u":
                body = fade(spid, dur, "wipe(down)")
            elif eff == "fly_l":
                body = anim(spid, "ppt_x", "0-#ppt_w/2", "#ppt_x", dur) + anim(spid, "ppt_y", "#ppt_y", "#ppt_y", dur)
            elif eff == "fly_r":
                body = anim(spid, "ppt_x", "1+#ppt_w/2", "#ppt_x", dur) + anim(spid, "ppt_y", "#ppt_y", "#ppt_y", dur)
            else:  # fly_b
                body = anim(spid, "ppt_x", "#ppt_x", "#ppt_x", dur) + anim(spid, "ppt_y", "1+#ppt_h/2", "#ppt_y", dur)
            effs.append(head + st + body + "</p:childTnLst></p:cTn></p:par>")
        inner.append(f'<p:par><p:cTn id="{next(nid)}" fill="hold"><p:stCondLst><p:cond delay="{t}"/></p:stCondLst>'
                     f'<p:childTnLst>{"".join(effs)}</p:childTnLst></p:cTn></p:par>')
        t += g["gap"] if g["gap"] is not None else 280
    return pv, "".join(inner)


def finish(slide, a: Anim | None, transition="fade"):
    el = slide._element
    trans = {
        "fade": '<p:transition xmlns:p="http://schemas.openxmlformats.org/presentationml/2006/main" spd="med"><p:fade/></p:transition>',
        "push": '<p:transition xmlns:p="http://schemas.openxmlformats.org/presentationml/2006/main" spd="slow"><p:push dir="u"/></p:transition>',
        "prism": ('<mc:AlternateContent xmlns:mc="http://schemas.openxmlformats.org/markup-compatibility/2006">'
                  '<mc:Choice xmlns:p14="http://schemas.microsoft.com/office/powerpoint/2010/main" Requires="p14">'
                  '<p:transition xmlns:p="http://schemas.openxmlformats.org/presentationml/2006/main" spd="slow" p14:dur="1400">'
                  '<p14:prism isContent="1"/></p:transition></mc:Choice><mc:Fallback>'
                  '<p:transition xmlns:p="http://schemas.openxmlformats.org/presentationml/2006/main" spd="slow"><p:push dir="u"/></p:transition>'
                  '</mc:Fallback></mc:AlternateContent>'),
    }[transition]
    el.append(etree.fromstring(trans))
    if a and a.groups:
        groups, bld = [], []
        for g in a.groups:
            items = []
            for shp, eff, dur in g["items"]:
                items.append((shp.shape_id, eff, dur))
                if shp._element.tag == qn("p:sp"):
                    bld.append(shp.shape_id)
            groups.append({"items": items, "gap": g["gap"]})
        pv, inner = _timing_xml(groups)
        bl = "".join(f'<p:bldP spid="{i}" grpId="0" animBg="1"/>' for i in dict.fromkeys(bld))
        xml = (f'<p:timing {pv}><p:tnLst><p:par><p:cTn id="1" dur="indefinite" restart="never" nodeType="tmRoot"><p:childTnLst>'
               f'<p:seq concurrent="1" nextAc="seek"><p:cTn id="2" dur="indefinite" nodeType="mainSeq"><p:childTnLst>'
               f'<p:par><p:cTn id="3" fill="hold"><p:stCondLst><p:cond delay="indefinite"/><p:cond evt="onBegin" delay="0"><p:tn val="2"/></p:cond>'
               f'</p:stCondLst><p:childTnLst>{inner}</p:childTnLst></p:cTn></p:par></p:childTnLst></p:cTn>'
               f'<p:prevCondLst><p:cond evt="onPrev" delay="0"><p:tgtEl><p:sldTgt/></p:tgtEl></p:cond></p:prevCondLst>'
               f'<p:nextCondLst><p:cond evt="onNext" delay="0"><p:tgtEl><p:sldTgt/></p:tgtEl></p:cond></p:nextCondLst></p:seq>'
               f'</p:childTnLst></p:cTn></p:par></p:tnLst>' + (f"<p:bldLst>{bl}</p:bldLst>" if bl else "") + "</p:timing>")
        el.append(etree.fromstring(xml))


# ------------------------------------------------------------------ cadres de slide
prs = Presentation()
prs.slide_width, prs.slide_height = Inches(13.333), Inches(7.5)
BLANK = prs.slide_layouts[6]
N = [0]


def new(dark=False):
    s = prs.slides.add_slide(BLANK)
    s.background.fill.solid()
    s.background.fill.fore_color.rgb = NIGHT if dark else WHITE
    N[0] += 1
    return s


def frame(part, title, lead=None, notes=""):
    s = new()
    a = Anim()
    chip(s, 0.6, 0.42, f"{part + 1} · {PARTS[part]}")
    t = text(s, 0.6, 0.82, 12.1, 0.7, title, size=29, font=H, color=NIGHT)
    if lead:
        text(s, 0.6, 1.5, 11.6, 0.5, lead, size=15, color=BODY)
    for i in range(len(PARTS)):
        box(s, 0.6 + i * 0.34, 7.05, 0.26, 0.07, fill=VIOLET if i == part else LINE, radius=0.5)
    text(s, 2.75, 6.97, 6, 0.25, "Djib Express · Soutenance MLOps", size=10, color=MUTED)
    text(s, 11.9, 6.97, 0.85, 0.25, str(N[0]), size=10, color=MUTED, align=PP_ALIGN.RIGHT)
    s.notes_slide.notes_text_frame.text = notes
    a.add(t, "fade", 400, gap=200)
    return s, a


def divider(part, title, sub, photo, notes):
    s = new(dark=True)
    a = Anim()
    picture(s, AS / "photos" / photo, 0, 0, 13.333, 7.5, mode="cover")
    grad(s, 0, 0, 13.333, 7.5, [(0, "15123A", 96), (55, "1E1650", 86), (100, "2A0E7A", 35)], ang=0)
    num = text(s, 0.9, 1.55, 4, 1.6, f"0{part + 1}", size=96, font=H, color=TURQ_L)
    tt = text(s, 0.9, 3.2, 8.5, 1.4, title, size=44, font=H, color=WHITE)
    st = text(s, 0.9, 4.55, 7.2, 1.2, sub, size=17, color=C("D9D3F5"))
    dots = group(s)
    for i in range(len(PARTS)):
        box(dots, 0.9 + i * 0.5, 6.45, 0.38, 0.08, fill=TURQ_L if i == part else C("4A4280"), radius=0.5)
    a.add(num, "zoom", 600)
    a.add(tt, "rise", 600, gap=250)
    a.add(st, "fade", 600)
    a.with_(dots, "wipe_l", 600)
    s.notes_slide.notes_text_frame.text = notes
    finish(s, a, "prism")
    return s


def card(c, x, y, w, h, title, body, ic=None, style="tint", fill=WHITE, line=LINE, tsize=15.5, bsize=12.5, shadow=True):
    g = group(c)
    box(g, x, y, w, h, fill=fill, line=line, radius=0.08, shadow=shadow)
    tx = x + 0.25
    if ic:
        icon(g, ic, x + 0.25, y + 0.25, 0.55, style)
        ty = y + 0.95
    else:
        ty = y + 0.25
    text(g, tx, ty, w - 0.5, 0.4, title, size=tsize, font=BS, color=INK)
    text(g, tx, ty + 0.42, w - 0.5, h - (ty - y) - 0.5, body, size=bsize, color=BODY, spacing=1.15)
    return g


def stat(c, x, y, w, value, label, color=VIOLET, vsize=30, lsize=12, h=1.2, fill=TINT, vfont=H):
    g = group(c)
    box(g, x, y, w, h, fill=fill, radius=0.1)
    text(g, x + 0.22, y + 0.14, w - 0.44, 0.6, value, size=vsize, color=color, font=vfont)
    text(g, x + 0.22, y + 0.16 + vsize / 72 + 0.1, w - 0.44, h - 0.5, label, size=lsize, color=BODY)
    return g


def node(c, x, y, w, h, title, sub=None, fill=WHITE, line=LINE, tcolor=INK, scolor=BODY, ic=None, style="tint",
         tsize=13.5, ssize=11, shadow=True, radius=0.14):
    g = group(c)
    box(g, x, y, w, h, fill=fill, line=line, radius=radius, shadow=shadow)
    ix = 0
    if ic:
        d = min(0.5, h - 0.24)
        icon(g, ic, x + 0.14, y + (h - d) / 2, d, style)
        ix = d + 0.12
    paras = [[(title, {"font": BS, "size": tsize, "color": tcolor})]]
    if sub:
        paras.append([(sub, {"size": ssize, "color": scolor})])
    text(g, x + 0.14 + ix, y + 0.06, w - 0.28 - ix, h - 0.12, paras, anchor=MSO_ANCHOR.MIDDLE, spacing=1.05)
    return g


def browser(c, path, x, y, w, url="djib-express.onrender.com"):
    """Capture dans un cadre de navigateur ; renvoie un groupe."""
    iw, ih = Image.open(path).size
    h = w * ih / iw
    g = group(c)
    box(g, x, y, w, h + 0.32, fill=WHITE, line=LINE, radius=0.035, shadow=True)
    for i, col in enumerate(("FF5F57", "FEBC2E", "28C840")):
        box(g, x + 0.14 + i * 0.17, y + 0.11, 0.1, 0.1, fill=C(col), shape=MSO_SHAPE.OVAL)
    bar = box(g, x + 0.75, y + 0.07, min(3.2, w - 1.0), 0.19, fill=TINT2, radius=0.5)
    label_in(bar, [[(url, {"size": 8, "color": MUTED})]], margin=0.05)
    picture(g, path, x + 0.02, y + 0.31, w - 0.04, h - 0.02, mode="cover")
    return g


def style_chart(ch, size=11):
    ch.font.name = B
    ch.font.size = Pt(size)
    ch.font.color.rgb = BODY


def bar_chart(s, x, y, w, h, cats, series, horizontal=True, fmt="0.00", legend=False, gap=60, overlap=0,
              point_colors=None, label_size=11, vmax=None, cat_size=11.5, labels=True):
    cd = CategoryChartData()
    cd.categories = cats
    for name, vals, _ in series:
        cd.add_series(name, vals)
    kind = XL_CHART_TYPE.BAR_CLUSTERED if horizontal else XL_CHART_TYPE.COLUMN_CLUSTERED
    gf = s.shapes.add_chart(kind, Inches(x), Inches(y), Inches(w), Inches(h), cd)
    ch = gf.chart
    style_chart(ch)
    ch.has_title = False
    plot = ch.plots[0]
    plot.gap_width = gap
    plot.overlap = overlap
    plot.vary_by_categories = False
    for (name, vals, col), ser in zip(series, plot.series):
        ser.format.fill.solid()
        ser.format.fill.fore_color.rgb = col
        ser.format.line.color.rgb = WHITE
        ser.format.line.width = Pt(1.5)
        if labels:
            ser.data_labels.show_value = True
            ser.data_labels.number_format = fmt
            ser.data_labels.number_format_is_linked = False
            ser.data_labels.font.size = Pt(label_size)
            ser.data_labels.font.color.rgb = INK
            ser.data_labels.position = XL_LABEL_POSITION.OUTSIDE_END
    if point_colors:
        for i, col in enumerate(point_colors):
            pt = plot.series[0].points[i]
            pt.format.fill.solid()
            pt.format.fill.fore_color.rgb = col
    va, ca = ch.value_axis, ch.category_axis
    va.visible = False
    va.has_major_gridlines = False
    va.minimum_scale = 0
    if vmax:
        va.maximum_scale = vmax
    ca.format.line.color.rgb = LINE
    ca.tick_labels.font.size = Pt(cat_size)
    ca.tick_labels.font.color.rgb = INK
    ca.has_major_gridlines = False
    if horizontal:
        ca.reverse_order = True
    ch.has_legend = legend
    if legend:
        ch.legend.position = XL_LEGEND_POSITION.TOP
        ch.legend.include_in_layout = False
        ch.legend.font.size = Pt(12)
        ch.legend.font.color.rgb = INK
    return gf


def donut(s, x, y, w, h, cats, vals, colors, hole=68):
    cd = CategoryChartData()
    cd.categories = cats
    cd.add_series("s", vals)
    gf = s.shapes.add_chart(XL_CHART_TYPE.DOUGHNUT, Inches(x), Inches(y), Inches(w), Inches(h), cd)
    ch = gf.chart
    style_chart(ch)
    ch.has_legend = False
    ch.has_title = False
    ser = ch.plots[0].series[0]
    for i, col in enumerate(colors):
        pt = ser.points[i]
        pt.format.fill.solid()
        pt.format.fill.fore_color.rgb = col
        pt.format.line.color.rgb = WHITE
        pt.format.line.width = Pt(2)
    dn = ch._chartSpace.find(".//" + qn("c:doughnutChart"))
    hs = dn.find(qn("c:holeSize"))
    if hs is None:
        hs = etree.SubElement(dn, qn("c:holeSize"))
    hs.set("val", str(hole))
    return gf


def legend_row(c, x, y, items, size=12):
    g = group(c)
    cx = x
    for lab, col in items:
        box(g, cx, y + 0.05, 0.16, 0.16, fill=col, radius=0.25)
        w = 0.32 + 0.085 * len(lab) * size / 12
        text(g, cx + 0.24, y, w, 0.3, lab, size=size, color=INK)
        cx += w + 0.3
    return g


# ================================================================== SLIDES (15)
import math

km, kb = K["models"], K["models"]["if"]["budgets"]["0.002"]
dc = DJ["comparison"]
reg_djib = REG["models"].get("djib-behavior", {}).get("versions", [])
reg_kag = REG["models"].get("kaggle-isoforest", {}).get("versions", [])
names = ED["scenario_names"]
v = K["variability"]
vb = DJ["variability"]

# ---------------------------------------------------------------- 1. Titre
s = new(dark=True)
a = Anim()
ph = picture(s, AS / "photos" / "aerial.jpg", 5.6, 0, 7.733, 7.5, mode="cover")
grad(s, 5.6, 0, 7.733, 7.5, [(0, "15123A", 100), (45, "15123A", 55), (100, "2A0E7A", 20)], ang=0)
logo = s.shapes.add_picture(str(ROOT / "mobile/assets/images/logo_mark.png"), Inches(0.8), Inches(0.75), Inches(0.62), Inches(0.62))
brand = text(s, 1.55, 0.83, 4, 0.5, [[("Djib ", {"font": H, "size": 24, "color": WHITE}), ("Express", {"font": H, "size": 24, "color": TURQ_L})]])
kick = chip(s, 0.8, 1.95, "Projet 5 · Déploiement des modèles d'IA · Master 2", fill=C("2E2670"), color=TURQ_L, size=11.5)
t1 = text(s, 0.8, 2.45, 6.6, 2.2, "Arrêter la fraude au mobile money avant le débit", size=36, font=H, color=WHITE, spacing=1.02)
t2 = text(s, 0.8, 4.55, 5.9, 0.9, "Une chaîne MLOps complète, des données brutes jusqu'à une application de transfert d'argent en ligne.",
          size=16, color=C("D9D3F5"))
au = text(s, 0.8, 5.65, 6, 1.1, [[("Kenedid Yacin Boulaleh  ·  Abdoulrazak Houssein Mahamoud", {"font": BS, "size": 14, "color": WHITE})],
                                  [("Encadrement : Pr. Mephu", {"size": 13, "color": C("B9B2E0")})]], spacing=1.3)
phone = picture(s, AS / "flutter" / "flutter_ph2.png", 8.9, 0.75, 2.85, 6.2)
a.add(ph, "fade", 900, gap=150)
a.add(logo, "zoom", 500)
a.with_(brand, "fade", 500)
a.add(kick, "fade", 400)
a.add(t1, "rise", 700, gap=350)
a.add(t2, "fade", 500)
a.add(phone, "fly_b", 900, gap=400)
a.add(au, "fade", 600)
s.notes_slide.notes_text_frame.text = (
    "Bonjour. Nous sommes Kenedid et Abdoulrazak ; notre projet, encadré par le Pr Mephu, s'appelle Djib Express. "
    "C'est une application de transfert d'argent pour Djibouti dans laquelle chaque opération est contrôlée AVANT que l'argent ne parte. "
    "Le sujet du cours est le MLOps : nous montrons donc moins « un modèle » qu'une chaîne complète et reproductible, "
    "des données jusqu'au service en production. Plan en quinze slides : contexte, solution, démarche MLOps, données et EDA, pipeline et modèles, industrialisation, produit, limites.")
finish(s, a, "fade")

# ---------------------------------------------------------------- 2. Contexte & problème
s, a = frame(0, "L'argent circule par le téléphone, la fraude aussi",
             notes=("Le contexte : à Djibouti, une grande partie des paiements du quotidien passe par des wallets mobiles comme Waafi, D-Money, CAC Pay ou Saba. "
                    "Djib Express est une plateforme de transfert entre comptes, reliée à ces wallets. Trois propriétés du métier rendent la fraude dangereuse : "
                    "c'est instantané, difficile à annuler, et le volume interdit de tout vérifier à la main. "
                    "Au centre, les six grandes familles de fraude que nous ciblons. À droite, le dilemme : laisser passer une fraude fait perdre de l'argent, bloquer un client honnête lui fait perdre confiance. "
                    "En bas, l'étape 1 du cours : un besoin testable, avec des critères chiffrés. Nous ne citons pas de chiffres de marché, faute de source officielle."))
ph = picture(s, AS / "photos" / "street.jpg", 0.6, 1.75, 4.2, 2.3, mode="cover", radius=0.06)
a.add(ph, "fade", 600)
wl = group(s)
for i, w_ in enumerate(["waafi", "dmoney", "cac", "saba"]):
    png = AS / "photos" / f"wallet_{w_}.png"
    if not png.exists():
        Image.open(ROOT / "backend/static/images" / f"wallet_{w_}.webp").convert("RGBA").save(png)
    box(wl, 0.75 + i * 1.0, 3.62, 0.88, 0.58, fill=WHITE, radius=0.2, shadow=True)
    picture(wl, png, 0.8 + i * 1.0, 3.66, 0.78, 0.5)
a.add(wl, "rise", 450)
for i, (ic, tt_, bd) in enumerate([("bolt", "Instantané", "l'argent part en secondes : décider avant le débit"),
                                    ("history_toggle_off", "Difficile à annuler", "parti chez un complice, il est rarement récupéré"),
                                    ("groups", "Volume", "des milliers d'opérations : pas de relecture humaine")]):
    g = group(s)
    icon(g, ic, 0.6, 4.42 + i * 0.62, 0.46, "violet" if i == 0 else "tint")
    text(g, 1.18, 4.42 + i * 0.62, 3.65, 0.6, [[(tt_ + " : ", {"font": BS, "size": 12}), (bd, {"size": 11.5, "color": BODY})]], spacing=1.05)
    a.add(g, "fly_l", 400, gap=130)
types_ = [("person_off", "Prise de compte", "mot de passe volé, compte vidé"), ("sim_card", "SIM swap", "numéro transféré sur une autre SIM"),
          ("hub", "Comptes mules", "collecte puis transit des fonds"), ("call_split", "Smurfing", "montant découpé sous les seuils"),
          ("handshake", "Arnaque (APP)", "la victime envoie elle-même"), ("smart_toy", "Robots", "rafales d'opérations la nuit")]
for i, (ic, tt_, bd) in enumerate(types_):
    x = 5.05 + (i % 2) * 2.02
    y = 1.75 + (i // 2) * 1.47
    g = group(s)
    box(g, x, y, 1.9, 1.35, fill=WHITE, line=LINE, radius=0.1, shadow=True)
    icon(g, ic, x + 0.15, y + 0.15, 0.45, "coralt")
    text(g, x + 0.15, y + 0.66, 1.65, 0.3, tt_, size=12, font=BS)
    text(g, x + 0.15, y + 0.93, 1.68, 0.42, bd, size=9.5, color=BODY, spacing=1.0)
    a.add(g, "zoom", 380, gap=120)
pn = group(s)
box(pn, 9.25, 1.75, 3.48, 4.32, fill=NIGHT, radius=0.06)
text(pn, 9.5, 1.95, 2.4, 0.45, "Le dilemme", size=19, font=H, color=WHITE)
icon(pn, "balance", 11.95, 1.9, 0.55, "night")
box(pn, 9.5, 2.65, 2.98, 1.25, fill=C("3A1E2A"), radius=0.1)
text(pn, 9.65, 2.75, 2.7, 1.1, [[("Fraude manquée", {"font": BS, "size": 13.5, "color": C("FF8A8E")})],
                                 [("l'argent est perdu, souvent sans recours", {"size": 11.5, "color": C("F2D7D8")})]], spacing=1.15)
box(pn, 9.5, 4.02, 2.98, 1.25, fill=C("2E2670"), radius=0.1)
text(pn, 9.65, 4.12, 2.7, 1.1, [[("Client honnête bloqué", {"font": BS, "size": 13.5, "color": LILAC})],
                                 [("il perd confiance et quitte le service", {"size": 11.5, "color": C("D9D3F5")})]], spacing=1.15)
text(pn, 9.5, 5.4, 3.0, 0.6, "→ un budget d'alertes : peu d'alertes, mais les bonnes", size=11.5, color=TURQ_L, font=BS)
a.add(pn, "fly_r", 600, gap=250)
bd_ = group(s)
box(bd_, 0.6, 6.25, 12.13, 0.55, fill=TINT, radius=0.25)
text(bd_, 0.85, 6.3, 11.7, 0.45, [[("Besoin testable (étape 1 du cours) : ", {"font": BS, "size": 12, "color": VIOLET}),
                                   ("PR-AUC et rappel à budget d'alertes fixé · moins de 1 % de clients légitimes retenus · décision rendue avant le débit",
                                    {"size": 12, "color": INK})]], anchor=MSO_ANCHOR.MIDDLE)
a.add(bd_, "wipe_l", 600)
finish(s, a)

# ---------------------------------------------------------------- 3. Solution : décision avant le débit + gel
s, a = frame(0, "Notre solution : décider avant que l'argent ne parte",
             notes=("Voici la solution en une image. Le client demande un transfert ; le moteur de sécurité calcule un score entre 0 et 1 AVANT le débit, "
                    "en combinant 21 règles métier lisibles et un modèle comportemental. En dessous de 0,5 l'opération passe ; entre 0,5 et 0,7 elle passe mais sera revue ; "
                    "entre 0,7 et 0,9 les fonds sont réservés et l'analyste décide ; au-delà de 0,9 elle est refusée. "
                    "Si l'analyste confirme une fraude, c'est la sécurité maximale : les fonds retenus sont saisis, le solde est immobilisé, le compte est gelé, il ne peut plus ni envoyer ni recevoir, "
                    "et le bénéficiaire est surveillé. Les décisions des analystes deviennent des étiquettes qui alimentent le réentraînement : c'est la boucle MLOps. "
                    "Le client, lui, ne voit jamais les mots fraude ou score : seulement un vocabulaire de sécurité."))
st0 = node(s, 0.6, 3.3, 2.1, 1.0, "Transfert demandé", "site ou application", ic="payments", style="tint", tsize=12.5, ssize=10.5)
a.add(st0, "fly_l", 450)
sc_ = group(s)
arrow(sc_, 2.72, 3.8, 3.05, 3.8, color=VIOLET, width=2.25)
o = box(sc_, 3.1, 3.15, 1.35, 1.3, fill=NIGHT, shape=MSO_SHAPE.OVAL)
label_in(o, [[("Score", {"font": BS, "size": 13, "color": TURQ_L})], [("règles + modèle", {"size": 9.5, "color": WHITE})]])
a.add(sc_, "zoom", 450, gap=200)
brs = [(1.75, "< 0,5", "Passe", "débit immédiat", GREEN), (2.85, "0,5–0,7", "Passe + revue", "contrôle a posteriori", C("2F6FED")),
       (3.95, "0,7–0,9", "Retenue", "fonds réservés", AMBER), (5.05, "≥ 0,9", "Bloquée", "opération refusée", CORAL)]
for y, rg_, tt_, sb, col in brs:
    g = group(s)
    arrow(g, 4.47, 3.8, 5.05, y + 0.4, color=col, width=2)
    box(g, 5.1, y, 2.75, 0.8, fill=WHITE, line=col, radius=0.18, lw=1.75, shadow=True)
    b_ = box(g, 5.22, y + 0.18, 0.85, 0.44, fill=col, radius=0.4)
    label_in(b_, [[(rg_, {"font": BS, "size": 9.5, "color": WHITE})]], margin=0.01)
    text(g, 6.17, y + 0.1, 1.65, 0.65, [[(tt_, {"font": BS, "size": 12})], [(sb, {"size": 9.5, "color": BODY})]], spacing=1.05)
    a.add(g, "wipe_l", 350, gap=140)
an = group(s)
arrow(an, 7.88, 4.35, 8.3, 4.35, color=AMBER, width=2.25)
box(an, 8.35, 3.75, 1.75, 1.2, fill=TINT, radius=0.12)
icon(an, "admin_panel_settings", 8.95, 3.83, 0.5, "violet")
text(an, 8.42, 4.35, 1.6, 0.55, "L'analyste enquête", size=11, font=BS, align=PP_ALIGN.CENTER)
a.add(an, "zoom", 450, gap=250)
ok_ = group(s)
arrow(ok_, 9.25, 3.73, 9.25, 2.95, color=GREEN, width=2)
box(ok_, 8.35, 1.75, 4.38, 1.15, fill=C("E7F6EF"), radius=0.12)
icon(ok_, "check_circle", 8.55, 2.02, 0.6, "green")
text(ok_, 9.3, 1.87, 3.3, 0.95, [[("Légitime", {"font": BS, "size": 13.5, "color": GREEN})], [("le transfert repart automatiquement", {"size": 11, "color": BODY})]], spacing=1.1)
a.add(ok_, "rise", 450, gap=200)
fz = group(s)
arrow(fz, 10.12, 4.35, 10.45, 4.35, color=CORAL, width=2.25)
box(fz, 10.5, 3.15, 2.23, 2.7, fill=NIGHT, radius=0.08)
icon(fz, "ac_unit", 10.68, 3.3, 0.5, "night")
text(fz, 11.25, 3.36, 1.4, 0.5, "Fraude confirmée", size=11, font=BS, color=C("FF8A8E"))
text(fz, 10.68, 3.95, 1.95, 1.85, [[("• fonds retenus saisis", {"size": 10.5, "color": WHITE})], [("• solde immobilisé", {"size": 10.5, "color": WHITE})],
                                   [("• compte gelé : ni envoi ni réception", {"size": 10.5, "color": WHITE})],
                                   [("• bénéficiaire surveillé", {"size": 10.5, "color": WHITE})]], spacing=1.2)
a.add(fz, "fly_r", 600)
lp = group(s)
box(lp, 0.6, 6.12, 12.13, 0.65, fill=TURQ_T, radius=0.25)
icon(lp, "cycle", 0.78, 6.19, 0.5, "turq")
text(lp, 1.45, 6.17, 11.1, 0.55, [[("Boucle MLOps : ", {"font": BS, "size": 12.5, "color": TURQ_D}),
                                   ("les décisions des analystes deviennent des étiquettes → réentraînement → nouveau modèle candidat → promotion approuvée.",
                                    {"size": 12.5, "color": INK})]], anchor=MSO_ANCHOR.MIDDLE)
a.add(lp, "wipe_l", 700)
finish(s, a)

# ---------------------------------------------------------------- 4. Démarche MLOps (cycle du cours)
s, a = frame(1, "La démarche : le cycle de vie du cours, outillé à chaque étape",
             notes=("Nous avons suivi le cycle de vie du cours : cadrage, données, entraînement, validation, déploiement, exploitation. "
                    "Chaque nœud indique la séance du cours correspondante et ce que nous avons construit. Séance 1 : le besoin chiffré et le budget d'alertes. "
                    "Séance 2 : la reproductibilité, avec DVC, le contrat de données, le manifeste haché et la graine 42. Séances 3 et 4 : le pipeline, MLflow et le registre. "
                    "Séance 3 encore pour la validation : lignes de base, intervalles de confiance, McNemar et portes qualité. Séance 5 : Docker, l'API et l'export ONNX. "
                    "Séance 6 : la CI/CD, l'entraînement continu et la surveillance de la dérive. Au centre, les pratiques transverses ; les résultats d'exploitation renvoient au besoin, aux données ou au modèle."))
cx, cy, R = 6.67, 4.2, 2.0
cyc = [("Cadrage", "S1 · besoin chiffré, budget", "target"), ("Données", "S2 · DVC, contrat, EDA", "database"),
       ("Entraînement", "S3-S4 · pipeline, MLflow", "model_training"), ("Validation", "S3 · baselines, IC, portes", "fact_check"),
       ("Déploiement", "S5 · Docker, API, ONNX", "rocket_launch"), ("Exploitation", "S6 · CI/CD/CT, dérive", "monitoring")]
ring = s.shapes.add_shape(MSO_SHAPE.OVAL, Inches(cx - R), Inches(cy - R), Inches(2 * R), Inches(2 * R))
ring.fill.background()
ring.line.color.rgb = LINE
ring.line.width = Pt(3)
ring.line.dash_style = 4
a.add(ring, "zoom", 600)
ctr = group(s)
box(ctr, cx - 1.25, cy - 0.72, 2.5, 1.44, fill=NIGHT, radius=0.5)
text(ctr, cx - 1.15, cy - 0.6, 2.3, 1.2, [[("CI · CD · CT", {"font": BS, "size": 15, "color": TURQ_L})],
                                        [("monitoring continu", {"size": 12, "color": C("D9D3F5")})]], align=PP_ALIGN.CENTER, anchor=MSO_ANCHOR.MIDDLE)
a.add(ctr, "zoom", 500)
for i, (tt_, sb, ic) in enumerate(cyc):
    ang = -90 + i * 60
    px, py = cx + R * math.cos(math.radians(ang)) * 1.32, cy + R * math.sin(math.radians(ang))
    g = node(s, px - 1.45, py - 0.45, 2.9, 0.9, f"{i + 1}  {tt_}", sb, ic=ic, style="violet" if i % 2 == 0 else "turq", tsize=13.5, ssize=10.5)
    a.add(g, "zoom", 380, gap=170)
finish(s, a)

# ---------------------------------------------------------------- 5. Architecture
s, a = frame(1, "Architecture : qui parle à qui",
             notes=("L'architecture en quatre couches. En haut, les utilisateurs : le site web, l'application Flutter et la console de l'analyste. "
                    "Au centre, l'application Django : comptes, transactions, le moteur de sécurité qui note chaque opération avant le débit, et une API REST. "
                    "Le moteur charge le paquet Python fraudml : les règles YAML et le modèle de production pris dans le registre. "
                    "En bas, les données versionnées par DVC, le suivi MLflow et un stockage HDFS. À droite, l'outillage : GitHub Actions, Docker, GHCR et l'hébergement Render."))
lay = [("Utilisateurs", 1.75, [("language", "Site web", "Django, responsive"), ("smartphone", "Application Flutter", "API REST /api/v1"),
                               ("admin_panel_settings", "Console analyste", "alertes, gel, modèles")]),
       ("Application", 3.05, [("payments", "Comptes et transferts", "débit après décision"), ("shield", "Moteur de sécurité", "score avant le débit"),
                              ("code", "API REST", "jetons, 409 si gelé")]),
       ("Modèles", 4.35, [("rule", "21 règles YAML", "versionnées, lisibles"), ("psychology", "Modèle comportemental", "Isolation Forest"),
                          ("inventory_2", "Registre", "production / staging")]),
       ("Données", 5.65, [("database", "DVC", "brut → Parquet"), ("science", "MLflow", "runs, métriques"), ("dns", "HDFS", "stockage distribué")])]
for li, (lname, y, items) in enumerate(lay):
    g = group(s)
    text(g, 0.6, y + 0.33, 1.5, 0.4, lname, size=12.5, font=BS, color=VIOLET)
    for j, (ic, tt_, sb) in enumerate(items):
        node(g, 2.0 + j * 2.75, y, 2.6, 1.0, tt_, sb, ic=ic, style="violet" if li == 1 and j == 1 else "tint",
             fill=TURQ_T if li == 1 and j == 1 else WHITE, tsize=12.5, ssize=10.5)
    a.add(g, "rise", 450, gap=220)
    if li < 3:
        ar = arrow(s, 6.1, y + 1.02, 6.1, y + 1.28, color=VIOLET, width=2)
        a.with_(ar, "fade", 300)
ops = group(s)
box(ops, 10.45, 1.75, 2.28, 4.9, fill=NIGHT, radius=0.07)
text(ops, 10.65, 1.95, 1.9, 0.35, "Outillage", size=14, font=BS, color=TURQ_L)
for j, (ic, tt_) in enumerate([("sync", "GitHub Actions"), ("deployed_code", "Docker"), ("inventory_2", "GHCR"), ("cloud_upload", "Render")]):
    icon(ops, ic, 10.7, 2.5 + j * 1.0, 0.5, "night")
    text(ops, 11.3, 2.6 + j * 1.0, 1.4, 0.35, tt_, size=12, color=WHITE)
a.add(ops, "fly_r", 600, gap=250)
finish(s, a)

# ---------------------------------------------------------------- 6. Données & contrat
s, a = frame(2, "Deux jeux de données, un contrat avant tout entraînement",
             notes=(f"Deux jeux. Kaggle Credit Card Fraud, public : {fr(EK['n'])} transactions après suppression des doublons, dont {EK['n_fraud']} fraudes, soit {pct(EK['fraud_rate'], 2)} ; "
                    "variables V1 à V28 anonymisées par ACP. Il sert de banc d'essai pour comparer les modèles sur de vraies fraudes. "
                    f"Djib, synthétique, que nous avons généré : {fr(ED['n'])} opérations, 1 500 comptes, {ED['days']} jours, {pct(ED['fraud_rate'], 1)} de fraudes en {ED['n_scenarios']} scénarios. "
                    "Pourquoi synthétique ? Aucune donnée bancaire djiboutienne réelle n'était accessible, pour des raisons de confidentialité : c'est notre principale limite. "
                    "En bas, la préparation : le CSV est suivi par DVC, il passe un contrat de huit contrôles dont sept bloquants, les doublons sont retirés, "
                    "et un manifeste enregistre l'empreinte des données, reprise par chaque modèle du registre."))
for j, (ttl, tag, ic, st_, vals) in enumerate([
        ("Kaggle Credit Card Fraud", "public · banc d'essai des modèles", "query_stats", "violet",
         [(fr(EK["n"]), "transactions"), (str(EK["n_fraud"]), "fraudes étiquetées"), (pct(EK["fraud_rate"], 2), "taux de fraude"),
          ("30", "variables (V1–V28 ACP)")]),
        ("Djib Express synthétique", "généré · moteur branché sur le site", "dataset", "turq",
         [(fr(ED["n"]), f"opérations, {ED['days']} jours"), ("1 500", "comptes simulés"), (pct(ED["fraud_rate"], 1), "taux de fraude"),
          (str(ED["n_scenarios"]), "scénarios de fraude")])]):
    x = 0.6 + j * 6.15
    g = group(s)
    box(g, x, 1.75, 5.95, 3.15, fill=WHITE, line=LINE, radius=0.06, shadow=True)
    icon(g, ic, x + 0.3, 1.97, 0.62, st_)
    text(g, x + 1.1, 1.97, 4.6, 0.4, ttl, size=17, font=BS)
    text(g, x + 1.1, 2.36, 4.6, 0.3, tag, size=11.5, color=VIOLET if j == 0 else TURQ_D, font=BS)
    for k, (val, lab) in enumerate(vals):
        xx = x + 0.3 + (k % 2) * 2.75
        yy = 2.85 + (k // 2) * 0.98
        box(g, xx, yy, 2.6, 0.86, fill=TINT if j == 0 else TURQ_T, radius=0.12)
        text(g, xx + 0.18, yy + 0.06, 2.35, 0.45, val, size=20, font=H, color=VIOLET if j == 0 else TURQ_D)
        text(g, xx + 0.18, yy + 0.5, 2.35, 0.3, lab, size=10.5, color=BODY)
    a.add(g, "fly_l" if j == 0 else "fly_r", 600, gap=280)
flow = [("receipt_long", "CSV brut", "suivi par DVC"), ("fact_check", "Contrat", "8 contrôles, 7 bloquants"),
        ("filter_alt", "Nettoyage", f"{fr(284807 - EK['n'])} doublons retirés"), ("layers", "Parquet + manifeste", "empreinte hachée"),
        ("call_split", "Découpage", "train / val / test")]
for i, (ic, tt_, sb) in enumerate(flow):
    x = 0.6 + i * 2.45
    g = node(s, x, 5.15, 2.2, 1.0, tt_, sb, ic=ic, style="violet" if i in (1, 3) else "tint", tsize=12.5, ssize=10)
    a.add(g, "rise", 350, gap=110)
    if i < 4:
        ar = arrow(s, x + 2.22, 5.65, x + 2.43, 5.65, color=VIOLET, width=2.25)
        a.with_(ar, "fade", 250)
ok = text(s, 0.6, 6.35, 12.1, 0.35, [[("Dernier run : ", {"font": BS, "size": 11.5, "color": GREEN}),
                                     ("les 8 contrôles du contrat Djib sont passés (colonnes, identifiants uniques, montants, types, dates, pas d'auto-transfert, taux de fraude).",
                                      {"size": 11.5, "color": BODY})]])
a.add(ok, "fade", 400)
finish(s, a)

# ---------------------------------------------------------------- 7. EDA Kaggle
rate = EK["rate_by_hour"]
hmax = max(range(24), key=lambda i: rate[i])
s, a = frame(2, "Analyse exploratoire Kaggle : rares, souvent petites, mais isolées",
             notes=(f"Trois constats sur le jeu Kaggle. Un : le déséquilibre. {pct(EK['fraud_rate'], 2)} de fraudes ; un modèle qui dit toujours « légitime » a 99,8 % d'accuracy et n'attrape rien. "
                    "D'où nos métriques : PR-AUC et rappel à budget d'alertes. "
                    f"Deux : le montant seul ne suffit pas. La médiane des fraudes est de {fr(EK['amount_median_fraud'], 0)} € contre {fr(EK['amount_median_legit'], 0)} €, avec beaucoup de petits tests à 1 €. "
                    "Trois : certaines composantes séparent nettement les classes. La statistique de Kolmogorov-Smirnov dépasse 0,75 pour V14, V10, V12 et V4 : les fraudes occupent des valeurs extrêmes. "
                    f"C'est l'hypothèse de la détection d'anomalies, d'où l'Isolation Forest. Nous avons aussi vu que la nuit, le taux de fraude monte jusqu'à {fr(rate[hmax], 2)} % à {hmax} h, d'où les variables horaires."))
d1 = donut(s, 0.45, 1.75, 3.2, 3.2, ["Légitimes", "Fraudes"], [EK["n"] - EK["n_fraud"], EK["n_fraud"]], [VIOLET, CORAL], hole=72)
a.add(d1, "zoom", 700)
ce = text(s, 0.9, 2.95, 2.3, 0.9, [[(pct(EK["fraud_rate"], 2), {"font": H, "size": 24, "color": CORAL})], [("de fraudes", {"size": 11.5, "color": BODY})]],
          align=PP_ALIGN.CENTER)
a.with_(ce, "fade", 500)
img = picture(s, AS / "k_amount.png", 3.8, 1.75, 4.45, 3.2)
a.add(img, "wipe_l", 700, gap=300)
img2 = picture(s, AS / "k_features.png", 8.4, 1.7, 4.35, 3.3)
a.add(img2, "wipe_l", 700, gap=300)
for x_, w_, cap in [(0.6, 3.0, "1 fraude pour 600 : la part rouge est à peine visible"), (3.85, 4.35, "Part de chaque classe par montant (€, échelle log)"),
                    (8.45, 4.3, "Les 4 variables les plus séparatrices (KS)")]:
    a.with_(text(s, x_, 5.0, w_, 0.3, cap, size=10.5, color=MUTED, align=PP_ALIGN.CENTER), "fade", 300)
for i, (ic, tt_, bd, st_) in enumerate([("balance", "Déséquilibre extrême", "PR-AUC et rappel à budget, jamais l'accuracy (99,8 % sans rien détecter)", "violet"),
                                         ("paid", "Le montant ne suffit pas", f"médiane fraude {fr(EK['amount_median_fraud'], 0)} € contre {fr(EK['amount_median_legit'], 0)} € ; heuristique ≈ hasard", "violet"),
                                         ("insights", "Des points isolés", "V14, V10, V12, V4 : KS > 0,75 → détection d'anomalies (Isolation Forest)", "turq")]):
    x = 0.6 + i * 4.1
    g = group(s)
    box(g, x, 5.45, 3.93, 1.3, fill=TINT if st_ == "violet" else TURQ_T, radius=0.1)
    icon(g, ic, x + 0.18, 5.62, 0.55, st_)
    text(g, x + 0.88, 5.55, 2.95, 1.15, [[(tt_, {"font": BS, "size": 12.5})], [(bd, {"size": 10.5, "color": BODY})]], spacing=1.08)
    a.add(g, "rise", 450, gap=160)
finish(s, a)

# ---------------------------------------------------------------- 8. EDA Djib
scen = ED["scenarios"]
sig = ED["signals"]
s, a = frame(2, "Analyse exploratoire Djib : douze fraudes, douze comportements",
             notes=("Sur le jeu Djib, la fraude n'est pas un bloc homogène. À gauche, le nombre d'opérations frauduleuses par scénario : les robots et le smurfing en produisent beaucoup, le SIM swap très peu. "
                    "À droite, l'heure : les opérations normales suivent la journée, les robots agissent entre minuit et cinq heures. "
                    "Ce que nous en tirons : des montants très différents selon le scénario, donc pas de seuil unique ; des variables horaires et de vélocité ; et une coupure temporelle, "
                    "entraînement sur les 70 % les plus anciens, test sur les 30 % suivants. "
                    f"Point d'honnêteté : dans ces données synthétiques, certains signaux sont parfaits ; une opération depuis un nouvel appareil est une fraude dans {fr(sig['Nouvel appareil']['with'], 0)} % des cas. "
                    "Les scores Djib seront donc optimistes : c'est pourquoi nous vérifions aussi tout sur le jeu Kaggle réel."))
ch = bar_chart(s, 0.45, 1.95, 4.9, 3.55, [names[k] for k in scen], [("n", list(scen.values()), CORAL)], fmt="0", gap=35, cat_size=10, label_size=10)
a.add(ch, "wipe_l", 800)
a.with_(text(s, 0.6, 1.7, 4.8, 0.3, "Opérations frauduleuses par scénario", size=12, font=BS), "fade", 300)
img = picture(s, AS / "d_heatmap_hour.png", 5.6, 1.75, 7.15, 3.75)
a.add(img, "wipe_l", 800, gap=300)
for i, (ic, tt_, bd, st_) in enumerate([("paid", "Montants", "robot ≈ 300 Fdj, mule en transit ≈ 360 000 Fdj : pas de seuil unique", "tint"),
                                         ("schedule", "Heure et vélocité", "robots entre 0 h et 5 h ; fenêtres d'activité 1 h et 24 h", "tint"),
                                         ("call_split", "Coupure temporelle", "train = passé 70 %, test = futur 30 %", "tint"),
                                         ("warning", "Signaux trop parfaits", f"« nouvel appareil » = fraude à {fr(sig['Nouvel appareil']['with'], 0)} % : scores optimistes", "coral")]):
    x = 0.6 + i * 3.08
    g = group(s)
    box(g, x, 5.7, 2.9, 1.08, fill=CORAL_T if st_ == "coral" else TINT, radius=0.12)
    icon(g, ic, x + 0.15, 5.85, 0.48, st_ if st_ == "coral" else "violet")
    text(g, x + 0.75, 5.78, 2.08, 0.98, [[(tt_, {"font": BS, "size": 12})], [(bd, {"size": 10, "color": BODY})]], spacing=1.05)
    a.add(g, "rise", 400, gap=150)
finish(s, a)

# ---------------------------------------------------------------- 9. Pipeline DVC
s, a = frame(3, "Le pipeline DVC : quatre étapes, une seule commande",
             notes=("Le pipeline est décrit dans dvc.yaml. Quatre étapes : prepare transforme le CSV Kaggle en Parquet validé ; synthesize génère les données Djib à partir des paramètres ; "
                    "train_kaggle entraîne et compare les modèles non supervisés ; train_djib entraîne le moteur hybride. "
                    "Chaque étape déclare ses dépendances, ses paramètres et ses sorties ; dvc repro ne relance que ce qui a changé. "
                    "Chaque entraînement écrit ses métriques, ses figures, un run MLflow et une version candidate dans le registre. "
                    "Découpage : stratifié 70/20/10 sur Kaggle, temporel 70/30 sur Djib ; transformations apprises sur le train seulement, sélection sur la validation, test utilisé une seule fois."))
dag = [(0.6, 1.9, "prepare", "creditcard.csv → Parquet", "params : data", "violet"),
       (0.6, 4.0, "synthesize", "génère les opérations Djib", "params : seed, djib.synthetic", "turq"),
       (4.55, 1.9, "train_kaggle", "IF, OCSVM, LOF, XGBoost (réf.)", "params : kaggle, quality_gates", "violet"),
       (4.55, 4.0, "train_djib", "21 règles + Isolation Forest", "params : djib, decision", "turq")]
gs_ = {}
for x, y, n_, d_, p_, st_ in dag:
    g = group(s)
    box(g, x, y, 3.4, 1.55, fill=WHITE, line=VIOLET if st_ == "violet" else TURQ_D, radius=0.1, lw=1.75, shadow=True)
    icon(g, "terminal", x + 0.2, y + 0.22, 0.5, st_)
    text(g, x + 0.85, y + 0.22, 2.4, 0.4, n_, size=15, font="Consolas", color=INK)
    text(g, x + 0.85, y + 0.62, 2.45, 0.4, d_, size=11.5, color=BODY)
    text(g, x + 0.85, y + 1.0, 2.45, 0.4, p_, size=10, color=MUTED)
    gs_[n_] = g
a.add(gs_["prepare"], "fly_l", 500)
a.with_(gs_["synthesize"], "fly_l", 500)
ar1 = arrow(s, 4.0, 2.68, 4.53, 2.68, color=VIOLET, width=2.5)
a.add(ar1, "wipe_l", 300, gap=80)
a.with_(arrow(s, 4.0, 4.78, 4.53, 4.78, color=VIOLET, width=2.5), "wipe_l", 300)
a.add(gs_["train_kaggle"], "fly_l", 500)
a.with_(gs_["train_djib"], "fly_l", 500)
for y, m_, f_ in [(1.9, "metrics_kaggle.json", "figures/kaggle_*.png"), (4.0, "metrics_djib.json", "figures/djib_*.png")]:
    g = group(s)
    arrow(g, 7.95, y + 0.78, 8.5, y + 0.78, color=VIOLET, width=2.5)
    box(g, 8.55, y, 4.18, 1.55, fill=TINT, radius=0.1)
    for k, (ic, lab) in enumerate([("query_stats", m_), ("insights", f_), ("inventory_2", "registre + run MLflow")]):
        icon(g, ic, 8.75, y + 0.15 + k * 0.45, 0.36, "tint")
        text(g, 9.25, y + 0.2 + k * 0.45, 3.4, 0.3, lab, size=11, font="Consolas", color=INK)
    a.add(g, "wipe_l", 500, gap=150)
cmd = group(s)
box(cmd, 0.6, 5.85, 12.13, 0.92, fill=NIGHT, radius=0.15)
text(cmd, 0.9, 5.93, 11.6, 0.8, [[("$ dvc repro", {"font": "Consolas", "size": 13, "color": TURQ_L}),
                                   ("   ne relance que les étapes dont une dépendance ou un paramètre a changé (params.yaml, seed 42)", {"size": 12, "color": WHITE})],
                                  [("Découpage : ", {"font": BS, "size": 12, "color": TURQ_L}),
                                   ("Kaggle stratifié 70/20/10 · Djib temporel 70/30 · transformations apprises sur le train · test utilisé une seule fois",
                                    {"size": 12, "color": WHITE})]], anchor=MSO_ANCHOR.MIDDLE, spacing=1.3)
a.add(cmd, "fade", 500)
finish(s, a)

# ---------------------------------------------------------------- 10. Modèles
s, a = frame(3, "Deux experts complémentaires, un score hybride",
             notes=("Le moteur combine deux experts. Les règles métier, 21, écrites en YAML et versionnées : par exemple, une SIM changée il y a moins de 72 heures suivie d'un gros transfert. "
                    "Elles sont lisibles et précises, mais ne voient que ce qu'on a prévu. Le modèle comportemental, une Isolation Forest de 300 arbres, apprend le comportement normal à partir de 26 variables "
                    "(montant rapporté aux habitudes, vélocité sur 1 h et 24 h, nouveau destinataire, âge du compte, heure) et repère ce qui s'en écarte, même sans règle. "
                    "Les deux scores sont combinés ainsi : risque = 1 − (1 − règles) × (1 − 0,5 × modèle). Les règles comptent pleinement ; le modèle fait monter le risque avec un poids limité à 0,5, choisi par balayage entre 0,45 et 0,6. À lui seul, il peut demander une revue, jamais retenir l'argent d'un client. Le score final déclenche la revue à 0,5, la retenue à 0,7 et le blocage à 0,9. "
                    "Sur Kaggle, nous avons comparé l'Isolation Forest à One-Class SVM et LOF, avec XGBoost supervisé comme plafond de référence."))
e1 = card(s, 0.6, 1.8, 3.9, 2.55, "21 règles métier (YAML)", "Lisibles, versionnées, auditables. Ex. : SIM changée < 72 h puis gros transfert ; rafale de 5 envois en 10 min.",
          "rule", "violet")
e2 = card(s, 0.6, 4.5, 3.9, 2.25, "Isolation Forest", "300 arbres, non supervisé, sur 26 variables comportementales : montant, vélocité, destinataire, âge du compte, heure.",
          "psychology", "turq")
a.add(e1, "fly_l", 500)
a.add(e2, "fly_l", 500, gap=200)
fu = group(s)
arrow(fu, 4.6, 3.1, 5.35, 3.85, color=VIOLET, width=2.5)
arrow(fu, 4.6, 5.6, 5.35, 4.55, color=TURQ_D, width=2.5)
o = box(fu, 5.4, 3.35, 2.3, 1.7, fill=NIGHT, shape=MSO_SHAPE.OVAL)
label_in(o, [[("Fusion", {"font": BS, "size": 14, "color": TURQ_L})], [("1 − (1 − règles)", {"size": 11, "color": WHITE})], [("× (1 − 0,5 × modèle)", {"size": 11, "color": WHITE})]])
a.add(fu, "zoom", 600, gap=250)
gauge = group(s)
arrow(gauge, 7.75, 4.2, 8.1, 4.2, color=VIOLET, width=2.5)
text(gauge, 8.2, 1.85, 4.5, 0.35, "Score final → décision", size=15, font=BS)
for k, (lo, hi, lab, col, ic, sty) in enumerate([(0.0, 0.5, "Laisser passer", GREEN, "check_circle", "green"), (0.5, 0.7, "Revue a posteriori", C("2F6FED"), "visibility", "violet"),
                                                  (0.7, 0.9, "Retenir les fonds", AMBER, "pause_circle", "amber"), (0.9, 1.0, "Bloquer", CORAL, "block", "coral")]):
    y = 2.4 + k * 1.05
    box(gauge, 8.2, y, 4.53, 0.9, fill=WHITE, line=LINE, radius=0.15, shadow=True)
    b_ = box(gauge, 8.35, y + 0.17, 1.15, 0.56, fill=col, radius=0.3)
    label_in(b_, [[(f"{fr(lo, 1)}–{fr(hi, 1)}", {"font": BS, "size": 11, "color": WHITE})]], margin=0.02)
    text(gauge, 9.7, y + 0.27, 2.4, 0.4, lab, size=13.5, font=BS)
    icon(gauge, ic, 12.1, y + 0.2, 0.5, sty)
a.add(gauge, "wipe_u", 800, gap=300)
finish(s, a)

# ---------------------------------------------------------------- 11. Évaluation
order = [("Hasard", K["baselines"]["hasard"]["pr_auc"]), ("Montant élevé", list(K["baselines"].values())[1]["pr_auc"]),
         ("LOF", km["lof"]["pr_auc"]), ("Ensemble", km["ens"]["pr_auc"]), ("One-Class SVM", km["ocsvm"]["pr_auc"]),
         ("Isolation Forest", km["if"]["pr_auc"]), ("XGBoost (réf. supervisée)", km["xgb"]["pr_auc"])]
s, a = frame(3, "Évaluation : mieux que les lignes de base, et significativement",
             notes=(f"À gauche, Kaggle : PR-AUC sur le test. Le hasard donne {fr(order[0][1], 3)}, une heuristique « montant élevé » {fr(order[1][1], 3)}. "
                    f"L'Isolation Forest atteint {fr(km['if']['pr_auc'], 3)}, plus de cent fois le hasard, et bat One-Class SVM et LOF. Au budget de 0,2 % d'alertes, elle attrape {pct(kb['recall'], 0)} des fraudes. "
                    f"XGBoost, supervisé, monte à {fr(km['xgb']['pr_auc'], 2)} : c'est un plafond de référence, pas le modèle déployé. Sur 5 graines : {fr(v['pr_auc_mean'], 3)} ± {fr(v['pr_auc_std'], 3)}. "
                    f"À droite, Djib, sur la période future : règles seules {fr(dc['rules']['pr_auc'], 3)}, modèle seul {fr(dc['ml']['pr_auc'], 3)}, hybride {fr(dc['hybrid']['pr_auc'], 3)} avec un rappel de {pct(dc['hybrid']['recall'], 0)}. "
                    f"McNemar donne p < 10⁻⁷⁰ : la différence est significative ; l'IC bootstrap de l'hybride, {fr(vb['bootstrap_hybrid_pr_auc']['ci_low'], 2)} à {fr(vb['bootstrap_hybrid_pr_auc']['ci_high'], 2)}, ne recoupe pas celui des règles. "
                    f"Et seulement {pct(DJ['normal_hold_rate'], 2)} des clients légitimes sont retenus. Rappel : données synthétiques, scores probablement optimistes."))
a.add(text(s, 0.6, 1.7, 6, 0.3, "Kaggle : PR-AUC sur le jeu de test", size=12.5, font=BS), "fade", 300)
ch = bar_chart(s, 0.45, 1.95, 6.1, 3.85, [o_[0] for o_ in order], [("PR-AUC", [o_[1] for o_ in order], VIOLET)], fmt="0.000",
               gap=40, point_colors=[LINE, LINE, LILAC, LILAC, LILAC, VIOLET, C("B9B2E0")], vmax=0.95, cat_size=10.5, label_size=10)
a.with_(ch, "wipe_l", 900)
a.add(text(s, 6.85, 1.7, 6, 0.3, "Djib : trois systèmes sur la période future", size=12.5, font=BS), "fade", 300, gap=300)
ch2 = bar_chart(s, 6.75, 1.95, 6.0, 3.85, ["Précision", "Rappel", "PR-AUC"],
                [("Règles seules", [dc["rules"]["precision"], dc["rules"]["recall"], dc["rules"]["pr_auc"]], VIOLET),
                 ("Modèle seul", [dc["ml"]["precision"], dc["ml"]["recall"], dc["ml"]["pr_auc"]], ORANGE),
                 ("Hybride", [dc["hybrid"]["precision"], dc["hybrid"]["recall"], dc["hybrid"]["pr_auc"]], TURQ_D)],
                horizontal=False, fmt="0.00", legend=True, gap=70, overlap=-8, vmax=1.08, label_size=10, cat_size=12)
a.with_(ch2, "wipe_u", 900)
kp = [(fr(km["if"]["pr_auc"], 3), "PR-AUC Isolation Forest (hasard : " + fr(order[0][1], 3) + ")", VIOLET),
      (pct(kb["recall"], 0), "des fraudes attrapées avec 0,2 % d'alertes", VIOLET),
      (fr(dc["hybrid"]["pr_auc"], 3), f"PR-AUC hybride, IC 95 % [{fr(vb['bootstrap_hybrid_pr_auc']['ci_low'], 2)} ; {fr(vb['bootstrap_hybrid_pr_auc']['ci_high'], 2)}]", TURQ_D),
      ("p < 10⁻⁷⁰", f"McNemar ; {pct(DJ['normal_hold_rate'], 2)} de légitimes retenus", TURQ_D)]
for i, (val, lab, col) in enumerate(kp):
    g = group(s)
    box(g, 0.6 + i * 3.08, 5.95, 2.92, 0.85, fill=TINT if col == VIOLET else TURQ_T, radius=0.12)
    text(g, 0.78 + i * 3.08, 6.0, 2.65, 0.4, val, size=17, font=H, color=col)
    text(g, 0.78 + i * 3.08, 6.38, 2.65, 0.4, lab, size=9.5, color=BODY, spacing=1.0)
    a.add(g, "rise", 400, gap=140)
finish(s, a)

# ---------------------------------------------------------------- 12. Industrialisation : CI/CD, portes, registre, CT
stage_col = {"production": GREEN, "staging": AMBER, "archived": MUTED}
s, a = frame(4, "Industrialiser : tester, promouvoir avec prudence, réentraîner",
             notes=("Trois mécanismes. En haut, la CI GitHub Actions à chaque push : ruff, tests ML et backend, portes qualité des modèles, construction de l'image Docker, test de fumée de l'image de scoring, publication sur GHCR. "
                    "En bas à gauche, le registre : chaque entraînement crée un run MLflow et une version candidate, en staging ou en mode shadow. La mise en production exige une approbation humaine documentée ; "
                    "exemple réel, la version 4 du moteur Djib a été rejetée et archivée, la version 2 reste en production, la version 3 attend. "
                    "À droite, les portes qualité : 6 sur 6 pour Kaggle, 5 sur 5 pour Djib ; si une seule échoue, pas de promotion et la CI échoue. "
                    "Enfin l'entraînement continu chaque lundi, qui ouvre une pull request sans promouvoir seul, et un agent de veille horaire qui peut le déclencher. Render redéploie la branche main automatiquement."))
ci = [("bug_report", "lint", "ruff"), ("fact_check", "test", "ML + backend"), ("verified", "model-gates", "portes qualité"),
      ("deployed_code", "docker", "build"), ("speed", "serving-image", "test de fumée"), ("cloud_upload", "publish", "GHCR, tag SHA")]
a.add(text(s, 0.6, 1.7, 8, 0.35, [[("ci.yml", {"font": "Consolas", "size": 12.5, "color": VIOLET}), ("   à chaque push et pull request", {"size": 12, "color": BODY})]]), "fade", 300)
for i, (ic, tt_, sb) in enumerate(ci):
    x = 0.6 + i * 2.05
    g = group(s)
    box(g, x, 2.1, 1.85, 1.45, fill=WHITE, line=LINE, radius=0.1, shadow=True)
    icon(g, ic, x + 0.65, 2.22, 0.55, "violet")
    text(g, x + 0.1, 2.85, 1.65, 0.3, tt_, size=12, font="Consolas", align=PP_ALIGN.CENTER)
    text(g, x + 0.1, 3.17, 1.65, 0.3, sb, size=10, color=BODY, align=PP_ALIGN.CENTER)
    a.add(g, "fly_l", 330, gap=100)
    if i < 5:
        a.with_(arrow(s, x + 1.87, 2.82, x + 2.03, 2.82, color=VIOLET, width=2), "fade", 200)
rg = group(s)
box(rg, 0.6, 3.85, 6.1, 2.92, fill=TINT, radius=0.05)
text(rg, 0.85, 3.97, 5.6, 0.35, "Registre : champion contre challenger", size=13.5, font=BS)
for k, (ic, lab) in enumerate([("science", "Run MLflow"), ("inventory_2", "Candidat"), ("gavel", "Approbation"), ("rocket_launch", "Production")]):
    xx = 0.85 + k * 1.47
    box(rg, xx, 4.45, 1.3, 0.95, fill=WHITE, line=LINE, radius=0.12)
    icon(rg, ic, xx + 0.45, 4.52, 0.4, "violet" if k in (0, 3) else "tint")
    text(rg, xx + 0.05, 4.97, 1.2, 0.35, lab, size=10.5, font=BS, align=PP_ALIGN.CENTER)
    if k < 3:
        arrow(rg, xx + 1.31, 4.92, xx + 1.46, 4.92, color=VIOLET, width=1.75)
yy = 5.62
for mname, vers in [("djib-behavior", reg_djib), ("kaggle-isoforest", reg_kag)]:
    text(rg, 0.85, yy + 0.05, 1.9, 0.3, mname, size=10.5, font="Consolas")
    xx = 2.6
    for vv in vers:
        st_ = vv.get("stage", "")
        lab = {"production": "production", "staging": "candidat", "archived": "archivé"}.get(st_, st_)
        b_ = box(rg, xx, yy, 0.96, 0.38, fill=stage_col.get(st_, MUTED), radius=0.4)
        label_in(b_, [[(f"{vv['version']} · {lab}", {"font": BS, "size": 8.5, "color": WHITE})]], margin=0.01)
        xx += 1.01
    yy += 0.52
a.add(rg, "rise", 550, gap=250)
gt = group(s)
box(gt, 6.95, 3.85, 5.78, 1.55, fill=NIGHT, radius=0.07)
icon(gt, "verified", 7.15, 4.02, 0.5, "night")
text(gt, 7.8, 4.0, 4.8, 0.4, [[("Portes qualité  ", {"font": BS, "size": 13.5, "color": TURQ_L}),
                               (f"Kaggle {sum(c_['passed'] for c_ in K['quality_gate']['checks'])}/{len(K['quality_gate']['checks'])} · "
                                f"Djib {sum(c_['passed'] for c_ in DJ['quality_gate']['checks'])}/{len(DJ['quality_gate']['checks'])}", {"size": 12.5, "color": WHITE})]])
text(gt, 7.15, 4.58, 5.4, 0.8, "PR-AUC ≥ 0,25 · rappel ≥ 0,60 · meilleur que la ligne de base · non-régression ≥ −0,02 · légitimes retenus < 1 %",
     size=11, color=C("D9D3F5"), spacing=1.15)
a.add(gt, "fly_r", 500, gap=200)
ct = group(s)
box(ct, 6.95, 5.55, 5.78, 1.22, fill=TURQ_T, radius=0.07)
icon(ct, "model_training", 7.15, 5.7, 0.5, "turq")
text(ct, 7.8, 5.63, 4.85, 1.1, [[("ct.yml ", {"font": "Consolas", "size": 11.5, "color": TURQ_D}), ("chaque lundi : réentraîne, compare, ouvre une PR", {"size": 11, "color": INK})],
                                [("agent.yml ", {"font": "Consolas", "size": 11.5, "color": TURQ_D}), ("toutes les heures : veille → déclenche le CT", {"size": 11, "color": INK})],
                                [("Render ", {"font": "Consolas", "size": 11.5, "color": TURQ_D}), ("redéploie main automatiquement", {"size": 11, "color": INK})]], spacing=1.2)
a.add(ct, "fly_r", 500)
finish(s, a)

# ---------------------------------------------------------------- 13. Serving & monitoring
ox = K["onnx"]
dr = DJ["drift_train_vs_test"]["features"][:7]
s, a = frame(4, "Servir en temps réel, puis surveiller la dérive",
             notes=("En haut, le chemin d'une requête : le client envoie un transfert, par le site ou par l'API REST de l'application mobile ; Django appelle le moteur, qui charge le modèle de production depuis le registre ; "
                    "la décision tombe, et seulement ensuite le compte est débité ou les fonds réservés. "
                    f"Tout est conteneurisé : application, serveur MLflow, cluster HDFS et image de scoring, testée par un test de fumée. Le modèle Kaggle est aussi exporté en ONNX, parité vérifiée à {sci(ox['max_abs_diff'])} près. "
                    "En bas, la surveillance. Le cours distingue la dérive des données, P(X), et la dérive du concept, P(Y|X). Nous mesurons la première avec le PSI : avertissement à 0,10, alerte à 0,25. "
                    f"La variable la plus dérivante est history_len_log, PSI {fr(dr[0]['psi'], 2)} : c'est attendu, l'historique des comptes s'allonge avec le temps. Une alerte de dérive demande une analyse, pas une réaction automatique. "
                    "La dérive du concept se suit avec la précision des alertes, grâce aux décisions des analystes."))
req = [("smartphone", "Client", "site ou app"), ("code", "API Django", "POST /api/v1/…"), ("shield", "Moteur", "règles + modèle"),
       ("alt_route", "Décision", "4 issues possibles"), ("payments", "Débit", "ou fonds réservés")]
for i, (ic, tt_, sb) in enumerate(req):
    x = 0.6 + i * 2.48
    g = node(s, x, 1.8, 2.25, 0.95, tt_, sb, ic=ic, style="violet" if i == 2 else "tint", fill=TURQ_T if i == 2 else WHITE, tsize=12.5, ssize=10)
    a.add(g, "rise", 350, gap=110)
    if i < 4:
        a.with_(arrow(s, x + 2.27, 2.27, x + 2.46, 2.27, color=VIOLET, width=2.25), "fade", 250)
mdl = group(s)
arrow(mdl, 5.83, 2.77, 5.83, 3.05, color=TURQ_D, width=2, dash=True)
b_ = box(mdl, 4.55, 3.05, 2.55, 0.38, fill=TURQ_T, radius=0.4)
label_in(b_, [[("modèle de production (registre)", {"font": BS, "size": 10, "color": TURQ_D})]])
a.add(mdl, "fade", 350)
a.add(text(s, 0.6, 3.6, 6.6, 0.3, "Dérive des données : PSI train → test (7 variables les plus dérivantes)", size=12, font=BS), "fade", 300, gap=250)
cols_ = [CORAL if f_["psi"] >= 0.25 else (AMBER if f_["psi"] >= 0.10 else TURQ_D) for f_ in dr]
ch = bar_chart(s, 0.45, 3.85, 6.7, 2.65, [f_["feature"] for f_ in dr], [("PSI", [f_["psi"] for f_ in dr], VIOLET)], fmt="0.00",
               gap=35, point_colors=cols_, vmax=0.95, cat_size=10, label_size=10)
a.with_(ch, "wipe_l", 900)
a.with_(legend_row(s, 0.7, 6.5, [("alerte ≥ 0,25", CORAL), ("avertissement ≥ 0,10", AMBER), ("stable", TURQ_D)], size=10.5), "fade", 300)
dk = group(s)
box(dk, 7.45, 3.6, 5.28, 1.6, fill=NIGHT, radius=0.07)
text(dk, 7.7, 3.7, 4.9, 0.35, "docker compose + vérifications", size=13, font=BS, color=TURQ_L)
for k, (ic, tt_) in enumerate([("language", "web"), ("science", "mlflow"), ("dns", "hdfs"), ("deployed_code", "serving")]):
    icon(dk, ic, 7.7 + k * 1.25, 4.12, 0.42, "night")
    text(dk, 8.17 + k * 1.25, 4.2, 0.8, 0.3, tt_, size=10.5, font="Consolas", color=WHITE)
text(dk, 7.7, 4.7, 4.9, 0.45, f"ONNX : écart max {sci(ox['max_abs_diff'])} · test de fumée : santé, requête, 422", size=10.5, color=C("D9D3F5"))
a.add(dk, "fly_r", 500, gap=200)
dv = group(s)
box(dv, 7.45, 5.35, 5.28, 1.42, fill=TINT, radius=0.07)
text(dv, 7.7, 5.45, 4.9, 1.3, [[("Données, P(X) : ", {"font": BS, "size": 11.5, "color": VIOLET}), ("PSI par variable, chaque jour", {"size": 11, "color": INK})],
                               [("Concept, P(Y|X) : ", {"font": BS, "size": 11.5, "color": TURQ_D}), ("précision des alertes selon les analystes", {"size": 11, "color": INK})],
                               [("history_len_log dérive : normal, l'historique s'allonge", {"size": 10.5, "color": BODY})]], spacing=1.25)
a.add(dv, "fly_r", 500)
finish(s, a)

# ---------------------------------------------------------------- 14. Produit : site + QR + console + Flutter
s, a = frame(5, "Le produit : un site en ligne et une application mobile",
             notes=("Le site est hébergé sur Render et accessible maintenant : le QR code ouvre djib-express.onrender.com, avec un compte de démonstration client. "
                    "Le service est sur l'offre gratuite : après une période d'inactivité, le premier chargement prend une trentaine de secondes. "
                    "Côté client, c'est une banque mobile : solde, envoi, dépôt et retrait par wallet ; le client ne voit jamais les mots fraude ou score. "
                    "Côté analyste, la console explique chaque alerte et permet de libérer ou de geler ; dix comptes gelés de démonstration existent en ligne. "
                    "À droite, l'application Flutter, dans le dossier mobile du dépôt, qui utilise la même API REST. En toute honnêteté : ces écrans sont des maquettes reconstituées fidèlement "
                    "à partir du code Dart, car le SDK Flutter n'est pas installé sur la machine qui a produit cette présentation ; nous ne l'avons pas recompilée ici."))
br = browser(s, AS / "shots" / "sout_landing.png", 0.6, 1.75, 5.45)
a.add(br, "fade", 700)
for i, (ic, t__) in enumerate([("lock", "Client : vocabulaire de sécurité uniquement"), ("admin_panel_settings", "Analyste : alertes expliquées, libérer ou geler"),
                                ("ac_unit", "10 comptes gelés de démonstration en ligne")]):
    g = group(s)
    icon(g, ic, 0.6, 5.65 + i * 0.38, 0.32, "tint" if i < 2 else "coralt")
    text(g, 1.02, 5.67 + i * 0.38, 5.2, 0.3, t__, size=11.5, font=BS)
    a.add(g, "fade", 300, gap=110)
qr = group(s)
box(qr, 6.55, 1.75, 2.85, 5.02, fill=NIGHT, radius=0.06)
box(qr, 6.75, 1.95, 2.45, 2.45, fill=WHITE, radius=0.06)
picture(qr, AS / "qr_site.png", 6.83, 2.03, 2.29, 2.29)
text(qr, 6.65, 4.55, 2.65, 0.6, "Scannez et essayez", size=14, font=BS, color=WHITE, align=PP_ALIGN.CENTER)
text(qr, 6.65, 4.95, 2.65, 0.35, "djib-express.onrender.com", size=11, color=TURQ_L, align=PP_ALIGN.CENTER)
text(qr, 6.65, 5.5, 2.65, 1.1, [[("Compte démo", {"font": BS, "size": 10.5, "color": C("B9B2E0")})], [("demo@djibexpress.dj", {"size": 10.5, "color": WHITE})],
                                [("Demo-Djib-2026", {"size": 10.5, "color": WHITE})]], align=PP_ALIGN.CENTER, spacing=1.2)
a.add(qr, "zoom", 700, gap=300)
p1 = picture(s, AS / "flutter" / "flutter_ph2.png", 9.55, 1.72, 2.05, 4.45)
p2 = picture(s, AS / "flutter" / "flutter_ph3.png", 10.75, 2.15, 2.05, 4.45)
a.add(p1, "fly_b", 700, gap=250)
a.add(p2, "fly_b", 700, gap=250)
a.add(text(s, 9.5, 6.62, 3.3, 0.3, "Flutter : maquettes d'après le code Dart", size=9.5, color=MUTED, align=PP_ALIGN.CENTER), "fade", 300)
finish(s, a)

# ---------------------------------------------------------------- 15. Limites, perspectives, merci
s = new(dark=True)
a = Anim()
ph = picture(s, AS / "photos" / "assal_pano.jpg", 0, 0, 13.333, 7.5, mode="cover")
grad(s, 0, 0, 13.333, 7.5, [(0, "15123A", 96), (65, "1E1650", 88), (100, "2A0E7A", 55)], ang=0)
a.add(ph, "fade", 800)
t1 = text(s, 0.8, 0.6, 8.5, 0.8, "Limites assumées, suite du projet", size=32, font=H, color=WHITE)
a.add(t1, "rise", 600, gap=250)
lim = [("dataset", "Données synthétiques", "signaux trop parfaits : scores Djib optimistes"),
       ("schedule", "Fraude qui évolue", f"contrôle temporel Kaggle : PR-AUC {fr(K['temporal_check']['pr_auc'], 3)}"),
       ("smartphone", "Flutter non recompilé", "SDK absent de la machine du deck"),
       ("cloud_upload", "Hébergement gratuit", "mise en veille, premier chargement lent")]
nxt = [("handshake", "Pilote réel", "données anonymisées d'un opérateur"),
       ("school", "Apprentissage supervisé", f"étiquettes analystes ; XGBoost {fr(km['xgb']['pr_auc'], 2)} sur Kaggle"),
       ("sync", "Réentraînement sur dérive", "le PSI déclenche le CT"),
       ("security", "Vérification renforcée", "code SMS avant de libérer une opération")]
for col_i, (hd, lst_, sty, colr) in enumerate([("Limites", lim, "coral", C("FF8A8E")), ("Perspectives", nxt, "turq", TURQ_L)]):
    x = 0.8 + col_i * 4.15
    a.add(text(s, x, 1.65, 3.9, 0.4, hd, size=16, font=BS, color=colr), "fade", 300, gap=150)
    for k, (ic, tt_, bd) in enumerate(lst_):
        g = group(s)
        y = 2.15 + k * 1.02
        box(g, x, y, 3.95, 0.9, fill=C("FFFFFF"), alpha=8, radius=0.15)
        icon(g, ic, x + 0.15, y + 0.17, 0.55, sty)
        text(g, x + 0.85, y + 0.1, 3.0, 0.75, [[(tt_, {"font": BS, "size": 12.5, "color": WHITE})], [(bd, {"size": 10.5, "color": C("D9D3F5")})]], spacing=1.05)
        a.add(g, "fly_l" if col_i == 0 else "fly_r", 380, gap=110)
qr = group(s)
box(qr, 9.35, 1.65, 3.2, 3.95, fill=WHITE, radius=0.07)
picture(qr, AS / "qr_site.png", 9.55, 1.85, 2.8, 2.8)
text(qr, 9.45, 4.75, 3.0, 0.8, [[("Essayez le site", {"font": BS, "size": 13, "color": INK})], [("djib-express.onrender.com", {"size": 11, "color": VIOLET})]],
     align=PP_ALIGN.CENTER, spacing=1.2)
a.add(qr, "zoom", 700, gap=300)
t3 = text(s, 0.8, 6.3, 11.8, 0.8, [[("Merci de votre attention. Questions ?", {"font": H, "size": 24, "color": TURQ_L})],
                                    [("Kenedid Yacin Boulaleh  ·  Abdoulrazak Houssein Mahamoud  ·  encadrement Pr. Mephu", {"size": 12, "color": C("B9B2E0")})]],
          spacing=1.15)
a.add(t3, "rise", 600)
s.notes_slide.notes_text_frame.text = (
    "Pour finir, nos limites, dites franchement. Le moteur Djib est entraîné sur des données synthétiques, avec des signaux trop parfaits : ses scores sont optimistes. "
    f"Sur Kaggle, un contrôle temporel fait chuter la PR-AUC à {fr(K['temporal_check']['pr_auc'], 3)} : la fraude change dans le temps, ce qui justifie l'entraînement continu. "
    "L'application Flutter n'a pas été recompilée sur cette machine, et l'hébergement gratuit met le site en veille. "
    "La suite : un pilote sur données réelles anonymisées, un modèle supervisé nourri par les étiquettes des analystes, un réentraînement déclenché par la dérive, et un code SMS pour libérer les opérations retenues. "
    "Merci ; le QR code permet d'essayer le site pendant les questions.")
finish(s, a, "fade")

prs.save(OUT)
print("écrit", OUT, N[0], "slides")
