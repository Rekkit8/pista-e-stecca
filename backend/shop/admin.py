# Configura prodotti, marche e ordini nell’amministrazione Django.
from django import forms
from django.conf import settings
from django.contrib import admin, messages
from django.core.exceptions import ValidationError
from django.utils.html import format_html

from .models import Categoria, ElementoOrdine, EventoOrdine, Marca, Ordine, Prodotto
from .utils import tipo_immagine


@admin.register(Categoria)
class CategoriaAdmin(admin.ModelAdmin):
    list_display = ("nome", "slug")
    prepopulated_fields = {"slug": ("nome",)}


@admin.register(Marca)
class MarcaAdmin(admin.ModelAdmin):
    list_display = ("nome", "paese", "ordine")
    search_fields = ("nome", "paese")
    prepopulated_fields = {"slug": ("nome",)}


class ProdottoAdminForm(forms.ModelForm):
    """Il file caricato finisce nella colonna BLOB del database (non su disco)."""
    carica_immagine = forms.FileField(required=False, label="Immagine (JPG, PNG o WebP, massimo 2 MB)")
    rimuovi_immagine = forms.BooleanField(required=False, label="Rimuovi l'immagine attuale")

    class Meta:
        model = Prodotto
        fields = ["categoria", "marca", "nome", "slug", "descrizione", "prezzo", "giacenza", "attivo",
                  "codice_prodotto", "fonte_url", "foto_url", "caratteristiche", "nota_disciplina"]

    # Controlla e prepara l’immagine caricata dall’amministratore.
    def clean_carica_immagine(self):
        file = self.cleaned_data.get("carica_immagine")
        if not file:
            return None
        dati = file.read(settings.MAX_IMMAGINE + 1)
        if len(dati) > settings.MAX_IMMAGINE:
            raise ValidationError("L'immagine supera i 2 MB.")
        tipo = tipo_immagine(dati)
        if tipo is None:
            raise ValidationError("L'immagine deve essere un file JPG, PNG o WebP.")
        return dati, tipo


# Configura elenco, ricerca, miniature e modifica prodotti in Django Admin.
@admin.register(Prodotto)
class ProdottoAdmin(admin.ModelAdmin):
    form = ProdottoAdminForm
    list_display = ("miniatura", "nome", "marca", "categoria", "prezzo", "giacenza", "attivo")
    list_display_links = ("miniatura", "nome")
    list_editable = ("prezzo", "giacenza", "attivo")
    list_filter = ("categoria", "marca", "attivo")
    search_fields = ("nome", "descrizione", "codice_prodotto")
    prepopulated_fields = {"slug": ("nome",)}

    # Restituisce i record visibili per questa richiesta, applicando i filtri previsti.
    def get_queryset(self, request):
        return super().get_queryset(request).per_catalogo()

    # Metodo miniatura: completa la gestione di prodotto.
    @admin.display(description="Foto")
    def miniatura(self, obj):
        if getattr(obj, "con_immagine", False):
            return format_html('<img src="/api/prodotti/{}/immagine/" width="48" height="48" '
                               'style="object-fit:cover;border-radius:6px">', obj.pk)
        return "–"

    # Salva il prodotto e applica l’immagine preparata dal modulo.
    def save_model(self, request, obj, form, change):
        nuova = form.cleaned_data.get("carica_immagine")
        if nuova:
            obj.immagine, obj.immagine_tipo = nuova
        elif form.cleaned_data.get("rimuovi_immagine"):
            obj.immagine, obj.immagine_tipo = None, ""
        super().save_model(request, obj, form, change)


class ElementoOrdineInline(admin.TabularInline):
    model = ElementoOrdine
    extra = 0
    can_delete = False
    fields = ("nome_prodotto", "prezzo_unitario", "quantita")
    readonly_fields = fields

    # Nasconde la creazione manuale di righe che si generano nel flusso ordine.
    def has_add_permission(self, request, obj=None):
        return False


class EventoOrdineInline(admin.TabularInline):
    model = EventoOrdine
    extra = 0
    can_delete = False
    fields = ("creato_il", "stato", "nota")
    readonly_fields = fields

    # Nasconde la creazione manuale di righe che si generano nel flusso ordine.
    def has_add_permission(self, request, obj=None):
        return False


# Funzione di supporto  azione stato.
def _azione_stato(stato, etichetta):
    @admin.action(description=etichetta)
    def azione(modeladmin, request, queryset):
        fatti = 0
        for ordine in queryset:
            try:
                ordine.cambia_stato(stato, nota=f"Aggiornato da {request.user.email}")
                fatti += 1
            except ValidationError as errore:
                modeladmin.message_user(request, f"{ordine.numero}: {errore.messages[0]}", messages.WARNING)
        if fatti:
            modeladmin.message_user(request, f"{fatti} ordini aggiornati.", messages.SUCCESS)
    azione.__name__ = f"segna_{stato}"
    return azione


# Configura gli ordini e le azioni disponibili in Django Admin.
@admin.register(Ordine)
class OrdineAdmin(admin.ModelAdmin):
    list_display = ("numero", "utente", "stato", "totale", "creato_il", "consegna_prevista", "codice_tracking")
    list_filter = ("stato",)
    search_fields = ("utente__email", "codice_tracking", "nome_spedizione")
    date_hierarchy = "creato_il"
    inlines = [EventoOrdineInline, ElementoOrdineInline]
    actions = [_azione_stato("in_preparazione", "Segna come IN PREPARAZIONE"),
               _azione_stato("spedito", "Segna come SPEDITO (genera il tracking)"),
               _azione_stato("consegnato", "Segna come CONSEGNATO"),
               _azione_stato("annullato", "ANNULLA (rimette i pezzi in magazzino)")]
    # Lo stato cambia solo con le azioni, così la cronologia resta coerente; si possono ritoccare tracking e consegna
    fields = ("utente", "stato", "totale", "spese_spedizione", "nome_spedizione", "indirizzo", "citta", "cap",
              "telefono", "pagamento_metodo", "pagamento_circuito", "pagamento_ultime4", "codice_tracking", "consegna_prevista",
              "spedito_il", "consegnato_il", "creato_il")
    readonly_fields = ("utente", "stato", "totale", "spese_spedizione", "nome_spedizione", "indirizzo", "citta", "cap",
                       "telefono", "pagamento_metodo", "pagamento_circuito", "pagamento_ultime4", "spedito_il", "consegnato_il", "creato_il")

    # Nasconde la creazione manuale di righe che si generano nel flusso ordine.
    def has_add_permission(self, request):
        return False        # gli ordini nascono solo dall'acquisto

    # Impedisce la cancellazione manuale di ordini dallo storico.
    def has_delete_permission(self, request, obj=None):
        return False        # lo storico degli ordini non si cancella
