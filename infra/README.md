# infra/

IaC per the house standard (cyberphy → signals lineage):

- `aws/tofu/` — OpenTofu, one `.tf` per concern (`vpc.tf`, `security.tf`,
  `ec2.tf`, …) plus the fixed trio `versions.tf` / `provider.tf` /
  `variables.tf` / `outputs.tf`. Developer isolation: every resource carries
  an `Owner` tag (`developer_email`) and a `developer_prefix` in its name;
  both are auto-detected by tooling — do NOT set them in tfvars.
  `terraform.tfvars` = shared committed defaults; `local.auto.tfvars` =
  per-developer overrides (gitignored).
- `aws/ansible/` — component-named roles (`defaults/ tasks/ templates/
  files/ handlers/`), verb/scope-named single-intent playbooks
  (`site.yml`, `teardown.yml`, …). The inventory is GENERATED from tofu
  state, never hand-edited. The canonical `zarf-deploy` role splits into
  four tagged stages: stage → init → deploy → verify (signals pattern).

Plan-time gates live in `policy/tofu/`; run them before provision/destroy.
