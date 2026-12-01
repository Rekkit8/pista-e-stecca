# Crea token specifici per confermare gli indirizzi email degli account.
from django.contrib.auth.tokens import PasswordResetTokenGenerator


# Personalizza la generazione dei token di conferma account.
class ConfermaEmailToken(PasswordResetTokenGenerator):
    """Token firmato per il link di conferma email.

    L'impronta include is_active: appena l'account viene attivato il token cambia,
    quindi il link funziona una sola volta. Scade dopo PASSWORD_RESET_TIMEOUT secondi."""
    key_salt = "accounts.ConfermaEmailToken"

    # Metodo _make_hash_value: completa la gestione di confermaemailtoken.
    def _make_hash_value(self, user, timestamp):
        return f"{user.pk}{user.email}{user.is_active}{timestamp}"


conferma_token = ConfermaEmailToken()
