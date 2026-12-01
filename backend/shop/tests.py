# Verifica catalogo, carrello, checkout, ordini, permessi e gestione.
import io
from datetime import date, timedelta
from decimal import Decimal

from django.contrib.auth import get_user_model
from django.core.cache import cache
from django.test import TestCase
from django.utils import timezone
from rest_framework.test import APIClient

from .models import Categoria, ElementoCarrello, Ordine, Prodotto
from .payments import circuito_da_numero, errori_carta, luhn_valido

User = get_user_model()
PNG = b"\x89PNG\r\n\x1a\n" + b"0" * 64
VISA_OK = "4242 4242 4242 4242"
VISA_RIFIUTATA = "4000 0000 0000 0002"


# Funzione di supporto carta.
def carta(numero=VISA_OK, **extra):
    anno = date.today().year + 2
    dati = {"nome": "Marco Rossi", "indirizzo": "Via del Pattinaggio 12", "citta": "Bologna", "cap": "40100",
            "telefono": "3331234567", "carta_intestatario": "Marco Rossi", "carta_numero": numero,
            "carta_mese": 12, "carta_anno": anno, "carta_cvv": "123"}
    dati.update(extra)
    return dati


class Base(TestCase):
    # Metodo setUp: completa la gestione di base.
    def setUp(self):
        cache.clear()
        self.cat_pattini = Categoria.objects.create(nome="Pattini", slug="pattini")
        self.cat_stecche = Categoria.objects.create(nome="Stecche", slug="stecche")
        self.pattini = Prodotto.objects.create(categoria=self.cat_pattini, nome="Pattini Pro", slug="pattini-pro",
                                               descrizione="Pattini da gara", prezzo=Decimal("120.00"), giacenza=5,
                                               immagine=PNG, immagine_tipo="image/png")
        self.stecca = Prodotto.objects.create(categoria=self.cat_stecche, nome="Stecca Pro", slug="stecca-pro",
                                              descrizione="Stecca in composito", prezzo=Decimal("40.00"), giacenza=3)
        self.nascosto = Prodotto.objects.create(categoria=self.cat_stecche, nome="Vecchia stecca", slug="vecchia",
                                                prezzo=Decimal("10.00"), giacenza=9, attivo=False)
        self.cliente = User.objects.create_user("cliente@example.com", "PasswordSicura!1", first_name="Marco")
        self.altro = User.objects.create_user("altro@example.com", "PasswordSicura!1", first_name="Altro")
        self.gestore = User.objects.create_user("gestore@example.com", "PasswordSicura!1", first_name="Giulia", is_staff=True)
        self.c = APIClient()
        self.c.force_authenticate(self.cliente)
        self.g = APIClient()
        self.g.force_authenticate(self.gestore)

    # Metodo aggiungi: completa la gestione di base.
    def aggiungi(self, prodotto, quantita=1, client=None):
        return (client or self.c).post("/api/carrello/elementi/", {"prodotto_id": prodotto.pk, "quantita": quantita}, format="json")

    # Metodo ordine_pagato: completa la gestione di base.
    def ordine_pagato(self, utente=None):
        ordine = Ordine.objects.create(utente=utente or self.cliente, totale=Decimal("127.90"), spese_spedizione=Decimal("7.90"),
                                       nome_spedizione="X", indirizzo="Via 1", citta="Roma", cap="00100")
        ordine.elementi.create(prodotto=self.pattini, nome_prodotto="Pattini Pro", prezzo_unitario=Decimal("120.00"), quantita=1)
        ordine.eventi.create(stato=Ordine.Stato.PAGATO)
        return ordine


