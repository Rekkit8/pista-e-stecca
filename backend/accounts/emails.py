"""Invio delle email HTML (conferma account, recupero password)."""
# Prepara e invia email HTML per account, recupero password e ordini.
import os
import smtplib

from django.conf import settings
from django.contrib.auth.tokens import default_token_generator
from django.core.mail import EmailMultiAlternatives
from django.template.loader import render_to_string
from django.utils.encoding import force_bytes
from django.utils.http import urlsafe_base64_encode

from .tokens import conferma_token

LOGO = os.path.join(os.path.dirname(__file__), "static", "accounts", "logo-email.png")


# Estende il messaggio email per incorporare il logo del sito.
class EmailConLogo(EmailMultiAlternatives):
    """Email testo + HTML in cui il logo viaggia DENTRO il messaggio (multipart/related) e l'HTML
    lo richiama con src="cid:logo". (Django 6 non permette più di farlo con mixed_subtype.)"""
    logo = None

    # Metodo message: completa la gestione di emailconlogo.
    def message(self, *args, **kwargs):
        messaggio = super().message(*args, **kwargs)
        if self.logo:
            parte_html = messaggio.get_body(preferencelist=("html",))
            parte_html.add_related(self.logo, "image", "png", cid="<logo>",
                                   disposition="inline", filename="logo.png")
        return messaggio


def invia_email_azione(utente, oggetto, titolo, intro, pulsante, url, scadenza_minuti, piede):
    """Email con un pulsante: versione testo + versione HTML con il logo incorporato.
    Ritorna True se è stata consegnata al server di posta."""
    testo = (f"Ciao {utente.first_name},\n\n{intro}\n\n{url}\n\n"
             f"Il link è valido per {scadenza_minuti} minuti.\n\n{piede}")
    html = render_to_string("accounts/email_azione.html", {
        "nome": utente.first_name, "titolo": titolo, "intro": intro, "pulsante": pulsante,
        "url": url, "scadenza": scadenza_minuti, "piede": piede,
        "sito": settings.SITE_NAME, "con_logo": settings.EMAIL_USA_LOGO,
    })
    messaggio = EmailConLogo(oggetto, testo, settings.DEFAULT_FROM_EMAIL, [utente.email])
    messaggio.attach_alternative(html, "text/html")
    if settings.EMAIL_USA_LOGO:
        with open(LOGO, "rb") as f:
            messaggio.logo = f.read()
    try:
        inviata = bool(messaggio.send())
        # La console stampa il messaggio nel terminale, ma non lo consegna all'indirizzo email.
        smtp_attivo = settings.EMAIL_BACKEND == "django.core.mail.backends.smtp.EmailBackend"
        return inviata and smtp_attivo
    except (OSError, smtplib.SMTPException) as errore:
        print("Invio email fallito:", errore)
        return False


# Genera la coppia identificativo/token associata a un utente.
def _coppia_uid_token(utente, generatore):
    return urlsafe_base64_encode(force_bytes(utente.pk)), generatore.make_token(utente)


def invia_conferma_account(utente):
    """Ritorna (inviata, link)."""
    uid, token = _coppia_uid_token(utente, conferma_token)
    link = f"{settings.FRONTEND_URL}/conferma/{uid}/{token}"
    inviata = invia_email_azione(
        utente, f"Conferma il tuo account - {settings.SITE_NAME}",
        titolo="Conferma il tuo account",
        intro="Grazie per esserti registrato. Per attivare l'account basta un clic: "
              "conferma che questo indirizzo email è tuo.",
        pulsante="Conferma l'account", url=link, scadenza_minuti=settings.PASSWORD_RESET_TIMEOUT // 60,
        piede=f"Hai ricevuto questa email perché {utente.email} è stato usato per registrarsi a "
              f"{settings.SITE_NAME}. Se non sei stato tu, ignora questo messaggio: l'account non verrà attivato.")
    if not inviata:
        print("Link di conferma (email non inviata):", link)
    return inviata, link


