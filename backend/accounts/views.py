# Implementa le richieste API per autenticazione, registrazione e gestione sessioni.
from django.conf import settings
from django.contrib.auth import get_user_model, login, logout
from django.contrib.auth.password_validation import validate_password
from django.contrib.auth.tokens import default_token_generator
from django.core.exceptions import ValidationError as DjangoValidationError
from django.utils.decorators import method_decorator
from django.utils.encoding import force_str
from django.utils.http import urlsafe_base64_decode
from django.views.decorators.csrf import ensure_csrf_cookie
from rest_framework import status
from rest_framework.permissions import AllowAny, IsAuthenticated
from rest_framework.response import Response
from rest_framework.throttling import ScopedRateThrottle
from rest_framework.views import APIView

from .emails import invia_conferma_account, invia_recupero_password, link_di_sviluppo
from .serializers import (LoginSerializer, RecuperoSerializer, RegistrazioneSerializer,
                          ReimpostaSerializer, TokenLinkSerializer, UtenteSerializer)
from .tokens import conferma_token

User = get_user_model()


def utente_da_uid(uid):
    """Trova l'utente dal codice nel link, oppure None se il codice è falso."""
    try:
        return User.objects.get(pk=force_str(urlsafe_base64_decode(uid)))
    except (TypeError, ValueError, OverflowError, User.DoesNotExist):
        return None


# Fornisce al browser il cookie CSRF richiesto dalle operazioni che modificano dati.
class CsrfView(APIView):
    """Imposta il cookie csrftoken: il frontend lo rimanda nell'intestazione X-CSRFToken."""
    authentication_classes = []
    permission_classes = [AllowAny]

    # Gestisce una richiesta di lettura e restituisce i dati consentiti.
    @method_decorator(ensure_csrf_cookie)
    def get(self, request):
        return Response({"ok": True})


# Restituisce i dati dell’utente che ha effettuato l’accesso.
class MeView(APIView):
    """Chi sono? Sempre 200: 'utente' è null se non sei collegato."""
    # Gestisce una richiesta di lettura e restituisce i dati consentiti.
    def get(self, request):
        if request.user.is_authenticated:
            return Response({"utente": UtenteSerializer(request.user).data})
        return Response({"utente": None})


# Crea un account non attivo e avvia l’invio della conferma email.
class RegistrazioneView(APIView):
    authentication_classes = []
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "registrazione"

    # Gestisce l’invio di dati e l’operazione richiesta dal client.
    def post(self, request):
        serializer = RegistrazioneSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        utente = serializer.save()
        inviata, link = invia_conferma_account(utente)
        return Response({"inviata": inviata, "email": utente.email,
                         "link_sviluppo": link_di_sviluppo(inviata, link)},
                        status=status.HTTP_201_CREATED)


# Convalida il token ricevuto via email e attiva l’account.
class ConfermaView(APIView):
    authentication_classes = []

    # Gestisce l’invio di dati e l’operazione richiesta dal client.
    def post(self, request):
        serializer = TokenLinkSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        utente = utente_da_uid(serializer.validated_data["uid"])
        if utente is None or not conferma_token.check_token(utente, serializer.validated_data["token"]):
            return Response({"detail": "Link non valido o scaduto."}, status=status.HTTP_400_BAD_REQUEST)
        utente.is_active = True
        utente.save(update_fields=["is_active"])
        return Response({"detail": "Account attivato: ora puoi accedere."})


# Verifica le credenziali e apre la sessione dell’utente.
class LoginView(APIView):
    authentication_classes = []
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "login"

    # Gestisce l’invio di dati e l’operazione richiesta dal client.
    def post(self, request):
        serializer = LoginSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        email = serializer.validated_data["email"].strip().lower()
        password = serializer.validated_data["password"]

        utente = User.objects.filter(email__iexact=email).first()
        if utente is None:
            User().set_password(password)      # stesso tempo di risposta anche se l'email non esiste
            password_ok = False
        else:
            password_ok = utente.check_password(password)
        if not password_ok:
            return Response({"detail": "Email o password errati."}, status=status.HTTP_401_UNAUTHORIZED)
        if not utente.is_active:
            return Response({"detail": "Account non ancora attivo: apri il link che ti abbiamo inviato per email.",
                             "codice": "non_attivo"}, status=status.HTTP_403_FORBIDDEN)

        login(request, utente)                 # crea la sessione (cookie sessionid)
        return Response({"utente": UtenteSerializer(utente).data})


# Chiude la sessione autenticata.
class LogoutView(APIView):
    permission_classes = [IsAuthenticated]

    # Gestisce l’invio di dati e l’operazione richiesta dal client.
    def post(self, request):
        logout(request)
        return Response({"ok": True})


# Richiede il link per reimpostare la password.
class RecuperoPasswordView(APIView):
    authentication_classes = []
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "recupero"

    # Gestisce l’invio di dati e l’operazione richiesta dal client.
    def post(self, request):
        serializer = RecuperoSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        utente = User.objects.filter(email__iexact=serializer.validated_data["email"].strip(),
                                     is_active=True).first()
        link, inviata = None, True
        if utente:
            inviata, link = invia_recupero_password(utente)
        # Risposta identica sia che l'account esista sia che non esista (nessuno può scoprire chi è iscritto)
        return Response({"detail": "Se l'indirizzo è iscritto, riceverai un'email con le istruzioni.",
                         "link_sviluppo": link_di_sviluppo(inviata, link) if utente else None})


# Convalida il token di recupero e salva la nuova password.
class ReimpostaPasswordView(APIView):
    authentication_classes = []

    # Gestisce l’invio di dati e l’operazione richiesta dal client.
    def post(self, request):
        serializer = ReimpostaSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        dati = serializer.validated_data
        utente = utente_da_uid(dati["uid"])
        if utente is None or not default_token_generator.check_token(utente, dati["token"]):
            return Response({"detail": "Link non valido o scaduto."}, status=status.HTTP_400_BAD_REQUEST)
        try:
            validate_password(dati["password"], utente)
        except DjangoValidationError as errore:
            return Response({"password": list(errore.messages)}, status=status.HTTP_400_BAD_REQUEST)
        utente.set_password(dati["password"])
        utente.save(update_fields=["password"])    # il cambio password invalida anche il vecchio link
        return Response({"detail": "Password aggiornata: ora puoi accedere."})
