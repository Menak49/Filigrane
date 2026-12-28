"""Met un filigrane sur tous les PDF et toutes les images d'un dossier.

Le rendu reprend celui de DossierFacile (service de l'État, code source sous licence MIT :
https://github.com/MTES-MCT/dossierfacile-backend, classe BOPdfDocumentTemplate). Chaque page
devient une image, ce qui empêche de retirer le filigrane comme un simple calque du PDF.

Tout se passe sur l'ordinateur : aucun document n'est envoyé sur Internet. Les originaux ne sont
jamais modifiés.
"""

from __future__ import annotations

import argparse
import math
import random
import sys
from collections import Counter
from collections.abc import Iterator
from pathlib import Path

import pypdfium2
from PIL import Image, ImageDraw, ImageFilter, ImageFont, ImageOps, ImageSequence

TEXTE_PAR_DEFAUT = "DOCUMENTS EXCLUSIVEMENT DESTINÉS À LA LOCATION IMMOBILIÈRE"
IMAGES = {".jpg", ".jpeg", ".png", ".webp", ".bmp", ".tif", ".tiff"}
PDF = ".pdf"

RESOLUTION = 150
PAGE_A4 = (1240, 1754)
QUALITE_JPEG = 90
TAILLE_POLICE = 28
GRIS = (64, 64, 64)
ANGLE = 25
NOMBRE_DE_LIGNES = 10
LONGUEUR_MINIMALE = 128
POLICES = ("arial.ttf", "Arial.ttf", "DejaVuSans.ttf", "LiberationSans-Regular.ttf")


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


def charger_police() -> ImageFont.FreeTypeFont | ImageFont.ImageFont:
    for nom in POLICES:
        try:
            return ImageFont.truetype(nom, TAILLE_POLICE)
        except OSError:
            continue
    return ImageFont.load_default(TAILLE_POLICE)


def attenuer(calque: Image.Image, opacite: float) -> Image.Image:
    calque = calque.copy()
    calque.putalpha(calque.getchannel("A").point(lambda valeur: round(valeur * opacite)))
    return calque


