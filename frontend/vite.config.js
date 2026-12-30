import tailwind from "@tailwindcss/vite";
import { readFileSync, writeFileSync, mkdirSync } from "node:fs";
import { resolve } from "node:path";
function missing(server) {
  server.middlewares.use(async (req, res, next) => {
    const path = req.url.split("?")[0];
    if (
      !req.headers.accept?.includes("text/html") ||
      /^\/(?:scan\/?|(?:scan\/)?index\.html)?$/.test(path)
    )
      return next();
    const source = readFileSync(
      resolve(
        server.config.root,
        server.transformIndexHtml ? "index.html" : "dist/404.html",
      ),
      "utf8",
    );
    res.statusCode = 404;
    res.setHeader("Content-Type", "text/html");
    res.end(
      server.transformIndexHtml
        ? await server.transformIndexHtml(path, source)
        : source,
    );
  });
}
export default {
  plugins: [
    tailwind(),
    {
      name: "swiftship-pages",
      configureServer: missing,
      configurePreviewServer: missing,
      writeBundle({ dir }) {
        const html = readFileSync(resolve(dir, "index.html"), "utf8");
        const page = (title, body) =>
          html
            .replace(
              /<title>.*?<\/title>/,
              '<meta name="robots" content="noindex"/><title>' +
                title +
                " | SwiftShip</title>",
            )
            .replace(
              /<div id="root">[\s\S]*?<\/div>/,
              '<div id="root">' + body + "</div>",
            );
        mkdirSync(resolve(dir, "scan"), { recursive: true });
        writeFileSync(
          resolve(dir, "scan/index.html"),
          page("Scan freight records", "Loading workspace…"),
        );
        writeFileSync(
          resolve(dir, "404.html"),
          page(
            "Page not found",
            '<h1>404 · Page not found</h1><a href="/">Return home</a>',
          ),
        );
      },
    },
  ],
};
