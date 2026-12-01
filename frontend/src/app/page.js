"use client";
// Pagina iniziale del negozio con introduzione e accesso alle categorie.
import Link from "next/link";
import { useEffect, useState } from "react";
import { api } from "@/lib/api";
import SchedaProdotto from "@/components/Prodotto";
import LogoMarca from "@/components/LogoMarca";

// Disegno del campo da hockey su pista (linee in rosso, come sul parquet)
function Pista() {
  return (
    <svg className="pista" viewBox="0 0 400 230" role="img" aria-label="Disegno di una pista da hockey">
      <rect x="6" y="6" width="388" height="218" rx="46" fill="#17304f" stroke="#fff" strokeWidth="3" />
      <line x1="200" y1="6" x2="200" y2="224" stroke="#d62839" strokeWidth="3" />
      <circle cx="200" cy="115" r="34" fill="none" stroke="#d62839" strokeWidth="3" />
      <circle cx="200" cy="115" r="4" fill="#d62839" />
      <rect x="6" y="75" width="42" height="80" fill="none" stroke="#fff" strokeWidth="2" />
      <rect x="352" y="75" width="42" height="80" fill="none" stroke="#fff" strokeWidth="2" />
      <rect x="0" y="100" width="6" height="30" fill="#d62839" />
      <rect x="394" y="100" width="6" height="30" fill="#d62839" />
      <circle cx="262" cy="150" r="7" fill="#fff" />
    </svg>
  );
}

// Componente che costruisce la pagina iniziale del negozio.
export default function Home() {
  const [categorie, setCategorie] = useState([]);
  const [marche, setMarche] = useState([]);
  const [novita, setNovita] = useState([]);
  const [errore, setErrore] = useState(false);

  useEffect(() => {
    api("categorie/").then(setCategorie).catch(() => setErrore(true));
    api("marche/").then(setMarche).catch(() => setErrore(true));
    api("prodotti/?ordine=novita&per_pagina=4").then((d) => setNovita(d.results)).catch(() => setErrore(true));
  }, []);

  return (
    <>
      <section className="eroe">
        <div>
          <h1>Tutto per l&apos;hockey su pista</h1>
          <p>Stecche, pattini, ginocchiere, parastinchi, guanti e protezioni dei marchi specializzati.</p>
          <div className="eroe-azioni">
            <Link href="/prodotti" className="btn btn-grande">Vai al catalogo</Link>
            <Link href="/registrazione" className="btn btn-linea btn-grande">Crea un account</Link>
          </div>
        </div>
        <Pista />
      </section>

      {errore && <p className="avviso errore">Non riesco a contattare il server. Controlla che Django sia acceso sulla porta 8000.</p>}

      <h2>Categorie</h2>
      <div className="categorie">
        {categorie.map((c) => (
          <Link key={c.id} href={"/prodotti?categoria=" + c.slug} className="categoria">
            {c.nome} <small>{c.numero_prodotti}</small>
          </Link>
        ))}
      </div>

      <div className="intestazione">
        <h2>Marchi</h2>
        <Link href="/marche">Tutti i marchi</Link>
      </div>
      <div className="marchi-striscia">
        {marche.map((m) => <Link className="marchio-badge" href={"/marche/" + m.slug} key={m.id}>
          <LogoMarca slug={m.slug} nome={m.nome} />
          <span>{m.bandiera} {m.paese}</span>
        </Link>)}
      </div>

      <div className="intestazione">
        <h2>Ultimi arrivi</h2>
        <Link href="/prodotti">Vedi tutto il catalogo</Link>
      </div>
      <div className="griglia">
        {novita.map((p) => <SchedaProdotto key={p.id} prodotto={p} />)}
      </div>
      <p className="avviso-dati">Catalogo dimostrativo: prezzi e quantità non rappresentano disponibilità reale. Consulta la scheda del produttore o del rivenditore prima di acquistare. Il checkout del progetto simula il pagamento.</p>
    </>
  );
}
