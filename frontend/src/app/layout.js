import "./globals.css";
import AuthProvider from "@/components/AuthProvider";
import Header from "@/components/Header";
import ThemeProvider from "@/components/ThemeProvider";
import Link from "next/link";

export const metadata = {
  title: "Pista & Stecca - hockey su pista",
  description: "Pattini, stecche, palline e protezioni per l'hockey su pista.",
};

export default function RootLayout({ children }) {
  return (
    <html lang="it">
      <body>
        <ThemeProvider>
        <AuthProvider>
          <Header />
          <main className="contenitore principale">{children}</main>
          <footer className="piede">
            <div className="contenitore">
              <p>Pista &amp; Stecca: progetto scolastico. I pagamenti sono simulati: nessuna carta viene addebitata.</p>
              <p><Link href="/prodotti">Catalogo</Link></p>
            </div>
          </footer>
        </AuthProvider>
        </ThemeProvider>
      </body>
    </html>
  );
}
