"use client";
// Mostra gli ordini appartenenti all’utente autenticato.
import Link from "next/link";
import { useEffect, useState } from "react";
import { api, messaggi } from "@/lib/api";
import { data, euro } from "@/lib/formati";
import Solo from "@/components/Solo";
import Stato from "@/components/Stato";
import Messaggi from "@/components/Messaggi";

// Carica e mostra gli ordini dell’utente.
function Ordini() {
  const [ordini, setOrdini] = useState(null);
  const [errore, setErrore] = useState(null);

  useEffect(() => { api("ordini/").then(setOrdini).catch((e) => setErrore(messaggi(e))); }, []);

  return (
    <>
      <h1>I miei ordini</h1>
      <Messaggi frasi={errore} />
      {!ordini && !errore && <p className="vuoto">Caricamento…</p>}
      {ordini?.length === 0 && <p className="vuoto">Non hai ancora fatto ordini. <Link href="/prodotti">Vai al catalogo.</Link></p>}
      {ordini?.map((o) => (
        <Link key={o.id} href={"/ordini/" + o.id} className="ordine-riga">
          <div>
            <strong>Ordine {o.numero}</strong>
            <p className="piccolo" style={{ margin: 0 }}>del {data(o.creato_il)}</p>
          </div>
          <Stato stato={o.stato} etichetta={o.stato_label} />
          <div>
            {o.stato === "spedito" && o.consegna_prevista && <span className="piccolo">Arriva entro il {data(o.consegna_prevista)}</span>}
            {o.stato === "consegnato" && o.consegnato_il && <span className="piccolo">Consegnato il {data(o.consegnato_il)}</span>}
          </div>
          <strong>{euro(o.totale)}</strong>
        </Link>
      ))}
    </>
  );
}

// Esporta la pagina con gli ordini del cliente.
export default function PaginaOrdini() {
  return <Solo><Ordini /></Solo>;
}