class CatalogoTests(Base):
    # Verifica il comportamento: elenco pubblico solo prodotti attivi.
    def test_elenco_pubblico_solo_prodotti_attivi(self):
        r = APIClient().get("/api/prodotti/")
        self.assertEqual(r.status_code, 200)
        self.assertEqual(r.json()["count"], 2)
        nomi = [p["nome"] for p in r.json()["results"]]
        self.assertEqual(nomi, ["Pattini Pro", "Stecca Pro"])
        self.assertNotIn("Vecchia stecca", nomi)

    # Verifica il comportamento: filtri ricerca e ordinamento.
    def test_filtri_ricerca_e_ordinamento(self):
        anon = APIClient()
        self.assertEqual([p["slug"] for p in anon.get("/api/prodotti/?categoria=stecche").json()["results"]], ["stecca-pro"])
        self.assertEqual(anon.get("/api/prodotti/?q=composito").json()["count"], 1)
        self.assertEqual(anon.get("/api/prodotti/?q=nessuno").json()["count"], 0)
        self.assertEqual([p["slug"] for p in anon.get("/api/prodotti/?ordine=-prezzo").json()["results"]], ["pattini-pro", "stecca-pro"])
        self.assertEqual([p["slug"] for p in anon.get("/api/prodotti/?ordine=prezzo").json()["results"]], ["stecca-pro", "pattini-pro"])

    # Verifica il comportamento: dettaglio e prodotto inattivo.
    def test_dettaglio_e_prodotto_inattivo(self):
        self.assertEqual(APIClient().get("/api/prodotti/pattini-pro/").json()["prezzo"], "120.00")
        self.assertEqual(APIClient().get("/api/prodotti/vecchia/").status_code, 404)

    # Verifica il comportamento: immagine dal database e elenco leggero.
    def test_immagine_dal_database_e_elenco_leggero(self):
        r = APIClient().get("/api/prodotti/")
        per_slug = {p["slug"]: p for p in r.json()["results"]}
        self.assertTrue(per_slug["pattini-pro"]["immagine_url"].startswith(f"/api/prodotti/{self.pattini.pk}/immagine/"))
        self.assertIsNone(per_slug["stecca-pro"]["immagine_url"])
        img = APIClient().get(f"/api/prodotti/{self.pattini.pk}/immagine/")
        self.assertEqual((img.status_code, img["Content-Type"]), (200, "image/png"))
        self.assertEqual(img.content, PNG)
        self.assertIn("sandbox", img["Content-Security-Policy"])
        self.assertEqual(APIClient().get(f"/api/prodotti/{self.stecca.pk}/immagine/").status_code, 404)
        self.assertIn("immagine", Prodotto.objects.per_catalogo().first().get_deferred_fields())   # il BLOB non si carica negli elenchi

    # Verifica il comportamento: categorie con conteggio.
    def test_categorie_con_conteggio(self):
        r = APIClient().get("/api/categorie/").json()
        self.assertEqual({c["slug"]: c["numero_prodotti"] for c in r}, {"pattini": 1, "stecche": 1})   # il prodotto nascosto non conta


