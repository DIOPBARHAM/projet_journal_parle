"""Aperçu d'un PDF : chaque page est convertie en image PNG (pour l'interface).

Essai : python -m journal_parle.extraction.pdf_preview data/dev/exemple_synthetique.pdf
"""

from __future__ import annotations

import sys
from pathlib import Path

import pymupdf

DOSSIER_APERCU = Path("outputs/apercu")
NB_PAGES_MAX = 40
ZOOM = 1.3


def apercu_pdf(
    chemin_pdf: str | Path,
    dossier: Path = DOSSIER_APERCU,
    nb_pages_max: int = NB_PAGES_MAX,
) -> list[str]:
    """Convertit les premières pages d'un PDF en images PNG.

    Retourne la liste des chemins d'images, dans l'ordre des pages.
    Retourne une liste vide si le PDF est illisible (l'aperçu est facultatif :
    il ne doit jamais empêcher la conversion).
    """
    chemin = Path(chemin_pdf)
    sortie = dossier / chemin.stem
    sortie.mkdir(parents=True, exist_ok=True)
    images: list[str] = []
    try:
        with pymupdf.open(str(chemin)) as document:
            if document.needs_pass:
                return []
            for numero, page in enumerate(document, start=1):
                if numero > nb_pages_max:
                    break
                fichier = sortie / f"page_{numero:03d}.png"
                page.get_pixmap(matrix=pymupdf.Matrix(ZOOM, ZOOM)).save(str(fichier))
                images.append(str(fichier))
    except Exception:
        return []
    return images


if __name__ == "__main__":
    if len(sys.argv) != 2:
        print('Usage : python -m journal_parle.extraction.pdf_preview "fichier.pdf"')
        sys.exit(1)
    pages = apercu_pdf(sys.argv[1])
    print(f"{len(pages)} image(s) créée(s)")
    for p in pages:
        print(" ", p)