# Implementa API per catalogo, carrello, checkout, ordini e pannello gestore.
from datetime import timedelta
from decimal import Decimal

from django.conf import settings
from django.contrib.auth import get_user_model
from django.core.exceptions import ValidationError as DjangoValidationError
from django.db import transaction
from django.db.models.deletion import ProtectedError
from django.db.models import Count, F, Q, Sum
from django.http import Http404, HttpResponse
from django.shortcuts import get_object_or_404
from django.utils import timezone
from rest_framework import generics, status
from rest_framework.pagination import PageNumberPagination
from rest_framework.parsers import FormParser, JSONParser, MultiPartParser
from rest_framework.permissions import BasePermission, IsAuthenticated
from rest_framework.response import Response
from rest_framework.throttling import ScopedRateThrottle
from rest_framework.views import APIView

from .models import Categoria, ElementoCarrello, ElementoOrdine, EventoOrdine, Marca, Ordine, Prodotto, Riordino
from .payments import simula_pagamento
from .serializers import (AggiungiAlCarrelloSerializer, CategoriaSerializer, CheckoutSerializer,
                          MarcaSerializer, OrdineGestioneSerializer, OrdineSerializer, ProdottoGestioneSerializer,
                          ProdottoMiniSerializer, ProdottoSerializer, QuantitaSerializer,
                          StatoOrdineSerializer, RiordinoSerializer, CreaRiordinoSerializer)
from .serializers import (CreaUtenteGestioneSerializer, StatoUtenteSerializer,
                          UtenteGestioneSerializer)
from .utils import calcola_spedizione

User = get_user_model()


def euro(valore):
    """Importo come testo con due decimali ('80.00'): niente numeri decimali approssimati nel JSON."""
    return f"{Decimal(valore).quantize(Decimal('0.01')):.2f}"


# Permette le operazioni gestionali solo a utenti autenticati con ruolo gestore.
class IsGestore(BasePermission):
    """Solo utenti collegati con ruolo gestore (is_staff). Il controllo è sul server."""
    message = "Questa sezione è riservata ai gestori."

    # Autorizza o rifiuta la richiesta in base all’utente collegato.
    def has_permission(self, request, view):
        return bool(request.user and request.user.is_authenticated and request.user.is_staff)


# ================================================================ Catalogo (pubblico)
class CategoriaListView(generics.ListAPIView):
    serializer_class = CategoriaSerializer
    pagination_class = None

    # Restituisce i record visibili per questa richiesta, applicando i filtri previsti.
    def get_queryset(self):
        return (Categoria.objects.annotate(numero_prodotti=Count("prodotti", filter=Q(prodotti__attivo=True)))
                .filter(numero_prodotti__gt=0))


class MarcaListView(generics.ListAPIView):
    serializer_class = MarcaSerializer
    pagination_class = None

    # Restituisce i record visibili per questa richiesta, applicando i filtri previsti.
    def get_queryset(self):
        return Marca.objects.annotate(numero_prodotti=Count("prodotti", filter=Q(prodotti__attivo=True))).filter(numero_prodotti__gt=0)


class CatalogoPagination(PageNumberPagination):
    page_size = 12
    page_size_query_param = "per_pagina"
    max_page_size = 48


class ProdottoListView(generics.ListAPIView):
    """Catalogo con filtri: ?categoria=slug  ?q=testo  ?ordine=prezzo|-prezzo|nome|novita"""
    serializer_class = ProdottoSerializer
    pagination_class = CatalogoPagination

    ORDINI = {"prezzo": "prezzo", "-prezzo": "-prezzo", "nome": "nome", "novita": "-creato_il"}

    # Restituisce i record visibili per questa richiesta, applicando i filtri previsti.
    def get_queryset(self):
        qs = Prodotto.objects.per_catalogo().filter(attivo=True).select_related("categoria", "marca")
        categoria = self.request.query_params.get("categoria")
        marca = self.request.query_params.get("marca")
        if categoria:
            qs = qs.filter(categoria__slug=categoria)
        if marca:
            qs = qs.filter(marca__slug=marca)
        testo = self.request.query_params.get("q", "").strip()[:100]
        if testo:
            qs = qs.filter(Q(nome__icontains=testo) | Q(descrizione__icontains=testo)
                           | Q(categoria__nome__icontains=testo) | Q(marca__nome__icontains=testo))
        return qs.order_by(self.ORDINI.get(self.request.query_params.get("ordine"), "nome"), "id")