class CarrelloTests(Base):
    # Verifica il comportamento: serve il login.
    def test_serve_il_login(self):
        self.assertIn(APIClient().get("/api/carrello/").status_code, (401, 403))
        self.assertIn(APIClient().post("/api/carrello/elementi/", {"prodotto_id": self.pattini.pk}, format="json").status_code, (401, 403))

    # Verifica il comportamento: aggiungi somma e calcola spedizione.
    def test_aggiungi_somma_e_calcola_spedizione(self):
        r = self.aggiungi(self.stecca)
        self.assertEqual(r.status_code, 201)
        r = self.aggiungi(self.stecca)
        c = r.json()
        self.assertEqual(c["numero_articoli"], 2)
        self.assertEqual(c["subtotale"], "80.00")
        self.assertEqual(c["spese_spedizione"], "7.90")
        self.assertEqual(c["totale"], "87.90")
        c = self.aggiungi(self.pattini).json()          # 200.00 > 100: spedizione gratis
        self.assertEqual((c["subtotale"], c["spese_spedizione"], c["totale"]), ("200.00", "0.00", "200.00"))
        self.assertEqual(len(c["elementi"]), 2)

    # Verifica il comportamento: quantita limitata dal magazzino.
    def test_quantita_limitata_dal_magazzino(self):
        c = self.aggiungi(self.stecca, 10).json()
        self.assertEqual(c["numero_articoli"], 3)
        self.assertIn("Disponibili solo 3", c["avviso"])

    # Verifica il comportamento: prodotto esaurito nascosto o inesistente.
    def test_prodotto_esaurito_nascosto_o_inesistente(self):
        self.stecca.giacenza = 0
        self.stecca.save()
        self.assertEqual(self.aggiungi(self.stecca).status_code, 409)
        self.assertEqual(self.aggiungi(self.nascosto).status_code, 404)
        self.assertEqual(self.c.post("/api/carrello/elementi/", {"prodotto_id": 9999}, format="json").status_code, 404)
        self.assertEqual(self.c.post("/api/carrello/elementi/", {"prodotto_id": self.pattini.pk, "quantita": 0}, format="json").status_code, 400)

    # Verifica il comportamento: modifica ed elimina.
    def test_modifica_ed_elimina(self):
        elemento = self.aggiungi(self.pattini).json()["elementi"][0]
        r = self.c.patch(f"/api/carrello/elementi/{elemento['id']}/", {"quantita": 4}, format="json").json()
        self.assertEqual(r["numero_articoli"], 4)
        r = self.c.patch(f"/api/carrello/elementi/{elemento['id']}/", {"quantita": 50}, format="json").json()
        self.assertEqual(r["numero_articoli"], 5)                                  # massimo = giacenza
        r = self.c.delete(f"/api/carrello/elementi/{elemento['id']}/").json()
        self.assertEqual(r["numero_articoli"], 0)

    # Verifica il comportamento: il carrello di un altro non si tocca.
    def test_il_carrello_di_un_altro_non_si_tocca(self):
        elemento = self.aggiungi(self.pattini).json()["elementi"][0]
        altro = APIClient()
        altro.force_authenticate(self.altro)
        self.assertEqual(altro.patch(f"/api/carrello/elementi/{elemento['id']}/", {"quantita": 2}, format="json").status_code, 404)
        self.assertEqual(altro.delete(f"/api/carrello/elementi/{elemento['id']}/").status_code, 404)
        self.assertEqual(altro.get("/api/carrello/").json()["numero_articoli"], 0)
        self.assertEqual(ElementoCarrello.objects.count(), 1)


class PagamentoTests(TestCase):
    # Verifica il comportamento: luhn e circuiti.
    def test_luhn_e_circuiti(self):
        self.assertTrue(luhn_valido("4242424242424242"))
        self.assertFalse(luhn_valido("4242424242424241"))
        self.assertEqual(circuito_da_numero("4242424242424242"), "Visa")
        self.assertEqual(circuito_da_numero("5555555555554444"), "Mastercard")
        self.assertEqual(circuito_da_numero("378282246310005"), "American Express")
        self.assertEqual(circuito_da_numero("6011111111111117"), "Carta")

    # Verifica il comportamento: errori carta.
    def test_errori_carta(self):
        oggi = date(2026, 11, 28)
        self.assertEqual(errori_carta("Marco Rossi", "4242424242424242", 12, 2028, "123", oggi), {})
        self.assertIn("carta_numero", errori_carta("Marco Rossi", "4242424242424241", 12, 2028, "123", oggi))
        self.assertIn("carta_anno", errori_carta("Marco Rossi", "4242424242424242", 10, 2026, "123", oggi))   # scaduta
        self.assertEqual(errori_carta("Marco Rossi", "4242424242424242", 11, 2026, "123", oggi), {})           # scade a fine mese
        self.assertIn("carta_mese", errori_carta("Marco Rossi", "4242424242424242", 13, 2028, "123", oggi))
        self.assertIn("carta_cvv", errori_carta("Marco Rossi", "4242424242424242", 12, 2028, "12", oggi))
        self.assertIn("carta_cvv", errori_carta("Marco Rossi", "378282246310005", 12, 2028, "123", oggi))     # Amex: 4 cifre
        self.assertIn("carta_intestatario", errori_carta("  ", "4242424242424242", 12, 2028, "123", oggi))


