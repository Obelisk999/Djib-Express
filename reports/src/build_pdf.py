"""Imprime reports/src/rapport.html en reports/rapport_projet5.pdf (Chromium headless via Playwright)."""
from pathlib import Path

from playwright.sync_api import sync_playwright

HERE = Path(__file__).resolve().parent
with sync_playwright() as p:
    b = p.chromium.launch()
    pg = b.new_page()
    pg.goto((HERE / "rapport.html").as_uri(), wait_until="networkidle")
    pg.pdf(path=str(HERE.parent / "rapport_projet5.pdf"), format="A4", print_background=True,
           display_header_footer=True, header_template="<span></span>",
           footer_template='<div style="font:8px sans-serif;color:#7B8794;width:100%;text-align:center">'
                           'Projet 5 · Djib Express · <span class="pageNumber"></span>/<span class="totalPages"></span></div>',
           margin={"top": "16mm", "bottom": "16mm", "left": "17mm", "right": "17mm"})
    b.close()
print("ok")
