# Definisce le tabelle e le relazioni di catalogo, carrello, ordini e riordini.
import secrets
from datetime import timedelta
from decimal import Decimal

from django.conf import settings
from django.core.exceptions import ValidationError
from django.core.validators import MinValueValidator
from django.db import models, transaction
from django.db.models import BooleanField, ExpressionWrapper, F, Q
from django.utils import timezone


# Rappresenta una categoria del catalogo.
class Categoria(models.Model):
    nome = models.CharField(max_length=60, unique=True)
    slug = models.SlugField(unique=True)

    class Meta:
        verbose_name_plural = "categorie"
        ordering = ["nome"]

    # Restituisce una descrizione leggibile dell’oggetto.
    def __str__(self):
        return self.nome


# Rappresenta una marca e i suoi dati descrittivi.
class Marca(models.Model):
    nome = models.CharField(max_length=80, unique=True)
    slug = models.SlugField(unique=True)
    paese = models.CharField(max_length=60)
    bandiera = models.CharField(max_length=8, blank=True)
    sito_url = models.URLField(max_length=300)
    logo_url = models.URLField(max_length=500, blank=True)
    descrizione = models.TextField(blank=True)
    ordine = models.PositiveSmallIntegerField(default=0)

    class Meta:
        ordering = ["ordine", "nome"]

    # Restituisce una descrizione leggibile dell’oggetto.
    def __str__(self):
        return self.nome


# Fornisce query riutilizzabili per leggere il catalogo senza caricare subito i BLOB.
class ProdottoQuerySet(models.QuerySet):
    def per_catalogo(self):
        """Elenco leggero: NON carica il file dell'immagine (BLOB), aggiunge solo
        un flag 'con_immagine' che dice se esiste."""
        return self.defer("immagine").annotate(
            con_immagine=ExpressionWrapper(Q(immagine__isnull=False), output_field=BooleanField()))


# Rappresenta un articolo, con prezzo, giacenza, categoria, marca e immagine.
class Prodotto(models.Model):
    categoria = models.ForeignKey(Categoria, on_delete=models.PROTECT, related_name="prodotti")
    marca = models.ForeignKey(Marca, on_delete=models.PROTECT, related_name="prodotti", null=True, blank=True)
    nome = models.CharField(max_length=120)
    slug = models.SlugField(max_length=140, unique=True)
    descrizione = models.TextField(blank=True)
    codice_prodotto = models.CharField(max_length=40, blank=True)
    fonte_url = models.URLField(max_length=500, blank=True)
    foto_url = models.URLField(max_length=500, blank=True)
    caratteristiche = models.JSONField(default=list, blank=True)
    nota_disciplina = models.CharField(max_length=240, blank=True)
    prezzo = models.DecimalField(max_digits=8, decimal_places=2, validators=[MinValueValidator(Decimal("0.01"))])
    giacenza = models.PositiveIntegerField(default=0)
    attivo = models.BooleanField(default=True, help_text="Se disattivato non compare nel catalogo")
    # L'immagine è salvata direttamente nel database (colonna BLOB), come richiede la consegna
    immagine = models.BinaryField(null=True, blank=True, editable=False)
    immagine_tipo = models.CharField(max_length=40, blank=True)
    creato_il = models.DateTimeField(auto_now_add=True)
    aggiornato_il = models.DateTimeField(auto_now=True)

    objects = ProdottoQuerySet.as_manager()

    class Meta:
        verbose_name_plural = "prodotti"
        ordering = ["nome"]

    # Restituisce una descrizione leggibile dell’oggetto.
    def __str__(self):
        return self.nome


# Collega un prodotto al carrello di un utente e ne memorizza la quantità.
class ElementoCarrello(models.Model):
    utente = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.CASCADE, related_name="carrello")
    prodotto = models.ForeignKey(Prodotto, on_delete=models.CASCADE)
    quantita = models.PositiveIntegerField(default=1)
    aggiunto_il = models.DateTimeField(auto_now_add=True)

    class Meta:
        constraints = [models.UniqueConstraint(fields=["utente", "prodotto"], name="un_prodotto_per_carrello")]
        ordering = ["aggiunto_il"]


