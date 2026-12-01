# Raccoglie funzioni condivise per immagini, spedizione e slug dei prodotti.
from decimal import Decimal

from django.conf import settings
from django.utils.text import slugify


def tipo_immagine(dati):
    """Riconosce JPG, PNG e WebP dai primi byte del file, senza fidarsi dell'estensione
    o del tipo dichiarato dal browser. Ritorna il mimetype oppure None."""
    if dati.startswith(b"\xff\xd8\xff"):
        return "image/jpeg"
    if dati.startswith(b"\x89PNG\r\n\x1a\n"):
        return "image/png"
    if dati[:4] == b"RIFF" and dati[8:12] == b"WEBP":
        return "image/webp"
    return None


def calcola_spedizione(subtotale):
    """Spedizione gratuita sopra la soglia, altrimenti costo fisso."""
    if subtotale <= 0 or subtotale >= settings.SPEDIZIONE_GRATIS_SOPRA:
        return Decimal("0.00")
    return settings.SPEDIZIONE_COSTO


# Genera uno slug URL non duplicato per un oggetto.
def slug_unico(modello, testo, escludi_pk=None):
    base = slugify(testo)[:120] or "prodotto"
    slug, n = base, 2
    while modello.objects.filter(slug=slug).exclude(pk=escludi_pk).exists():
        slug = f"{base}-{n}"
        n += 1
    return slug


def url_immagine(prodotto, ha_immagine):
    """Indirizzo dell'immagine servita dal database (con la data per aggiornare la cache del browser)."""
    if not ha_immagine:
        return None
    return f"/api/prodotti/{prodotto.pk}/immagine/?v={int(prodotto.aggiornato_il.timestamp())}"
