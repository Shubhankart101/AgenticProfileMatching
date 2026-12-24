# Deployment runbook

## One-time Azure setup

```powershell
az login
az account set --subscription <id>

# Remote state storage
az group create -n rg-tfstate -l centralindia
az storage account create -n <stateaccount> -g rg-tfstate --sku Standard_LRS --allow-blob-public-access false
az storage container create --account-name <stateaccount> -n tfstate --auth-mode login

# App registration + federated credential for GitHub Actions (repeat per environment)
$app = az ad app create --display-name sp-profilematch-gh --query appId -o tsv
az ad sp create --id $app
az role assignment create --assignee $app --role Contributor --scope /subscriptions/<id>
az role assignment create --assignee $app --role "User Access Administrator" --scope /subscriptions/<id>
az role assignment create --assignee $app --role "Storage Blob Data Contributor" `
  --scope $(az storage account show -n <stateaccount> --query id -o tsv)
az ad app federated-credential create --id $app --parameters '{
  "name":"gh-dev","issuer":"https://token.actions.githubusercontent.com",
  "subject":"repo:Shubhankart101/Agentic-Profile-Matching:environment:dev",
  "audiences":["api://AzureADTokenExchange"]}'
```

Then create the GitHub environments `dev` / `prod` and set `AZURE_CLIENT_ID`, `AZURE_TENANT_ID`, `AZURE_SUBSCRIPTION_ID`, `TF_STATE_RESOURCE_GROUP`, `TF_STATE_STORAGE_ACCOUNT`.

## Deploy

- **Via pipeline:** push to `main` or run the *deploy* workflow and pick the environment.
- **Manually:**

```powershell
cd infra
terraform init -backend-config="resource_group_name=rg-tfstate" -backend-config="storage_account_name=<stateaccount>" `
  -backend-config="container_name=tfstate" -backend-config="key=profilematch-dev.tfstate"
terraform apply -var-file=environments/dev.tfvars -var subscription_id=<id>

$acr = terraform output -raw registry_name
$server = terraform output -raw registry_login_server
az acr build --registry $acr --image profile-matching:manual ..
terraform apply -var-file=environments/dev.tfvars -var subscription_id=<id> `
  -var container_image="$server/profile-matching:manual" -var container_port=8000
```

## Verify

```powershell
curl "$(terraform output -raw app_url)/healthz"
az containerapp logs show -n $(terraform output -raw container_app_name) -g $(terraform output -raw resource_group_name) --follow
```

## Tear down

```powershell
terraform destroy -var-file=environments/dev.tfvars -var subscription_id=<id>
```

## Troubleshooting

| Symptom | Cause / fix |
|---|---|
| `AuthorizationFailed` on role assignment | Deploy identity lacks User Access Administrator |
| Backend `403` on init | Missing Storage Blob Data Contributor on the state account |
| Container app revision unhealthy after release | Port mismatch - confirm `container_port=8000` reached the apply |
| Image pull `unauthorized` | AcrPull assignment still propagating; restart the revision after a minute |
