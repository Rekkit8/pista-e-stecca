// Visualizza messaggi di errore, conferma o informazione.
// Riquadro con uno o più messaggi (errori o conferme).
export default function Messaggi({ tipo = "errore", frasi }) {
  if (!frasi || (Array.isArray(frasi) && frasi.length === 0)) return null;
  const lista = Array.isArray(frasi) ? frasi : [frasi];
  return (
    <div className={"avviso " + tipo} role={tipo === "errore" ? "alert" : "status"}>
      {lista.map((f, i) => <p key={i}>{f}</p>)}
    </div>
  );
}