class ProdottoDetailView(generics.RetrieveAPIView):
    serializer_class = ProdottoSerializer
    lookup_field = "slug"

    # Restituisce i record visibili per questa richiesta, applicando i filtri previsti.
    def get_queryset(self):
        return Prodotto.objects.per_catalogo().filter(attivo=True).select_related("categoria", "marca")


class ImmagineProdottoView(APIView):
    """Restituisce l'immagine salvata nel database (colonna BLOB)."""
    authentication_classes = []

    # Gestisce una richiesta di lettura e restituisce i dati consentiti.
    def get(self, request, pk):
        prodotto = Prodotto.objects.only("immagine", "immagine_tipo").filter(pk=pk).first()
        if prodotto is None or not prodotto.immagine:
            raise Http404
        risposta = HttpResponse(bytes(prodotto.immagine), content_type=prodotto.immagine_tipo or "application/octet-stream")
        risposta["Cache-Control"] = "public, max-age=3600"
        risposta["Content-Security-Policy"] = "default-src 'none'; style-src 'unsafe-inline'; sandbox"
        risposta["X-Content-Type-Options"] = "nosniff"
        return risposta


# ================================================================ Carrello (utente collegato)
def dati_carrello(utente):
    elementi = list(ElementoCarrello.objects.filter(utente=utente).select_related("prodotto")
                    .defer("prodotto__immagine"))
    con_immagine = set(Prodotto.objects.filter(pk__in=[e.prodotto_id for e in elementi],
                                               immagine__isnull=False).values_list("pk", flat=True))
    righe = []
    subtotale = Decimal("0.00")
    for e in elementi:
        e.prodotto.con_immagine = e.prodotto_id in con_immagine
        parziale = e.prodotto.prezzo * e.quantita
        subtotale += parziale
        righe.append({"id": e.pk, "quantita": e.quantita, "subtotale": euro(parziale),
                      "prodotto": ProdottoMiniSerializer(e.prodotto).data})
    spese = calcola_spedizione(subtotale)
    return {"elementi": righe, "numero_articoli": sum(e.quantita for e in elementi),
            "subtotale": euro(subtotale), "spese_spedizione": euro(spese), "totale": euro(subtotale + spese),
            "spedizione_gratis_sopra": euro(settings.SPEDIZIONE_GRATIS_SOPRA)}


class CarrelloView(APIView):
    permission_classes = [IsAuthenticated]

    # Gestisce una richiesta di lettura e restituisce i dati consentiti.
    def get(self, request):
        return Response(dati_carrello(request.user))


class CarrelloAggiungiView(APIView):
    permission_classes = [IsAuthenticated]

    # Gestisce l’invio di dati e l’operazione richiesta dal client.
    def post(self, request):
        serializer = AggiungiAlCarrelloSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        with transaction.atomic():
            prodotto = (Prodotto.objects.select_for_update().defer("immagine")
                        .filter(pk=serializer.validated_data["prodotto_id"], attivo=True).first())
            if prodotto is None:
                return Response({"detail": "Prodotto non trovato."}, status=status.HTTP_404_NOT_FOUND)
            if prodotto.giacenza < 1:
                return Response({"detail": "Prodotto esaurito."}, status=status.HTTP_409_CONFLICT)
            elemento, _ = ElementoCarrello.objects.get_or_create(
                utente=request.user, prodotto=prodotto, defaults={"quantita": 0})
            nuova = elemento.quantita + serializer.validated_data["quantita"]
            avviso = None
            if nuova > prodotto.giacenza:
                nuova = prodotto.giacenza
                avviso = f"Disponibili solo {prodotto.giacenza} pezzi."
            elemento.quantita = nuova
            elemento.save(update_fields=["quantita"])
        risposta = dati_carrello(request.user)
        risposta["avviso"] = avviso
        return Response(risposta, status=status.HTTP_201_CREATED)


class CarrelloElementoView(APIView):
    permission_classes = [IsAuthenticated]

    # Metodo _elemento: completa la gestione di carrelloelemento.
    def _elemento(self, request, pk):
        return get_object_or_404(ElementoCarrello.objects.select_related("prodotto").defer("prodotto__immagine"),
                                 pk=pk, utente=request.user)

    # Aggiorna solo i campi indicati nella richiesta.
    def patch(self, request, pk):
        elemento = self._elemento(request, pk)
        serializer = QuantitaSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        elemento.quantita = min(serializer.validated_data["quantita"], max(elemento.prodotto.giacenza, 1))
        elemento.save(update_fields=["quantita"])
        return Response(dati_carrello(request.user))

    # Elimina il record se i vincoli del database lo permettono.
    def delete(self, request, pk):
        self._elemento(request, pk).delete()
        return Response(dati_carrello(request.user))


