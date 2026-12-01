"use client";
// Pannello gestore per ordini, account clienti, giacenze e riordini.
import { useCallback, useEffect, useState } from "react";
import { api, messaggi } from "@/lib/api";
import { data, dataOra, euro } from "@/lib/formati";
import Solo from "@/components/Solo";
import Messaggi from "@/components/Messaggi";
import Stato from "@/components/Stato";

const STATI_ORDINE = ["da_pagare", "pagato", "in_preparazione", "spedito", "consegnato", "annullato"];
const ETICHETTE = { da_pagare: "In attesa di pagamento", pagato: "Pagato", in_preparazione: "In preparazione", spedito: "Spedito", consegnato: "Consegnato", annullato: "Annullato" };

// Coordina caricamento e azioni dell’area gestore.
function Gestione() {
  const [scheda, setScheda] = useState("ordini");
  const [prodotti, setProdotti] = useState(null); const [ordini, setOrdini] = useState(null); const [utenti, setUtenti] = useState(null);
  const [nuovoUtente, setNuovoUtente] = useState({ nome: "", email: "", password: "" });
  const [errore, setErrore] = useState(null); const [ok, setOk] = useState(null); const [quantita, setQuantita] = useState({}); const [note, setNote] = useState({}); const [attesa, setAttesa] = useState(false);
  const caricaMagazzino = useCallback(() => api("gestione/magazzino/").then((d) => setProdotti(d)).catch((e) => setErrore(messaggi(e))), []);
  const caricaOrdini = useCallback(() => api("gestione/ordini/").then(setOrdini).catch((e) => setErrore(messaggi(e))), []);
  const caricaUtenti = useCallback(() => api("gestione/utenti/").then(setUtenti).catch((e) => setErrore(messaggi(e))), []);
  useEffect(() => { caricaOrdini(); caricaMagazzino(); caricaUtenti(); }, [caricaOrdini, caricaMagazzino, caricaUtenti]);

  async function crea(e, prodottoId) {
    e.preventDefault(); setOk(null); setErrore(null); setAttesa(true);
    try { await api("gestione/magazzino/", { metodo: "POST", corpo: { prodotto_id: prodottoId, quantita: Number(quantita[prodottoId] || 1) } }); setOk("Riordino registrato."); await caricaMagazzino(); }
    catch (err) { setErrore(messaggi(err)); } finally { setAttesa(false); }
  }
  async function ricevuto(id) {
    setErrore(null); setOk(null); setAttesa(true);
    try { await api(`gestione/riordini/${id}/ricevuto/`, { metodo: "POST", corpo: {} }); setOk("Merce ricevuta: giacenza aggiornata."); await caricaMagazzino(); }
    catch (err) { setErrore(messaggi(err)); } finally { setAttesa(false); }
  }
  async function aggiornaOrdine(o) {
    const stato = note[`stato-${o.id}`] || o.stato;
    if (stato === o.stato) return;
    setErrore(null); setOk(null); setAttesa(true);
    try {
      const risposta = await api(`gestione/ordini/${o.id}/stato/`, { metodo: "POST", corpo: { stato, nota: note[`nota-${o.id}`] || "" } });
      setOk(risposta.email_inviata ? `Ordine ${o.numero} aggiornato. Email inviata al cliente.` : `Ordine ${o.numero} aggiornato, ma l’email non è stata inviata. Controlla la configurazione SMTP.`); setNote((n) => ({ ...n, [`stato-${o.id}`]: "", [`nota-${o.id}`]: "" })); await caricaOrdini();
    } catch (err) { setErrore(messaggi(err)); } finally { setAttesa(false); }
  }
  async function cambiaUtente(u) {
    setErrore(null); setOk(null); setAttesa(true);
    try { await api("gestione/utenti/", { metodo: "PATCH", corpo: { utente_id: u.id, attivo: !u.attivo } }); setOk(`Account ${u.email} ${u.attivo ? "disattivato" : "attivato"}.`); await caricaUtenti(); }
    catch (err) { setErrore(messaggi(err)); } finally { setAttesa(false); }
  }
  async function creaUtente(e) {
    e.preventDefault(); setErrore(null); setOk(null); setAttesa(true);
    try {
      const utente = await api("gestione/utenti/", { metodo: "POST", corpo: nuovoUtente });
      setNuovoUtente({ nome: "", email: "", password: "" });
      setOk(`Account cliente ${utente.email} creato e attivato.`);
      await caricaUtenti();
    } catch (err) { setErrore(messaggi(err)); } finally { setAttesa(false); }
  }
  async function eliminaUtente(u) {
    if (!window.confirm(`Eliminare definitivamente l'account ${u.email}? L'operazione non si può annullare.`)) return;
    setErrore(null); setOk(null); setAttesa(true);
    try {
      await api(`gestione/utenti/${u.id}/`, { metodo: "DELETE" });
      setOk(`Account ${u.email} eliminato.`);
      await caricaUtenti();
    } catch (err) { setErrore(messaggi(err)); } finally { setAttesa(false); }
  }

  return <><h1>Area gestore</h1><p className="introduzione">Ordini dei clienti, account e magazzino.</p>
    <div className="sottomenu" role="tablist" aria-label="Sezioni gestione">
      {[ ["ordini", "Ordini"], ["utenti", "Account clienti"], ["magazzino", "Magazzino"] ].map(([id, label]) => <button key={id} type="button" className={`scheda-tab ${scheda === id ? "attivo" : ""}`} role="tab" aria-selected={scheda === id} onClick={() => { setScheda(id); setErrore(null); setOk(null); }}>{label}{id === "ordini" && ordini ? ` (${ordini.length})` : ""}</button>)}
    </div>
    <Messaggi frasi={errore} /><Messaggi tipo="ok" frasi={ok} />
    {scheda === "ordini" && <section role="tabpanel"><h2>Ordini ricevuti</h2>{!ordini && <p className="vuoto">Caricamento ordini…</p>}{ordini?.length === 0 && <p className="vuoto">Non ci sono ancora ordini.</p>}
      {ordini?.map((o) => <article className="pannello pannello-ordine" key={o.id}>
        <div className="gestione-ordine-intestazione"><div><h3>Ordine {o.numero}</h3><p className="piccolo">Ricevuto il {dataOra(o.creato_il)} · {o.cliente.nome || "Cliente"} · <a href={`mailto:${o.cliente.email}`}>{o.cliente.email}</a></p></div><Stato stato={o.stato} etichetta={o.stato_label} /><strong>{euro(o.totale)}</strong></div>
        <div className="gestione-ordine-dettagli"><div><strong>Consegna</strong><br />{o.nome_spedizione}<br />{o.indirizzo}, {o.cap} {o.citta}{o.telefono && <><br />{o.telefono}</>}</div><div><strong>Pagamento</strong><br />{o.pagamento_metodo === "carta" ? `${o.pagamento_circuito} ·•• ${o.pagamento_ultime4} (simulato)` : o.pagamento_metodo === "bonifico" ? "Bonifico bancario" : "Pagamento alla consegna"}{o.codice_tracking && <><br /><strong>Tracking:</strong> {o.codice_tracking}</>}</div></div>
        <details className="gestione-righe"><summary>Prodotti ordinati ({o.elementi.reduce((n, r) => n + r.quantita, 0)} pezzi)</summary><ul>{o.elementi.map((r) => <li key={`${r.prodotto_id}-${r.nome_prodotto}`}>{r.quantita} × {r.nome_prodotto} — {euro(r.subtotale)}</li>)}</ul></details>
        <div className="gestione-cambio-stato"><label className="campo"><span>Stato ordine</span><select value={note[`stato-${o.id}`] || o.stato} onChange={(e) => setNote((n) => ({ ...n, [`stato-${o.id}`]: e.target.value }))}>{STATI_ORDINE.map((s) => <option value={s} key={s}>{ETICHETTE[s]}</option>)}</select></label><label className="campo"><span>Nota per il cliente (facoltativa)</span><input value={note[`nota-${o.id}`] || ""} onChange={(e) => setNote((n) => ({ ...n, [`nota-${o.id}`]: e.target.value }))} placeholder="Ad esempio: il pacco è stato affidato al corriere" /></label><button className="btn" disabled={attesa || (note[`stato-${o.id}`] || o.stato) === o.stato} onClick={() => aggiornaOrdine(o)}>Aggiorna stato e invia email</button></div>
      </article>)}
    </section>}
    {scheda === "utenti" && <section role="tabpanel"><h2>Account clienti</h2><p className="introduzione">Crea un account, attivalo o disattivalo, oppure elimina un cliente che non ha ordini associati.</p>
      <form className="pannello gestione-crea-utente" onSubmit={creaUtente}>
        <h3>Crea account cliente</h3>
        <div className="riga-campi-3">
          <label className="campo"><span>Nome</span><input required maxLength={100} value={nuovoUtente.nome} onChange={(e) => setNuovoUtente((v) => ({ ...v, nome: e.target.value }))} autoComplete="name" /></label>
          <label className="campo"><span>Email</span><input required type="email" maxLength={254} value={nuovoUtente.email} onChange={(e) => setNuovoUtente((v) => ({ ...v, email: e.target.value }))} autoComplete="email" /></label>
          <label className="campo"><span>Password iniziale</span><input required type="password" minLength={8} value={nuovoUtente.password} onChange={(e) => setNuovoUtente((v) => ({ ...v, password: e.target.value }))} autoComplete="new-password" /></label>
        </div>
        <p className="piccolo">L’account viene attivato subito. La password deve rispettare le regole di sicurezza del sito.</p>
        <button className="btn" disabled={attesa}>Crea account</button>
      </form>
      {!utenti && <p className="vuoto">Caricamento account…</p>}{utenti?.length === 0 && <p className="vuoto">Non ci sono account clienti.</p>}
      {utenti?.length > 0 && <div className="tabella-scroll"><table><thead><tr><th>Cliente</th><th>Email</th><th>Registrato il</th><th>Stato</th><th>Azioni</th></tr></thead><tbody>{utenti.map((u) => <tr key={u.id}><td>{u.nome || "—"}</td><td><a href={`mailto:${u.email}`}>{u.email}</a></td><td>{data(u.registrato_il)}</td><td><span className={`stato ${u.attivo ? "stato-consegnato" : "stato-annullato"}`}>{u.attivo ? "Attivo" : "Disattivato"}</span></td><td><div className="azioni-utenti"><button className={`btn ${u.attivo ? "btn-linea" : ""}`} disabled={attesa} onClick={() => cambiaUtente(u)}>{u.attivo ? "Disattiva account" : "Attiva account"}</button><button className="btn btn-elimina" disabled={attesa} onClick={() => eliminaUtente(u)}>Elimina</button></div></td></tr>)}</tbody></table></div>}
    </section>}
    {scheda === "magazzino" && <section role="tabpanel"><h2>Giacenze e riordini</h2><p className="introduzione">Registra le richieste di rifornimento. Quando arriva la merce, segnala la ricezione per aggiornare automaticamente le scorte.</p>{!prodotti && <p className="vuoto">Caricamento magazzino…</p>}
      {prodotti && <><div className="tabella-scroll"><table><thead><tr><th>Prodotto</th><th>Categoria</th><th className="num">Disponibili</th><th>Ordina pezzi</th></tr></thead><tbody>{prodotti.prodotti.map((p) => <tr key={p.id}><td>{p.nome}</td><td>{p.categoria}</td><td className="num"><strong>{p.giacenza}</strong></td><td><form className="magazzino-azioni" onSubmit={(e) => crea(e, p.id)}><input aria-label={`Pezzi da riordinare per ${p.nome}`} type="number" min="1" max="10000" value={quantita[p.id] || 1} onChange={(e) => setQuantita((x) => ({ ...x, [p.id]: e.target.value }))} /><button className="btn" disabled={attesa}>Crea riordino</button></form></td></tr>)}</tbody></table></div>
        <h3 style={{ marginTop: "2rem" }}>Ordini ai fornitori</h3>{prodotti.riordini.length ? <div className="tabella-scroll"><table><thead><tr><th>Prodotto</th><th className="num">Pezzi</th><th>Stato</th><th>Azione</th></tr></thead><tbody>{prodotti.riordini.map((r) => <tr key={r.id}><td>{r.prodotto_nome}</td><td className="num">{r.quantita}</td><td>{r.stato_label}</td><td>{r.stato === "in_attesa" && <button className="btn btn-linea" disabled={attesa} onClick={() => ricevuto(r.id)}>Segna ricevuto</button>}</td></tr>)}</tbody></table></div> : <p className="vuoto">Non ci sono ancora riordini.</p>}</>}
    </section>}
  </>;
}
// Applica il controllo di ruolo gestore alla pagina di gestione.
export default function PaginaGestione() { return <Solo ruolo="gestore"><Gestione /></Solo>; }
