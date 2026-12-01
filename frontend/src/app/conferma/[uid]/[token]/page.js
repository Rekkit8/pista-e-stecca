"use client";
// Pagina raggiunta dal link email per confermare e attivare un account.
import Link from "next/link";
import { useParams } from "next/navigation";
import { useEffect, useRef, useState } from "react";
import { api, messaggi } from "@/lib/api";
import Messaggi from "@/components/Messaggi";

// Pagina aperta dal link nell'email di registrazione
export default function Conferma() {
  const { uid, token } = useParams();
  const [esito, setEsito] = useState({ stato: "attesa" });
  const fatto = useRef(false);   // evita la doppia chiamata in sviluppo (il token è monouso)

  useEffect(() => {
    if (fatto.current) return;
    fatto.current = true;
    api("auth/conferma/", { metodo: "POST", corpo: { uid, token } })
      .then((d) => setEsito({ stato: "ok", testo: d.detail }))
      .catch((e) => setEsito({ stato: "errore", testo: messaggi(e) }));
  }, [uid, token]);

  return (
    <div className="pannello stretto">
      <h1>Conferma account</h1>
      {esito.stato === "attesa" && <p>Verifica in corso…</p>}
      {esito.stato === "ok" && <><Messaggi tipo="ok" frasi={esito.testo} /><Link className="btn" href="/accedi">Accedi</Link></>}
      {esito.stato === "errore" && <><Messaggi frasi={esito.testo} /><p>Il link potrebbe essere scaduto. Prova ad <Link href="/accedi">accedere</Link>, oppure <Link href="/registrazione">registrati di nuovo</Link>.</p></>}
    </div>
  );
}
