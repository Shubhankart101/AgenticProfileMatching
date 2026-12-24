locals {
  suffix = "${var.workload_name}-${var.environment_name}"
  tags = merge({
    workload    = var.workload_name
    environment = var.environment_name
    managedBy   = "terraform"
  }, var.tags)
}

resource "random_string" "unique" {
  length  = 5
  upper   = false
  special = false
  keepers = {
    subscription = var.subscription_id
    suffix       = local.suffix
  }
}

resource "azurerm_resource_group" "this" {
  name     = "rg-${local.suffix}"
  location = var.location
  tags     = local.tags
}

module "monitoring" {
  source              = "./modules/monitoring"
  name                = local.suffix
  location            = var.location
  resource_group_name = azurerm_resource_group.this.name
  tags                = local.tags
}

module "identity" {
  source              = "./modules/identity"
  name                = "id-${local.suffix}"
  location            = var.location
  resource_group_name = azurerm_resource_group.this.name
  tags                = local.tags
}

module "registry" {
  source              = "./modules/registry"
  name                = "acr${substr(replace(var.workload_name, "-", ""), 0, 12)}${var.environment_name}${random_string.unique.result}"
  location            = var.location
  resource_group_name = azurerm_resource_group.this.name
  sku                 = var.acr_sku
  pull_principal_id   = module.identity.principal_id
  tags                = local.tags
}

module "container_apps_env" {
  source                     = "./modules/container_apps_env"
  name                       = "cae-${local.suffix}"
  location                   = var.location
  resource_group_name        = azurerm_resource_group.this.name
  log_analytics_workspace_id = module.monitoring.workspace_id
  tags                       = local.tags
}

module "container_app" {
  source                      = "./modules/container_app"
  name                        = "ca-${local.suffix}"
  resource_group_name         = azurerm_resource_group.this.name
  environment_id              = module.container_apps_env.id
  identity_id                 = module.identity.id
  registry_server             = module.registry.login_server
  image                       = var.container_image
  target_port                 = var.container_port
  min_replicas                = var.min_replicas
  max_replicas                = var.max_replicas
  app_insights_connection_str = module.monitoring.app_insights_connection_string
  tags                        = local.tags

  # The AcrPull assignment must exist before the first image pull.
  depends_on = [module.registry]
}
