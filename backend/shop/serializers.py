# Valida e converte i dati scambiati tra API, database e frontend.
import re
from decimal import Decimal

from django.contrib.auth import get_user_model
from django.contrib.auth.password_validation import validate_password
from django.core.exceptions import ValidationError as DjangoValidationError
from rest_framework import serializers

from .models import Categoria, Marca, Ordine, Prodotto, Riordino
from .payments import errori_carta
from .utils import slug_unico, tipo_immagine, url_immagine

User = get_user_model()


class CategoriaSerializer(serializers.ModelSerializer):
    numero_prodotti = serializers.IntegerField(read_only=True)

    class Meta:
        model = Categoria
        fields = ["id", "nome", "slug", "numero_prodotti"]


class MarcaSerializer(serializers.ModelSerializer):
    numero_prodotti = serializers.IntegerField(read_only=True)

    class Meta:
        model = Marca
        fields = ["id", "nome", "slug", "paese", "bandiera", "sito_url", "logo_url", "descrizione", "numero_prodotti"]


class MarcaMiniSerializer(serializers.ModelSerializer):
    class Meta:
        model = Marca
        fields = ["id", "nome", "slug", "paese", "bandiera", "sito_url", "logo_url"]


class ProdottoSerializer(serializers.ModelSerializer):
    categoria = CategoriaSerializer(read_only=True)
    marca = MarcaMiniSerializer(read_only=True)
    immagine_url = serializers.SerializerMethodField()
    disponibile = serializers.SerializerMethodField()

    class Meta:
        model = Prodotto
        fields = ["id", "nome", "slug", "descrizione", "prezzo", "giacenza", "categoria", "marca",
                  "codice_prodotto", "fonte_url", "foto_url", "caratteristiche", "nota_disciplina",
                  "immagine_url", "disponibile"]

    # Restituisce l’indirizzo da cui il frontend può caricare l’immagine.
    def get_immagine_url(self, obj):
        if obj.foto_url:
            return obj.foto_url
        ha = getattr(obj, "con_immagine", None)
        return url_immagine(obj, bool(obj.immagine) if ha is None else ha)

    # Calcola se il prodotto può essere aggiunto al carrello.
    def get_disponibile(self, obj):
        return obj.giacenza > 0


class ProdottoMiniSerializer(ProdottoSerializer):
    """Versione ridotta, usata dentro carrello e ordini."""
    class Meta(ProdottoSerializer.Meta):
        fields = ["id", "nome", "slug", "prezzo", "giacenza", "immagine_url", "foto_url"]


# ------------------------------------------------------------------ Ordini
class ElementoOrdineSerializer(serializers.Serializer):
    prodotto_id = serializers.IntegerField(read_only=True)
    nome_prodotto = serializers.CharField(read_only=True)
    prezzo_unitario = serializers.DecimalField(max_digits=8, decimal_places=2, read_only=True)
    quantita = serializers.IntegerField(read_only=True)
    subtotale = serializers.DecimalField(max_digits=10, decimal_places=2, read_only=True)


class EventoOrdineSerializer(serializers.Serializer):
    stato = serializers.CharField(read_only=True)
    stato_label = serializers.CharField(source="get_stato_display", read_only=True)
    nota = serializers.CharField(read_only=True)
    creato_il = serializers.DateTimeField(read_only=True)


PERCORSO = [Ordine.Stato.PAGATO, Ordine.Stato.IN_PREPARAZIONE, Ordine.Stato.SPEDITO, Ordine.Stato.CONSEGNATO]


# Prepara i dati dell’ordine e il percorso di avanzamento per il cliente.
class OrdineSerializer(serializers.ModelSerializer):
    numero = serializers.CharField(read_only=True)
    stato_label = serializers.CharField(source="get_stato_display", read_only=True)
    elementi = ElementoOrdineSerializer(many=True, read_only=True)
    eventi = EventoOrdineSerializer(many=True, read_only=True)
    percorso = serializers.SerializerMethodField()

    class Meta:
        model = Ordine
        fields = ["id", "numero", "stato", "stato_label", "creato_il", "spese_spedizione", "totale",
                  "nome_spedizione", "indirizzo", "citta", "cap", "telefono",
                  "pagamento_circuito", "pagamento_ultime4", "pagamento_metodo",
                  "codice_tracking", "spedito_il", "consegna_prevista", "consegnato_il",
                  "elementi", "eventi", "percorso"]

    def get_percorso(self, ordine):
        """Mostra solo i passi raggiunti fino allo stato attuale, anche dopo una correzione del gestore."""
        if ordine.stato == Ordine.Stato.ANNULLATO:
            return None
        indice_corrente = {stato: indice for indice, stato in enumerate(PERCORSO)}.get(ordine.stato, -1)
        indici = {stato.value: indice for indice, stato in enumerate(PERCORSO)}
        date = {}
        for evento in ordine.eventi.all():
            if evento.stato in indici and indici[evento.stato] <= indice_corrente:
                date[evento.stato] = evento.creato_il
        return [{"stato": s.value, "label": s.label, "fatto": s.value in date, "data": date.get(s.value)}
                for s in PERCORSO]


