import React, { Suspense, lazy } from "react";
import { createRoot, hydrateRoot } from "react-dom/client";
import { ArrowRight } from "lucide-react";
import Home from "./pages/Home";
import "./styles/style.css";
import "./styles/road.css";
import { Brand } from "./components/Brand";
const Workspace = lazy(() => import("./main"));
function Missing() {
  return (
    <div className="missing frame">
      <Brand />
      <main>
        <div className="kicker">404 / Page not found</div>
        <h1>This route ends here.</h1>
        <p>Check the address or return to SwiftShip.</p>
        <a href="/" className="scan-link">
          Back home <ArrowRight size={18} />
        </a>
      </main>
    </div>
  );
}
const path = location.pathname
  .replace(/\/index\.html$/, "/")
  .replace(/\/$/, "");
const scan = path === "/scan";
if (path) {
  document.title = scan
    ? "Scan freight records | SwiftShip"
    : "Page not found | SwiftShip";
  const robots =
    document.querySelector('meta[name="robots"]') ||
    document.createElement("meta");
  robots.name = "robots";
  robots.content = "noindex";
  document.head.append(robots);
}
const root = document.getElementById("root");
if (!path && root.hasAttribute("data-prerendered")) hydrateRoot(root, <Home />);
else
  createRoot(root).render(
    !path ? (
      <Home />
    ) : scan ? (
      <Suspense
        fallback={
          <div className="boot">
            <Brand />
            <div className="skeleton">
              <i />
              <i />
            </div>
          </div>
        }
      >
        <Workspace />
      </Suspense>
    ) : (
      <Missing />
    ),
  );
