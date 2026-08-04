# ui/

The synth web UI (Vite + React, to be scaffolded) consumes the standard
dark/light design system from **cldr-design-template** by
provenance-headered downstream copy — never by npm dependency and never by
local fork:

- Synced files carry a `Canonical: cldr-design-template@<sha> <path>`
  header. **Do not edit them locally; fix upstream, then re-sync.**
- Already synced: `src/styles/theme-keiretsu.css` (the OKLCH kumo token
  ramp + the three keiretsu laws) and `src/theme/colorMode.ts`.
- Theming is two independent axes on `<html>`: `data-theme`
  (`keiretsu` | `cloudera`) × `data-mode` (`dark` | `light`), initialized
  pre-paint. No Tailwind `dark:` variants — flip `data-mode` only.
- The ghostty-web terminal comes from atelier's `ui/` (tracked for
  upstreaming into the template); its WS proxy contract lives in
  `src/synth/gateway/`.

Bootstrap recipe: cldr-design-template
`docs/current/src/architecture/USING_THE_TEMPLATE.md` §3.
