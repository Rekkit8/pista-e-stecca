"use client";
// Pagina checkout: raccoglie consegna e pagamento e invia l’ordine al backend.
import Link from "next/link";
import { useEffect, useMemo, useState } from "react";
import { useRouter } from "next/navigation";
import { api, erroriCampo, messaggi } from "@/lib/api";
import { euro } from "@/lib/formati";
import { useAuth } from "@/components/AuthProvider";
import Solo from "@/components/Solo";
import Messaggi from "@/components/Messaggi";

// Rende un campo del checkout con etichetta e validazione.
function Campo({ id, etichetta, errori, suggerimento, ...resto }) {
  return <div className="campo"><label htmlFor={id}>{etichetta}</label><input id={id} name={id} aria-invalid={!!errori[id]} {...resto} />
    {errori[id] && <p className="errore-campo">{errori[id]}</p>}{suggerimento && <p className="suggerimento">{suggerimento}</p>}</div>;
}

// Individua il circuito della carta dalle cifre già digitate.
function circuito(numero) {
  const n = numero.replace(/\D/g, "");
  if (n.startsWith("4")) return "Visa";
  if (["34", "37"].some((x) => n.startsWith(x))) return "American Express";
  const prefisso = Number(n.slice(0, 4));
  if (/^5[1-5]/.test(n) || (n.length >= 4 && prefisso >= 2221 && prefisso <= 2720)) return "Mastercard";
  return n.length >= 4 ? "Circuito non riconosciuto" : "";
}

