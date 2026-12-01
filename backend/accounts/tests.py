# Verifica registrazione, conferma email, login, CSRF e recupero password.
import re
from unittest import mock

from django.contrib.auth import get_user_model
from django.core import mail
from django.core.cache import cache
from django.test import override_settings
from rest_framework.test import APIClient, APITestCase
from rest_framework.throttling import ScopedRateThrottle

User = get_user_model()
PASSWORD = "UnaPasswordSicura!42"


# Funzione di supporto dati registrazione.
def dati_registrazione(**extra):
    base = {"nome": "Luca", "email": "luca@example.com", "password": PASSWORD, "password2": PASSWORD}
    base.update(extra)
    return base


# Funzione di supporto uid token da email.
def uid_token_da_email(messaggio):
    trovato = re.search(r"/(?:conferma|reimposta-password)/([^/\s]+)/([^/\s]+)", messaggio.body)
    return trovato.group(1), trovato.group(2)


class RegistrazioneTests(APITestCase):
    # Metodo setUp: completa la gestione di registrazione.
    def setUp(self):
        cache.clear()

    # Verifica il comportamento: registrazione crea utente disattivo e invia email.
    def test_registrazione_crea_utente_disattivo_e_invia_email(self):
        r = self.client.post("/api/auth/registrazione/", dati_registrazione(), format="json")
        self.assertEqual(r.status_code, 201)
        utente = User.objects.get(email="luca@example.com")
        self.assertFalse(utente.is_active)
        self.assertFalse(utente.is_staff)
        self.assertEqual(utente.ruolo, "cliente")
        self.assertNotEqual(utente.password, PASSWORD)             # nel database c'è solo l'hash
        self.assertTrue(utente.password.startswith("pbkdf2_"))
        self.assertEqual(len(mail.outbox), 1)
        messaggio = mail.outbox[0]
        self.assertEqual(messaggio.to, ["luca@example.com"])
        self.assertIn("/conferma/", messaggio.body)
        html = messaggio.alternatives[0][0]
        self.assertIn("Conferma l&#x27;account", html)
        self.assertIn("cid:logo", html)
        self.assertTrue(any(p.get("Content-ID") == "<logo>" for p in messaggio.message().walk()))

    # Verifica il comportamento: validazioni.
    def test_validazioni(self):
        r = self.client.post("/api/auth/registrazione/", dati_registrazione(password2="diversa"), format="json")
        self.assertEqual(r.status_code, 400)
        self.assertIn("password2", r.json())
        r = self.client.post("/api/auth/registrazione/", dati_registrazione(password="12345678", password2="12345678"), format="json")
        self.assertEqual(r.status_code, 400)                        # password troppo comune
        r = self.client.post("/api/auth/registrazione/", dati_registrazione(email="non-una-mail"), format="json")
        self.assertEqual(r.status_code, 400)
        self.assertEqual(User.objects.count(), 0)

    # Verifica il comportamento: email gia usata anche con maiuscole.
    def test_email_gia_usata_anche_con_maiuscole(self):
        User.objects.create_user("luca@example.com", PASSWORD, first_name="Luca")
        r = self.client.post("/api/auth/registrazione/", dati_registrazione(email="LUCA@Example.com"), format="json")
        self.assertEqual(r.status_code, 400)
        self.assertIn("email", r.json())

    # Verifica il comportamento: conferma attiva l account una sola volta.
    def test_conferma_attiva_l_account_una_sola_volta(self):
        self.client.post("/api/auth/registrazione/", dati_registrazione(), format="json")
        uid, token = uid_token_da_email(mail.outbox[0])
        r = self.client.post("/api/auth/login/", {"email": "luca@example.com", "password": PASSWORD}, format="json")
        self.assertEqual(r.status_code, 403)
        self.assertEqual(r.json()["codice"], "non_attivo")
        self.assertEqual(self.client.post("/api/auth/conferma/", {"uid": uid, "token": "falso"}, format="json").status_code, 400)
        self.assertEqual(self.client.post("/api/auth/conferma/", {"uid": "xx", "token": token}, format="json").status_code, 400)
        self.assertEqual(self.client.post("/api/auth/conferma/", {"uid": uid, "token": token}, format="json").status_code, 200)
        self.assertTrue(User.objects.get(email="luca@example.com").is_active)
        self.assertEqual(self.client.post("/api/auth/conferma/", {"uid": uid, "token": token}, format="json").status_code, 400)

    # Verifica il comportamento: link di sviluppo solo se richiesto.
    @override_settings(MODALITA_SVILUPPO=True, EMAIL_HOST_USER="")
    def test_link_di_sviluppo_solo_se_richiesto(self):
        r = self.client.post("/api/auth/registrazione/", dati_registrazione(), format="json")
        self.assertIn("/conferma/", r.json()["link_sviluppo"])

    # Verifica il comportamento: nessun link in risposta di default.
    def test_nessun_link_in_risposta_di_default(self):
        r = self.client.post("/api/auth/registrazione/", dati_registrazione(), format="json")
        self.assertIsNone(r.json()["link_sviluppo"])


