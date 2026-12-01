"use client";
// Condivide stato e operazioni di accesso tra i componenti React.
// Tiene in memoria, per tutto il sito, chi è collegato e cosa c'è nel carrello.
import { createContext, useCallback, useContext, useEffect, useState } from "react";
import { api } from "@/lib/api";

const Contesto = createContext(null);
export const useAuth = () => useContext(Contesto);

// Carica sessione e rende disponibili login e logout ai componenti.
export default function AuthProvider({ children }) {
  const [utente, setUtente] = useState(null);
  const [caricato, setCaricato] = useState(false);
  const [carrello, setCarrello] = useState(null);

  const ricaricaCarrello = useCallback(async () => {
    try {
      setCarrello(await api("carrello/"));
    } catch {
      setCarrello(null);
    }
  }, []);

  // All'avvio: ottiene il cookie CSRF e chiede al server "chi sono?"
  useEffect(() => {
    (async () => {
      try {
        await fetch("/api/auth/csrf/", { credentials: "same-origin" });
        const { utente } = await api("auth/me/");
        setUtente(utente);
        if (utente) await ricaricaCarrello();
      } catch {
        /* backend spento: il sito resta navigabile ma senza account */
      }
      setCaricato(true);
    })();
  }, [ricaricaCarrello]);

  async function accedi(email, password) {
    const { utente } = await api("auth/login/", { metodo: "POST", corpo: { email, password } });
    setUtente(utente);
    await ricaricaCarrello();
    return utente;
  }

  async function esci() {
    await api("auth/logout/", { metodo: "POST" });
    setUtente(null);
    setCarrello(null);
  }

  return (
    <Contesto.Provider value={{ utente, caricato, carrello, setCarrello, ricaricaCarrello, accedi, esci }}>
      {children}
    </Contesto.Provider>
  );
}