# ================================================================ Ordini (utente collegato)
def ordini_con_dettagli():
    return Ordine.objects.select_related("utente").prefetch_related("elementi", "eventi")


# Controlla il carrello e le scorte, crea l’ordine e simula il pagamento.
class CheckoutView(APIView):
    """Acquisto: controlla il magazzino, simula il pagamento, crea l'ordine, svuota il carrello.
    Tutto in una transazione: o va a buon fine tutto o non cambia niente."""
    permission_classes = [IsAuthenticated]
    throttle_classes = [ScopedRateThrottle]
    throttle_scope = "checkout"

    # Gestisce l’invio di dati e l’operazione richiesta dal client.
    def post(self, request):
        serializer = CheckoutSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        d = serializer.validated_data

        with transaction.atomic():
            righe = list(ElementoCarrello.objects.filter(utente=request.user))
            if not righe:
                return Response({"detail": "Il carrello è vuoto."}, status=status.HTTP_400_BAD_REQUEST)

            # Blocca i prodotti finché la transazione non finisce: due acquisti insieme non vendono lo stesso pezzo
            prodotti = {p.pk: p for p in Prodotto.objects.select_for_update().defer("immagine")
                        .filter(pk__in=[r.prodotto_id for r in righe])}
            problemi = []
            for r in righe:
                p = prodotti.get(r.prodotto_id)
                if p is None or not p.attivo:
                    problemi.append({"prodotto": p.nome if p else "Prodotto", "motivo": "non più disponibile"})
                elif p.giacenza < r.quantita:
                    problemi.append({"prodotto": p.nome, "motivo": f"disponibili solo {p.giacenza} pezzi"})
            if problemi:
                return Response({"detail": "Alcuni prodotti non sono disponibili nella quantità richiesta.",
                                 "problemi": problemi}, status=status.HTTP_409_CONFLICT)

            # Il prezzo si legge SEMPRE dal database, mai dalla richiesta del browser
            subtotale = sum((prodotti[r.prodotto_id].prezzo * r.quantita for r in righe), Decimal("0.00"))
            spese = calcola_spedizione(subtotale)
            totale = subtotale + spese

            metodo = d["metodo_pagamento"]
            esito = simula_pagamento(d["carta_numero"], totale) if metodo == "carta" else None
            if esito and not esito.ok:
                return Response({"detail": esito.messaggio, "codice": "carta_rifiutata"}, status=status.HTTP_402_PAYMENT_REQUIRED)
            stato = Ordine.Stato.DA_PAGARE if metodo != "carta" else Ordine.Stato.PAGATO

            ordine = Ordine.objects.create(
                utente=request.user, totale=totale, spese_spedizione=spese,
                nome_spedizione=d["nome"], indirizzo=d["indirizzo"], citta=d["citta"], cap=d["cap"],
                telefono=d.get("telefono", ""),
                pagamento_circuito=esito.circuito if esito else "", pagamento_ultime4=esito.ultime4 if esito else "",
                pagamento_metodo=metodo,
                stato=stato,
                consegna_prevista=timezone.localdate() + timedelta(days=settings.CONSEGNA_STIMA_GIORNI))
            for r in righe:
                p = prodotti[r.prodotto_id]
                ElementoOrdine.objects.create(ordine=ordine, prodotto=p, nome_prodotto=p.nome,
                                              prezzo_unitario=p.prezzo, quantita=r.quantita)
                Prodotto.objects.filter(pk=p.pk).update(giacenza=F("giacenza") - r.quantita)
            ElementoCarrello.objects.filter(utente=request.user).delete()
            EventoOrdine.objects.create(ordine=ordine, stato=stato,
                nota="Pagamento simulato con carta" if metodo == "carta" else "Ordine creato, pagamento da completare")

        ordine = ordini_con_dettagli().get(pk=ordine.pk)
        from accounts.emails import invia_email_ordine
        invia_email_ordine(ordine)
        return Response(OrdineSerializer(ordine).data,
                        status=status.HTTP_201_CREATED)


class OrdineListView(generics.ListAPIView):
    permission_classes = [IsAuthenticated]
    serializer_class = OrdineSerializer
    pagination_class = None

    # Restituisce i record visibili per questa richiesta, applicando i filtri previsti.
    def get_queryset(self):
        return ordini_con_dettagli().filter(utente=self.request.user)      # solo i MIEI ordini


