import { StrictMode } from "react";
import { createRoot } from "react-dom/client";
// index.css carries the load-bearing kumo+tailwind entry order (and pulls
// in theme-keiretsu.css); base.css stays last so its body rules still apply.
import "./index.css";
import "./styles/base.css";
import { initColorMode } from "./theme/colorMode";
import App from "./App";

// Theme axis is fixed (keiretsu); only data-mode toggles. Restore the
// saved mode BEFORE the first render (atelier precedent) so the page
// never paints in the wrong mode.
document.documentElement.dataset.theme = "keiretsu";
initColorMode();

createRoot(document.getElementById("root")!).render(
  <StrictMode>
    <App />
  </StrictMode>,
);