# Aggiunge al dettaglio dell’ordine i dati utili al gestore.
class OrdineGestioneSerializer(OrdineSerializer):
    cliente = serializers.SerializerMethodField()

    class Meta(OrdineSerializer.Meta):
        fields = OrdineSerializer.Meta.fields + ["cliente"]

    # Restituisce nome ed email del cliente associato all’ordine.
    def get_cliente(self, ordine):
        return {"id": ordine.utente_id, "nome": ordine.utente.first_name, "email": ordine.utente.email}


class AggiungiAlCarrelloSerializer(serializers.Serializer):
    prodotto_id = serializers.IntegerField()
    quantita = serializers.IntegerField(min_value=1, max_value=99, default=1)


class QuantitaSerializer(serializers.Serializer):
    quantita = serializers.IntegerField(min_value=1, max_value=99)


# Controlla i dati di spedizione e i campi del metodo di pagamento scelto.
class CheckoutSerializer(serializers.Serializer):
    metodo_pagamento = serializers.ChoiceField(choices=[("carta", "Carta"), ("contrassegno", "Pagamento alla consegna"), ("bonifico", "Bonifico bancario")], default="carta")
    nome = serializers.CharField(max_length=100)
    indirizzo = serializers.CharField(max_length=200)
    citta = serializers.CharField(max_length=80)
    cap = serializers.RegexField(r"^\d{5}$", error_messages={"invalid": "Il CAP è di 5 cifre."})
    telefono = serializers.RegexField(r"^[0-9 +]{6,20}$", required=False, allow_blank=True,
                                      error_messages={"invalid": "Numero di telefono non valido."})
    # Dati della carta: servono SOLO per questa richiesta, non vengono mai salvati
    carta_intestatario = serializers.CharField(max_length=100, write_only=True, required=False, allow_blank=True)
    carta_numero = serializers.CharField(max_length=32, write_only=True, required=False, allow_blank=True)
    carta_mese = serializers.IntegerField(write_only=True, required=False)
    carta_anno = serializers.IntegerField(write_only=True, required=False)
    carta_cvv = serializers.CharField(max_length=4, write_only=True, required=False, allow_blank=True)

    # Controlla i dati ricevuti prima di consentire il salvataggio.
    def validate(self, dati):
        if dati["metodo_pagamento"] == "carta":
            dati["carta_numero"] = re.sub(r"[\s-]", "", dati.get("carta_numero", ""))
            errori = errori_carta(dati.get("carta_intestatario", ""), dati["carta_numero"], dati.get("carta_mese", 0),
                                  dati.get("carta_anno", 0), dati.get("carta_cvv", ""))
            if errori:
                raise serializers.ValidationError(errori)
        return dati


class RiordinoSerializer(serializers.ModelSerializer):
    prodotto_nome = serializers.CharField(source="prodotto.nome", read_only=True)
    giacenza = serializers.IntegerField(source="prodotto.giacenza", read_only=True)
    stato_label = serializers.CharField(source="get_stato_display", read_only=True)
    class Meta:
        model = Riordino
        fields = ["id", "prodotto", "prodotto_nome", "giacenza", "quantita", "stato", "stato_label", "creato_il", "ricevuto_il"]


class CreaRiordinoSerializer(serializers.Serializer):
    prodotto_id = serializers.IntegerField()
    quantita = serializers.IntegerField(min_value=1, max_value=10000)


class UtenteGestioneSerializer(serializers.Serializer):
    id = serializers.IntegerField(read_only=True)
    email = serializers.EmailField(read_only=True)
    nome = serializers.CharField(source="first_name", read_only=True)
    attivo = serializers.BooleanField(source="is_active", read_only=True)
    registrato_il = serializers.DateTimeField(source="date_joined", read_only=True)


