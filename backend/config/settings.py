"""Impostazioni del progetto. I valori che cambiano da un computer all'altro
(password, database, email) si leggono dal file .env."""
# Raccoglie configurazioni, sicurezza, database, email e applicazioni del progetto.
import os
import sys
from decimal import Decimal
from pathlib import Path

import certifi
from dotenv import load_dotenv

BASE_DIR = Path(__file__).resolve().parent.parent
load_dotenv(BASE_DIR / ".env")
# Il Python fornito da python.org su macOS può non trovare i CA installati dal sistema.
# Certifi fornisce l'elenco CA verificato usato da OpenSSL per il TLS SMTP.
os.environ.setdefault("SSL_CERT_FILE", certifi.where())

TESTING = "test" in sys.argv


# Converte un valore testuale di configurazione in un booleano.
def env_bool(nome, default=False):
    valore = os.environ.get(nome)
    if valore is None:
        return default
    return valore.strip().lower() in {"1", "true", "si", "sì", "yes"}


# ---------------------------------------------------------------- Sicurezza
SECRET_KEY = os.environ.get("SECRET_KEY") or "chiave-solo-per-sviluppo-non-usarla-in-produzione"
DEBUG = env_bool("DEBUG", True)
ALLOWED_HOSTS = [h.strip() for h in os.environ.get("ALLOWED_HOSTS", "localhost,127.0.0.1").split(",") if h.strip()]

FRONTEND_URL = os.environ.get("FRONTEND_URL", "http://localhost:3000").rstrip("/")
# Il browser parla con Next.js (porta 3000) che inoltra a Django: Django deve fidarsi di quell'origine
CSRF_TRUSTED_ORIGINS = [
    FRONTEND_URL,
    "http://127.0.0.1:3000",
    "http://localhost:3000",
    # Consente l'uso del sito da un altro dispositivo o browser sulla LAN locale.
    "http://192.168.1.116:3000",
]
CSRF_COOKIE_HTTPONLY = False          # il frontend deve poter leggere il token CSRF
CSRF_COOKIE_SAMESITE = "Lax"
SESSION_COOKIE_SAMESITE = "Lax"
SESSION_COOKIE_HTTPONLY = True        # JavaScript non può leggere il cookie di sessione
SESSION_COOKIE_AGE = 60 * 60 * 24 * 7
PASSWORD_RESET_TIMEOUT = 3600         # i link nelle email valgono 1 ora
DATA_UPLOAD_MAX_MEMORY_SIZE = 4 * 1024 * 1024
FILE_UPLOAD_MAX_MEMORY_SIZE = 4 * 1024 * 1024

# ---------------------------------------------------------------- Applicazioni
INSTALLED_APPS = [
    "django.contrib.admin",
    "django.contrib.auth",
    "django.contrib.contenttypes",
    "django.contrib.sessions",
    "django.contrib.messages",
    "django.contrib.staticfiles",
    "rest_framework",
    "accounts",
    "shop",
]

MIDDLEWARE = [
    "django.middleware.security.SecurityMiddleware",
    "django.contrib.sessions.middleware.SessionMiddleware",
    "django.middleware.common.CommonMiddleware",
    "django.middleware.csrf.CsrfViewMiddleware",
    "django.contrib.auth.middleware.AuthenticationMiddleware",
    "django.contrib.messages.middleware.MessageMiddleware",
    "django.middleware.clickjacking.XFrameOptionsMiddleware",
]

ROOT_URLCONF = "config.urls"
WSGI_APPLICATION = "config.wsgi.application"

TEMPLATES = [{
    "BACKEND": "django.template.backends.django.DjangoTemplates",
    "DIRS": [],
    "APP_DIRS": True,
    "OPTIONS": {"context_processors": [
        "django.template.context_processors.request",
        "django.contrib.auth.context_processors.auth",
        "django.contrib.messages.context_processors.messages",
    ]},
}]

