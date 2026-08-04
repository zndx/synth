# Deluge first light — engine-to-music capstone

The session arc, silent device to engine-sequenced music, all verified
against hardware:

1. **Provisioning** — flashed community 1.3.0 (own submodule build after
   the dbt `.git`-file workaround); identity/ping/7-seg probes live;
   unit is 7-segment hardware. Two flash-backed switches provisioned via
   the Agenda FSM (MIDI Follow ch A, clock input) — one attested by ear,
   one proven by 900+ answering clock ticks.
2. **Observation** — screen mirror (WS fan-out, last-frame replay),
   client-side semantic decode via the firmware's segment font, and the
   menu-position tracker: window-exact matching over a firmware-derived
   **menu forest** (`bin/extract_menu_tree.py` → 616 nodes / 7 roots —
   settings + per-context editor roots, entry gestures ⇧+SELECT/SELECT,
   resume-at-last-item semantics). Guidebook 4.0 (docling extract in
   `build/`) supplies interaction grammar; source stays authoritative
   (community nodes the manual lacks: Sample Slice Mode, Hold Press
   Time, …).
3. **Guidance** — `/deluge` renders the you-are-here map (own flex+SVG
   layout after kumo Flow's positioning failed to engage; kumo 2.8.0
   pinned) with the focal agenda step beside the mirror computing
   turn-by-turn directions; auto-verify fires the probe once when the
   walk to a target completes (probes are active — never on a timer).
4. **Control** — Popup, SendMidi (notes/CC; CC 89 clip-launch through
   Follow), Transport with the engine as **clock leader** (0xF8 @ 24
   PPQN, drift-corrected) and **sequencer**: pattern events on the tick
   grid (`transport start --bpm N --pattern demo`). Boards of Deluge
   played under engine time. Music confirmed in the room.

New derived constraints: MIDI Start alone arms a follower (needs our
ticks); SysEx servicing starves during external-clock follow (mirror
stalls while rolling — idle the poll when leader); silent roll = no
launched clip (musical state, not fault).

Next: smsysex filesystem RPC (song/clip authorship — "write notes to the
clip" properly), durable agenda state, pattern as proto message /
harness-generated grooves, iPad mic monitoring (TLS gate), census PR
follow-through with aegir.
