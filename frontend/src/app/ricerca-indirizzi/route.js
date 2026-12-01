// Endpoint Next.js che cerca indirizzi e restituisce suggerimenti per il checkout.
import { NextResponse } from "next/server";

const AREA_ITALIA = "6.6,35.4,18.6,47.2";

// Cerca indirizzi simili e restituisce i risultati al checkout.
export async function GET(request) {
  const q = (new URL(request.url).searchParams.get("q") || "").trim();
  if (q.length < 3) return NextResponse.json({ features: [] });
  if (q.length > 120) return NextResponse.json({ detail: "Testo di ricerca troppo lungo." }, { status: 400 });

  const url = new URL("https://photon.komoot.io/api/");
  url.searchParams.set("q", q);
  url.searchParams.set("limit", "8");
  url.searchParams.set("countrycode", "IT");
  url.searchParams.set("bbox", AREA_ITALIA);
  url.searchParams.set("lat", "42.8");
  url.searchParams.set("lon", "12.8");
  url.searchParams.set("zoom", "5");

  try {
    const response = await fetch(url, {
      // L'istanza pubblica Photon al momento non supporta lang=it: le etichette
      // degli indirizzi italiani arrivano già nella lingua locale dai dati OSM.
      headers: { Accept: "application/json", "Accept-Language": "it-IT,it;q=0.9", "User-Agent": "PistaESteccaCheckout/1.0" },
      signal: AbortSignal.timeout(9000),
      cache: "no-store",
    });
    if (!response.ok) return NextResponse.json({ detail: "Servizio indirizzi temporaneamente non disponibile." }, { status: 502 });
    const risultati = await response.json();
    return NextResponse.json({ features: risultati.features || [] }, { headers: { "Cache-Control": "no-store" } });
  } catch {
    return NextResponse.json({ detail: "Impossibile raggiungere il servizio indirizzi." }, { status: 502 });
  }
}
