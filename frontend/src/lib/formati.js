// Funzioni condivise per formattare prezzi, date e stati degli ordini.
export const euro = (v) =>
  Number(v).toLocaleString("it-IT", { style: "currency", currency: "EUR" });

// Formatta una data per l’interfaccia italiana.
export const data = (v) =>
  v ? new Date(v).toLocaleDateString("it-IT", { day: "numeric", month: "long", year: "numeric" }) : "";

// Formatta data e ora per l’interfaccia.
export const dataOra = (v) =>
  v ? new Date(v).toLocaleString("it-IT", { day: "numeric", month: "short", hour: "2-digit", minute: "2-digit" }) : "";

// Passaggi consentiti per il gestore (stessa regola del backend, in Ordine.TRANSIZIONI)
export const PROSSIMI_STATI = {
  da_pagare: ["in_preparazione", "annullato"],
  pagato: ["in_preparazione", "annullato"],
  in_preparazione: ["spedito", "annullato"],
  spedito: ["consegnato"],
  consegnato: [],
  annullato: [],
};

export const NOMI_STATO = {
  da_pagare: "In attesa di pagamento",
  pagato: "Pagato",
  in_preparazione: "In preparazione",
  spedito: "Spedito",
  consegnato: "Consegnato",
  annullato: "Annullato",
};
