"use client";
// Componenti riutilizzabili per immagini, acquisto e scheda prodotto.
import Link from "next/link";
import { useState } from "react";
import { useRouter } from "next/navigation";
import { api, messaggi } from "@/lib/api";
import { euro } from "@/lib/formati";
import { useAuth } from "./AuthProvider";

// Mostra l’immagine del prodotto con un ripiego se manca.
export function Immagine({ prodotto, className = "" }) {
  return prodotto.immagine_url
    // eslint-disable-next-line @next/next/no-img-element
    ? <img src={prodotto.immagine_url} alt={prodotto.nome} className={className} loading="lazy" />
    : <div className={"senza-foto " + className}>Nessuna foto</div>;
}

// Aggiunge il prodotto al carrello e aggiorna lo stato dell’interfaccia.
export function AggiungiAlCarrello({ prodotto, grande = false }) {
  const { utente, setCarrello } = useAuth();
  const router = useRouter();
  const [stato, setStato] = useState("");

  async function aggiungi() {
    if (!utente) return router.push("/accedi?avanti=" + encodeURIComponent("/prodotti/" + prodotto.slug));
    setStato("...");
    try {
      const dati = await api("carrello/elementi/", { metodo: "POST", corpo: { prodotto_id: prodotto.id, quantita: 1 } });
      setCarrello(dati);
      setStato(dati.avviso || "Aggiunto al carrello");
    } catch (e) {
      setStato(messaggi(e)[0]);
    }
    setTimeout(() => setStato(""), 2500);
  }

  if (!prodotto.disponibile) return <span className="esaurito">Esaurito</span>;
  return (
    <div className="aggiungi">
      <button className={"btn" + (grande ? " btn-grande" : "")} onClick={aggiungi} disabled={stato === "..."}>
        Aggiungi al carrello
      </button>
      {stato && stato !== "..." && <span className="piccolo" role="status">{stato}</span>}
    </div>
  );
}

// Mostra i dati principali del prodotto in una scheda riutilizzabile.
export default function SchedaProdotto({ prodotto }) {
  return (
    <article className="scheda">
      <Link href={"/prodotti/" + prodotto.slug} className="scheda-foto">
        <Immagine prodotto={prodotto} />
      </Link>
      <div className="scheda-corpo">
        {prodotto.marca && <p className="marca-riga"><span className="bandiera">{prodotto.marca.bandiera}</span><strong>{prodotto.marca.nome}</strong></p>}
        <p className="piccolo">{prodotto.categoria?.nome}</p>
        <h3><Link href={"/prodotti/" + prodotto.slug}>{prodotto.nome}</Link></h3>
        {prodotto.nota_disciplina && <p className="nota-disciplina">{prodotto.nota_disciplina}</p>}
        <span className="piccolo">Prezzo indicativo</span>
        <p className="prezzo">{euro(prodotto.prezzo)}</p>
        {prodotto.disponibile && prodotto.giacenza <= 3 && <p className="piccolo poche">Ultimi {prodotto.giacenza} pezzi</p>}
        <AggiungiAlCarrello prodotto={prodotto} />
      </div>
    </article>
  );
}
