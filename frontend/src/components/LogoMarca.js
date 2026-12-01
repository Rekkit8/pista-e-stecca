"use client";
// Sceglie e mostra il logo della marca in base al tema attivo.
import { useTema } from "@/components/ThemeProvider";

// Seleziona la versione del logo adatta al tema corrente.
export default function LogoMarca({ slug, nome, className = "" }) {
  const { tema } = useTema();
  const variante = tema === "scuro" ? "white" : "black";
  const shockDoctor = {
    black: "https://www.shockdoctor.com/cdn/shop/files/SD_logo_black_0157f845-7078-492c-b119-2e89945b75a1.svg?v=1737394226",
    white: "https://www.shockdoctor.com/cdn/shop/files/SD_logo_white_56280d20-e4bf-4a8c-a2bb-9db536020722.svg?v=1737394257",
  };
  const src = slug === "shock-doctor" ? shockDoctor[variante] : `/logos/${slug}-${variante}.png`;
  return <img className={`logo-marca-immagine ${className}`} src={src} alt={`Logo ${nome} (${variante === "black" ? "nero" : "bianco"})`} loading="lazy" />;
}
