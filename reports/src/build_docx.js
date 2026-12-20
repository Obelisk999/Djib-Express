// Rapport technique (DOCX) assemblé à partir des sources Markdown du dépôt.
// Une seule source de vérité : modifier docs/*.md puis relancer `node reports/src/build_docx.js`.
const fs = require("fs");
const path = require("path");
const {
  Document, Packer, Paragraph, TextRun, HeadingLevel, AlignmentType, Table, TableRow, TableCell,
  WidthType, BorderStyle, ShadingType, ImageRun, TableOfContents, PageBreak, Footer, PageNumber,
  LevelFormat, ExternalHyperlink,
} = require("docx");

const SRC = __dirname;
const ROOT = path.resolve(SRC, "..", "..");
const C = { ink: "17212B", ink2: "4A5866", line: "D9E2DF", g: "0B7A86", gs: "DDF0EF", salt: "F5F8F7" };
const FONT = "Calibri", HEAD = "Calibri";
const PAGE_W = 11906 - 2 * 1247; // A4 moins les marges (DXA)

// Chapitres : [titre, fichier Markdown]
const CHAPTERS = [
  ["Synthèse et résultats", path.join(SRC, "rapport_technique.md")],
  ["Audit du projet existant", path.join(ROOT, "docs/01_audit_existant.md")],
  ["Notions du cours appliquées au projet", path.join(ROOT, "docs/02_lien_cours_projet.md")],
  ["Plan de refonte", path.join(ROOT, "docs/03_plan_refonte.md")],
  ["Règles de détection des fraudes", path.join(ROOT, "docs/04_regles_fraude.md")],
  ["Architecture et déploiement", path.join(ROOT, "docs/05_architecture.md")],
  ["Agent IA de veille", path.join(ROOT, "docs/06_agent_veille.md")],
  ["Application mobile Flutter", path.join(ROOT, "mobile/README.md")],
];

// ---------------------------------------------------------------- texte en ligne
function inline(text, base = {}) {
  const runs = [];
  // liens [t](u) → texte ; puis gras, italique, code
  text = text.replace(/\[([^\]]+)\]\(([^)]+)\)/g, "$1");
  const re = /(\*\*(?:[^*]|\*[^*]+\*)+\*\*|`[^`]+`|\*[^*\s][^*]*\*|(?<![\w])_[^_]+_(?![\w]))/g;
  let last = 0, m;
  while ((m = re.exec(text))) {
    if (m.index > last) runs.push(new TextRun({ text: text.slice(last, m.index), ...base }));
    const t = m[0];
    if (t.startsWith("**")) runs.push(...inline(t.slice(2, -2), { ...base, bold: true }));
    else if (t.startsWith("`")) runs.push(new TextRun({ ...base, text: t.slice(1, -1), font: "Consolas", size: base.size || 18, color: C.g }));
    else runs.push(...inline(t.slice(1, -1), { ...base, italics: true }));
    last = m.index + t.length;
  }
  if (last < text.length) runs.push(new TextRun({ text: text.slice(last), ...base }));
  return runs;
}

const cellBorder = { style: BorderStyle.SINGLE, size: 4, color: C.line };
function table(rows) {
  const n = rows[0].length;
  // largeur proportionnelle à la longueur moyenne du contenu, bornée
  const lens = Array.from({ length: n }, (_, j) =>
    Math.min(60, Math.max(8, rows.reduce((a, r) => a + (r[j] || "").length, 0) / rows.length)));
  const tot = lens.reduce((a, b) => a + b, 0);
  const widths = lens.map((l) => Math.floor((l / tot) * PAGE_W));
  widths[n - 1] += PAGE_W - widths.reduce((a, b) => a + b, 0);
  return new Table({
    width: { size: PAGE_W, type: WidthType.DXA },
    columnWidths: widths,
    rows: rows.map((r, i) => new TableRow({
      tableHeader: i === 0,
      children: widths.map((w, j) => new TableCell({
        width: { size: w, type: WidthType.DXA },
        borders: { top: cellBorder, bottom: cellBorder, left: cellBorder, right: cellBorder },
        shading: i === 0 ? { fill: C.gs, type: ShadingType.CLEAR, color: "auto" } : undefined,
        margins: { top: 50, bottom: 50, left: 90, right: 90 },
        children: [new Paragraph({ children: inline(r[j] || "", { size: 18, bold: i === 0 ? true : undefined }) })],
      })),
    })),
  });
}

