# Filigrane

Met un filigrane sur les PDF et les images directement dans un dossier (sans parcourir ses sous-dossiers).

## Installation

Python 3.10 ou plus :

    python -m venv .venv
    .venv\Scripts\python -m pip install -r requirements.txt

## Utilisation

    .venv\Scripts\python filigrane.py                                  # fenêtres de choix
    .venv\Scripts\python filigrane.py "C:\Mes documents\Dossier"
    .venv\Scripts\python filigrane.py "C:\...\Dossier" --texte "Réservé à l'agence X"
    .venv\Scripts\python filigrane.py "C:\...\Dossier" --sortie "D:\Résultat"

- Texte par défaut, celui de DossierFacile :
  « DOCUMENTS EXCLUSIVEMENT DESTINÉS À LA LOCATION IMMOBILIÈRE ».
- Chaque fichier donne un PDF dans `<dossier>_filigrane`. Les originaux ne sont pas modifiés.
  Relancer le script remplace les PDF déjà produits.
- Formats : PDF, JPG, PNG, WEBP, BMP, TIFF. Les autres (Word, HEIC...) sont signalés et ignorés.
- Un PDF protégé par mot de passe est signalé en échec.

## Et l'API de l'État ?

L'API de FiligraneFacile (`api.filigrane.beta.gouv.fr`) était arrêtée le 27/12/2026. Le script
reprend donc le rendu de DossierFacile, dont le code est ouvert (licence MIT) :
[dossierfacile-backend](https://github.com/MTES-MCT/dossierfacile-backend). Tout se fait sur
l'ordinateur, sans envoi de documents.

Une différence : DossierFacile laisse les QR codes sans filigrane, pas ce script. Un QR code ou un
2D-Doc (avis d'imposition) peut donc devenir illisible.
