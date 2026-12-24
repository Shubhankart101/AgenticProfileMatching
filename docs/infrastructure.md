# Azure infrastructure (Terraform)

Root module in [infra/](../infra/) creates the resource group and composes single-purpose child modules.

```text
infra/
  versions.tf        terraform + provider constraints, partial azurerm backend
  variables.tf       inputs (subscription_id, environment_name, container_image, scaling, ...)
  main.tf            resource group + module composition, naming, tags
  outputs.tf         registry_name, registry_login_server, container_app_name, app_url, ...
  environments/
    dev.tfvars       scale-to-zero, Basic ACR
    prod.tfvars      min 1 replica, Standard ACR
  modules/
    monitoring/          Log Analytics workspace + Application Insights
    identity/            user-assigned managed identity
    registry/            Azure Container Registry + AcrPull role assignment
    container_apps_env/  Container Apps environment (logs -> Log Analytics)
    container_app/       Container App (external ingress, HTTP autoscale)
```

## Resources and naming

| Resource | Name |
|---|---|
| Resource group | `rg-<workload>-<env>` |
| Log Analytics / App Insights | `log-...` / `appi-...` |
| Managed identity | `id-<workload>-<env>` |
| Container Registry | `acr<workload><env><5-char random>` (globally unique) |
| Container Apps environment / app | `cae-...` / `ca-...` |

## Design notes

- **No registry passwords.** Admin user is disabled; the app pulls with a user-assigned identity granted `AcrPull`. The role assignment is created before the app (`depends_on = [module.registry]`).
- **Two-stage image rollout.** The first apply uses a public placeholder image (port 80) so the registry exists; the pipeline then builds the real image and applies the *same configuration* with `TF_VAR_container_image` / `TF_VAR_container_port=8000`.
- **Remote state.** `backend "azurerm" {}` is a partial configuration; storage account, container and key are passed with `-backend-config` (one state file per environment).
- **Observability.** Console logs go to Log Analytics; the App Insights connection string is a (sensitive) Container Apps secret exposed as `APPLICATIONINSIGHTS_CONNECTION_STRING`.
- **Scaling.** HTTP rule at 20 concurrent requests. The agent keeps conversations in memory, so use `max_replicas = 1` if you need strict session continuity (see [limitations](limitations.md)).
- **Resumes** are baked into the image (`data/resumes`).

## Validate locally

```powershell
cd infra
terraform fmt -check -recursive
terraform init -backend=false
terraform validate
```

## Plan against a real subscription

```powershell
terraform init -backend-config="resource_group_name=rg-tfstate" -backend-config="storage_account_name=<sa>" `
  -backend-config="container_name=tfstate" -backend-config="key=profilematch-dev.tfstate"
terraform plan -var-file=environments/dev.tfvars -var subscription_id=<id>
```

## Adding a module

Create `infra/modules/<name>/main.tf` with `variable`s and `output`s, call it from `main.tf`, and keep naming and tags in the root module.
