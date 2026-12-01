# Definisce il modello utente personalizzato e la creazione sicura degli account.
from django.contrib.auth.models import AbstractUser, BaseUserManager
from django.db import models


# Crea utenti e superutenti applicando le regole del modello personalizzato.
class UserManager(BaseUserManager):
    """Gestisce la creazione degli utenti: si accede con l'email, non con uno username."""
    use_in_migrations = True

    # Metodo _crea: completa la gestione di usermanager.
    def _crea(self, email, password, **extra):
        if not email:
            raise ValueError("L'email è obbligatoria")
        utente = self.model(email=self.normalize_email(email).lower(), **extra)
        utente.set_password(password)          # salva l'hash, mai la password
        utente.save(using=self._db)
        return utente

    # Metodo create_user: completa la gestione di usermanager.
    def create_user(self, email, password=None, **extra):
        extra.setdefault("is_staff", False)
        extra.setdefault("is_superuser", False)
        return self._crea(email, password, **extra)

    # Metodo create_superuser: completa la gestione di usermanager.
    def create_superuser(self, email, password=None, **extra):
        extra.setdefault("is_staff", True)
        extra.setdefault("is_superuser", True)
        return self._crea(email, password, **extra)


# Definisce i campi dell’utente e usa l’email come identificativo di accesso.
class User(AbstractUser):
    """Utente del negozio. Due ruoli: 'cliente' (utente base) e 'gestore' (is_staff)."""
    username = None
    email = models.EmailField("email", unique=True)
    telefono = models.CharField(max_length=30, blank=True)

    USERNAME_FIELD = "email"
    REQUIRED_FIELDS = ["first_name"]
    objects = UserManager()

    # Metodo ruolo: completa la gestione di user.
    @property
    def ruolo(self):
        return "gestore" if self.is_staff else "cliente"

    # Restituisce una descrizione leggibile dell’oggetto.
    def __str__(self):
        return self.email
