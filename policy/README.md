# policy/

Conftest/OPA gates (house standard: `deny` blocking / `warn` advisory /
`info` reporting; deny messages name their remediation).

- `environment/` — gates on the materialized config (`just policy`).
- `k8s/` — per-deployment-modality preconditions (laptop k3d → workstation
  RKE2 → airgap), added as those modalities land (cyberphy pattern:
  `policy/k8s/<modality>/requirements.rego`).
- `tofu/` — plan-time gates for `infra/aws/tofu` (developer isolation:
  every resource carries `Owner`; destroys are cross-developer-guarded).