def calque_de_texte(cote: int, texte: str) -> Image.Image:
    """Carré transparent rempli de lignes de texte, à espacement légèrement aléatoire."""
    motif = f"  {texte}     "
    ligne = motif * (1 + LONGUEUR_MINIMALE // len(motif))
    calque = Image.new("RGBA", (cote, cote), (*GRIS, 0))
    dessin = ImageDraw.Draw(calque)
    police = charger_police()
    while dessin.textlength(ligne, font=police) < cote:
        ligne += motif
    espacement = cote / random.uniform(8, 10)
    for numero in range(1, NOMBRE_DE_LIGNES + 1):
        dessin.text((0, numero * espacement), ligne, font=police, fill=(*GRIS, 255), anchor="ls")
    return attenuer(calque, random.uniform(0.52, 0.6))


def appliquer_filigrane(page: Image.Image, texte: str) -> Image.Image:
    """Texte incliné, plus un halo flou qui gêne l'effacement automatique."""
    cote = math.ceil(math.hypot(*page.size))
    net = calque_de_texte(cote, texte)
    flou = net.filter(ImageFilter.GaussianBlur(random.randint(45, 65) / 3))
    calque = net.rotate(ANGLE, resample=Image.Resampling.BILINEAR)
    calque.alpha_composite(attenuer(flou, random.uniform(0.75, 0.95)))
    gauche, haut = (cote - page.width) // 2, (cote - page.height) // 2
    calque = calque.crop((gauche, haut, gauche + page.width, haut + page.height))
    return Image.alpha_composite(page.convert("RGBA"), calque).convert("RGB")


def filigraner(source: Path, destination: Path, texte: str) -> None:
    pages = [appliquer_filigrane(ajuster_a_la_page(page), texte) for page in lire_pages(source)]
    if not pages:
        raise ValueError("aucune page")
    destination.parent.mkdir(parents=True, exist_ok=True)
    pages[0].save(
        destination,
        format="PDF",
        save_all=True,
        append_images=pages[1:],
        resolution=RESOLUTION,
        quality=QUALITE_JPEG,
    )


def lister_fichiers(dossier: Path, sortie: Path) -> list[Path]:
    """Tous les fichiers, sous-dossiers compris, sauf les résultats déjà produits."""
    fichiers = (chemin for chemin in dossier.rglob("*") if chemin.is_file())
    return sorted(chemin for chemin in fichiers if sortie not in chemin.parents)


def choisir_destinations(fichiers: list[Path], dossier: Path, sortie: Path) -> dict[Path, Path]:
    """Un PDF par fichier ; `a.jpg` et `a.png` donnent `a.jpg.pdf` et `a.png.pdf`."""
    sans_extension = Counter(str(fichier.with_suffix("")).lower() for fichier in fichiers)
    destinations = {}
    for fichier in fichiers:
        unique = sans_extension[str(fichier.with_suffix("")).lower()] == 1
        nom = f"{fichier.stem if unique else fichier.name}.pdf"
        destinations[fichier] = sortie / fichier.relative_to(dossier).with_name(nom)
    return destinations


def traiter_dossier(dossier: Path, sortie: Path, texte: str) -> int:
    """Filigrane tout le dossier et affiche le bilan ; renvoie le nombre d'échecs."""
    fichiers = lister_fichiers(dossier, sortie)
    acceptes = [fichier for fichier in fichiers if fichier.suffix.lower() in IMAGES | {PDF}]
    reussis = 0
    for source, destination in choisir_destinations(acceptes, dossier, sortie).items():
        try:
            filigraner(source, destination, texte)
        except Exception as erreur:
            print(f"ÉCHEC   {source.relative_to(dossier)} : {erreur}")
        else:
            reussis += 1
            print(f"ok      {source.relative_to(dossier)}")
    for fichier in sorted(set(fichiers) - set(acceptes)):
        print(f"ignoré  {fichier.relative_to(dossier)} (ni PDF ni image prise en charge)")
    print(f"\n{reussis} fichier(s) filigrané(s) sur {len(fichiers)} dans {sortie}")
    return len(acceptes) - reussis


def demander_dossier_et_texte(texte: str | None) -> tuple[Path, str]:
    """Fenêtres de choix, quand le dossier n'est pas donné en argument."""
    from tkinter import Tk, filedialog, simpledialog

    fenetre = Tk()
    fenetre.withdraw()
    dossier = filedialog.askdirectory(title="Dossier à filigraner", mustexist=True)
    if not dossier:
        raise SystemExit("Aucun dossier choisi.")
    if texte is None:
        texte = simpledialog.askstring(
            "Filigrane", "Texte du filigrane :", initialvalue=TEXTE_PAR_DEFAUT
        )
        if texte is None:
            raise SystemExit("Annulé.")
    fenetre.destroy()
    return Path(dossier), texte


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Met un filigrane sur tous les PDF et images d'un dossier."
    )
    parser.add_argument("dossier", type=Path, nargs="?", help="sans dossier, une fenêtre s'ouvre")
    parser.add_argument("-t", "--texte", help=f"par défaut : {TEXTE_PAR_DEFAUT}")
    parser.add_argument("-s", "--sortie", type=Path, help="par défaut : <dossier>_filigrane")
    args = parser.parse_args()

    dossier, texte = args.dossier, args.texte
    if dossier is None:
        dossier, texte = demander_dossier_et_texte(texte)
    texte = (texte or "").strip() or TEXTE_PAR_DEFAUT
    dossier = dossier.resolve()
    if not dossier.is_dir():
        parser.error(f"dossier introuvable : {dossier}")
    sortie = (args.sortie or dossier.with_name(f"{dossier.name}_filigrane")).resolve()
    if sortie == dossier or sortie in dossier.parents:
        parser.error("la sortie doit être un autre dossier, pour ne pas écraser les originaux")
    sys.exit(1 if traiter_dossier(dossier, sortie, texte) else 0)


if __name__ == "__main__":
    main()
