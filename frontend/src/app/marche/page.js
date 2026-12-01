"use client";
// Mostra l’elenco delle marche presenti nel catalogo.
import Link from "next/link";
import { useEffect, useState } from "react";
import { api } from "@/lib/api";
import LogoMarca from "@/components/LogoMarca";

// Carica e mostra l’elenco delle marche.
export default function Marche() {
  const [marche, setMarche] = useState([]);
  useEffect(() => { api("marche/").then(setMarche).catch(() => setMarche([])); }, []);
  return <>
    <p className="briciole"><Link href="/">Home</Link> / Marche</p>
    <h1>Marchi</h1>
    <p className="introduzione">Marchi di hockey su pista e attrezzatura correlata. Le schede indicano l'origine del marchio e rimandano alle fonti.</p>
    <div className="marchi-griglia">
      {marche.map((m) => <article className="marchio-card" key={m.id}>
        <Link href={"/marche/" + m.slug} className="marchio-logo">
          <LogoMarca slug={m.slug} nome={m.nome} />
        </Link>
        <h2><Link href={"/marche/" + m.slug}>{m.nome}</Link></h2>
        <p>{m.bandiera} {m.paese}</p>
        <p>{m.descrizione}</p>
        <div className="azioni-riga">
          <Link className="btn btn-linea" href={"/marche/" + m.slug}>Vedi prodotti ({m.numero_prodotti})</Link>
          <a href={m.sito_url} target="_blank" rel="noreferrer">Sito ufficiale ↗</a>
        </div>
      </article>)}
    </div>
  </>;
}
