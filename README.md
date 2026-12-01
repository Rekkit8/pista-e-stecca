# Pista & Stecca — negozio di hockey su pista

Progetto completo con backend Django e frontend Next.js. Include catalogo suddiviso in categorie, pagine per ogni articolo, filtro per marca, carrello, checkout dimostrativo, area ordini e pannello gestore. La pagina Gestione mostra le giacenze, permette di registrare riordini e aggiorna le scorte quando la merce viene ricevuta. Il gestore può inoltre creare account cliente, attivarli/disattivarli ed eliminare quelli senza ordini associati; gli account collegati a ordini si possono disattivare per conservare lo storico. Le schede prodotto mostrano marca, foto, caratteristiche e collegamento alla fonte. Il checkout supporta carta simulata, pagamento alla consegna e bonifico simulato; nessun pagamento viene elaborato realmente. Prezzi e giacenze del catalogo demo vanno sostituiti prima di un uso commerciale. Il numero completo della carta non viene conservato.

## Avvio rapido su Mac

Al primo avvio, installa le dipendenze e prepara il database. Per provare senza MySQL, usa SQLite.

### Preparazione iniziale (una sola volta)

```bash
cd backend
python3 -m venv .venv
source .venv/bin/activate
pip install -r requirements.txt
# Solo al primo avvio: -n evita di sovrascrivere un .env già configurato.
cp -n .env.example .env
# Modifica DB_ENGINE=sqlite nel file .env per la prova locale
python manage.py migrate
python manage.py seed_demo
```

Il seed stampa le credenziali dimostrative nel terminale. Installa anche le dipendenze frontend:

```bash
cd ../frontend
npm ci
```

### Avvii successivi

Dalla cartella principale `hockey`, avvia entrambi i server con un solo comando:

```bash
bash avvia.sh
```

Apri <http://localhost:3000>. Per fermare frontend e backend, premi **Ctrl+C** nel terminale.

Il catalogo comprende stecche, pattini, ginocchiere, parastinchi, guanti, parapalle/conchiglie, paradenti e telai/componenti. Le immagini dei prodotti e i loghi vengono caricati dai rispettivi siti o cataloghi dei marchi/rivenditori, quindi il browser necessita di una connessione internet. Il catalogo è preparato dal comando `python manage.py seed_demo`.

Il proxy Next.js inoltra le richieste `/api/...` a Django sulla porta 8000. Per usare un altro indirizzo Django, imposta `DJANGO_URL` prima di `bash avvia.sh` o dei comandi di produzione.

Il checkout offre ricerca indirizzi tramite Photon, basato sui dati OpenStreetMap. Mantieni l'attribuzione mostrata accanto al campo di ricerca; il servizio pubblico può limitare richieste e non garantisce disponibilità. Il selettore Tema chiaro/scuro salva la preferenza nel browser e adatta anche i loghi di marca.

## Produzione e build

```bash
npm run build
npm start
```

Per avviare il backend con MySQL, imposta i valori `DB_*` in `backend/.env` (vedi `backend/README.md`). Il backend contiene anche i test automatici: `python manage.py test`.

### Email di conferma registrazione e ordine

La registrazione crea un account non attivo e invia un link di conferma. L'indirizzo mittente configurato è `angelottiomar@gmail.com`. Per recapitare l'email, completa `EMAIL_HOST_PASSWORD` in `backend/.env` con una password per app Google (serve la verifica in due passaggi; non usare la normale password Gmail). Host e porta sono `smtp.gmail.com:587`. Senza password per app, in sviluppo l'email e il link vengono stampati nel terminale del backend. Configura inoltre `FRONTEND_URL` con l'indirizzo pubblico del sito quando distribuisci l'app.

Dopo il checkout viene inviata all'indirizzo dell'account un'email riepilogativa con numero ordine, prodotti, totale e metodo di pagamento. Usa la stessa configurazione Gmail; senza credenziali SMTP, l'email dimostrativa viene stampata nel terminale Django.

## Struttura

- `backend/` — Django, API, autenticazione, catalogo, carrello, ordini e admin.
- `frontend/` — app Next.js in italiano.
- `backend/README.md` — dettagli su funzioni, API e carte di prova.
