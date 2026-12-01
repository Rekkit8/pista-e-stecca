"use client";
// Protegge una pagina: se non sei collegato ti manda al login; per "gestore" controlla anche il ruolo.
// (Il controllo vero è sempre sul server: questo serve solo a non mostrare pagine inutili.)
import { useEffect } from "react";
import { usePathname, useRouter } from "next/navigation";
import { useAuth } from "./AuthProvider";

export default function Solo({ ruolo, children }) {
  const { utente, caricato } = useAuth();
  const router = useRouter();
  const percorso = usePathname();

  useEffect(() => {
    if (caricato && !utente) router.replace("/accedi?avanti=" + encodeURIComponent(percorso));
  }, [caricato, utente, router, percorso]);

  if (!caricato || !utente) return <p className="vuoto">Caricamento…</p>;
  if (ruolo === "gestore" && utente.ruolo !== "gestore")
    return <p className="avviso errore">Questa sezione è riservata ai gestori.</p>;
  return children;
}
