variable "subscription_id" {
  description = "Target Azure subscription ID."
  type        = string
}

variable "workload_name" {
  description = "Short workload name used in resource names."
  type        = string
  default     = "profilematch"
}

variable "environment_name" {
  description = "Deployment environment."
  type        = string
  validation {
    condition     = contains(["dev", "test", "prod"], var.environment_name)
    error_message = "environment_name must be dev, test or prod."
  }
}

variable "location" {
  type    = string
  default = "centralindia"
}

variable "container_image" {
  description = "Container image. The placeholder is replaced by the pipeline after the registry exists."
  type        = string
  default     = "mcr.microsoft.com/k8se/quickstart:latest"
}

variable "container_port" {
  type    = number
  default = 80
}

variable "min_replicas" {
  type    = number
  default = 0
}

variable "max_replicas" {
  type    = number
  default = 2
}

variable "acr_sku" {
  type    = string
  default = "Basic"
  validation {
    condition     = contains(["Basic", "Standard", "Premium"], var.acr_sku)
    error_message = "acr_sku must be Basic, Standard or Premium."
  }
}

variable "tags" {
  type    = map(string)
  default = {}
}
