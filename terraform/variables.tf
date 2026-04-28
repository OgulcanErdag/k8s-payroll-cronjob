variable "kubeconfig_path" {
  description = "Path to kubeconfig file"
  type        = string
  default     = "~/.kube/config"
}

variable "kube_context" {
  description = "Kubernetes context (kubeadm default: kubernetes-admin@kubernetes)"
  type        = string
  default     = "kubernetes-admin@kubernetes"
}

variable "namespace" {
  description = "Kubernetes namespace"
  type        = string
  default     = "payroll"
}

variable "environment" {
  description = "Deployment environment"
  type        = string
  default     = "dev"
}

variable "image_repository" {
  type    = string
  default = "ogierdag/lohnabrechnung-sender"
}

variable "image_tag" {
  type    = string
  default = "1.0.0"
}

variable "cron_schedule" {
  description = "CronJob schedule (cron syntax)"
  type        = string
  default     = "*/5 * * * *"
}

variable "smtp_host" {
  type    = string
  default = "smtp.gmail.com"
}

variable "smtp_port" {
  type    = number
  default = 587
}

variable "smtp_user" {
  description = "SMTP user (your Gmail address)"
  type        = string
  sensitive   = true
}

variable "smtp_password" {
  description = "SMTP password — Gmail App Password, NOT your normal password!"
  type        = string
  sensitive   = true
}

variable "mail_recipient" {
  description = "Email recipient of the payslip"
  type        = string
}

variable "employee_name" {
  type    = string
  default = "Max Mustermann"
}