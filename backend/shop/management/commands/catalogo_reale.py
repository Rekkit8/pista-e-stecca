"""Carica un catalogo dimostrativo basato su articoli reali e fonti pubbliche dei marchi."""
# Definisce marche e prodotti demo e li carica nel database tramite un comando Django.
import secrets
import json
import re
from datetime import timedelta
from decimal import Decimal
from pathlib import Path
from xml.sax.saxutils import escape

from django.core.management.base import BaseCommand
from django.db import transaction
from django.utils import timezone

from accounts.models import User
from shop.models import Categoria, ElementoOrdine, EventoOrdine, Marca, Ordine, Prodotto


CATEGORIE = [
    ("Stecche", "stecche", "#d9481c"),
    ("Pattini", "pattini", "#1d5fd1"),
    ("Ginocchiere", "ginocchiere", "#7a3fc4"),
    ("Parastinchi", "parastinchi", "#0f8f6e"),
    ("Guanti", "guanti", "#c42f56"),
    ("Parapalle e conchiglie", "parapalle", "#ad6a12"),
    ("Paradenti", "paradenti", "#2b7fa8"),
    ("Telai e componenti", "telai-componenti", "#304967"),
    ("Accessori", "accessori", "#546a7b"),
    ("Protezioni portiere", "protezioni-portiere", "#253a65"),
]

# Paese = origine del marchio. Prezzi dimostrativi in euro, verificare sul sito fonte.
MARCHE = [
    {"nome": "Meneghini", "slug": "meneghini", "paese": "Italia", "bandiera": "🇮🇹", "ordine": 1,
     "sito_url": "https://meneghinihockey.it/it/", "logo_url": "https://meneghinihockey.it/img/logo-1678194875.jpg",
     "descrizione": "Attrezzatura specializzata per hockey su pista, prodotta e venduta da un'azienda di Thiene, Vicenza."},
    {"nome": "Azemad", "slug": "azemad", "paese": "Portogallo", "bandiera": "🇵🇹", "ordine": 2,
     "sito_url": "https://sport.azemad.com/loja/", "logo_url": "https://sport.azemad.com/wp-content/uploads/2023/10/azemad-logo-black.svg",
     "descrizione": "Marchio portoghese dedicato all'hockey su pista: stecche, pattini e protezioni."},
    {"nome": "Reno", "slug": "reno", "paese": "Spagna", "bandiera": "🇪🇸", "ordine": 3,
     "sito_url": "https://www.hockeyreno.com/es/history", "logo_url": "https://www.hockeyreno.com/images/logo/LogoReno.webp",
     "descrizione": "Marchio di hockey su pista prodotto da JONALEX Sport a Cerdanyola del Vallès, in Catalogna."},
    {"nome": "Sioux", "slug": "sioux", "paese": "Spagna", "bandiera": "🇪🇸", "ordine": 4,
     "sito_url": "https://hockeyteam.es/es/brand/41-sioux", "logo_url": "https://hockeyteam.es/img/m/41-brand_default.jpg",
     "descrizione": "Attrezzatura e accessori per hockey su pista, tra cui pattini, protezioni e palline."},
    {"nome": "Kumbre", "slug": "kumbre", "paese": "Italia", "bandiera": "🇮🇹", "ordine": 5,
     "sito_url": "https://www.solopatin.com/it/", "logo_url": "https://www.solopatin.com/img/m/65.jpg",
     "descrizione": "Linea di attrezzatura per hockey su pista, con protezioni per giocatore."},
    {"nome": "Roll-Line", "slug": "roll-line", "paese": "Italia", "bandiera": "🇮🇹", "ordine": 6,
     "sito_url": "https://roll-line.it/it/", "logo_url": "https://roll-line.it/wp-content/uploads/2022/11/cropped-Roll-line-logo.png",
     "descrizione": "Telai, freni e componenti. La linea Hockey comprende i telai Blaster e Agile."},
    {"nome": "Bauer", "slug": "bauer", "paese": "Canada", "bandiera": "🇨🇦", "ordine": 8,
     "sito_url": "https://www.bauer.com/", "logo_url": "https://www.bauer.com/cdn/shop/files/bauer-logo_200x.png?v=1654529087",
     "descrizione": "Marchio canadese di hockey su ghiaccio. Le schede Bauer sono chiaramente segnalate come prodotti ice hockey."},
    {"nome": "Shock Doctor", "slug": "shock-doctor", "paese": "Stati Uniti", "bandiera": "🇺🇸", "ordine": 9,
     "sito_url": "https://www.shockdoctor.com/", "logo_url": "https://www.shockdoctor.com/cdn/shop/files/SD_logo_black_0157f845-7078-492c-b119-2e89945b75a1.svg",
     "descrizione": "Protezioni sportive e paradenti. I prodotti sono indicati con le discipline e le istruzioni del produttore."},
]

