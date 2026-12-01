// Centralizza richieste HTTP, cookie CSRF e traduzione degli errori API.
// Tutte le chiamate al backend Django passano da qui.

export class ErroreApi extends Error {
  constructor(stato, dati) {
    super("Errore API");
    this.stato = stato;
    this.dati = dati;
  }
}

// Legge il cookie CSRF necessario alle richieste che modificano dati.
function leggiCookie(nome) {
  const m = document.cookie.match(new RegExp("(?:^|; )" + nome + "=([^;]*)"));
  return m ? decodeURIComponent(m[1]) : null;
}

/**
 * api("carrello/")                                     -> GET
 * api("auth/login/", { metodo: "POST", corpo: {...} })  -> POST con JSON
 * api("gestione/prodotti/", { metodo: "POST", form })   -> POST con FormData (file)
 */
// Centralizza chiamate API, invio JSON/FormData e gestione della risposta.
export async function api(percorso, { metodo = "GET", corpo, form } = {}) {
  const opzioni = { method: metodo, credentials: "same-origin", headers: {} };

  if (metodo !== "GET") {
    // Django richiede il token CSRF in ogni richiesta che modifica dati
    let token = leggiCookie("csrftoken");
    if (!token) {
      await fetch("/api/auth/csrf/", { credentials: "same-origin" });
      token = leggiCookie("csrftoken");
    }
    opzioni.headers["X-CSRFToken"] = token || "";
  }
  if (form) {
    opzioni.body = form; // il browser imposta da solo il Content-Type multipart
  } else if (corpo !== undefined) {
    opzioni.headers["Content-Type"] = "application/json";
    opzioni.body = JSON.stringify(corpo);
  }

  let risposta;
  try {
    risposta = await fetch("/api/" + percorso, opzioni);
  } catch {
    throw new ErroreApi(0, { detail: "Server non raggiungibile. Django è acceso?" });
  }
  let dati = null;
  try {
    dati = await risposta.json();
  } catch {
    /* risposte senza corpo (es. 204) */
  }
  if (!risposta.ok) throw new ErroreApi(risposta.status, dati);
  return dati;
}

/** Tutti gli errori come elenco di frasi da mostrare all'utente. */
// Trasforma errori API in messaggi da mostrare nel sito.
export function messaggi(errore) {
  const d = errore?.dati;
  if (!d) return [errore?.message || "Errore imprevisto."];
  if (typeof d === "string") return [d];
  const frasi = [];
  if (d.detail) frasi.push(d.detail);
  if (Array.isArray(d.problemi)) d.problemi.forEach((p) => frasi.push(`${p.prodotto}: ${p.motivo}`));
  for (const [chiave, valore] of Object.entries(d)) {
    if (chiave === "detail" || chiave === "problemi" || chiave === "codice") continue;
    (Array.isArray(valore) ? valore : [valore]).forEach((m) => frasi.push(typeof m === "string" ? m : JSON.stringify(m)));
  }
  return frasi.length ? frasi : ["Errore imprevisto."];
}

/** Errori per campo: { cap: "Il CAP è di 5 cifre." } */
// Converte errori di validazione in una mappa campo-messaggio.
export function erroriCampo(errore) {
  const d = errore?.dati;
  const risultato = {};
  if (d && typeof d === "object") {
    for (const [chiave, valore] of Object.entries(d)) {
      if (["detail", "problemi", "codice"].includes(chiave)) continue;
      risultato[chiave] = Array.isArray(valore) ? valore[0] : String(valore);
    }
  }
  return risultato;
}