AUTH_USER_MODEL = "accounts.User"
AUTH_PASSWORD_VALIDATORS = [
    {"NAME": "django.contrib.auth.password_validation.MinimumLengthValidator", "OPTIONS": {"min_length": 8}},
    {"NAME": "django.contrib.auth.password_validation.CommonPasswordValidator"},
]

# ---------------------------------------------------------------- Database
if os.environ.get("DB_ENGINE", "sqlite") == "mysql":
    DATABASES = {"default": {
        "ENGINE": "django.db.backends.mysql",
        "NAME": os.environ.get("DB_NAME", "hockeyshop"),
        "USER": os.environ.get("DB_USER", "root"),
        "PASSWORD": os.environ.get("DB_PASSWORD", ""),
        "HOST": os.environ.get("DB_HOST", "127.0.0.1"),
        "PORT": os.environ.get("DB_PORT", "3306"),
        "OPTIONS": {"charset": "utf8mb4"},
    }}
else:
    DATABASES = {"default": {"ENGINE": "django.db.backends.sqlite3", "NAME": BASE_DIR / "db.sqlite3"}}
DEFAULT_AUTO_FIELD = "django.db.models.BigAutoField"

# ---------------------------------------------------------------- Lingua e file statici
LANGUAGE_CODE = "it"
TIME_ZONE = "Europe/Rome"
USE_I18N = True
USE_TZ = True
STATIC_URL = "static/"

# ---------------------------------------------------------------- API (Django REST Framework)
REST_FRAMEWORK = {
    "DEFAULT_AUTHENTICATION_CLASSES": ["rest_framework.authentication.SessionAuthentication"],
    "DEFAULT_PERMISSION_CLASSES": ["rest_framework.permissions.AllowAny"],
    "DEFAULT_PAGINATION_CLASS": "rest_framework.pagination.PageNumberPagination",
    "PAGE_SIZE": 12,
    # Freni anti-abuso (richieste per indirizzo IP). Nei test sono alzati per non dare fastidio.
    "DEFAULT_THROTTLE_RATES": {
        "login": "1000/min" if TESTING else "10/min",
        "registrazione": "1000/min" if TESTING else "10/hour",
        "recupero": "1000/min" if TESTING else "5/hour",
        "checkout": "1000/min" if TESTING else "20/hour",
    },
}

# ---------------------------------------------------------------- Email
SITE_NAME = "Pista & Stecca"
EMAIL_HOST_USER = os.environ.get("EMAIL_HOST_USER", "")
EMAIL_HOST_PASSWORD = os.environ.get("EMAIL_HOST_PASSWORD", "")
if EMAIL_HOST_USER and EMAIL_HOST_PASSWORD and not TESTING:
    EMAIL_BACKEND = "django.core.mail.backends.smtp.EmailBackend"
    EMAIL_HOST = os.environ.get("EMAIL_HOST", "smtp.gmail.com")
    EMAIL_PORT = int(os.environ.get("EMAIL_PORT", "587"))
    EMAIL_USE_TLS = True
    EMAIL_TIMEOUT = 10
    DEFAULT_FROM_EMAIL = f"{SITE_NAME} <{EMAIL_HOST_USER}>"
    EMAIL_USA_LOGO = True
else:
    # Senza SMTP le email vengono stampate nel terminale (con il link da aprire)
    EMAIL_BACKEND = "django.core.mail.backends.console.EmailBackend" if not TESTING else "django.core.mail.backends.locmem.EmailBackend"
    DEFAULT_FROM_EMAIL = f"{SITE_NAME} <noreply@localhost>"
    EMAIL_USA_LOGO = TESTING
MODALITA_SVILUPPO = env_bool("MODALITA_SVILUPPO", False)

# ---------------------------------------------------------------- Regole del negozio
SPEDIZIONE_COSTO = Decimal("7.90")
SPEDIZIONE_GRATIS_SOPRA = Decimal("100.00")
CONSEGNA_STIMA_GIORNI = 5          # stima alla creazione dell'ordine
CONSEGNA_DOPO_SPEDIZIONE_GIORNI = 2  # consegna prevista quando l'ordine parte
MAX_IMMAGINE = 2 * 1024 * 1024     # 2 MB