# slug, categoria, marca, nome, descrizione, prezzo, giacenza, codice, foto, fonte, caratteristiche, nota
PRODOTTI = [
    ("meneghini-gr4", "stecche", "meneghini", "Stecca Meneghini GR4",
     "Stecca da hockey su pista sviluppata con Gerard Riba. Il produttore descrive un manico leggero e resistente e una curva bilanciata per controllo, passaggi e tiro.",
     "55.74", 12, "180121", "https://meneghinihockey.it/1536-large_default/stecca-meneghini-gr4.jpg",
     "https://meneghinihockey.it/it/stecche-giocatore/stecca-meneghini-gr4",
     ["Sviluppata con Gerard Riba", "Manico leggero e resistente", "Curva bilanciata"], "Hockey su pista"),
    ("azemad-super", "stecche", "azemad", "Stecca Azemad Super",
     "Modello Super della linea di stecche Azemad per hockey su pista. La scheda ufficiale descrive una geometria flessibile e leggera che favorisce sensibilità e controllo della pallina.",
     "84.87", 8, "SU0602", "https://sport.azemad.com/wp-content/uploads/AZEMADSport_SU0602_A1_1080X1080-300x300.png",
     "https://sport.azemad.com/loja/", ["Linea Super", "Geometria flessibile e leggera", "Stecca da hockey su pista"], "Hockey su pista"),
    ("reno-raven", "stecche", "reno", "Stecca Reno Raven",
     "Stecca Reno della linea Raven, presente nel catalogo hockey del rivenditore specializzato. Verificare lunghezza e curva disponibili prima dell'acquisto.",
     "57.85", 5, "Raven", "https://www.lestelskates.com/11387-medium_default/stick-reno-raven.jpg",
     "https://www.lestelskates.com/it/brand/38-reno-hockey", ["Linea Reno Raven", "Lunghezza e curva da selezionare presso il rivenditore"], "Hockey su pista"),

    ("reno-flash", "pattini", "reno", "Pattini hockey Reno Flash",
     "Pattino quad per avviamento all'hockey e al pattinaggio. Il modello Flash compare nel catalogo Reno; controllare la misura e la composizione del set presso il rivenditore.",
     "65.29", 6, "Flash", "https://www.lestelskates.com/11256-medium_default/pattini-hockey-reno-flash-reno-hockey-6529-eur.jpg",
     "https://www.lestelskates.com/it/brand/38-reno-hockey", ["Pattino quad", "Modello di avviamento", "Taglie da verificare sul catalogo"], "Hockey su pista / avviamento"),
    ("sioux-starter", "pattini", "sioux", "Pattini scuola Sioux Starter",
     "Pattino economico per iniziare, indicato dal rivenditore come adatto alle scuole di hockey e pattinaggio. È commercializzato nelle misure junior 28–34 e 40–42.",
     "65.00", 5, "SX-2070", "https://hockeyteam.es/3377-large_default/patines-escuela-sioux-starter-28-34.jpg",
     "https://hockeyteam.es/es/escuela/1108-patines-escuela-sioux-starter-28-34.html", ["Misure junior 28–34", "Pattino quad da scuola", "Adatto all'avviamento"], "Hockey su pista / avviamento"),
    ("azemad-eclipse-mini", "pattini", "azemad", "Pattini Azemad Eclipse Mini Hockey",
     "Pattino completo Azemad per mini hockey. Le schede di catalogo indicano misure junior; verificare disponibilità e composizione della versione selezionata.",
     "85.00", 4, "HBM01", "https://sport.azemad.com/wp-content/uploads/AZEMADSport_HBM01-R_A1_1080X1080-300x300.png",
     "https://sport.azemad.com/loja/page/2/", ["Set completo junior", "Misure indicate in catalogo: 25–35", "Varianti colore"], "Hockey su pista / mini hockey"),
    ("meneghini-scarpa-light", "pattini", "meneghini", "Scarpa Meneghini Light",
     "Scarpa professionale da montare su telaio. Tomaia in pelle, suola e sottopiede in cuoio, foro anti-sudorazione e imbottitura Air-Memory secondo la scheda del produttore.",
     "196.00", 0, "0101", "https://meneghinihockey.it/1582-large_default/scarpa-light.jpg",
     "https://meneghinihockey.it/it/scarpe-pattini/scarpa-light", ["Tomaia in pelle", "Suola e sottopiede in cuoio", "Imbottitura Air-Memory"], "È la sola scarpa: telaio, ruote e montaggio si acquistano separatamente. La pagina fonte la segnala non disponibile."),

    ("meneghini-impact-knee", "ginocchiere", "meneghini", "Ginocchiere Meneghini Impact",
     "Ginocchiere della gamma Impact. La scheda Meneghini indica chiusura con due bottoni a pressione e velcro ad alta tenuta, lavabili in lavatrice.",
     "43.50", 10, "1405", "https://meneghinihockey.it/1122-large_default/ginocchiere-impact.jpg",
     "https://meneghinihockey.it/it/ginocchiere-giocatore/ginocchiere-impact", ["Due bottoni a pressione", "Velcro ad alta tenuta", "Lavabili in lavatrice"], "Hockey su pista"),
    ("azemad-eclipse-knee", "ginocchiere", "azemad", "Ginocchiere Azemad Eclipse",
     "Ginocchiere Eclipse per hockey su pista. Azemad descrive una calzata ergonomica e imbottitura pensata per comfort e assorbimento durante il pattinaggio.",
     "62.73", 8, "HJO01", "https://sport.azemad.com/wp-content/uploads/AZEMADSport_HJO01-R_A1_1080X1080-300x300.png",
     "https://sport.azemad.com/loja/", ["Linea Eclipse", "Taglie S/M/L/XL secondo listino", "Versioni e colori soggetti a disponibilità"], "Hockey su pista"),
    ("kumbre-ginocchiere-blu", "ginocchiere", "kumbre", "Ginocchiere hockey Kumbre Blu",
     "Ginocchiere Kumbre per hockey su pista, in colorazione blu. Prodotto e marca documentati dal rivenditore; taglia e disponibilità vanno verificate sulla pagina fonte.",
     "39.90", 6, "Kumbre Blu", "https://www.solopatin.com/25505-large_default/ginocchiere-hockey-kumbre-blu.jpg",
     "https://www.solopatin.com/it/ginocchiere-hockey/5475-643433-ginocchiere-hockey-kumbre-blu.html", ["Colore blu", "Protezione per giocatore", "Taglie secondo disponibilità"], "Hockey su pista"),
    ("reno-master-tex-knee", "ginocchiere", "reno", "Ginocchiere Reno Master Tex",
     "Ginocchiere Reno Master Tex per hockey su pista. Il rivenditore descrive il rivestimento esterno come lavabile e pensato per scorrere sul contatto con la pista.",
     "53.72", 5, "Master Tex", "https://www.lestelskates.com/10034-medium_default/ginocchio-reno-master-reno-hockey-5372-eur.jpg",
     "https://www.lestelskates.com/it/brand/38-reno-hockey", ["Rivestimento esterno lavabile", "Modello Master Tex", "Taglie da verificare sul catalogo"], "Hockey su pista"),

    ("meneghini-karbon-shin", "parastinchi", "meneghini", "Parastinchi Meneghini Karbon",
     "Parastinchi anatomici in carbonio. Il produttore li descrive come leggeri e con resistenza agli impatti; le misure sono disponibili in più taglie.",
     "104.00", 3, "1703", "https://meneghinihockey.it/997-large_default/shin-guards-model-karbon.jpg",
     "https://meneghinihockey.it/en/player-shinguards/shin-guards-model-karbon", ["Carbonio sagomato", "Taglie S, M, L, XL", "Lunghezza indicativa 25–33 cm secondo taglia"], "Hockey su pista"),
    ("sioux-compozito", "parastinchi", "sioux", "Parastinchi Sioux Compozito",
     "Parastinchi Sioux in fibra adattabili alla forma di ciascuna gamba. Il rivenditore riporta protezione anatomica e taglie XS–L.",
     "86.00", 4, "SX-6591", "https://hockeyteam.es/3477-large_default/espinilleras-sioux-compozito.jpg",
     "https://hockeyteam.es/es/categorias/1130-570103-espinilleras-sioux-compozito.html", ["Fibra sagomata", "Taglie XS, S, M, L", "Versione Compozito"], "Hockey su pista"),
    ("reno-carbon-shin", "parastinchi", "reno", "Parastinchi Reno Carbon",
     "Parastinchi Reno in carbonio per hockey su pista, disponibili in taglie per categorie diverse. Il prezzo e le misure riportati dal rivenditore possono cambiare.",
     "67.90", 4, "Carbon", "https://www.lestelskates.com/1092-medium_default/parastinchi-reno-carbon-reno-hockey-5620-eur.jpg",
     "https://www.lestelskates.com/it/brand/38-reno-hockey", ["Carbonio", "Taglie di categoria", "Protezione anatomica"], "Hockey su pista"),

    ("meneghini-light-pro-gloves", "guanti", "meneghini", "Guanti Meneghini Light Pro",
     "Guanti da giocatore Light Pro con cuciture esterne. Meneghini li presenta come modello top di gamma con attenzione a comfort e protezione.",
     "60.00", 6, "1304", "https://meneghinihockey.it/1301-home_default/guanti-light-pro.jpg",
     "https://meneghinihockey.it/it/guanti", ["Cuciture esterne", "Modello top di gamma", "Taglie da selezionare"], "Hockey su pista"),
    ("azemad-eclipse-gloves", "guanti", "azemad", "Guanti Azemad Eclipse",
     "Guanti Eclipse da hockey su pista con palmo Clarino per sensibilità e controllo della stecca. Il catalogo riporta taglie S–XL e versioni junior.",
     "66.42", 7, "HLU01", "https://sport.azemad.com/wp-content/uploads/AZEMADSport_HLU01-R_A1_1080X1080-300x300.png",
     "https://sport.azemad.com/loja/", ["Palmo Clarino", "Taglie S/M/L/XL", "Linea Eclipse"], "Hockey su pista"),
    ("reno-master-gloves", "guanti", "reno", "Guanti Reno Master",
     "Guanti Reno Master per giocatore di hockey su pista. Immagine e prodotto sono presenti nel catalogo del rivenditore specializzato.",
     "61.98", 4, "Master", "https://www.lestelskates.com/10033-medium_default/guanti-hockey-player-reno-master-reno-hockey-6198-eur.jpg",
     "https://www.lestelskates.com/it/brand/38-reno-hockey", ["Modello Master", "Taglie da verificare sul catalogo", "Attrezzatura per giocatore"], "Hockey su pista"),
    ("bauer-supreme-fuse-glove", "guanti", "bauer", "Guanti Bauer Supreme Fuse Senior",
     "Guanti Bauer Supreme Fuse da hockey su ghiaccio. Bauer descrive la linea Supreme con vestibilità anatomica e supporto strutturato.",
     "239.99", 2, "Supreme Fuse Senior", "https://www.bauer.com/cdn/shop/files/1067090__black-white_1_6332a4f2-d157-4c7f-9602-3d2808ff1a41_1445x.png?v=1777437200",
     "https://www.bauer.com/products/bauer-supreme-fuse-glove-senior", ["Linea Supreme", "Vestibilità anatomica", "Taglia Senior"], "Prodotto da hockey su ghiaccio: non è una protezione specifica da hockey su pista."),

    ("meneghini-slip-portaconchiglia", "parapalle", "meneghini", "Slip Meneghini porta conchiglia",
     "Slip tecnico porta conchiglia per protezione inguinale. La conchiglia protettiva si acquista separatamente, salvo diversa indicazione della variante.",
     "10.20", 12, "1901", "https://meneghinihockey.it/1548-large_default/slip-portaconchiglia.jpg",
     "https://meneghinihockey.it/it/altri-accessori/slip-portaconchiglia", ["Supporto per conchiglia", "Taglie da selezionare"], "La conchiglia non è inclusa se la pagina prodotto non indica diversamente."),
    ("azemad-coquilha", "parapalle", "azemad", "Conchiglia Azemad",
     "Conchiglia protettiva Azemad, codice HCUP01 nel listino ufficiale. Controllare compatibilità e taglia con il rivenditore.",
     "4.80", 12, "HCUP01", "https://sport.azemad.com/wp-content/uploads/AZEMADSport_HCUP01_A1_1080X1080-300x300.png",
     "https://sport.azemad.com/loja/page/3/", ["Codice catalogo HCUP01", "Protezione inguinale"], "Protezione individuale: scegliere la misura adatta."),

    ("roll-line-blaster", "telai-componenti", "roll-line", "Telaio Roll-Line Blaster Hockey",
     "Telaio Roll-Line dedicato all'hockey, pensato per il livello intermedio. Costruzione in alluminio lavorato CNC, kingpin da 13 mm a 16°, assi in acciaio da 7 mm e freno Hockey incluso.",
     "160.00", 3, "Blaster", "https://roll-line.it/wp-content/uploads/13-BLASTER.jpg",
     "https://roll-line.it/en/plates/blaster/", ["Alluminio lavorato CNC", "Kingpin 13 mm / 16°", "Assi in acciaio 7 mm", "Misure 130–190"], "Il telaio richiede scarpa e montaggio compatibili; consultare le misure Roll-Line."),
    ("roll-line-agile", "telai-componenti", "roll-line", "Telaio Roll-Line Agile Hockey",
     "Telaio professionale per hockey con interasse ridotto e assetto ribassato. Il produttore indica basi destra/sinistra, misure 130–170, truck in alluminio e assi in acciaio da 7 mm.",
     "239.00", 2, "Agile", "https://roll-line.it/wp-content/uploads/2023/06/12-AGILE.jpg",
     "https://roll-line.it/en/plates/agile/", ["Interasse ridotto", "Assetto abbassato di 5 mm", "Misure 130–170", "Freno Hockey Ambra"], "Il telaio richiede scarpa e montaggio compatibili; il produttore vende tramite rivenditori."),
    ("shock-doctor-gel-max-power-mouthguard", "paradenti", "shock-doctor", "Paradenti Shock Doctor Gel Max Power",
     "Paradenti sportivo sagomabile con rivestimento Gel-Fit e telaio protettivo Shock Frame. Il produttore lo indica per hockey e altri sport di contatto; segui le istruzioni di sagomatura e verifica l'idoneità per la tua disciplina.",
     "20.99", 5, "6901A", "https://www.shockdoctor.com/cdn/shop/files/SD6901Y_GelMaxPower_front.jpg?v=1725561796",
     "https://www.shockdoctor.com/products/gel-max-power-mouthguard", ["Sagomabile", "Tether removibile", "Taglie Adult e Youth"], "Prezzo indicativo convertito dal listino in USD; controlla la fonte per il prezzo corrente."),
]


