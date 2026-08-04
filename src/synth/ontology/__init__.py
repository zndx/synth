"""Deluge device ontology — SysML v2 model + projections.

Design note: docs/scratch/2026-08-04/020417_deluge_sysml_model.md

Layout:
  sysml/deluge.sysml  — authoring form (definitions + individuals)
  facts.py            — firmware-derived facts (the ONLY source for
                        load-bearing values; see the Derived: rule)
  projector (future)  — regenerates derived model fragments and the
                        OWL/SKOS consumption artifact, content-addressed
                        for artifact-by-reference federation

Hard rule: load-bearing facts (VID/PID, cable count, SysEx commands,
protocol limits) are DERIVED from the pinned components/oss-deluge
source and stamped `Derived: oss-deluge@<sha> <path>` — never authored
by hand. Hand-authored semantics live apart from derived fragments so
regeneration never clobbers judgment.
"""
