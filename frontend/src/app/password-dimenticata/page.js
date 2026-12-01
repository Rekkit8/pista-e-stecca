"use client";
// Pagina che richiede via email il link per reimpostare la password.
import { useState } from "react";
import { api, messaggi } from "@/lib/api";
import Messaggi from "@/components/Messaggi";

// Invia la richiesta di recupero password.
export default function PasswordDimenticata() {
  const [email, setEmail] = useState("");
  const [risposta, setRisposta] = useState(null);
  const [errore, setErrore] = useState(null);

  async function invia(e) {
    e.preventDefault();
    setErrore(null);
    try {
      setRisposta(await api("auth/recupero-password/", { metodo: "POST", corpo: { email } }));
    } catch (err) { setErrore(messaggi(err)); }
  }

  return (
    <div className="pannello stretto">
      <h1>Recupero password</h1>
      <Messaggi frasi={errore} />
      {risposta ? (
        <>
          <Messaggi tipo="ok" frasi={risposta.detail} />
          {risposta.link_sviluppo && (
            <p className="avviso info">Modalità sviluppo: <a href={risposta.link_sviluppo}>link per reimpostare la password</a>.</p>
          )}
        </>
      ) : (
        <form className="form" onSubmit={invia}>
          <div className="campo">
            <label htmlFor="email">Email del tuo account</label>
            <input id="email" type="email" value={email} onChange={(e) => setEmail(e.target.value)} required autoComplete="email" />
          </div>
          <button className="btn">Invia il link</button>
        </form>
      )}
    </div>
  );
}
