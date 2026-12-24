output "resource_group_name" {
  value = azurerm_resource_group.this.name
}

output "registry_name" {
  value = module.registry.name
}

output "registry_login_server" {
  value = module.registry.login_server
}

output "container_app_name" {
  value = module.container_app.name
}

output "app_url" {
  value = "https://${module.container_app.fqdn}"
}
