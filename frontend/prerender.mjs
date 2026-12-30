import { createServer, loadEnv } from "vite";
import { readFile, writeFile } from "node:fs/promises";
import { createElement } from "react";
import { renderToString } from "react-dom/server";

// Render the marketing route only. No API requests or customer data at build time.
const server = await createServer({
  configFile: false,
  server: { middlewareMode: true, hmr: false, watch: null },
  optimizeDeps: { noDiscovery: true },
});
try {
  const { default: Home } = await server.ssrLoadModule("/src/pages/Home.jsx");
  const markup = renderToString(createElement(Home));
  const site = loadEnv("production", process.cwd()).VITE_SITE_URL;
  const origin = site ? new URL(site).origin : "";
  const social = origin
    ? '<link rel="canonical" href="' +
      origin +
      '/"><meta property="og:image" content="' +
      origin +
      '/highway.webp">'
    : "";
  const info = {
    "@context": "https://schema.org",
    "@type": "WebApplication",
    name: "SwiftShip",
    applicationCategory: "BusinessApplication",
    operatingSystem: "Web",
    description:
      "Reconcile shipment records, carrier scans and freight invoices.",
  };
  const html = (await readFile("dist/index.html", "utf8"))
    .replace(
      /<div id="root">[\s\S]*?<\/div>/,
      () => '<div id="root" data-prerendered>' + markup + "</div>",
    )
    .replace(
      "</head>",
      social +
        '<script type="application/ld+json">' +
        JSON.stringify(info) +
        "</script></head>",
    );
  await writeFile("dist/index.html", html);
} finally {
  await server.close();
}
