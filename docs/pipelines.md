# CI/CD pipelines and templates

Two equivalent implementations built from reusable templates.

## GitHub Actions - [.github/workflows/](../.github/workflows/)

Reusable workflows (`workflow_call`) are prefixed with `_`:

| Template | Inputs | Purpose |
|---|---|---|
| `_ci-python.yml` | `python-version` | Install, `ruff check`, `pytest`, demo smoke test |
| `_terraform-validate.yml` | - | `terraform fmt -check`, `init -backend=false`, `validate` |
| `_deploy-infra.yml` | `environment`, `container-image`, `container-port`, `plan-only` | OIDC auth, `terraform init` (remote state), `plan`, `apply`, outputs (`registry-name`, `app-url`, ...) |
| `_build-image.yml` | `environment`, `registry-name`, `image-name` | `az acr build`, outputs the image reference tagged with the commit SHA |

Entry workflows:

- `ci.yml` - pull requests / non-main pushes: Python CI + Terraform validation.
- `deploy.yml` - push to `main` or manual run (`dev` / `prod`):

```mermaid
flowchart LR
    ci[_ci-python] --> infra
    validate[_terraform-validate] --> infra
    infra["_deploy-infra<br/>(placeholder image)"] --> image[_build-image]
    image --> release["_deploy-infra<br/>(real image, port 8000)"]
    release --> smoke[curl /healthz]
```

### Required configuration

Per GitHub **Environment** (`dev`, `prod`) add secrets `AZURE_CLIENT_ID`, `AZURE_TENANT_ID`, `AZURE_SUBSCRIPTION_ID` for an app registration with a federated credential for that environment, plus the remote-state secrets `TF_STATE_RESOURCE_GROUP`, `TF_STATE_STORAGE_ACCOUNT` (and optionally `TF_STATE_CONTAINER`, default `tfstate`). The identity needs **Contributor** and **User Access Administrator** (Terraform creates a role assignment) on the subscription, and **Storage Blob Data Contributor** on the state storage account. Add required reviewers on `prod` for an approval gate. Each environment uses its own state key (`profilematch-<env>.tfstate`) and a per-environment concurrency group prevents parallel applies.

## Azure DevOps - [pipelines/](../pipelines/)

| File | Purpose |
|---|---|
| `azure-pipelines.yml` | Stages: `ci` -> `infra` -> `release`; parameters `environment`, `serviceConnection` |
| `templates/python-ci.yml` | Steps: install, lint, test, publish results |
| `templates/deploy-infra.yml` | Steps: `terraform init` (remote state) + `apply`, exposes `RegistryName` / `AppUrl` as output variables |
| `templates/build-image.yml` | Steps: `az acr build`, exposes `imageRef` |

Create an ARM service connection (workload identity federation) named `sc-profilematch`, or override the parameter. The Azure DevOps pipeline has not been run against a live organisation; GitHub Actions is the primary path.

## Design choices

- Same template deployed twice (bootstrap then release) instead of a separate "update image" script keeps infra as the single source of truth.
- Image tags are the commit SHA, so every deployment is traceable and rollbacks are a re-run.
- No long-lived credentials: OIDC / workload identity federation only.
