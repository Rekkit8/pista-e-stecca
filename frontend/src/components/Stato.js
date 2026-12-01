import { NOMI_STATO } from "@/lib/formati";

export default function Stato({ stato, etichetta }) {
  return <span className={"stato stato-" + stato}>{etichetta || NOMI_STATO[stato] || stato}</span>;
}
