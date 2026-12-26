"""Construit le rapport Word et son PDF, avec les vrais numéros de page.

1. generate_rapport.py écrit le .docx (sommaire et liste des figures sans numéros) ;
2. Word (Windows) ou LibreOffice (Linux, macOS) exporte le PDF ;
3. on cherche dans le PDF la page de chaque titre et de chaque figure (pages.json) ;
4. on régénère le .docx avec ces numéros, puis on réexporte le PDF.

Nécessite PyMuPDF, et Microsoft Word (avec pywin32) ou LibreOffice. Lancer depuis la racine du dépôt :
    python reports/src/build_rapport.py
"""
import json
import re
import shutil
import subprocess
import sys
from pathlib import Path

import fitz  # PyMuPDF

try:
    import win32com.client
except ImportError:          # hors Windows : LibreOffice prend le relais
    win32com = None

SRC = Path(__file__).resolve().parent
ROOT = SRC.parents[1]
DOCX = ROOT / "reports" / "Rapport_Detection_Fraude_Bancaire_MLOps.docx"
PDF = DOCX.with_suffix(".pdf")
BUILD = SRC / "build"


def generate():
    subprocess.run([sys.executable, str(SRC / "generate_rapport.py")], check=True)


def export_pdf():
    if win32com is None:
        office = shutil.which("soffice") or shutil.which("libreoffice")
        if office is None:
            sys.exit("Il faut Microsoft Word (Windows) ou LibreOffice pour exporter le PDF.")
        subprocess.run([office, "--headless", "--convert-to", "pdf", "--outdir", str(PDF.parent), str(DOCX)],
                       check=True, stdout=subprocess.DEVNULL)
        return
    word = win32com.client.DispatchEx("Word.Application")
    word.Visible = False
    try:
        d = word.Documents.Open(str(DOCX), ReadOnly=True)
        d.ExportAsFixedFormat(str(PDF), 17)  # wdExportFormatPDF
        d.Close(False)
    finally:
        word.Quit()


def norm(s):
    return re.sub(r"\s+", " ", s).strip().lower()


def find_pages():
    index = json.loads((BUILD / "index.json").read_text(encoding="utf-8"))
    pages = [norm(p.get_text()) for p in fitz.open(PDF)]
    first = lambda needle, start=0: next((i for i in range(start, len(pages)) if needle in pages[i]), None)  # noqa: E731

    toc_start = first("table des matières")
    toc_end = first("bibliographie & références", toc_start)
    nfig = index["figures"]
    fig_end = first(norm(f"Figure {nfig} "), toc_end + 1)
    skip = set(range(toc_start, fig_end + 1))
    fig_list_start = toc_end + 1

    out, cursor = {}, 0
    for num, titre, _ in index["toc"]:
        alias = {"Dédicaces & Remerciements": "Dédicaces", "Résumé / Abstract": "Résumé"}
        needle = norm(f"{num} {titre}" if num else alias.get(titre, titre))
        for i in range(cursor, len(pages)):
            if needle in pages[i] and (i not in skip or (titre == "Liste des Figures" and i == fig_list_start)):
                out[f"toc:{num} {titre}"] = i + 1
                cursor = i
                break
        else:
            print("  introuvable :", num, titre)
    for k in range(1, nfig + 1):
        i = first(norm(f"Figure {k} —"), fig_end + 1)
        if i is not None:
            out[f"fig:{k}"] = i + 1
    (BUILD / "pages.json").write_text(json.dumps(out, ensure_ascii=False, indent=1), encoding="utf-8")
    return len(pages)


if __name__ == "__main__":
    BUILD.mkdir(exist_ok=True)
    generate(); export_pdf(); find_pages()
    generate(); export_pdf(); n = find_pages()
    generate(); export_pdf()
    print(f"[DONE] {DOCX.name} et {PDF.name} : {n} pages")