# Cataloghi attuali rilevati da siti ufficiali e rivenditori specializzati; ogni scheda conserva la fonte.
EXTRA_FILE = Path(__file__).with_name("catalogo_extra.json")
if EXTRA_FILE.exists():
    for riga in json.loads(EXTRA_FILE.read_text(encoding="utf-8")):
        PRODOTTI.append((riga["slug"], riga["categoria"], riga["marca"], riga["nome"], riga["descrizione"],
                         riga["prezzo"], riga.get("giacenza", 5), riga.get("codice_prodotto", ""),
                         riga.get("foto_url", ""), riga["fonte_url"], riga.get("caratteristiche", []),
                         riga.get("nota_disciplina", "Hockey su pista")))


# Funzione di supporto  righe.
def _righe(testo, massimo=22):
    parole, righe, corrente = testo.split(), [], ""
    for parola in parole:
        if len(corrente) + len(parola) + 1 > massimo and corrente:
            righe.append(corrente)
            corrente = parola
        else:
            corrente = f"{corrente} {parola}".strip()
    return (righe + [corrente])[:2]


# Funzione di supporto segnaposto svg.
def segnaposto_svg(nome, categoria, colore):
    righe = "".join(f'<text x="28" y="{200 + i * 36}" font-family="Arial" font-size="28" font-weight="700" fill="#fff">{escape(r.upper())}</text>'
                    for i, r in enumerate(_righe(nome)))
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 400 300"><rect width="400" height="300" fill="{colore}"/>'
            f'<text x="28" y="38" font-family="Arial" font-size="14" fill="#dbe8f6">{escape(categoria.upper())}</text>{righe}</svg>').encode()


