"use client";
// Mostra il catalogo con ricerca, filtri, ordinamento e paginazione.
import Link from "next/link";
import { Suspense, useEffect, useState } from "react";
import { useRouter, useSearchParams } from "next/navigation";
import { api, messaggi } from "@/lib/api";
import SchedaProdotto from "@/components/Prodotto";
import Messaggi from "@/components/Messaggi";

// Gestisce ricerca, filtri, ordinamento e paginazione dei prodotti.
function Catalogo() {
  const router = useRouter();
  const parametri = useSearchParams();
  const categoria = parametri.get("categoria") || "";
  const marca = parametri.get("marca") || "";
  const q = parametri.get("q") || "";
  const ordine = parametri.get("ordine") || "nome";
  const pagina = Number(parametri.get("pagina") || 1);

  const [testo, setTesto] = useState(q);
  const [categorie, setCategorie] = useState([]);
  const [marche, setMarche] = useState([]);
  const [dati, setDati] = useState(null);
  const [errore, setErrore] = useState(null);

  useEffect(() => { api("categorie/").then(setCategorie).catch(() => {}); }, []);
  useEffect(() => { api("marche/").then(setMarche).catch(() => {}); }, []);
  useEffect(() => setTesto(q), [q]);

  useEffect(() => {
    const p = new URLSearchParams();
    if (categoria) p.set("categoria", categoria);
    if (marca) p.set("marca", marca);
    if (q) p.set("q", q);
    p.set("ordine", ordine);
    p.set("page", pagina);
    setErrore(null);
    api("prodotti/?" + p.toString())
      .then(setDati)
      .catch((e) => { setDati(null); setErrore(messaggi(e)); });
  }, [categoria, marca, q, ordine, pagina]);

  // Aggiorna l'indirizzo (?categoria=...&q=...) così il filtro si può condividere o ricaricare
  function vai(nuovi) {
    const p = new URLSearchParams({ categoria, marca, q, ordine, pagina: 1, ...nuovi });
    [...p.keys()].forEach((k) => (!p.get(k) || (k === "pagina" && p.get(k) === "1") || (k === "ordine" && p.get(k) === "nome")) && p.delete(k));
    router.push("/prodotti" + (p.toString() ? "?" + p.toString() : ""));
  }

  const totalePagine = dati ? Math.max(1, Math.ceil(dati.count / 12)) : 1;

  return (
    <>
      <h1>Catalogo</h1>
      <div className="categorie">
        <Link href="/prodotti" className={"categoria" + (!categoria ? " attiva" : "")}>Tutti</Link>
        {categorie.map((c) => (
          <Link key={c.id} href={"/prodotti?categoria=" + c.slug} className={"categoria" + (categoria === c.slug ? " attiva" : "")}>
            {c.nome} <small>{c.numero_prodotti}</small>
          </Link>
        ))}
      </div>

      <div className="marche-filtri" aria-label="Filtra per marchio">
        <Link href="/prodotti" className={"marchio-filtro" + (!marca ? " attivo" : "")}>Tutti i marchi</Link>
        {marche.map((m) => <Link key={m.id} href={"/prodotti?marca=" + m.slug + (categoria ? "&categoria=" + categoria : "")}
          className={"marchio-filtro" + (marca === m.slug ? " attivo" : "")}>
          {m.bandiera} {m.nome}
        </Link>)}
      </div>

      <form className="filtri" onSubmit={(e) => { e.preventDefault(); vai({ q: testo.trim() }); }} role="search">
        <input type="search" placeholder="Cerca un prodotto" value={testo} onChange={(e) => setTesto(e.target.value)} aria-label="Cerca un prodotto" />
        <button className="btn" type="submit">Cerca</button>
        <select value={ordine} onChange={(e) => vai({ ordine: e.target.value })} aria-label="Ordina per">
          <option value="nome">Ordina per nome</option>
          <option value="prezzo">Prezzo crescente</option>
          <option value="-prezzo">Prezzo decrescente</option>
          <option value="novita">Novità</option>
        </select>
      </form>

      <Messaggi frasi={errore} />
      {!dati && !errore && <p className="vuoto">Caricamento…</p>}
      {dati && dati.results.length === 0 && <p className="vuoto">Nessun prodotto trovato. Prova a cambiare i filtri.</p>}
      {dati && (
        <>
          <p className="piccolo">{dati.count} prodotti</p>
          <div className="griglia">{dati.results.map((p) => <SchedaProdotto key={p.id} prodotto={p} />)}</div>
          {totalePagine > 1 && (
            <nav className="paginazione" aria-label="Pagine">
              <button className="btn btn-linea" disabled={pagina <= 1} onClick={() => vai({ pagina: pagina - 1 })}>Precedente</button>
              <span>Pagina {pagina} di {totalePagine}</span>
              <button className="btn btn-linea" disabled={pagina >= totalePagine} onClick={() => vai({ pagina: pagina + 1 })}>Successiva</button>
            </nav>
          )}
        </>
      )}
    </>
  );
}

// Esporta la pagina del catalogo prodotti.
export default function PaginaCatalogo() {
  // useSearchParams richiede Suspense nella build di Next.js
  return <Suspense fallback={<p className="vuoto">Caricamento…</p>}><Catalogo /></Suspense>;
}
