"""Met un filigrane sur tous les PDF et toutes les images d'un dossier.

Le rendu reprend celui de DossierFacile (service de l'État, code source sous licence MIT :
https://github.com/MTES-MCT/dossierfacile-backend, classe BOPdfDocumentTemplate). Chaque page
devient une image, ce qui empêche de retirer le filigrane comme un simple calque du PDF.

Tout se passe sur l'ordinateur : aucun document n'est envoyé sur Internet. Les originaux ne sont
jamais modifiés.
"""

from __future__ import annotations

from collections.abc import Iterator
from pathlib import Path

import pypdfium2
from PIL import Image, ImageOps, ImageSequence

PDF = ".pdf"

PAGE_A4 = (1240, 1754)


def lire_pages(fichier: Path) -> Iterator[Image.Image]:
    """Les pages d'un PDF, ou l'image (toutes ses pages pour un TIFF), en couleurs."""
    if fichier.suffix.lower() == PDF:
        with pypdfium2.PdfDocument(fichier) as document:
            for page in document:
                echelle = 2 * max(PAGE_A4) / max(page.get_size())
                yield page.render(scale=echelle).to_pil().convert("RGB")
        return
    with Image.open(fichier) as image:
        for vue in ImageSequence.Iterator(image):
            yield sur_fond_blanc(ImageOps.exif_transpose(vue))


def sur_fond_blanc(image: Image.Image) -> Image.Image:
    """Remplace la transparence par du blanc (sinon elle deviendrait noire)."""
    image = image.convert("RGBA")
    fond = Image.new("RGBA", image.size, "white")
    return Image.alpha_composite(fond, image).convert("RGB")


def ajuster_a_la_page(image: Image.Image) -> Image.Image:
    """Centre l'image sur une page A4, en portrait ou en paysage selon sa forme."""
    page = PAGE_A4 if image.height >= image.width else PAGE_A4[::-1]
    return ImageOps.pad(image, page, color="white")
