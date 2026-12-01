"use client";
// Pagina carrello: carica gli articoli, aggiorna le quantità e permette di rimuoverli.
import Link from "next/link";
import { useState } from "react";
import { api, messaggi } from "@/lib/api";
import { euro } from "@/lib/formati";
import { useAuth } from "@/components/AuthProvider";
import Solo from "@/components/Solo";
import Messaggi from "@/components/Messaggi";
import { Immagine } from "@/components/Prodotto";

// Gestisce articoli e quantità del carrello.
function Carrello() {
  const { carrello, setCarrello } = useAuth();
  const [errore, setErrore] = useState(null);

  async function cambia(riga, quantita) {
    setErrore(null);
    try {
      setCarrello(await api(`carrello/elementi/${riga.id}/`, { metodo: "PATCH", corpo: { quantita } }));
    } catch (e) { setErrore(messaggi(e)); }
  }
  async function togli(riga) {
    setErrore(null);
    try {
      setCarrello(await api(`carrello/elementi/${riga.id}/`, { metodo: "DELETE" }));
    } catch (e) { setErrore(messaggi(e)); }
  }

  if (!carrello) return <p className="vuoto">Caricamento…</p>;
  if (carrello.elementi.length === 0)
    return (
      <>
        <h1>Il tuo carrello</h1>
        <p className="vuoto">Il carrello è vuoto. <Link href="/prodotti">Scegli qualcosa dal catalogo.</Link></p>
      </>
    );

  return (
    <>
      <h1>Il tuo carrello</h1>
      <Messaggi frasi={errore} />
      <div className="due-colonne">
        <section className="pannello">
          {carrello.elementi.map((r) => (
            <div className="riga-carrello" key={r.id}>
              <Immagine prodotto={r.prodotto} />
              <div>
                <h3><Link href={"/prodotti/" + r.prodotto.slug}>{r.prodotto.nome}</Link></h3>
                <p className="piccolo">{euro(r.prodotto.prezzo)} al pezzo</p>
                <div className="quantita">
                  <button onClick={() => cambia(r, r.quantita - 1)} disabled={r.quantita <= 1} aria-label="Una in meno">−</button>
                  <span aria-live="polite">{r.quantita}</span>
                  <button onClick={() => cambia(r, r.quantita + 1)} disabled={r.quantita >= r.prodotto.giacenza} aria-label="Una in più">+</button>
                  <button className="rimuovi-x" type="button" onClick={() => togli(r)} aria-label={`Rimuovi ${r.prodotto.nome} dal carrello`} title="Rimuovi dal carrello">×</button>
                </div>
              </div>
              <strong>{euro(r.subtotale)}</strong>
            </div>
          ))}
        </section>
        <aside className="pannello riepilogo">
          <h2>Riepilogo</h2>
          <dl>
            <dt>Prodotti</dt><dd>{euro(carrello.subtotale)}</dd>
            <dt>Spedizione</dt><dd>{Number(carrello.spese_spedizione) === 0 ? "Gratis" : euro(carrello.spese_spedizione)}</dd>
          </dl>
          <dl><dt className="totale">Totale</dt><dd className="totale">{euro(carrello.totale)}</dd></dl>
          {Number(carrello.spese_spedizione) > 0 && (
            <p className="piccolo">Spedizione gratuita per ordini da {euro(carrello.spedizione_gratis_sopra)}.</p>
          )}
          <Link href="/checkout" className="btn">Procedi al pagamento</Link>
        </aside>
      </div>
    </>
  );
}

// Pagina client del carrello.
export default function PaginaCarrello() {
  return <Solo><Carrello /></Solo>;
}