class CheckoutTests(Base):
    # Verifica il comportamento: acquisto riuscito.
    def test_acquisto_riuscito(self):
        self.aggiungi(self.pattini, 2)
        self.aggiungi(self.stecca, 1)
        r = self.c.post("/api/ordini/checkout/", carta(), format="json")
        self.assertEqual(r.status_code, 201, r.content)
        o = r.json()
        self.assertEqual((o["stato"], o["totale"], o["spese_spedizione"]), ("pagato", "280.00", "0.00"))
        self.assertEqual((o["pagamento_circuito"], o["pagamento_ultime4"]), ("Visa", "4242"))
        self.assertEqual(len(o["elementi"]), 2)
        self.assertEqual([e["stato"] for e in o["eventi"]], ["pagato"])
        self.assertIsNotNone(o["consegna_prevista"])
        self.assertEqual(o["codice_tracking"], "")
        self.pattini.refresh_from_db()
        self.stecca.refresh_from_db()
        self.assertEqual((self.pattini.giacenza, self.stecca.giacenza), (3, 2))     # magazzino scalato
        self.assertEqual(ElementoCarrello.objects.count(), 0)                        # carrello svuotato

    # Verifica il comportamento: il numero di carta non viene mai salvato.
    def test_il_numero_di_carta_non_viene_mai_salvato(self):
        self.aggiungi(self.stecca)
        r = self.c.post("/api/ordini/checkout/", carta(carta_cvv="987"), format="json")
        self.assertEqual(r.status_code, 201)
        testo = repr(Ordine.objects.values().first()) + r.content.decode()
        self.assertNotIn("4242424242424242", testo)
        self.assertNotIn("4242 4242 4242 4242", testo)
        self.assertNotIn("987", repr(Ordine.objects.values().first()))
        self.assertEqual(Ordine.objects.get().pagamento_ultime4, "4242")

    # Verifica il comportamento: il prezzo arriva dal database non dal browser.
    def test_il_prezzo_arriva_dal_database_non_dal_browser(self):
        self.aggiungi(self.stecca)
        r = self.c.post("/api/ordini/checkout/", carta(prezzo="0.01", totale="0.01"), format="json")
        self.assertEqual(r.json()["totale"], "47.90")        # 40.00 + 7.90 di spedizione

    # Verifica il comportamento: carta rifiutata non cambia niente.
    def test_carta_rifiutata_non_cambia_niente(self):
        self.aggiungi(self.pattini, 2)
        r = self.c.post("/api/ordini/checkout/", carta(VISA_RIFIUTATA), format="json")
        self.assertEqual(r.status_code, 402)
        self.assertEqual(r.json()["codice"], "carta_rifiutata")
        self.assertEqual(Ordine.objects.count(), 0)
        self.assertEqual(ElementoCarrello.objects.count(), 1)
        self.pattini.refresh_from_db()
        self.assertEqual(self.pattini.giacenza, 5)

    # Verifica il comportamento: dati non validi.
    def test_dati_non_validi(self):
        self.aggiungi(self.stecca)
        r = self.c.post("/api/ordini/checkout/", carta("4242 4242 4242 4241"), format="json")
        self.assertEqual(r.status_code, 400)
        self.assertIn("carta_numero", r.json())
        r = self.c.post("/api/ordini/checkout/", carta(cap="12"), format="json")
        self.assertIn("cap", r.json())
        r = self.c.post("/api/ordini/checkout/", carta(carta_anno=2020), format="json")
        self.assertIn("carta_anno", r.json())
        self.assertEqual(Ordine.objects.count(), 0)

    # Verifica il comportamento: carrello vuoto.
    def test_carrello_vuoto(self):
        self.assertEqual(self.c.post("/api/ordini/checkout/", carta(), format="json").status_code, 400)

    # Verifica il comportamento: magazzino cambiato dopo l aggiunta al carrello.
    def test_magazzino_cambiato_dopo_l_aggiunta_al_carrello(self):
        self.aggiungi(self.stecca, 3)
        Prodotto.objects.filter(pk=self.stecca.pk).update(giacenza=1)
        r = self.c.post("/api/ordini/checkout/", carta(), format="json")
        self.assertEqual(r.status_code, 409)
        self.assertEqual(r.json()["problemi"][0]["prodotto"], "Stecca Pro")
        self.assertEqual(Ordine.objects.count(), 0)

    # Verifica il comportamento: serve il login.
    def test_serve_il_login(self):
        self.assertIn(APIClient().post("/api/ordini/checkout/", carta(), format="json").status_code, (401, 403))


