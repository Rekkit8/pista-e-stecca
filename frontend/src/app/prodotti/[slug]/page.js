"use client";
// Mostra la scheda completa di un singolo prodotto.
import Link from "next/link";
import { useParams } from "next/navigation";
import { useEffect, useState } from "react";
import { api, messaggi } from "@/lib/api";
import { euro } from "@/lib/formati";
import { AggiungiAlCarrello, Immagine } from "@/components/Prodotto";
import Messaggi from "@/components/Messaggi";
import LogoMarca from "@/components/LogoMarca";

// Carica e mostra i dati di un singolo prodotto.
export default function DettaglioProdotto() {
  const { slug } = useParams();
  const [prodotto, setProdotto] = useState(null);
  const [errore, setErrore] = useState(null);

  useEffect(() => {
    api(`prodotti/${slug}/`).then(setProdotto).catch((e) => setErrore(e.stato === 404 ? ["Prodotto non trovato."] : messaggi(e)));
  }, [slug]);

  if (errore) return <><Messaggi frasi={errore} /><Link href="/prodotti">Torna al catalogo</Link></>;
  if (!prodotto) return <p className="vuoto">Caricamento…</p>;

  return (
    <>
      <p className="briciole">
        <Link href="/prodotti">Catalogo</Link> / <Link href={"/prodotti?categoria=" + prodotto.categoria.slug}>{prodotto.categoria.nome}</Link>
      </p>
      <div className="dettaglio">
        <div className="dettaglio-foto"><Immagine prodotto={prodotto} /></div>
        <div>
          {prodotto.marca && <div className="marchio-dettaglio">
            <LogoMarca slug={prodotto.marca.slug} nome={prodotto.marca.nome} />
            <span>{prodotto.marca.bandiera} {prodotto.marca.nome} · {prodotto.marca.paese}</span>
          </div>}
          <h1>{prodotto.nome}</h1>
          <p className="piccolo">Prezzo indicativo, da verificare presso il rivenditore</p>
          <p className="prezzo">{euro(prodotto.prezzo)}</p>
          <p>{prodotto.descrizione}</p>
          {prodotto.codice_prodotto && <p className="piccolo">Codice modello: <strong>{prodotto.codice_prodotto}</strong></p>}
          {prodotto.caratteristiche?.length > 0 && <section className="scheda-tecnica">
            <h2>Caratteristiche</h2>
            <ul>{prodotto.caratteristiche.map((riga, i) => <li key={i}>{riga}</li>)}</ul>
          </section>}
          {prodotto.nota_disciplina && <p className="avviso">{prodotto.nota_disciplina}</p>}
          <p className="piccolo avviso-dati">Prezzo e giacenza qui sono dimostrativi. Taglie, disponibilità e prezzo effettivi dipendono dalla fonte del prodotto.</p>
          <p className="piccolo">
            {prodotto.disponibile ? `Disponibili: ${prodotto.giacenza} pezzi` : "Al momento non disponibile"}
          </p>
          <AggiungiAlCarrello prodotto={prodotto} grande />
          {prodotto.fonte_url && <p className="fonte-prodotto"><a href={prodotto.fonte_url} target="_blank" rel="noreferrer">Scheda prodotto / rivenditore ↗</a></p>}
        </div>
      </div>
    </>
  );
}
