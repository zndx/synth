import tailwindcss from "@tailwindcss/vite";
import react from "@vitejs/plugin-react";
import { defineConfig } from "vite";

// Port 5391 sits in synth's shared-host lattice slot; the gateway
// (REST/WS bridge) listens on 8391 — see CLAUDE.md ports table.
export default defineConfig({
  plugins: [react(), tailwindcss()],
  server: {
    host: "0.0.0.0",
    port: 5391,
    strictPort: true,
    proxy: {
      "/api": "http://localhost:8391",
      "/ws": { target: "ws://localhost:8391", ws: true },
    },
  },
});