class OrdiniClienteTests(Base):
    # Verifica il comportamento: ogni cliente vede solo i suoi ordini.
    def test_ogni_cliente_vede_solo_i_suoi_ordini(self):
        mio = self.ordine_pagato()
        altrui = self.ordine_pagato(self.altro)
        elenco = self.c.get("/api/ordini/").json()
        self.assertEqual([o["id"] for o in elenco], [mio.pk])
        self.assertEqual(self.c.get(f"/api/ordini/{mio.pk}/").status_code, 200)
        self.assertEqual(self.c.get(f"/api/ordini/{altrui.pk}/").status_code, 404)

    # Verifica il comportamento: stato percorso e tracking visibili al cliente.
    def test_stato_percorso_e_tracking_visibili_al_cliente(self):
        o = self.ordine_pagato()
        o.cambia_stato(Ordine.Stato.IN_PREPARAZIONE)
        o.cambia_stato(Ordine.Stato.SPEDITO)
        dati = self.c.get(f"/api/ordini/{o.pk}/").json()
        self.assertEqual(dati["stato"], "spedito")
        self.assertEqual(dati["stato_label"], "Spedito")
        self.assertTrue(dati["codice_tracking"].startswith("PS"))
        self.assertEqual(dati["consegna_prevista"], str(timezone.localdate() + timedelta(days=2)))
        self.assertEqual([p["fatto"] for p in dati["percorso"]], [True, True, True, False])
        self.assertEqual([e["stato"] for e in dati["eventi"]], ["pagato", "in_preparazione", "spedito"])

    # Verifica il comportamento: ordine annullato non ha percorso.
    def test_ordine_annullato_non_ha_percorso(self):
        o = self.ordine_pagato()
        o.cambia_stato(Ordine.Stato.ANNULLATO)
        self.assertIsNone(self.c.get(f"/api/ordini/{o.pk}/").json()["percorso"])