function image(rel, caption, mdDir) {
  const file = path.resolve(mdDir, rel);
  if (!fs.existsSync(file)) return [new Paragraph({ children: [new TextRun({ text: `[image manquante : ${rel}]`, color: "D7263D" })] })];
  const buf = fs.readFileSync(file);
  const w = buf.readUInt32BE(16), h = buf.readUInt32BE(20); // en-tête PNG
  const maxW = 600, width = Math.min(maxW, w), height = Math.round((width * h) / w);
  const scale = Math.min(1, 560 / height); // pas plus haute que ~2/3 de page
  return [
    new Paragraph({ alignment: AlignmentType.CENTER, keepNext: true, spacing: { before: 120 },
      children: [new ImageRun({ type: "png", data: buf, transformation: { width: Math.round(width * scale), height: Math.round(height * scale) },
        altText: { title: caption, description: caption, name: path.basename(file) } })] }),
    new Paragraph({ alignment: AlignmentType.CENTER, spacing: { after: 200 },
      children: [new TextRun({ text: caption, italics: true, size: 17, color: C.ink2 })] }),
  ];
}

let listInstance = 0;
// ---------------------------------------------------------------- Markdown → blocs
function convert(md, mdDir, chapterTitle) {
  const out = [new Paragraph({ heading: HeadingLevel.HEADING_1, pageBreakBefore: true, children: [new TextRun(chapterTitle)] })];
  const lines = md.replace(/\r/g, "").split("\n");
  let i = 0, skippedTitle = false, inList = false;
  while (i < lines.length) {
    const l = lines[i];
    if (!l.trim()) { i++; continue; }
    if (!/^\s*([-*]|\d+\.)\s/.test(l)) inList = false;
    if (l.startsWith("```")) {
      const code = []; i++;
      while (i < lines.length && !lines[i].startsWith("```")) code.push(lines[i++]);
      i++;
      code.forEach((c, k) => out.push(new Paragraph({
        shading: { fill: C.salt, type: ShadingType.CLEAR, color: "auto" }, keepLines: true,
        spacing: { before: k === 0 ? 80 : 0, after: k === code.length - 1 ? 120 : 0, line: 240 },
        children: [new TextRun({ text: c || " ", font: "Consolas", size: 15 })] })));
      continue;
    }
    const h = l.match(/^(#{1,4})\s+(.*)/);
    if (h) {
      // Le titre « # » du fichier est remplacé par le titre du chapitre.
      if (h[1] === "#" && !skippedTitle) { skippedTitle = true; i++; continue; }
      const level = h[1].length <= 2 ? HeadingLevel.HEADING_2 : HeadingLevel.HEADING_3;
      out.push(new Paragraph({ heading: level, children: inline(h[2]) }));
      i++; continue;
    }
    if (l.trim().startsWith("|")) {
      const rows = [];
      while (i < lines.length && lines[i].trim().startsWith("|")) {
        const cells = lines[i].trim().replace(/^\||\|$/g, "").split("|").map((c) => c.trim());
        if (!cells.every((c) => /^:?-{2,}:?$/.test(c))) rows.push(cells);
        i++;
      }
      out.push(table(rows), new Paragraph({ spacing: { after: 80 }, children: [] }));
      continue;
    }
    const img = l.match(/^!\[([^\]]*)\]\(([^)]+)\)/);
    if (img) { out.push(...image(img[2], img[1], mdDir)); i++; continue; }
    const li = l.match(/^(\s*)([-*]|\d+\.)\s+(.*)/);
    if (li) {
      let text = li[3]; i++;
      while (i < lines.length && /^\s{2,}\S/.test(lines[i]) && !/^\s*([-*]|\d+\.)\s/.test(lines[i])) text += " " + lines[i++].trim();
      const lvl = li[1].length >= 2 ? 1 : 0;
      const ordered = /\d/.test(li[2]);
      if (ordered && lvl === 0 && !inList) listInstance++;
      inList = true;
      out.push(new Paragraph({ numbering: ordered ? { reference: "num", level: lvl, instance: listInstance } : { reference: "bul", level: lvl }, children: inline(text) }));
      continue;
    }
    if (l.startsWith(">")) {
      let text = "";
      while (i < lines.length && lines[i].startsWith(">")) text += " " + lines[i++].replace(/^>\s?/, "");
      out.push(new Paragraph({ indent: { left: 360 }, border: { left: { style: BorderStyle.SINGLE, size: 12, color: C.g, space: 8 } },
        children: inline(text.trim(), { color: C.ink2 }) }));
      continue;
    }
    let text = l.trim(); i++;
    while (i < lines.length && lines[i].trim() && !/^(#|```|\||!\[|>|\s*([-*]|\d+\.)\s)/.test(lines[i])) text += " " + lines[i++].trim();
    out.push(new Paragraph({ children: inline(text) }));
  }
  return out;
}

// ---------------------------------------------------------------- document
const cover = [
  new Paragraph({ spacing: { before: 2600 }, children: [new TextRun({ text: "Projet 5 — Détection d'anomalies", color: C.g, bold: true, size: 26, font: HEAD })] }),
  new Paragraph({ spacing: { before: 200, after: 200 }, children: [new TextRun({ text: "Djib Express : détection de fraude mobile money, du modèle non supervisé au système MLOps", bold: true, size: 48, font: HEAD })] }),
  new Paragraph({ border: { bottom: { style: BorderStyle.SINGLE, size: 12, color: C.g, space: 6 } }, children: [new TextRun({ text: "Rapport technique détaillé", size: 28, color: C.ink2 })] }),
  new Paragraph({ spacing: { before: 600 }, children: [new TextRun({ text: "Abdoulrazak Houssein Mahamoud & co-auteur·e", size: 24, bold: true })] }),
  new Paragraph({ children: [new TextRun({ text: "Master 2 — Déploiement des modèles d'IA (MLOps)", size: 22 })] }),
  new Paragraph({ children: [new TextRun({ text: "Décembre 2026", size: 22, color: C.ink2 })] }),
  new Paragraph({ spacing: { before: 1800 }, children: [new TextRun({ text: "Dépôt : djib-express-mlops · Rapport synthétique : rapport_projet5.pdf · Présentation : presentation_projet5.pptx", size: 18, color: C.ink2 })] }),
  new Paragraph({ children: [new PageBreak()] }),
  new Paragraph({ heading: HeadingLevel.HEADING_1, children: [new TextRun("Table des matières")] }),
  new TableOfContents("Table des matières", { hyperlink: true, headingStyleRange: "1-2" }),
  new Paragraph({ children: [new TextRun({ text: "Mettez à jour la table dans Word (clic droit → Mettre à jour les champs) si les numéros de page n'apparaissent pas.", italics: true, size: 16, color: C.ink2 })] }),
];

const body = [];
CHAPTERS.forEach(([title, file], k) => {
  body.push(...convert(fs.readFileSync(file, "utf8"), path.dirname(file), `${k + 1}. ${title}`));
});

const heading = (size, color, before, after) => ({
  run: { font: HEAD, size, bold: true, color },
  paragraph: { spacing: { before, after }, keepNext: true, keepLines: true },
});

const doc = new Document({
  creator: "Abdoulrazak Houssein Mahamoud",
  title: "Djib Express — rapport technique",
  description: "Projet 5 — détection d'anomalies, M2 MLOps",
  features: { updateFields: true },
  styles: {
    default: { document: { run: { font: FONT, size: 21, color: C.ink }, paragraph: { spacing: { after: 110, line: 276 } } } },
    paragraphStyles: [
      { id: "Heading1", name: "Heading 1", basedOn: "Normal", next: "Normal", quickFormat: true, ...heading(36, C.ink, 0, 240), paragraph: { spacing: { before: 0, after: 240 }, keepNext: true, keepLines: true, outlineLevel: 0 } },
      { id: "Heading2", name: "Heading 2", basedOn: "Normal", next: "Normal", quickFormat: true, ...heading(27, C.g, 300, 120), paragraph: { spacing: { before: 300, after: 120 }, keepNext: true, keepLines: true, outlineLevel: 1 } },
      { id: "Heading3", name: "Heading 3", basedOn: "Normal", next: "Normal", quickFormat: true, ...heading(23, C.ink, 220, 80), paragraph: { spacing: { before: 220, after: 80 }, keepNext: true, keepLines: true, outlineLevel: 2 } },
    ],
  },
  numbering: {
    config: [
      { reference: "bul", levels: [
        { level: 0, format: LevelFormat.BULLET, text: "•", alignment: AlignmentType.LEFT, style: { paragraph: { indent: { left: 360, hanging: 240 } } } },
        { level: 1, format: LevelFormat.BULLET, text: "–", alignment: AlignmentType.LEFT, style: { paragraph: { indent: { left: 720, hanging: 240 } } } }] },
      { reference: "num", levels: [
        { level: 0, format: LevelFormat.DECIMAL, text: "%1.", alignment: AlignmentType.LEFT, style: { paragraph: { indent: { left: 360, hanging: 300 } } } },
        { level: 1, format: LevelFormat.BULLET, text: "–", alignment: AlignmentType.LEFT, style: { paragraph: { indent: { left: 720, hanging: 240 } } } }] },
    ],
  },
  sections: [{
    properties: { page: { size: { width: 11906, height: 16838 }, margin: { top: 1247, bottom: 1247, left: 1247, right: 1247 } } },
    footers: { default: new Footer({ children: [new Paragraph({ alignment: AlignmentType.CENTER, children: [
      new TextRun({ text: "Djib Express — rapport technique · ", size: 16, color: C.ink2 }),
      new TextRun({ children: [PageNumber.CURRENT], size: 16, color: C.ink2 })] })] }) },
    children: [...cover, ...body],
  }],
});

Packer.toBuffer(doc).then((b) => {
  const out = path.join(SRC, "..", "rapport_technique_projet5.docx");
  fs.writeFileSync(out, b);
  console.log("écrit", out);
});
