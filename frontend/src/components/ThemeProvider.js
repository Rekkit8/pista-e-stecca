"use client";
// Gestisce il tema chiaro/scuro e conserva la preferenza nel browser.
import { createContext, useContext, useEffect, useMemo, useState } from "react";

const Tema = createContext(null);
export const useTema = () => useContext(Tema);

// Ripristina e aggiorna il tema salvato nel browser.
export default function ThemeProvider({ children }) {
  const [tema, setTema] = useState("chiaro");
  useEffect(() => {
    const salvato = localStorage.getItem("pista-tema");
    const scelto = salvato === "scuro" ? "scuro" : "chiaro";
    setTema(scelto);
    document.documentElement.dataset.tema = scelto;
  }, []);
  const valore = useMemo(() => ({
    tema,
    cambiaTema() {
      const prossimo = tema === "scuro" ? "chiaro" : "scuro";
      setTema(prossimo);
      localStorage.setItem("pista-tema", prossimo);
      document.documentElement.dataset.tema = prossimo;
    },
  }), [tema]);
  return <Tema.Provider value={valore}>{children}</Tema.Provider>;
}
