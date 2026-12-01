"use client";
// Pagina di registrazione con invio dei dati e conferma via email.
import Link from "next/link";
import { useState } from "react";
import { api, erroriCampo, messaggi } from "@/lib/api";
import Messaggi from "@/components/Messaggi";

// Gestisce il modulo di creazione account e la richiesta di conferma.
export default function Registrazione() {
  const [v, setV] = useState({ nome: "", email: "", password: "", password2: "" });
  const [errori, setErrori] = useState({});
  const [generali, setGenerali] = useState(null);
  const [fatto, setFatto] = useState(null);
  const [invio, setInvio] = useState(false);
  const cambia = (e) => setV({ ...v, [e.target.name]: e.target.value });

  async function invia(e) {
    e.preventDefault();
    setErrori({}); setGenerali(null); setInvio(true);
    try {
      setFatto(await api("auth/registrazione/", { metodo: "POST", corpo: v }));
    } catch (err) {
      setErrori(erroriCampo(err));
      if (err.dati?.detail) setGenerali(messaggi(err));
      setInvio(false);
    }
  }

  if (fatto)
    return (
      <div className="pannello stretto">
        <h1>{fatto.inviata ? "Controlla la tua email" : "Registrazione completata"}</h1>
        {fatto.inviata
          ? <p>Abbiamo inviato un link di conferma a <strong>{fatto.email}</strong>. Il link vale 1 ora: aprilo per attivare l&apos;account.</p>
          : <p>Non siamo riusciti a inviare l&apos;email a <strong>{fatto.email}</strong>. Controlla la configurazione SMTP del server.</p>}
        {fatto.link_sviluppo && (
          <p className="avviso info">
            Modalità sviluppo: puoi attivare l&apos;account con <a href={fatto.link_sviluppo}>questo link di conferma</a>.
          </p>
        )}
      </div>
    );

  const campo = (id, etichetta, tipo = "text", ac) => (
    <div className="campo">
      <label htmlFor={id}>{etichetta}</label>
      <input id={id} name={id} type={tipo} value={v[id]} onChange={cambia} required autoComplete={ac} aria-invalid={!!errori[id]} />
      {errori[id] && <p className="errore-campo">{errori[id]}</p>}
    </div>
  );

  return (
    <div className="pannello stretto">
      <h1>Crea un account</h1>
      <Messaggi frasi={generali} />
      <form className="form" onSubmit={invia} noValidate>
        {campo("nome", "Nome", "text", "given-name")}
        {campo("email", "Email", "email", "email")}
        {campo("password", "Password", "password", "new-password")}
        {campo("password2", "Ripeti la password", "password", "new-password")}
        <button className="btn" disabled={invio}>{invio ? "Registrazione…" : "Registrati"}</button>
      </form>
      <p style={{ marginTop: "1rem" }}>Hai già un account? <Link href="/accedi">Accedi</Link></p>
    </div>
  );
}
