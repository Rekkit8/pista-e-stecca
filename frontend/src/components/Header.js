"use client";
// Mostra logo, navigazione, tema, account e collegamento al carrello.
import Link from "next/link";
import { usePathname, useRouter } from "next/navigation";
import { useAuth } from "./AuthProvider";
import { useTema } from "./ThemeProvider";

// Mostra il logo testuale e grafico del sito.
export function Logo() {
  return (
    <span className="logo">
      <svg width="34" height="34" viewBox="0 0 34 34" aria-hidden="true">
        <circle cx="17" cy="17" r="15" fill="none" stroke="currentColor" strokeWidth="2" />
        <path d="M6 26 L22 8" stroke="currentColor" strokeWidth="3" strokeLinecap="round" />
        <circle cx="25" cy="24" r="3.5" fill="var(--rosso)" />
      </svg>
      Pista &amp; Stecca
    </span>
  );
}

// Mostra navigazione, account, tema e carrello.
export default function Header() {
  const { utente, carrello, esci } = useAuth();
  const { tema, cambiaTema } = useTema();
  const router = useRouter();
  const percorso = usePathname();
  const attivo = (p) => (percorso === p || percorso.startsWith(p + "/") ? "attivo" : "");

  return (
    <header className="testata">
      <div className="contenitore testata-riga">
        <Link href="/" aria-label="Pista & Stecca, home"><Logo /></Link>
        <nav className="menu" aria-label="Principale">
          <Link href="/prodotti" className={attivo("/prodotti")}>Catalogo</Link>
          <Link href="/marche" className={attivo("/marche")}>Marche</Link>
          {utente && !utente.ruolo.includes("gestore") && <Link href="/ordini" className={attivo("/ordini")}>I miei ordini</Link>}
          {utente?.ruolo === "gestore" && <Link href="/gestione" className={attivo("/gestione")}>Gestione</Link>}
        </nav>
        <div className="azioni">
          <button type="button" className="btn btn-linea tema-toggle" onClick={cambiaTema} aria-label={`Attiva tema ${tema === "scuro" ? "chiaro" : "scuro"}`} title={`Tema ${tema === "scuro" ? "chiaro" : "scuro"}`}>{tema === "scuro" ? "☀️ Chiaro" : "🌙 Scuro"}</button>
          <Link href="/carrello" className="carrello-link">
            Carrello
            {carrello?.numero_articoli > 0 && <span className="badge">{carrello.numero_articoli}</span>}
          </Link>
          {utente ? (
            <>
              <span className="saluto">Ciao, {utente.nome}</span>
              <button className="btn btn-linea" onClick={async () => { await esci(); router.push("/"); }}>Esci</button>
            </>
          ) : (
            <>
              <Link href="/accedi" className="btn btn-linea">Accedi</Link>
              <Link href="/registrazione" className="btn">Registrati</Link>
            </>
          )}
        </div>
      </div>
    </header>
  );
}
