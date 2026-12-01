"use client";
// Pagina di accesso: invia email e password e mostra la sessione dell’utente.
import Link from "next/link";
import { Suspense, useState } from "react";
import { useRouter, useSearchParams } from "next/navigation";
import { messaggi } from "@/lib/api";
import { useAuth } from "@/components/AuthProvider";
import Messaggi from "@/components/Messaggi";

// Gestisce il modulo di accesso e i relativi errori.
function Accesso() {
  const { accedi } = useAuth();
  const router = useRouter();
  const parametri = useSearchParams();
  const [email, setEmail] = useState("");
  const [password, setPassword] = useState("");
  const [errore, setErrore] = useState(null);
  const [invio, setInvio] = useState(false);

  async function invia(e) {
    e.preventDefault();
    setErrore(null); setInvio(true);
    try {
      const utente = await accedi(email, password);
      // "avanti" = la pagina da cui eri stato mandato qui (solo percorsi interni al sito)
      const avanti = parametri.get("avanti");
      router.push(avanti && avanti.startsWith("/") && !avanti.startsWith("//") ? avanti : utente.ruolo === "gestore" ? "/gestione" : "/");
    } catch (err) {
      setErrore(messaggi(err));
      setInvio(false);
    }
  }

  return (
    <div className="pannello stretto">
      <h1>Accedi</h1>
      <Messaggi frasi={errore} />
      <form className="form" onSubmit={invia}>
        <div className="campo">
          <label htmlFor="email">Email</label>
          <input id="email" type="email" value={email} onChange={(e) => setEmail(e.target.value)} required autoComplete="email" />
        </div>
        <div className="campo">
          <label htmlFor="password">Password</label>
          <input id="password" type="password" value={password} onChange={(e) => setPassword(e.target.value)} required autoComplete="current-password" />
        </div>
        <button className="btn" disabled={invio}>{invio ? "Accesso…" : "Accedi"}</button>
      </form>
      <p style={{ marginTop: "1rem" }}><Link href="/password-dimenticata">Password dimenticata?</Link></p>
      <p>Non hai un account? <Link href="/registrazione">Registrati</Link></p>
    </div>
  );
}

// Esporta la pagina di accesso.
export default function PaginaAccedi() {
  return <Suspense fallback={<p className="vuoto">Caricamento…</p>}><Accesso /></Suspense>;
}