# Rappresenta un ordine e coordina stati, totale, pagamento e aggiornamento scorte.
class Ordine(models.Model):
    class Stato(models.TextChoices):
        DA_PAGARE = "da_pagare", "In attesa di pagamento"
        PAGATO = "pagato", "Pagato"
        IN_PREPARAZIONE = "in_preparazione", "In preparazione"
        SPEDITO = "spedito", "Spedito"
        CONSEGNATO = "consegnato", "Consegnato"
        ANNULLATO = "annullato", "Annullato"

    # Da quale stato si può passare a quale: l'ordine avanza sempre in avanti
    TRANSIZIONI = {
        Stato.DA_PAGARE: {Stato.IN_PREPARAZIONE, Stato.ANNULLATO},
        Stato.PAGATO: {Stato.IN_PREPARAZIONE, Stato.ANNULLATO},
        Stato.IN_PREPARAZIONE: {Stato.SPEDITO, Stato.ANNULLATO},
        Stato.SPEDITO: {Stato.CONSEGNATO},
        Stato.CONSEGNATO: set(),
        Stato.ANNULLATO: set(),
    }

    utente = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT, related_name="ordini")
    stato = models.CharField(max_length=20, choices=Stato.choices, default=Stato.PAGATO)
    creato_il = models.DateTimeField(auto_now_add=True)
    spese_spedizione = models.DecimalField(max_digits=8, decimal_places=2, default=Decimal("0.00"))
    totale = models.DecimalField(max_digits=10, decimal_places=2)

    # Indirizzo di spedizione
    nome_spedizione = models.CharField(max_length=100)
    indirizzo = models.CharField(max_length=200)
    citta = models.CharField(max_length=80)
    cap = models.CharField(max_length=10)
    telefono = models.CharField(max_length=30, blank=True)

    # Pagamento (finto). Del numero di carta si conservano SOLO circuito e ultime 4 cifre.
    pagamento_circuito = models.CharField(max_length=20, blank=True)
    pagamento_ultime4 = models.CharField(max_length=4, blank=True)
    pagamento_metodo = models.CharField(max_length=20, default="carta")

    # Spedizione
    codice_tracking = models.CharField(max_length=40, blank=True)
    spedito_il = models.DateTimeField(null=True, blank=True)
    consegna_prevista = models.DateField(null=True, blank=True)
    consegnato_il = models.DateTimeField(null=True, blank=True)

    class Meta:
        verbose_name_plural = "ordini"
        ordering = ["-creato_il"]

    # Metodo numero: completa la gestione di ordine.
    @property
    def numero(self):
        return f"PS-{self.pk:06d}"

    # Restituisce una descrizione leggibile dell’oggetto.
    def __str__(self):
        return self.numero

    def cambia_stato(self, nuovo, nota="", consegna_prevista=None, codice_tracking=None, consenti_qualsiasi=False):
        """Aggiorna lo stato e la cronologia. Il gestore può correggere qualunque stato."""
        if nuovo == self.stato:
            raise ValidationError("L'ordine è già in questo stato.")
        if not consenti_qualsiasi and nuovo not in self.TRANSIZIONI[self.stato]:
            raise ValidationError(
                f"Non si può passare da «{self.get_stato_display()}» a «{self.Stato(nuovo).label}».")
        with transaction.atomic():
            stato_precedente = self.stato
            elementi = list(self.elementi.exclude(prodotto=None).values("prodotto_id", "quantita"))
            if stato_precedente == self.Stato.ANNULLATO and nuovo != self.Stato.ANNULLATO:
                quantita_per_prodotto = {}
                for elemento in elementi:
                    quantita_per_prodotto[elemento["prodotto_id"]] = (
                        quantita_per_prodotto.get(elemento["prodotto_id"], 0) + elemento["quantita"])
                prodotti = {p.pk: p for p in Prodotto.objects.select_for_update().filter(
                    pk__in=quantita_per_prodotto)}
                esauriti = [p.nome for pk, p in prodotti.items() if p.giacenza < quantita_per_prodotto[pk]]
                if esauriti:
                    raise ValidationError(
                        "Non è possibile riattivare l'ordine: scorte insufficienti per " + ", ".join(esauriti) + ".")
                for pk, quantita in quantita_per_prodotto.items():
                    Prodotto.objects.filter(pk=pk).update(giacenza=F("giacenza") - quantita)
            elif stato_precedente != self.Stato.ANNULLATO and nuovo == self.Stato.ANNULLATO:
                for elemento in elementi:
                    Prodotto.objects.filter(pk=elemento["prodotto_id"]).update(
                        giacenza=F("giacenza") + elemento["quantita"])

            if nuovo == self.Stato.SPEDITO:
                self.spedito_il = timezone.now()
                self.codice_tracking = codice_tracking or self.codice_tracking or f"PS{secrets.randbelow(10 ** 10):010d}"
                self.consegna_prevista = consegna_prevista or (
                    timezone.localdate() + timedelta(days=settings.CONSEGNA_DOPO_SPEDIZIONE_GIORNI))
                self.consegnato_il = None
            elif nuovo == self.Stato.CONSEGNATO:
                self.consegnato_il = timezone.now()
            elif nuovo in (self.Stato.DA_PAGARE, self.Stato.PAGATO, self.Stato.IN_PREPARAZIONE):
                self.spedito_il = None
                self.consegnato_il = None
                self.codice_tracking = ""
            self.stato = nuovo
            self.save()
            EventoOrdine.objects.create(ordine=self, stato=nuovo, nota=nota)


