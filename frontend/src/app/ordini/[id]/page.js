"use client";
// Mostra dettaglio, indirizzo, articoli e cronologia di un ordine del cliente.
import Link from "next/link";
import { useParams } from "next/navigation";
import { useEffect, useState } from "react";
import { api, messaggi } from "@/lib/api";
import { data, dataOra, euro } from "@/lib/formati";
import Solo from "@/components/Solo";
import Stato from "@/components/Stato";
import Percorso from "@/components/Percorso";
import Messaggi from "@/components/Messaggi";

// Carica e mostra i dati di dettaglio dell’ordine selezionato.
function Dettaglio() {
  const { id } = useParams();
  const [ordine, setOrdine] = useState(null);
  const [errore, setErrore] = useState(null);
  const [nuovo, setNuovo] = useState(false);

  useEffect(() => {
    setNuovo(new URLSearchParams(window.location.search).get("nuovo") === "1");
    api(`ordini/${id}/`).then(setOrdine).catch((e) => setErrore(e.stato === 404 ? ["Ordine non trovato."] : messaggi(e)));
  }, [id]);

  if (errore) return <><Messaggi frasi={errore} /><Link href="/ordini">Torna ai tuoi ordini</Link></>;
  if (!ordine) return <p className="vuoto">Caricamento…</p>;

  return (
    <>
      <p className="briciole"><Link href="/ordini">I miei ordini</Link> / {ordine.numero}</p>
      {nuovo && <Messaggi tipo="ok" frasi={ordine.stato === "da_pagare" ? "Ordine confermato. Il pagamento risulta ancora da completare." : "Ordine confermato: grazie per l'acquisto! Qui sotto puoi seguirne lo stato."} />}
      <div className="intestazione">
        <h1>Ordine {ordine.numero}</h1>
        <Stato stato={ordine.stato} etichetta={ordine.stato_label} />
      </div>

      <section className="pannello" style={{ marginBottom: "1.2rem" }}>
        {ordine.stato === "annullato" ? <p>Questo ordine è stato annullato.</p> : ordine.stato === "da_pagare" ? <p>Ordine ricevuto: pagamento in attesa. Il gestore aggiornerà lo stato quando sarà preso in carico.</p> : <Percorso percorso={ordine.percorso} />}
        <div className="info-spedizione">
          {ordine.consegna_prevista && ordine.stato !== "consegnato" && ordine.stato !== "annullato" && (
            <div><span className="piccolo">Consegna prevista</span><strong>{data(ordine.consegna_prevista)}</strong></div>
          )}
          {ordine.consegnato_il && <div><span className="piccolo">Consegnato il</span><strong>{data(ordine.consegnato_il)}</strong></div>}
          {ordine.codice_tracking && <div><span className="piccolo">Codice di tracciamento</span><strong>{ordine.codice_tracking}</strong></div>}
          <div><span className="piccolo">Spedito a</span><strong>{ordine.nome_spedizione}</strong>{ordine.indirizzo}, {ordine.cap} {ordine.citta}</div>
          <div><span className="piccolo">Pagamento</span><strong>{ordine.pagamento_metodo === "carta" ? `${ordine.pagamento_circuito} •••• ${ordine.pagamento_ultime4} (simulato)` : ordine.pagamento_metodo === "bonifico" ? "Bonifico bancario · in attesa" : "Pagamento alla consegna"}</strong></div>
        </div>
      </section>

      <div className="due-colonne">
        <section className="pannello">
          <h2>Prodotti</h2>
          <div className="tabella-scroll">
            <table>
              <thead><tr><th>Prodotto</th><th className="num">Prezzo</th><th className="num">Q.tà</th><th className="num">Totale</th></tr></thead>
              <tbody>
                {ordine.elementi.map((e, i) => (
                  <tr key={i}><td>{e.nome_prodotto}</td><td className="num">{euro(e.prezzo_unitario)}</td><td className="num">{e.quantita}</td><td className="num">{euro(e.subtotale)}</td></tr>
                ))}
              </tbody>
            </table>
          </div>
          <p style={{ textAlign: "right", marginTop: ".8rem" }}>
            Spedizione: {Number(ordine.spese_spedizione) === 0 ? "gratis" : euro(ordine.spese_spedizione)}<br />
            <strong>Totale {euro(ordine.totale)}</strong>
          </p>
        </section>
        <aside className="pannello">
          <h2>Cronologia</h2>
          <ul className="cronologia">
            {ordine.eventi.map((e, i) => (
              <li key={i}><span><strong>{e.stato_label}</strong>{e.nota && <span className="piccolo"> – {e.nota}</span>}</span><span className="piccolo">{dataOra(e.creato_il)}</span></li>
            ))}
          </ul>
        </aside>
      </div>
    </>
  );
}

// Esporta il dettaglio di un ordine.
export default function PaginaOrdine() {
  return <Solo><Dettaglio /></Solo>;
}