class OrdineDetailView(generics.RetrieveAPIView):
    permission_classes = [IsAuthenticated]
    serializer_class = OrdineSerializer

    # Restituisce i record visibili per questa richiesta, applicando i filtri previsti.
    def get_queryset(self):
        return ordini_con_dettagli().filter(utente=self.request.user)      # l'ordine di un altro dà 404


# ================================================================ Gestione (solo gestori)
class ProdottoGestioneListView(generics.ListCreateAPIView):
    permission_classes = [IsGestore]
    serializer_class = ProdottoGestioneSerializer
    parser_classes = [MultiPartParser, FormParser, JSONParser]
    pagination_class = None

    # Restituisce i record visibili per questa richiesta, applicando i filtri previsti.
    def get_queryset(self):
        return Prodotto.objects.per_catalogo().select_related("categoria").order_by("nome")


# Legge, modifica o elimina un prodotto tramite le API gestionali.
class ProdottoGestioneDetailView(generics.RetrieveUpdateDestroyAPIView):
    permission_classes = [IsGestore]
    serializer_class = ProdottoGestioneSerializer
    parser_classes = [MultiPartParser, FormParser, JSONParser]

    # Restituisce i record visibili per questa richiesta, applicando i filtri previsti.
    def get_queryset(self):
        return Prodotto.objects.per_catalogo().select_related("categoria")


# Restituisce gli ordini visibili al gestore, con filtro facoltativo per stato.
class OrdineGestioneListView(generics.ListAPIView):
    """Tutti gli ordini, filtrabili con ?stato=spedito"""
    permission_classes = [IsGestore]
    serializer_class = OrdineGestioneSerializer
    pagination_class = None

    # Restituisce i record visibili per questa richiesta, applicando i filtri previsti.
    def get_queryset(self):
        qs = ordini_con_dettagli()
        stato = self.request.query_params.get("stato")
        return qs.filter(stato=stato) if stato else qs


# Aggiorna lo stato di un ordine dal pannello gestore.
class OrdineStatoGestioneView(APIView):
    """Il gestore fa avanzare un ordine (preparazione, spedizione, consegna) e può indicare
    tracking e data di consegna prevista."""
    permission_classes = [IsGestore]

    # Gestisce l’invio di dati e l’operazione richiesta dal client.
    def post(self, request, pk):
        ordine = get_object_or_404(ordini_con_dettagli(), pk=pk)
        serializer = StatoOrdineSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        d = serializer.validated_data
        if d.get("consegna_prevista") and d["consegna_prevista"] < timezone.localdate():
            return Response({"consegna_prevista": ["La data di consegna non può essere nel passato."]},
                            status=status.HTTP_400_BAD_REQUEST)
        try:
            ordine.cambia_stato(d["stato"], nota=d.get("nota", ""), consegna_prevista=d.get("consegna_prevista"),
                                codice_tracking=d.get("codice_tracking"), consenti_qualsiasi=True)
        except DjangoValidationError as errore:
            return Response({"detail": errore.messages[0]}, status=status.HTTP_400_BAD_REQUEST)
        ordine = ordini_con_dettagli().get(pk=ordine.pk)
        from accounts.emails import invia_email_ordine
        email_inviata = invia_email_ordine(ordine, aggiornamento=True, nota=d.get("nota", ""))
        risposta = OrdineGestioneSerializer(ordine).data
        risposta["email_inviata"] = email_inviata
        return Response(risposta)


# Calcola i riepiloghi mostrati nell’area gestore.
class StatisticheGestioneView(APIView):
    permission_classes = [IsGestore]

    # Gestisce una richiesta di lettura e restituisce i dati consentiti.
    def get(self, request):
        validi = Ordine.objects.exclude(stato=Ordine.Stato.ANNULLATO)
        per_stato = {s.value: 0 for s in Ordine.Stato}
        for riga in Ordine.objects.values("stato").annotate(n=Count("id")):
            per_stato[riga["stato"]] = riga["n"]
        sotto_scorta = list(Prodotto.objects.filter(attivo=True, giacenza__lte=3)
                            .order_by("giacenza", "nome").values("id", "nome", "giacenza")[:10])
        piu_venduti = list(ElementoOrdine.objects.exclude(ordine__stato=Ordine.Stato.ANNULLATO)
                           .values("nome_prodotto").annotate(venduti=Sum("quantita")).order_by("-venduti")[:5])
        return Response({"incasso": euro(validi.aggregate(t=Sum("totale"))["t"] or Decimal("0.00")),
                         "numero_ordini": validi.count(), "ordini_per_stato": per_stato,
                         "sotto_scorta": sotto_scorta, "piu_venduti": piu_venduti})