# Valida i dati e crea un account cliente per il gestore.
class CreaUtenteGestioneSerializer(serializers.Serializer):
    nome = serializers.CharField(max_length=100)
    email = serializers.EmailField(max_length=254)
    password = serializers.CharField(write_only=True, trim_whitespace=False)

    # Normalizza l’email e impedisce la creazione di duplicati.
    def validate_email(self, valore):
        valore = valore.strip().lower()
        if User.objects.filter(email__iexact=valore).exists():
            raise serializers.ValidationError("Esiste già un account con questa email.")
        return valore

    # Controlla i dati ricevuti prima di consentire il salvataggio.
    def validate(self, dati):
        utente = User(email=dati["email"], first_name=dati["nome"].strip())
        try:
            validate_password(dati["password"], user=utente)
        except DjangoValidationError as errore:
            raise serializers.ValidationError({"password": list(errore.messages)}) from errore
        return dati

    # Crea e salva l’oggetto usando i dati già validati.
    def create(self, dati):
        return User.objects.create_user(
            email=dati["email"], password=dati["password"],
            first_name=dati["nome"].strip(), is_active=True,
        )


class StatoUtenteSerializer(serializers.Serializer):
    attivo = serializers.BooleanField()


class StatoOrdineSerializer(serializers.Serializer):
    stato = serializers.ChoiceField(choices=Ordine.Stato.choices)
    nota = serializers.CharField(max_length=200, required=False, allow_blank=True, default="")
    consegna_prevista = serializers.DateField(required=False, allow_null=True)
    codice_tracking = serializers.CharField(max_length=40, required=False, allow_blank=True)


# ------------------------------------------------------------------ Gestione prodotti (solo gestori)
class ProdottoGestioneSerializer(serializers.ModelSerializer):
    immagine = serializers.FileField(write_only=True, required=False, allow_null=True)
    rimuovi_immagine = serializers.BooleanField(write_only=True, required=False, default=False)
    immagine_url = serializers.SerializerMethodField()
    categoria_nome = serializers.CharField(source="categoria.nome", read_only=True)
    marca_nome = serializers.CharField(source="marca.nome", read_only=True)

    class Meta:
        model = Prodotto
        fields = ["id", "nome", "slug", "descrizione", "prezzo", "giacenza", "attivo", "categoria", "marca",
                  "categoria_nome", "marca_nome", "codice_prodotto", "fonte_url", "foto_url", "caratteristiche",
                  "nota_disciplina", "immagine", "rimuovi_immagine", "immagine_url"]
        read_only_fields = ["slug"]

    # Restituisce l’indirizzo da cui il frontend può caricare l’immagine.
    def get_immagine_url(self, obj):
        ha = getattr(obj, "con_immagine", None)
        return url_immagine(obj, bool(obj.immagine) if ha is None else ha)

    # Limita dimensione e formati ammessi per l’immagine caricata.
    def validate_immagine(self, file):
        from django.conf import settings
        if file is None:
            return None
        dati = file.read(settings.MAX_IMMAGINE + 1)
        if len(dati) > settings.MAX_IMMAGINE:
            raise serializers.ValidationError("L'immagine supera i 2 MB.")
        tipo = tipo_immagine(dati)
        if tipo is None:
            raise serializers.ValidationError("L'immagine deve essere un file JPG, PNG o WebP.")
        return dati, tipo                       # (byte, tipo) pronti per il database

    # Trasforma il file ricevuto nei byte da salvare nel campo immagine.
    def _applica_immagine(self, dati):
        nuova = dati.pop("immagine", None)
        rimuovi = dati.pop("rimuovi_immagine", False)
        if nuova:
            dati["immagine"], dati["immagine_tipo"] = nuova
        elif rimuovi:
            dati["immagine"], dati["immagine_tipo"] = None, ""
        return dati

    # Crea e salva l’oggetto usando i dati già validati.
    def create(self, dati):
        dati = self._applica_immagine(dati)
        dati["slug"] = slug_unico(Prodotto, dati["nome"])
        return super().create(dati)

    # Aggiorna un record esistente con i dati convalidati.
    def update(self, istanza, dati):
        dati = self._applica_immagine(dati)
        immagine_cambiata = "immagine" in dati
        istanza = super().update(istanza, dati)
        if immagine_cambiata:                   # aggiorna il flag calcolato prima della modifica
            istanza.con_immagine = istanza.immagine is not None
        return istanza
