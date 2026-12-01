// Mostra le tappe della navigazione o del percorso di un ordine.
import { data } from "@/lib/formati";

// Barra di avanzamento dell'ordine: pagato → in preparazione → spedito → consegnato
export default function Percorso({ percorso }) {
  if (!percorso) return null;
  return (
    <ol className="percorso">
      {percorso.map((p) => (
        <li key={p.stato} className={p.fatto ? "fatto" : ""}>
          <span className="punto" aria-hidden="true" />
          <strong>{p.label}</strong>
          <span className="piccolo">{p.fatto ? data(p.data) : "In attesa"}</span>
        </li>
      ))}
    </ol>
  );
}
