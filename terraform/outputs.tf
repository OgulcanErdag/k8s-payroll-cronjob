output "namespace" {
  value = kubernetes_namespace.payroll.metadata[0].name
}

output "cronjob_name" {
  value = "${helm_release.payroll.name}-cronjob"
}

output "next_steps" {
  value = <<-EOT

    Deployment successful!

    Useful commands:

    # View the cronjob
    kubectl get cronjob -n ${kubernetes_namespace.payroll.metadata[0].name}

    # Trigger manually (don't wait for the schedule)
    kubectl create job -n ${kubernetes_namespace.payroll.metadata[0].name} \\
      --from=cronjob/${helm_release.payroll.name}-cronjob test-run-$(date +%%s)

    # Check pods
    kubectl get pods -n ${kubernetes_namespace.payroll.metadata[0].name}

    # View logs
    kubectl logs -n ${kubernetes_namespace.payroll.metadata[0].name} \\
      -l app.kubernetes.io/name=payroll --tail=100

  EOT
}