class GestioneTests(Base):
    # Verifica il comportamento: i clienti non entrano nell area gestori.
    def test_i_clienti_non_entrano_nell_area_gestori(self):
        for url in ["/api/gestione/prodotti/", "/api/gestione/ordini/", "/api/gestione/statistiche/"]:
            self.assertEqual(self.c.get(url).status_code, 403, url)
            self.assertIn(APIClient().get(url).status_code, (401, 403), url)
        o = self.ordine_pagato()
        self.assertEqual(self.c.post(f"/api/gestione/ordini/{o.pk}/stato/", {"stato": "in_preparazione"}, format="json").status_code, 403)
        self.assertEqual(self.c.post("/api/gestione/prodotti/", {"nome": "X", "categoria": self.cat_stecche.pk, "prezzo": "5", "giacenza": 1}, format="json").status_code, 403)
        self.assertEqual(self.c.delete(f"/api/gestione/prodotti/{self.stecca.pk}/").status_code, 403)
        o.refresh_from_db()
        self.assertEqual(o.stato, "pagato")

    # Verifica il comportamento: il gestore porta l ordine fino alla consegna.
    def test_il_gestore_porta_l_ordine_fino_alla_consegna(self):
        o = self.ordine_pagato()
        url = f"/api/gestione/ordini/{o.pk}/stato/"
        self.assertEqual(self.g.post(url, {"stato": "consegnato"}, format="json").status_code, 400)       # non si saltano i passi
        self.assertEqual(self.g.post(url, {"stato": "in_preparazione", "nota": "Imballaggio"}, format="json").status_code, 200)
        domani = str(timezone.localdate() + timedelta(days=4))
        r = self.g.post(url, {"stato": "spedito", "codice_tracking": "BRT123456", "consegna_prevista": domani}, format="json").json()
        self.assertEqual((r["stato"], r["codice_tracking"], r["consegna_prevista"]), ("spedito", "BRT123456", domani))
        self.assertEqual(r["cliente"]["email"], "cliente@example.com")
        r = self.g.post(url, {"stato": "consegnato"}, format="json").json()
        self.assertEqual(r["stato"], "consegnato")
        self.assertIsNotNone(r["consegnato_il"])
        self.assertEqual(self.g.post(url, {"stato": "annullato"}, format="json").status_code, 400)        # finito: non si cambia più

    # Verifica il comportamento: data di consegna nel passato rifiutata.
    def test_data_di_consegna_nel_passato_rifiutata(self):
        o = self.ordine_pagato()
        o.cambia_stato(Ordine.Stato.IN_PREPARAZIONE)
        ieri = str(timezone.localdate() - timedelta(days=1))
        r = self.g.post(f"/api/gestione/ordini/{o.pk}/stato/", {"stato": "spedito", "consegna_prevista": ieri}, format="json")
        self.assertEqual(r.status_code, 400)

    # Verifica il comportamento: annullare rimette i pezzi in magazzino.
    def test_annullare_rimette_i_pezzi_in_magazzino(self):
        self.aggiungi(self.pattini, 2)
        ordine_id = self.c.post("/api/ordini/checkout/", carta(), format="json").json()["id"]
        self.pattini.refresh_from_db()
        self.assertEqual(self.pattini.giacenza, 3)
        self.g.post(f"/api/gestione/ordini/{ordine_id}/stato/", {"stato": "annullato"}, format="json")
        self.pattini.refresh_from_db()
        self.assertEqual(self.pattini.giacenza, 5)

    # Verifica il comportamento: elenco ordini con filtro.
    def test_elenco_ordini_con_filtro(self):
        self.ordine_pagato()
        spedito = self.ordine_pagato(self.altro)
        spedito.cambia_stato(Ordine.Stato.IN_PREPARAZIONE)
        self.assertEqual(len(self.g.get("/api/gestione/ordini/").json()), 2)
        self.assertEqual(len(self.g.get("/api/gestione/ordini/?stato=in_preparazione").json()), 1)

    # Verifica il comportamento: crud prodotti con immagine nel database.
    def test_crud_prodotti_con_immagine_nel_database(self):
        r = self.g.post("/api/gestione/prodotti/", {"nome": "Casco Nuovo", "categoria": self.cat_stecche.pk, "prezzo": "59.90",
                                                    "giacenza": 4, "descrizione": "Casco"}, format="json")
        self.assertEqual(r.status_code, 201, r.content)
        nuovo = r.json()
        self.assertEqual(nuovo["slug"], "casco-nuovo")
        self.assertIsNone(nuovo["immagine_url"])
        r2 = self.g.post("/api/gestione/prodotti/", {"nome": "Casco Nuovo", "categoria": self.cat_stecche.pk, "prezzo": "59.90", "giacenza": 1}, format="json")
        self.assertEqual(r2.json()["slug"], "casco-nuovo-2")                                  # slug sempre unico
        # carico un'immagine PNG (finisce nella colonna BLOB)
        r = self.g.patch(f"/api/gestione/prodotti/{nuovo['id']}/", {"immagine": io.BytesIO(PNG), "prezzo": "49.90"}, format="multipart")
        self.assertEqual(r.status_code, 200, r.content)
        self.assertTrue(r.json()["immagine_url"])
        self.assertEqual(Prodotto.objects.get(pk=nuovo["id"]).immagine_tipo, "image/png")
        self.assertEqual(Prodotto.objects.get(pk=nuovo["id"]).prezzo, Decimal("49.90"))
        # un file qualsiasi rinominato .png viene rifiutato
        falso = io.BytesIO(b"MZ questo non e' un'immagine")
        falso.name = "finto.png"
        r = self.g.patch(f"/api/gestione/prodotti/{nuovo['id']}/", {"immagine": falso}, format="multipart")
        self.assertEqual(r.status_code, 400)
        self.assertIn("immagine", r.json())
        # rimozione e cancellazione
        r = self.g.patch(f"/api/gestione/prodotti/{nuovo['id']}/", {"rimuovi_immagine": True}, format="json")
        self.assertIsNone(r.json()["immagine_url"])
        self.assertEqual(self.g.delete(f"/api/gestione/prodotti/{nuovo['id']}/").status_code, 204)
        self.assertFalse(Prodotto.objects.filter(pk=nuovo["id"]).exists())

    # Verifica il comportamento: prodotti non validi.
    def test_prodotti_non_validi(self):
        r = self.g.post("/api/gestione/prodotti/", {"nome": "", "categoria": self.cat_stecche.pk, "prezzo": "0", "giacenza": 1}, format="json")
        self.assertEqual(r.status_code, 400)
        self.assertEqual(set(r.json()) & {"nome", "prezzo"}, {"nome", "prezzo"})

    # Verifica il comportamento: prodotto eliminato non rovina gli ordini.
    def test_prodotto_eliminato_non_rovina_gli_ordini(self):
        o = self.ordine_pagato()
        self.g.delete(f"/api/gestione/prodotti/{self.pattini.pk}/")
        dati = self.c.get(f"/api/ordini/{o.pk}/").json()
        self.assertEqual(dati["elementi"][0]["nome_prodotto"], "Pattini Pro")           # l'ordine ricorda nome e prezzo

    # Verifica il comportamento: statistiche.
    def test_statistiche(self):
        self.ordine_pagato()
        annullato = self.ordine_pagato(self.altro)
        annullato.cambia_stato(Ordine.Stato.ANNULLATO)
        s = self.g.get("/api/gestione/statistiche/").json()
        self.assertEqual((s["numero_ordini"], s["incasso"]), (1, "127.90"))
        self.assertEqual(s["ordini_per_stato"]["annullato"], 1)
        self.assertEqual(s["piu_venduti"][0]["nome_prodotto"], "Pattini Pro")
        self.assertEqual([p["nome"] for p in s["sotto_scorta"]], ["Stecca Pro"])