# Conserva una riga acquistata e il prezzo valido al momento dell’ordine.
class ElementoOrdine(models.Model):
    """Una riga dell'ordine. Nome e prezzo sono copiati al momento dell'acquisto:
    se il prodotto cambia prezzo o viene eliminato, l'ordine resta com'era."""
    ordine = models.ForeignKey(Ordine, on_delete=models.CASCADE, related_name="elementi")
    prodotto = models.ForeignKey(Prodotto, on_delete=models.SET_NULL, null=True, blank=True)
    nome_prodotto = models.CharField(max_length=120)
    prezzo_unitario = models.DecimalField(max_digits=8, decimal_places=2)
    quantita = models.PositiveIntegerField()

    # Metodo subtotale: completa la gestione di elementoordine.
    @property
    def subtotale(self):
        return self.prezzo_unitario * self.quantita


# Registra ogni passaggio di stato nella cronologia dell’ordine.
class EventoOrdine(models.Model):
    """Cronologia dell'ordine: ogni cambio di stato lascia una riga."""
    ordine = models.ForeignKey(Ordine, on_delete=models.CASCADE, related_name="eventi")
    stato = models.CharField(max_length=20, choices=Ordine.Stato.choices)
    nota = models.CharField(max_length=200, blank=True)
    creato_il = models.DateTimeField(auto_now_add=True)

    class Meta:
        ordering = ["creato_il", "id"]


# Rappresenta una richiesta di rifornimento del magazzino.
class Riordino(models.Model):
    class Stato(models.TextChoices):
        IN_ATTESA = "in_attesa", "Da ricevere"
        RICEVUTO = "ricevuto", "Ricevuto"
        ANNULLATO = "annullato", "Annullato"

    prodotto = models.ForeignKey(Prodotto, on_delete=models.PROTECT, related_name="riordini")
    quantita = models.PositiveIntegerField(validators=[MinValueValidator(1)])
    stato = models.CharField(max_length=16, choices=Stato.choices, default=Stato.IN_ATTESA)
    creato_da = models.ForeignKey(settings.AUTH_USER_MODEL, on_delete=models.PROTECT)
    creato_il = models.DateTimeField(auto_now_add=True)
    ricevuto_il = models.DateTimeField(null=True, blank=True)

    class Meta:
        ordering = ["stato", "-creato_il"]

    # Restituisce una descrizione leggibile dell’oggetto.
    def __str__(self):
        return f"Riordino {self.prodotto.nome} × {self.quantita} ({self.get_stato_display()})"
