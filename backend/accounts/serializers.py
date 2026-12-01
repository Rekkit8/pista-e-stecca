# Valida i dati ricevuti per registrazione, accesso e recupero password.
from django.contrib.auth import get_user_model
from django.contrib.auth.password_validation import validate_password
from rest_framework import serializers

User = get_user_model()


# Controlla che la password e la sua conferma coincidano.
def _uguali(dati):
    if dati["password"] != dati["password2"]:
        raise serializers.ValidationError({"password2": "Le due password non coincidono."})


class UtenteSerializer(serializers.ModelSerializer):
    nome = serializers.CharField(source="first_name")
    ruolo = serializers.CharField(read_only=True)

    class Meta:
        model = User
        fields = ["id", "email", "nome", "ruolo"]


class RegistrazioneSerializer(serializers.Serializer):
    nome = serializers.CharField(max_length=100)
    email = serializers.EmailField(max_length=254)
    password = serializers.CharField(write_only=True, trim_whitespace=False)
    password2 = serializers.CharField(write_only=True, trim_whitespace=False)

    # Normalizza l’email e impedisce la creazione di duplicati.
    def validate_email(self, valore):
        valore = valore.strip().lower()
        if User.objects.filter(email__iexact=valore).exists():
            raise serializers.ValidationError("Esiste già un account con questa email.")
        return valore

    # Controlla i dati ricevuti prima di consentire il salvataggio.
    def validate(self, dati):
        _uguali(dati)
        validate_password(dati["password"])      # lunghezza minima e password troppo comuni
        return dati

    # Crea e salva l’oggetto usando i dati già validati.
    def create(self, dati):
        # L'account nasce DISATTIVO: si attiva solo aprendo il link inviato per email
        return User.objects.create_user(
            email=dati["email"], password=dati["password"],
            first_name=dati["nome"].strip(), is_active=False)


class LoginSerializer(serializers.Serializer):
    email = serializers.EmailField()
    password = serializers.CharField(trim_whitespace=False)


class TokenLinkSerializer(serializers.Serializer):
    uid = serializers.CharField()
    token = serializers.CharField()


class RecuperoSerializer(serializers.Serializer):
    email = serializers.EmailField()


class ReimpostaSerializer(TokenLinkSerializer):
    password = serializers.CharField(write_only=True, trim_whitespace=False)
    password2 = serializers.CharField(write_only=True, trim_whitespace=False)

    # Controlla i dati ricevuti prima di consentire il salvataggio.
    def validate(self, dati):
        _uguali(dati)
        return dati
