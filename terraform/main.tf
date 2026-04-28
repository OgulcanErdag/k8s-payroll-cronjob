terraform {
  required_version = ">= 1.5.0"
  required_providers {
    kubernetes = {
      source  = "hashicorp/kubernetes"
      version = "~> 2.30"
    }
    helm = {
      source  = "hashicorp/helm"
      version = "~> 2.13"
    }
  }
}

provider "kubernetes" {
  config_path    = var.kubeconfig_path
  config_context = var.kube_context
}

provider "helm" {
  kubernetes {
    config_path = var.kubeconfig_path
    config_context = var.kube_context
    }
}
# Namespace
resource "kubernetes_namespace" "payroll" {
  metadata {
    name = var.namespace
    labels = {
      "app.kubernetes.io/managed-by" = "terraform"
      environment                    = var.environment
    }
  }
}

# SMTP Secret — managed separately from Helm
# (so the password does NOT end up as plaintext in the helm release)
resource "kubernetes_secret" "smtp_credentials" {
  metadata {
    name      = "smtp-credentials"
    namespace = kubernetes_namespace.payroll.metadata[0].name
    labels = {
      "app.kubernetes.io/managed-by" = "terraform"
    }
  }

  data = {
    SMTP_USER     = var.smtp_user
    SMTP_PASSWORD = var.smtp_password
  }

  type = "Opaque"
}

# Helm Release
resource "helm_release" "payroll" {
  name      = "payroll"
  namespace = kubernetes_namespace.payroll.metadata[0].name
  chart     = "${path.module}/../charts/payroll"

  values = [
    yamlencode({
      image = {
        repository = var.image_repository
        tag        = var.image_tag
      }
      cronjob = {
        schedule = var.cron_schedule
      }
      smtp = {
        host = var.smtp_host
        port = tostring(var.smtp_port)
      }
      mail = {
        recipient    = var.mail_recipient
        employeeName = var.employee_name
      }
      secret = {
        name = kubernetes_secret.smtp_credentials.metadata[0].name
      }
    })
  ]

  depends_on = [
    kubernetes_secret.smtp_credentials,
  ]
}