# Implementa il comando Django che prepara il catalogo dimostrativo.
class Command(BaseCommand):
    help = "Carica marche e prodotti reali per il catalogo dimostrativo."

    # Metodo add_arguments: completa la gestione di command.
    def add_arguments(self, parser):
        parser.add_argument("--password", help="Password per gli account demo; se manca ne viene generata una")

    # Esegue il comando Django e aggiorna i dati dimostrativi nel database.
    @transaction.atomic
    def handle(self, *args, **opzioni):
        categorie = {}
        colori = {}
        for nome, slug, colore in CATEGORIE:
            categorie[slug], _ = Categoria.objects.update_or_create(slug=slug, defaults={"nome": nome})
            colori[slug] = colore

        marche = {}
        for dati in MARCHE:
            marche[dati["slug"]], _ = Marca.objects.update_or_create(slug=dati["slug"], defaults=dati)

        prodotti = self._prodotti_senza_duplicati()
        slugs_attivi = {record[0] for record in prodotti}
        # Nasconde dal nuovo catalogo i vecchi articoli inventati senza cancellarli dallo storico ordini.
        Prodotto.objects.exclude(slug__in=slugs_attivi).update(attivo=False)
        for (slug, categoria, marca, nome, descrizione, prezzo, scorta, codice, foto, fonte, specifiche, nota) in prodotti:
            defaults = {
                "categoria": categorie[categoria], "marca": marche[marca], "nome": nome,
                "descrizione": descrizione, "prezzo": Decimal(prezzo),
                "attivo": True, "codice_prodotto": codice, "foto_url": foto,
                "fonte_url": fonte, "caratteristiche": specifiche, "nota_disciplina": nota,
            }
            prodotto, creato = Prodotto.objects.get_or_create(slug=slug, defaults={**defaults, "giacenza": scorta})
            if not creato:
                # Un aggiornamento del catalogo non deve mai cancellare le quantità gestite nel magazzino.
                Prodotto.objects.filter(pk=prodotto.pk).update(**defaults)

        self.stdout.write(self.style.SUCCESS(f"Catalogo aggiornato: {len(MARCHE)} marchi, {len(prodotti)} prodotti, {len(CATEGORIE)} categorie."))
        password = opzioni.get("password") or secrets.token_urlsafe(9)
        cliente, nuovo_cliente = User.objects.get_or_create(
            email="cliente@example.com", defaults={"first_name": "Marco", "last_name": "Rossi", "is_active": True})
        gestore, nuovo_gestore = User.objects.get_or_create(
            email="gestore@example.com", defaults={"first_name": "Giulia", "is_staff": True, "is_superuser": True, "is_active": True})
        for utente, nuovo in ((cliente, nuovo_cliente), (gestore, nuovo_gestore)):
            if nuovo or opzioni.get("password"):
                utente.set_password(password)
                utente.save()
        if nuovo_cliente or nuovo_gestore or opzioni.get("password"):
            self.stdout.write(self.style.SUCCESS(
                f"Account demo creati/aggiornati:\n  cliente: cliente@example.com\n  gestore: gestore@example.com\n  password: {password}\n"))
        else:
            self.stdout.write("Account demo già presenti (password invariata).")
        if not Ordine.objects.filter(utente=cliente).exists():
            self._ordini_demo(cliente)
            self.stdout.write("Creati 2 ordini demo per il cliente.")

    # Crea ordini di esempio e la relativa cronologia.
    def _ordini_demo(self, cliente):
        ora = timezone.now()
        prodotti = {p.slug: p for p in Prodotto.objects.defer("immagine")}
        ordini = [
            (9, [("meneghini-gr4", 1), ("azemad-super", 1)], Ordine.Stato.CONSEGNATO),
            (2, [("reno-raven", 1), ("azemad-eclipse-knee", 1)], Ordine.Stato.SPEDITO),
        ]
        for fa, righe, finale in ordini:
            iniziato = ora - timedelta(days=fa)
            totale_prodotti = sum((prodotti[s].prezzo * quantita for s, quantita in righe), Decimal("0"))
            spedizione = Decimal("0.00") if totale_prodotti >= 100 else Decimal("7.90")
            ordine = Ordine.objects.create(
                utente=cliente, totale=totale_prodotti + spedizione, spese_spedizione=spedizione,
                nome_spedizione="Marco Rossi", indirizzo="Via del Pattinaggio 12", citta="Bologna", cap="40100",
                pagamento_circuito="Visa", pagamento_ultime4="4242")
            for slug, quantita in righe:
                p = prodotti[slug]
                ElementoOrdine.objects.create(ordine=ordine, prodotto=p, nome_prodotto=p.nome,
                                              prezzo_unitario=p.prezzo, quantita=quantita)
            EventoOrdine.objects.create(ordine=ordine, stato=Ordine.Stato.PAGATO, nota="Pagamento ricevuto")
            passi = [(Ordine.Stato.IN_PREPARAZIONE, timedelta(hours=5)), (Ordine.Stato.SPEDITO, timedelta(days=1))]
            if finale == Ordine.Stato.CONSEGNATO:
                passi.append((Ordine.Stato.CONSEGNATO, timedelta(days=3)))
            for stato, intervallo in passi:
                ordine.cambia_stato(stato)
                EventoOrdine.objects.filter(ordine=ordine, stato=stato).update(creato_il=iniziato + intervallo)
            Ordine.objects.filter(pk=ordine.pk).update(
                creato_il=iniziato, spedito_il=iniziato + timedelta(days=1),
                consegna_prevista=(iniziato + timedelta(days=3)).date(),
                consegnato_il=iniziato + timedelta(days=3) if finale == Ordine.Stato.CONSEGNATO else None)
            EventoOrdine.objects.filter(ordine=ordine, stato=Ordine.Stato.PAGATO).update(creato_il=iniziato)

    # Evita di inserire più volte prodotti già presenti.
    def _prodotti_senza_duplicati(self):
        parole_generiche = {"hockey", "pista", "rink", "roller", "stick", "sticks", "stecca", "stecche",
                            "pattino", "pattini", "skate", "skates", "boot", "boots", "guanti", "glove",
                            "gloves", "ginocchiere", "knee", "kneepad", "kneepads", "parastinchi", "shin",
                            "guard", "guards", "pad", "pads", "da", "per", "su", "di", "the", "rink"}
        visti = set()
        slug_visti = set()
        risultato = []
        for r in PRODOTTI:
            if r[0] in slug_visti:
                continue
            slug_visti.add(r[0])
            marca, nome = r[2], r[3]
            parole = re.findall(r"[a-z0-9]+", nome.casefold())
            modello = " ".join(p for p in parole if p not in parole_generiche and p != marca)
            chiave_modello = (marca, r[1], modello or " ".join(parole))
            if chiave_modello in visti:
                continue
            visti.add(chiave_modello)
            risultato.append(r)
        return risultato
