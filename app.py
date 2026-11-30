"""Interface Gradio du Journal parlé : écran de départ, puis écran d'écoute.

Lancer : python -X utf8 app.py
"""

from __future__ import annotations

import gradio as gr

from journal_parle.extraction.pdf_preview import apercu_pdf
from journal_parle.pipeline import ErreurPipeline, executer
from journal_parle.tts.tts_engine import VOIX_PAR_DEFAUT

VOIX = ["fr-FR-DeniseNeural", "fr-FR-EloiseNeural", "fr-FR-HenriNeural"]

THEME = gr.themes.Soft(
    primary_hue="teal",
    secondary_hue="orange",
    neutral_hue="slate",
    radius_size="lg",
    font=[gr.themes.GoogleFont("Inter"), "ui-sans-serif", "system-ui", "sans-serif"],
)

# Réglages de mise en page
HAUTEUR_DOCUMENT = "calc(100vh - 135px)"   # hauteur du PDF affiché
LARGEUR_MAX = "1600px"
LARGEUR_DEPART = "560px"                   # largeur de la carte de départ

CSS = f"""
.gradio-container {{ max-width: {LARGEUR_MAX} !important; margin: auto;
  padding-top: 8px !important; padding-bottom: 0 !important; }}
footer {{ display: none !important; }}
.hero {{
  display: flex; align-items: center; justify-content: space-between; gap: 16px;
  background: linear-gradient(135deg, #1F2A44 0%, #0F8B8D 100%);
  color: #ffffff; border-radius: 14px; padding: 10px 20px; margin-bottom: 6px;
}}
.hero h1 {{ color: #ffffff; margin: 0; font-size: 1.4rem; }}
.hero p {{ color: #d9f0f0; margin: 0; font-size: 0.85rem; }}
.badge {{
  white-space: nowrap; padding: 5px 12px; border-radius: 999px;
  background: #E07A2F; color: #ffffff; font-size: 0.78rem; font-weight: 600;
}}
.carte {{ border: 1px solid rgba(15, 139, 141, 0.35); border-radius: 12px;
  padding: 8px 10px; margin-bottom: 6px; }}
.titre-carte {{ font-weight: 700; font-size: 0.95rem; color: #0F8B8D; margin: 0 0 2px 0; }}
#bouton-convertir {{ font-weight: 700; min-height: 46px; }}
#depart {{ max-width: {LARGEUR_DEPART}; margin: 5vh auto 0 auto; }}
#apercu {{ height: {HAUTEUR_DOCUMENT} !important; overflow-y: auto; }}
#apercu .grid-wrap, #apercu .preview {{ max-height: 100% !important; }}
"""

ENTETE = """
<div class="hero">
  <div>
    <h1>🎧 Journal parlé</h1>
    <p>Déposez un PDF : il devient un audio MP3 avec chapitres, à écouter en suivant le document.</p>
  </div>
  <span class="badge">Contenu synthétique : voix artificielle (Edge TTS)</span>
</div>
"""


def afficher_apercu(fichier):
    """Appelée au dépôt du PDF : retourne les images des pages."""
    if fichier is None:
        return []
    return apercu_pdf(fichier)


def passer_au_resultat(fichier):
    """Premier temps du clic : bascule vers l'écran d'écoute (ou refuse sans fichier)."""
    if fichier is None:
        raise gr.Error("Dépose d'abord un fichier PDF.")
    return gr.update(visible=False), gr.update(visible=True)


def revenir():
    """Retour à l'écran de départ, avec remise à zéro."""
    return (
        gr.update(visible=True), gr.update(visible=False),  # écrans
        None, [],                                           # fichier et aperçu
        None, None, "", "",                                 # audio, MP3, chapitres, statut
    )


def convertir(fichier, voix, evaluer, progression=gr.Progress()):
    """Second temps du clic : retourne (audio, téléchargement, chapitres, message)."""
    try:
        resultat = executer(
            fichier,
            voix=voix,
            evaluer=evaluer,
            progression=lambda f, m: progression(f, desc=m),
        )
    except ErreurPipeline as erreur:
        return None, None, "", f"Erreur : {erreur}"
    except Exception as erreur:  # dernier filet : ne jamais planter devant le jury
        return None, None, "", f"Erreur inattendue : {erreur}"

    chapitres = resultat.liste_chapitres.read_text(encoding="utf-8")
    message = "Conversion terminée."
    if evaluer:
        if resultat.cer is None:
            message += " CER non calculé : le chapitre 1 dépasse 3 000 caractères."
        else:
            message += f" CER (chapitre 1, Whisper small) : {resultat.cer.cer:.1%}."
    mp3 = str(resultat.mp3_final)
    return mp3, mp3, chapitres, message


with gr.Blocks(title="Journal parlé") as demo:
    gr.HTML(ENTETE)  # barre du haut : toujours visible

    # --- Écran de départ -------------------------------------------------------
    with gr.Column(visible=True, elem_id="depart") as vue_depart:
        with gr.Group(elem_classes="carte"):
            gr.HTML('<div class="titre-carte">1. Document</div>')
            entree = gr.File(label="Document PDF", file_types=[".pdf"],
                             type="filepath", height=190)
            voix = gr.Dropdown(VOIX, value=VOIX_PAR_DEFAUT, label="Voix")
            evaluer = gr.Checkbox(label="Calculer le CER (plus lent)", value=False)
            bouton = gr.Button("Convertir en audio", variant="primary",
                               elem_id="bouton-convertir")

    # --- Écran d'écoute --------------------------------------------------------
    with gr.Row(visible=False, equal_height=False) as vue_resultat:
        with gr.Column(scale=4, min_width=280):
            with gr.Group(elem_classes="carte"):
                gr.HTML('<div class="titre-carte">2. Écoute</div>')
                message = gr.Textbox(label="Statut", interactive=False, lines=2, max_lines=2)
                audio = gr.Audio(label="Lecteur", type="filepath")
                chapitres = gr.Textbox(label="Chapitres", lines=5, max_lines=5,
                                       interactive=False)
                telechargement = gr.File(label="Télécharger le MP3", height=70)
                retour = gr.Button("← Nouveau document")
        with gr.Column(scale=7, min_width=320):
            with gr.Group(elem_classes="carte"):
                gr.HTML('<div class="titre-carte">Document lu</div>')
                apercu = gr.Gallery(label="Pages du PDF", columns=1, height=520,
                                    object_fit="contain", elem_id="apercu")

    entree.change(afficher_apercu, entree, apercu)
    bouton.click(
        passer_au_resultat, entree, [vue_depart, vue_resultat]
    ).success(
        convertir,
        [entree, voix, evaluer],
        [audio, telechargement, chapitres, message],
    )
    retour.click(
        revenir,
        None,
        [vue_depart, vue_resultat, entree, apercu, audio, telechargement, chapitres, message],
    )


def lancer(**options):
    """Lance l'interface avec le thème et le style (utilisé aussi par Colab)."""
    return demo.launch(theme=THEME, css=CSS, **options)


if __name__ == "__main__":
    lancer()