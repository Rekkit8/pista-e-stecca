"use client";
// Mostra una marca e il catalogo dei suoi prodotti.
import Link from "next/link";
import { useParams } from "next/navigation";
import { useEffect, useState } from "react";
import { api } from "@/lib/api";
import SchedaProdotto from "@/components/Prodotto";
import LogoMarca from "@/components/LogoMarca";

// Carica e mostra una marca e i relativi articoli.
export default function DettaglioMarchio() {
  const { slug } = useParams();
  const [marca, setMarca] = useState(null);
  const [prodotti, setProdotti] = useState([]);
  useEffect(() => {
    api("marche/").then((v) => setMarca(v.find((m) => m.slug === slug) || null));
    api(`prodotti/?marca=${slug}&per_pagina=48`).then((v) => setProdotti(v.results || []));
  }, [slug]);
  if (!marca) return <p className="vuoto">Caricamento…</p>;
  return <>
    <p className="briciole"><Link href="/marche">Marche</Link> / {marca.nome}</p>
    <header className="marchio-intestazione">
      <LogoMarca slug={marca.slug} nome={marca.nome} />
      <div><h1>{marca.nome}</h1><p>{marca.bandiera} {marca.paese}</p><p>{marca.descrizione}</p>
        <a href={marca.sito_url} target="_blank" rel="noreferrer">Sito ufficiale ↗</a></div>
    </header>
    <h2>Prodotti {marca.nome}</h2>
    {prodotti.length ? <div className="griglia">{prodotti.map((p) => <SchedaProdotto key={p.id} prodotto={p} />)}</div>
      : <p className="vuoto">Al momento non ci sono articoli attivi per questo marchio.</p>}
  </>;
}
