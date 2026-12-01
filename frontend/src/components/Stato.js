// Mostra l’etichetta grafica dello stato di un ordine.
import { NOMI_STATO } from "@/lib/formati";

// Mostra l’etichetta e lo stile dello stato ordine.
export default function Stato({ stato, etichetta }) {
  return <span className={"stato stato-" + stato}>{etichetta || NOMI_STATO[stato] || stato}</span>;
}
