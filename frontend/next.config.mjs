// Configura Next.js e il proxy che inoltra le richieste API a Django.
/** @type {import('next').NextConfig} */
const nextConfig = {
  // Django vuole l'indirizzo CON la barra finale (/api/prodotti/): Next non deve toglierla
  skipTrailingSlashRedirect: true,
  async rewrites() {
    const django = process.env.DJANGO_URL || "http://127.0.0.1:8000";
    // Il browser parla solo con Next.js (porta 3000); le richieste /api/... vengono girate a Django.
    // Così cookie e CSRF funzionano come su un sito unico e non serve configurare il CORS.
    return [
      { source: "/api/:percorso*/", destination: `${django}/api/:percorso*/` },
      { source: "/api/:percorso*", destination: `${django}/api/:percorso*/` },
      { source: "/admin/:percorso*", destination: `${django}/admin/:percorso*` },
      { source: "/static/:percorso*", destination: `${django}/static/:percorso*` },
    ];
  },
};
export default nextConfig;