# Prepara e invia il link temporaneo per cambiare password.
def invia_recupero_password(utente):
    uid, token = _coppia_uid_token(utente, default_token_generator)
    link = f"{settings.FRONTEND_URL}/reimposta-password/{uid}/{token}"
    inviata = invia_email_azione(
        utente, f"Reimposta la tua password - {settings.SITE_NAME}",
        titolo="Reimposta la tua password",
        intro="Hai chiesto di cambiare la password del tuo account. Usa il pulsante per sceglierne una nuova.",
        pulsante="Scegli una nuova password", url=link, scadenza_minuti=settings.PASSWORD_RESET_TIMEOUT // 60,
        piede=f"Hai ricevuto questa email perché è stato chiesto il recupero della password per {utente.email}. "
              "Se non sei stato tu, ignora questo messaggio: la tua password non cambia.")
    if not inviata:
        print("Link recupero password (email non inviata):", link)
    return inviata, link


def invia_email_ordine(ordine, aggiornamento=False, nota=""):
    """Email HTML curata per conferma ordine e aggiornamenti del gestore."""
    from django.template.loader import render_to_string

    utente = ordine.utente
    stato = ordine.get_stato_display()
    if aggiornamento:
        oggetto = f"Aggiornamento ordine {ordine.numero} - {settings.SITE_NAME}"
        titolo = "Aggiornamento del tuo ordine"
        intro = f"Lo stato dell'ordine {ordine.numero} è stato aggiornato: {stato.lower()}."
    else:
        oggetto = f"Ordine {ordine.numero} confermato - {settings.SITE_NAME}"
        titolo = "Abbiamo ricevuto il tuo ordine"
        intro = f"Grazie per aver scelto {settings.SITE_NAME}. Il tuo ordine è stato registrato correttamente."

    righe = [{"nome": r.nome_prodotto, "quantita": r.quantita, "prezzo": r.prezzo_unitario,
              "subtotale": r.subtotale} for r in ordine.elementi.all()]
    metodo = {"carta": "Carta (pagamento simulato)", "contrassegno": "Pagamento alla consegna",
              "bonifico": "Bonifico bancario"}.get(ordine.pagamento_metodo, ordine.pagamento_metodo)
    url = f"{settings.FRONTEND_URL.rstrip('/')}/ordini/{ordine.pk}"
    testo = (f"Ciao {utente.first_name or 'cliente'},\n\n{intro}\n\nOrdine: {ordine.numero}\nStato: {stato}\n"
             f"Totale: € {ordine.totale:.2f}\nPagamento: {metodo}\n\nSegui l'ordine: {url}\n\n{settings.SITE_NAME}")
    html = render_to_string("accounts/email_ordine.html", {
        "sito": settings.SITE_NAME, "nome": utente.first_name or "cliente", "titolo": titolo,
        "intro": intro, "ordine": ordine, "righe": righe, "stato": stato, "metodo": metodo,
        "url_ordine": url, "aggiornamento": aggiornamento, "nota": nota,
        "con_logo": settings.EMAIL_USA_LOGO,
    })
    messaggio = EmailConLogo(oggetto, testo, settings.DEFAULT_FROM_EMAIL, [utente.email])
    messaggio.attach_alternative(html, "text/html")
    if settings.EMAIL_USA_LOGO:
        try:
            with open(LOGO, "rb") as f:
                messaggio.logo = f.read()
        except OSError as errore:
            print("Logo email non disponibile:", errore)
    try:
        inviata = bool(messaggio.send())
        # Il backend console è utile per provare il template, ma non recapita al cliente.
        smtp_attivo = settings.EMAIL_BACKEND == "django.core.mail.backends.smtp.EmailBackend"
        return inviata and smtp_attivo
    except (OSError, smtplib.SMTPException) as errore:
        print(f"Invio email ordine {ordine.numero} fallito:", errore)
        return False


def link_di_sviluppo(inviata, link):
    """Solo per le prove: restituisce il link da mostrare a schermo quando non c'è un SMTP vero
    (le email finiscono nel terminale) o quando l'invio è fallito."""
    smtp_attivo = settings.EMAIL_BACKEND == "django.core.mail.backends.smtp.EmailBackend"
    if settings.MODALITA_SVILUPPO and (not smtp_attivo or not inviata):
        return link
    return None