// Gestisce indirizzo, metodo di pagamento e invio dell’ordine.
function Checkout() {
  const { utente, carrello, ricaricaCarrello } = useAuth();
  const router = useRouter();
  const [v, setV] = useState({ nome: "", indirizzo: "", citta: "", cap: "", telefono: "", intestatario: "", numero: "", scadenza: "", cvv: "", metodo: "carta" });
  const [errori, setErrori] = useState({}); const [generali, setGenerali] = useState(null); const [invio, setInvio] = useState(false);
  const [query, setQuery] = useState(""); const [risultati, setRisultati] = useState([]); const [ricerca, setRicerca] = useState(false);
  const [statoRicerca, setStatoRicerca] = useState(""); const [indirizzoSelezionato, setIndirizzoSelezionato] = useState("");
  useEffect(() => { if (utente) setV((x) => ({ ...x, nome: x.nome || utente.nome })); }, [utente]);

  useEffect(() => {
    const testo = query.trim();
    if (testo.length < 3) { setRisultati([]); setRicerca(false); setStatoRicerca(""); return; }
    const controller = new AbortController();
    const timeout = setTimeout(async () => {
      setRicerca(true);
      try {
        const r = await fetch(`/ricerca-indirizzi?q=${encodeURIComponent(testo)}`, { signal: controller.signal });
        if (!r.ok) throw new Error("Ricerca non disponibile");
        const json = await r.json();
        if (controller.signal.aborted) return;
        const features = json.features || [];
        setRisultati(features);
        setStatoRicerca(features.length ? "risultati" : "nessun-risultato");
      } catch (e) {
        if (e.name !== "AbortError") { setRisultati([]); setStatoRicerca("errore"); }
      } finally { if (!controller.signal.aborted) setRicerca(false); }
    }, 450);
    return () => { clearTimeout(timeout); controller.abort(); };
  }, [query]);

  const circuit = useMemo(() => circuito(v.numero), [v.numero]);
  const cambia = (e) => setV((x) => ({ ...x, [e.target.name]: e.target.value }));
  const cambiaNumero = (e) => setV((x) => ({ ...x, numero: e.target.value.replace(/\D/g, "").slice(0, 19).replace(/(.{4})/g, "$1 ").trim() }));
  const cambiaScadenza = (e) => { let s = e.target.value.replace(/\D/g, "").slice(0, 4); if (s.length > 2) s = s.slice(0, 2) + "/" + s.slice(2); setV((x) => ({ ...x, scadenza: s })); };
  function scegliIndirizzo(feature) {
    const p = feature.properties || {};
    const viaBase = p.street || p.name || "";
    const strada = [viaBase, p.housenumber && p.housenumber !== viaBase ? p.housenumber : ""].filter(Boolean).join(" ");
    const citta = p.city || p.town || p.village || p.municipality || p.locality || p.district || p.county || "";
    const cap = p.postcode || "";
    setV((x) => ({ ...x, indirizzo: strada, citta, cap }));
    setIndirizzoSelezionato([strada, cap, citta].filter(Boolean).join(", "));
    setQuery(""); setRisultati([]); setRicerca(false); setStatoRicerca("");
  }

  async function invia(e) {
    e.preventDefault(); setErrori({}); setGenerali(null);
    const [mese, anno] = v.scadenza.split("/");
    if (v.metodo === "carta" && (!mese || !anno || anno.length < 2)) { setErrori({ scadenza: "Scrivi la scadenza come MM/AA." }); return; }
    setInvio(true);
    try {
      const corpo = { nome: v.nome, indirizzo: v.indirizzo, citta: v.citta, cap: v.cap, telefono: v.telefono, metodo_pagamento: v.metodo };
      if (v.metodo === "carta") Object.assign(corpo, { carta_intestatario: v.intestatario, carta_numero: v.numero, carta_mese: Number(mese), carta_anno: Number(anno), carta_cvv: v.cvv });
      const ordine = await api("ordini/checkout/", { metodo: "POST", corpo });
      await ricaricaCarrello(); router.push(`/ordini/${ordine.id}?nuovo=1`);
    } catch (err) {
      const campi = erroriCampo(err); const mappa = { carta_intestatario: "intestatario", carta_numero: "numero", carta_cvv: "cvv", carta_mese: "scadenza", carta_anno: "scadenza" };
      const convertiti = {}; for (const [k, m] of Object.entries(campi)) convertiti[mappa[k] || k] = m;
      setErrori(convertiti); if (err.dati?.detail || err.dati?.problemi || Object.keys(convertiti).some((k) => !["nome", "indirizzo", "citta", "cap", "telefono", "intestatario", "numero", "scadenza", "cvv"].includes(k))) setGenerali(messaggi(err));
      setInvio(false);
    }
  }

  if (!carrello) return <p className="vuoto">Caricamento…</p>;
  if (!carrello.elementi.length) return <p className="vuoto">Il carrello è vuoto. <Link href="/prodotti">Vai al catalogo.</Link></p>;
  return <><h1>Pagamento</h1><div className="due-colonne">
    <form className="form" onSubmit={invia} noValidate><Messaggi frasi={generali} />
      <fieldset className="form"><legend>Dove spedire</legend>
        <Campo id="nome" etichetta="Nome e cognome" value={v.nome} onChange={cambia} errori={errori} required autoComplete="name" />
        <div className="campo ricerca-indirizzo"><label htmlFor="cerca-indirizzo">Cerca indirizzo</label><input id="cerca-indirizzo" value={query} onChange={(e) => { setQuery(e.target.value); setIndirizzoSelezionato(""); }} placeholder="Scrivi via, numero civico, CAP o città" autoComplete="off" role="combobox" aria-autocomplete="list" aria-expanded={risultati.length > 0} aria-controls="lista-indirizzi" />
          {ricerca && <p className="suggerimento" aria-live="polite">Cerco indirizzi…</p>}
          {!ricerca && statoRicerca === "nessun-risultato" && <p className="suggerimento" role="status">Nessun indirizzo trovato. Prova con via e città oppure con il CAP.</p>}
          {!ricerca && statoRicerca === "errore" && <p className="suggerimento" role="status">La ricerca indirizzi non risponde al momento. Puoi compilare i campi sotto manualmente.</p>}
          {!!risultati.length && <div id="lista-indirizzi" className="suggerimenti-indirizzo" role="listbox" aria-label="Indirizzi simili"><strong className="piccolo">Scegli l’indirizzo corretto</strong>{risultati.map((f) => { const p = f.properties || {}; const via = p.street || p.name || p.locality || "Indirizzo"; const civico = p.housenumber && p.housenumber !== via ? p.housenumber : ""; const citta = p.city || p.town || p.village || p.municipality || p.locality || p.district || p.county || ""; const label = [via, civico].filter(Boolean).join(" "); const dettaglio = [p.postcode, citta, p.state].filter(Boolean).join(" · "); return <button type="button" role="option" aria-label={[label, dettaglio].filter(Boolean).join(", ")} key={`${p.osm_type}-${p.osm_id}`} onClick={() => scegliIndirizzo(f)}><span>{label}</span>{dettaglio && <small>{dettaglio}</small>}</button>; })}</div>}
          {indirizzoSelezionato && <p className="indirizzo-selezionato" role="status">✓ Indirizzo selezionato: {indirizzoSelezionato}</p>}
          <p className="suggerimento">Suggerimenti basati su OpenStreetMap tramite Photon. <a href="https://www.openstreetmap.org/copyright" target="_blank" rel="noreferrer">© OpenStreetMap</a></p>
        </div>
        <Campo id="indirizzo" etichetta="Indirizzo e numero civico" value={v.indirizzo} onChange={cambia} errori={errori} required autoComplete="street-address" />
        <div className="riga-campi-3"><Campo id="citta" etichetta="Città" value={v.citta} onChange={cambia} errori={errori} required autoComplete="address-level2" /><Campo id="cap" etichetta="CAP" value={v.cap} onChange={cambia} errori={errori} required inputMode="numeric" maxLength={5} autoComplete="postal-code" /><Campo id="telefono" etichetta="Telefono" value={v.telefono} onChange={cambia} errori={errori} autoComplete="tel" /></div>
      </fieldset>
      <fieldset className="form"><legend>Metodo di pagamento</legend>
        <div className="campo"><label htmlFor="metodo">Scegli come pagare</label><select id="metodo" name="metodo" value={v.metodo} onChange={cambia}><option value="carta">Carta (simulata)</option><option value="contrassegno">Pagamento alla consegna</option><option value="bonifico">Bonifico bancario</option></select></div>
        {v.metodo === "carta" ? <>
          <p className="avviso info">Pagamento dimostrativo: nessun addebito reale. Carte di prova: <strong>4242 4242 4242 4242</strong> e <strong>5555 5555 5555 4444</strong> (approvate); <strong>4000 0000 0000 0002</strong> (rifiutata).</p>
          <Campo id="intestatario" etichetta="Intestatario" value={v.intestatario} onChange={cambia} errori={errori} required autoComplete="cc-name" />
          <Campo id="numero" etichetta="Numero di carta" value={v.numero} onChange={cambiaNumero} errori={errori} required inputMode="numeric" autoComplete="cc-number" placeholder="4242 4242 4242 4242" />
          {circuit && <p className="suggerimento" aria-live="polite">Circuito rilevato: <strong>{circuit}</strong></p>}
          <div className="riga-campi"><Campo id="scadenza" etichetta="Scadenza (MM/AA)" value={v.scadenza} onChange={cambiaScadenza} errori={errori} required inputMode="numeric" autoComplete="cc-exp" placeholder="12/29" /><Campo id="cvv" etichetta="CVV" value={v.cvv} onChange={(e) => setV((x) => ({ ...x, cvv: e.target.value.replace(/\D/g, "").slice(0, 4) }))} errori={errori} required inputMode="numeric" autoComplete="cc-csc" type="password" /></div>
          <p className="suggerimento">Il numero e il CVV non vengono salvati.</p>
        </> : <p className="avviso info">{v.metodo === "bonifico" ? "Bonifico dimostrativo: il sito registra l’ordine in attesa di pagamento. Le coordinate bancarie non sono configurate, quindi non effettuare un bonifico reale." : "Pagamento alla consegna selezionato. Il pagamento è registrato come da saldare al ricevimento."}</p>}
      </fieldset>
      <button className="btn btn-grande" disabled={invio}>{invio ? "Invio ordine…" : `Conferma ordine · ${euro(carrello.totale)}`}</button>
    </form>
    <aside className="pannello riepilogo"><h2>Il tuo ordine</h2><dl>{carrello.elementi.map((r) => <FragmentoRiga key={r.id} nome={`${r.quantita} × ${r.prodotto.nome}`} importo={euro(r.subtotale)} />)}<dt>Spedizione</dt><dd>{Number(carrello.spese_spedizione) === 0 ? "Gratis" : euro(carrello.spese_spedizione)}</dd></dl><dl><dt className="totale">Totale</dt><dd className="totale">{euro(carrello.totale)}</dd></dl><Link href="/carrello">Modifica il carrello</Link></aside>
  </div></>;
}
// Rende una coppia voce/importo nel riepilogo checkout.
function FragmentoRiga({ nome, importo }) { return <><dt>{nome}</dt><dd>{importo}</dd></>; }
// Limita il checkout agli utenti autenticati.
export default function PaginaCheckout() { return <Solo><Checkout /></Solo>; }