class LoginTests(APITestCase):
    # Metodo setUp: completa la gestione di login.
    def setUp(self):
        cache.clear()
        self.utente = User.objects.create_user("anna@example.com", PASSWORD, first_name="Anna")

    # Verifica il comportamento: login logout e me.
    def test_login_logout_e_me(self):
        self.assertIsNone(self.client.get("/api/auth/me/").json()["utente"])
        r = self.client.post("/api/auth/login/", {"email": "ANNA@example.com", "password": PASSWORD}, format="json")
        self.assertEqual(r.status_code, 200)
        self.assertEqual(r.json()["utente"], {"id": self.utente.pk, "email": "anna@example.com", "nome": "Anna", "ruolo": "cliente"})
        self.assertTrue(r.cookies["sessionid"]["httponly"])
        self.assertEqual(self.client.get("/api/auth/me/").json()["utente"]["email"], "anna@example.com")
        self.assertEqual(self.client.post("/api/auth/logout/").status_code, 200)
        self.assertIsNone(self.client.get("/api/auth/me/").json()["utente"])

    # Verifica il comportamento: errori identici per email inesistente e password errata.
    def test_errori_identici_per_email_inesistente_e_password_errata(self):
        a = self.client.post("/api/auth/login/", {"email": "anna@example.com", "password": "sbagliata"}, format="json")
        b = self.client.post("/api/auth/login/", {"email": "nessuno@example.com", "password": "sbagliata"}, format="json")
        self.assertEqual((a.status_code, a.json()), (b.status_code, b.json()))
        self.assertEqual(a.status_code, 401)

    # Verifica il comportamento: logout richiede login.
    def test_logout_richiede_login(self):
        self.assertIn(self.client.post("/api/auth/logout/").status_code, (401, 403))

    # Verifica il comportamento: freno ai tentativi di login.
    def test_freno_ai_tentativi_di_login(self):
        with mock.patch.dict(ScopedRateThrottle.THROTTLE_RATES, {"login": "3/min"}):
            cache.clear()
            codici = [self.client.post("/api/auth/login/", {"email": "anna@example.com", "password": "x"}, format="json").status_code
                      for _ in range(5)]
        self.assertEqual(codici, [401, 401, 401, 429, 429])

    # Verifica il comportamento: csrf obbligatorio per utenti collegati.
    def test_csrf_obbligatorio_per_utenti_collegati(self):
        client = APIClient(enforce_csrf_checks=True)
        client.post("/api/auth/login/", {"email": "anna@example.com", "password": PASSWORD}, format="json")
        r = client.post("/api/carrello/elementi/", {"prodotto_id": 1}, format="json")
        self.assertEqual(r.status_code, 403)
        self.assertIn("CSRF", r.json()["detail"])
        client.get("/api/auth/csrf/")
        token = client.cookies["csrftoken"].value
        r = client.post("/api/carrello/elementi/", {"prodotto_id": 1}, format="json", HTTP_X_CSRFTOKEN=token)
        self.assertNotEqual(r.json().get("detail"), "CSRF Failed: CSRF token missing.")
        self.assertIn(r.status_code, (400, 404, 201))     # il token è valido: ora decide la logica del carrello


class RecuperoPasswordTests(APITestCase):
    # Metodo setUp: completa la gestione di recuperopassword.
    def setUp(self):
        cache.clear()
        self.utente = User.objects.create_user("anna@example.com", PASSWORD, first_name="Anna")

    # Verifica il comportamento: risposta identica con o senza account.
    def test_risposta_identica_con_o_senza_account(self):
        a = self.client.post("/api/auth/recupero-password/", {"email": "anna@example.com"}, format="json")
        b = self.client.post("/api/auth/recupero-password/", {"email": "nessuno@example.com"}, format="json")
        self.assertEqual((a.status_code, a.json()), (b.status_code, b.json()))
        self.assertEqual(len(mail.outbox), 1)                 # la mail parte solo per l'account che esiste

    # Verifica il comportamento: account non attivo non riceve email.
    def test_account_non_attivo_non_riceve_email(self):
        User.objects.create_user("inattivo@example.com", PASSWORD, first_name="X", is_active=False)
        self.client.post("/api/auth/recupero-password/", {"email": "inattivo@example.com"}, format="json")
        self.assertEqual(len(mail.outbox), 0)

    # Verifica il comportamento: reimposta password e link monouso.
    def test_reimposta_password_e_link_monouso(self):
        self.client.post("/api/auth/recupero-password/", {"email": "anna@example.com"}, format="json")
        uid, token = uid_token_da_email(mail.outbox[0])
        nuova = "NuovaPassword!2026x"
        debole = self.client.post("/api/auth/reimposta-password/", {"uid": uid, "token": token, "password": "12345678", "password2": "12345678"}, format="json")
        self.assertEqual(debole.status_code, 400)
        diverse = self.client.post("/api/auth/reimposta-password/", {"uid": uid, "token": token, "password": nuova, "password2": "altra"}, format="json")
        self.assertEqual(diverse.status_code, 400)
        r = self.client.post("/api/auth/reimposta-password/", {"uid": uid, "token": token, "password": nuova, "password2": nuova}, format="json")
        self.assertEqual(r.status_code, 200)
        self.assertEqual(self.client.post("/api/auth/login/", {"email": "anna@example.com", "password": PASSWORD}, format="json").status_code, 401)
        self.assertEqual(self.client.post("/api/auth/login/", {"email": "anna@example.com", "password": nuova}, format="json").status_code, 200)
        riuso = self.client.post("/api/auth/reimposta-password/", {"uid": uid, "token": token, "password": nuova + "1", "password2": nuova + "1"}, format="json")
        self.assertEqual(riuso.status_code, 400)

    # Verifica il comportamento: token di conferma non vale per il recupero.
    def test_token_di_conferma_non_vale_per_il_recupero(self):
        from .tokens import conferma_token
        from django.utils.encoding import force_bytes
        from django.utils.http import urlsafe_base64_encode
        uid = urlsafe_base64_encode(force_bytes(self.utente.pk))
        r = self.client.post("/api/auth/reimposta-password/", {"uid": uid, "token": conferma_token.make_token(self.utente),
                                                              "password": "NuovaPassword!2026x", "password2": "NuovaPassword!2026x"}, format="json")
        self.assertEqual(r.status_code, 400)