# Mostra le giacenze e registra richieste di riordino.
class RiordinoGestioneListView(APIView):
    permission_classes = [IsGestore]
    # Gestisce una richiesta di lettura e restituisce i dati consentiti.
    def get(self, request):
        prodotti = Prodotto.objects.filter(attivo=True).select_related("categoria", "marca").order_by("giacenza", "nome")
        riordini = Riordino.objects.select_related("prodotto").all()[:100]
        return Response({"prodotti": [{"id": p.pk, "nome": p.nome, "categoria": p.categoria.nome, "giacenza": p.giacenza} for p in prodotti],
                         "riordini": RiordinoSerializer(riordini, many=True).data})

    # Gestisce l’invio di dati e l’operazione richiesta dal client.
    def post(self, request):
        serializer = CreaRiordinoSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        p = get_object_or_404(Prodotto, pk=serializer.validated_data["prodotto_id"], attivo=True)
        r = Riordino.objects.create(prodotto=p, quantita=serializer.validated_data["quantita"], creato_da=request.user)
        return Response(RiordinoSerializer(r).data, status=status.HTTP_201_CREATED)


# Segna come ricevuto un riordino e incrementa le scorte.
class RiordinoRicevutoView(APIView):
    permission_classes = [IsGestore]
    # Gestisce l’invio di dati e l’operazione richiesta dal client.
    def post(self, request, pk):
        with transaction.atomic():
            riordino = get_object_or_404(Riordino.objects.select_for_update().select_related("prodotto"), pk=pk)
            if riordino.stato != Riordino.Stato.IN_ATTESA:
                return Response({"detail": "Il riordino è già stato gestito."}, status=status.HTTP_409_CONFLICT)
            Prodotto.objects.filter(pk=riordino.prodotto_id).update(giacenza=F("giacenza") + riordino.quantita)
            riordino.stato = Riordino.Stato.RICEVUTO
            riordino.ricevuto_il = timezone.now()
            riordino.save(update_fields=["stato", "ricevuto_il"])
        return Response(RiordinoSerializer(Riordino.objects.select_related("prodotto").get(pk=pk)).data)


# Elenca, crea, attiva/disattiva ed elimina gli account clienti.
class UtentiGestioneView(APIView):
    permission_classes = [IsGestore]

    # Gestisce una richiesta di lettura e restituisce i dati consentiti.
    def get(self, request):
        utenti = User.objects.filter(is_staff=False, is_superuser=False).order_by("-date_joined", "email")
        return Response(UtenteGestioneSerializer(utenti, many=True).data)

    # Gestisce l’invio di dati e l’operazione richiesta dal client.
    def post(self, request):
        serializer = CreaUtenteGestioneSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        utente = serializer.save()
        return Response(UtenteGestioneSerializer(utente).data, status=status.HTTP_201_CREATED)

    # Aggiorna solo i campi indicati nella richiesta.
    def patch(self, request):
        serializer = StatoUtenteSerializer(data=request.data)
        serializer.is_valid(raise_exception=True)
        utente_id = request.data.get("utente_id")
        if not str(utente_id or "").isdigit():
            return Response({"utente_id": ["Indica l'account da aggiornare."]}, status=status.HTTP_400_BAD_REQUEST)
        utente = get_object_or_404(User, pk=utente_id, is_staff=False, is_superuser=False)
        utente.is_active = serializer.validated_data["attivo"]
        utente.save(update_fields=["is_active"])
        return Response(UtenteGestioneSerializer(utente).data)

    # Elimina il record se i vincoli del database lo permettono.
    def delete(self, request, utente_id):
        utente = get_object_or_404(User, pk=utente_id, is_staff=False, is_superuser=False)
        if utente.ordini.exists():
            return Response(
                {"detail": "Questo account ha ordini associati. Disattivalo per impedirne l'accesso e conservare lo storico."},
                status=status.HTTP_409_CONFLICT,
            )
        try:
            utente.delete()
        except ProtectedError:
            return Response(
                {"detail": "L'account è collegato a dati da conservare. Puoi disattivarlo invece di eliminarlo."},
                status=status.HTTP_409_CONFLICT,
            )
        return Response(status=status.HTTP_204_NO_CONTENT)
