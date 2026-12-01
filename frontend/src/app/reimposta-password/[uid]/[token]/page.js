"use client";
// Pagina che convalida il token e salva la nuova password.
import Link from "next/link";
import { useParams } from "next/navigation";
import { useState } from "react";
import { api, erroriCampo, messaggi } from "@/lib/api";
import Messaggi from "@/components/Messaggi";

// Invia e conferma la nuova password.
export default function ReimpostaPassword() {
  const { uid, token } = useParams();
  const [password, setPassword] = useState("");
  const [password2, setPassword2] = useState("");
  const [errori, setErrori] = useState({});
  const [generali, setGenerali] = useState(null);
  const [fatto, setFatto] = useState(null);

  async function invia(e) {
    e.preventDefault();
    setErrori({}); setGenerali(null);
    try {
      const d = await api("auth/reimposta-password/", { metodo: "POST", corpo: { uid, token, password, password2 } });
      setFatto(d.detail);
    } catch (err) {
      const campi = erroriCampo(err);
      setErrori(campi);
      if (err.dati?.detail) setGenerali(messaggi(err));
    }
  }

  if (fatto)
    return <div className="pannello stretto"><h1>Password aggiornata</h1><Messaggi tipo="ok" frasi={fatto} /><Link className="btn" href="/accedi">Accedi</Link></div>;

  return (
    <div className="pannello stretto">
      <h1>Nuova password</h1>
      <Messaggi frasi={generali} />
      <form className="form" onSubmit={invia}>
        <div className="campo">
          <label htmlFor="password">Nuova password</label>
          <input id="password" type="password" value={password} onChange={(e) => setPassword(e.target.value)} required autoComplete="new-password" />
          {errori.password && <p className="errore-campo">{errori.password}</p>}
        </div>
        <div className="campo">
          <label htmlFor="password2">Ripeti la password</label>
          <input id="password2" type="password" value={password2} onChange={(e) => setPassword2(e.target.value)} required autoComplete="new-password" />
          {errori.password2 && <p className="errore-campo">{errori.password2}</p>}
        </div>
        <button className="btn">Salva la password</button>
      </form>
    </div>
  );
}