class AdminTests(Base):
    # Metodo setUp: completa la gestione di .
    def setUp(self):
        super().setUp()
        self.admin_user = User.objects.create_superuser("admin@example.com", "PasswordSicura!1", first_name="Admin")
        self.client.force_login(self.admin_user)

    # Verifica il comportamento: pagine admin.
    def test_pagine_admin(self):
        for url in ["/admin/", "/admin/shop/prodotto/", f"/admin/shop/prodotto/{self.pattini.pk}/change/", "/admin/shop/prodotto/add/",
                    "/admin/shop/ordine/", "/admin/shop/categoria/", "/admin/accounts/user/", "/admin/accounts/user/add/",
                    f"/admin/accounts/user/{self.cliente.pk}/change/"]:
            self.assertEqual(self.client.get(url).status_code, 200, url)

    # Verifica il comportamento: azione spedisci dall admin.
    def test_azione_spedisci_dall_admin(self):
        o = self.ordine_pagato()
        o.cambia_stato(Ordine.Stato.IN_PREPARAZIONE)
        r = self.client.post("/admin/shop/ordine/", {"action": "segna_spedito", "_selected_action": [o.pk]}, follow=True)
        self.assertEqual(r.status_code, 200)
        o.refresh_from_db()
        self.assertEqual(o.stato, "spedito")
        self.assertTrue(o.codice_tracking)

    # Verifica il comportamento: gli ordini non si creano ne cancellano dall admin.
    def test_gli_ordini_non_si_creano_ne_cancellano_dall_admin(self):
        self.assertEqual(self.client.get("/admin/shop/ordine/add/").status_code, 403)
        o = self.ordine_pagato()
        self.assertEqual(self.client.get(f"/admin/shop/ordine/{o.pk}/delete/").status_code, 403)
