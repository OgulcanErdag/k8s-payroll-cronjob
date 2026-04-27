<div align="center">

![Banner](./banner.svg)

# Lohnabrechnung CronJob Lab

**Kubernetes-native scheduled job pipeline for monthly payroll delivery — fully described as code.**

[![Kubernetes](https://img.shields.io/badge/kubernetes-1.29+-326CE5?logo=kubernetes&logoColor=white)](https://kubernetes.io/)
[![Terraform](https://img.shields.io/badge/terraform-1.5+-7B42BC?logo=terraform&logoColor=white)](https://www.terraform.io/)
[![Helm](https://img.shields.io/badge/helm-3.10+-0F1689?logo=helm&logoColor=white)](https://helm.sh/)
[![Docker](https://img.shields.io/badge/docker-required-2496ED?logo=docker&logoColor=white)](https://www.docker.com/)
[![Python](https://img.shields.io/badge/python-3.12-3776AB?logo=python&logoColor=white)](https://www.python.org/)
[![License](https://img.shields.io/badge/license-MIT-green)](./LICENSE)

[Overview](#overview) · [Architecture](#architecture) · [Quick Start](#quick-start) · [Step-by-Step Guide](./SOLUTION.md) · [Tech Stack](#tech-stack) · [What I Learned](#what-i-learned)

</div>

---

## Overview

This project demonstrates how to build a **production-style scheduled job** in Kubernetes — the kind of recurring task that traditionally lives in a Jenkins cron, but here is solved natively with `Kubernetes CronJob`, packaged as a `Helm Chart`, and orchestrated via `Terraform`.

The use case is intentionally realistic and DACH-relevant: every month, the cluster needs to **generate a Lohnabrechnung as PDF and send it via Gmail SMTP**. While the business logic is simplified, the surrounding infrastructure is the same pattern you would use for invoicing, report dispatch, batch ETL, or any scheduled workload in a real production environment.

The lab runs on a **self-managed kubeadm cluster** — no managed Kubernetes (EKS/GKE/AKS) is required — making it accessible for anyone with a Linux box or a few VMs.

### Why this exists

Most online tutorials show CronJob as a single YAML file applied with `kubectl apply -f`. That works in isolation but does not reflect how teams actually deploy workloads in 2026:

- Secrets do not belong in YAML committed to Git
- Configuration must be templatable across environments
- Infrastructure should be reproducible and auditable

This lab bridges that gap by combining three industry-standard tools (`Terraform` + `Helm` + `Kubernetes`) into one cohesive workflow that you could realistically pitch to a team.

## Architecture

<div align="center">

```
        ┌──────────────┐
        │  Terraform   │  ← orchestration layer
        └──────┬───────┘
               │
       ┌───────┴────────┐
       ▼                ▼
┌─────────────┐   ┌──────────────┐
│  K8s Secret │   │ Helm Release │
│ (SMTP creds)│   │   (Payroll)  │
└─────────────┘   └──────┬───────┘
                         │
                         ▼
               ┌──────────────────┐
               │  Kubernetes      │
               │  ┌────────────┐  │
               │  │  CronJob   │──┼─→ every 28th, 08:00
               │  │  + PVC     │  │   Europe/Berlin
               │  │  + SA      │  │
               │  └─────┬──────┘  │
               └────────┼─────────┘
                        ▼
                  ┌──────────┐       ┌─────────┐
                  │ Pod runs │──SMTP─→│  Gmail  │
                  │ Python   │       └─────────┘
                  └──────────┘
```

</div>

### Design decisions worth highlighting

| Decision | Why |
| :--- | :--- |
| **CronJob instead of Jenkins** | Cluster-native scheduling, no extra orchestrator dependency, declarative, monitorable via `kube_job_status_failed`. |
| **Secret separated from Helm** | Helm stores release values in etcd. Putting the SMTP password in `values.yaml` would persist it as plaintext alongside the release. Terraform creates the Secret as a standalone resource and Helm only references its name. |
| **`concurrencyPolicy: Forbid`** | Prevents two payroll jobs from running concurrently — for invoicing/payroll, a duplicate run means a duplicate email. |
| **`timeZone: Europe/Berlin`** | Without this, schedules run in UTC, which silently shifts the run time by 1–2 hours in DST. |
| **PVC for `/data`** | The PDF survives pod restarts and can be archived or fetched for audit. |
| **Non-root container** | The Dockerfile creates a `payroll` user with UID 1001 — minimal attack surface. |

## Tech Stack

| Layer | Technology | Purpose |
| :--- | :--- | :--- |
| **Container Runtime** | Docker | Build and ship the application image |
| **Orchestration** | Kubernetes (kubeadm) | Schedule and run the workload |
| **Package Manager** | Helm 3 | Template and version the Kubernetes manifests |
| **IaC** | Terraform 1.5+ | Manage namespace, secret, and helm release as code |
| **Application** | Python 3.12 + reportlab | Generate the PDF and send it via SMTP |
| **Mail Provider** | Gmail SMTP (App Password) | Deliver the email with the PDF attached |

## Quick Start

> A condensed version. The full step-by-step walkthrough is in [`SOLUTION.md`](./SOLUTION.md).

### Prerequisites

- A running `kubeadm` cluster with at least one Ready node
- A default `StorageClass` configured (`kubectl get sc`)
- `docker`, `kubectl`, `helm`, `terraform` installed locally
- A Gmail account with 2-Step Verification enabled

### 1. Build and push the image

```bash
cd app/
docker build -t <your-dockerhub-user>/lohnabrechnung-sender:1.0.0 .
docker push <your-dockerhub-user>/lohnabrechnung-sender:1.0.0
```

### 2. Generate a Gmail App Password

Visit https://myaccount.google.com/apppasswords and create a new app password. You will need this in step 3.

### 3. Configure Terraform

```bash
cd terraform/
cp terraform.tfvars.example terraform.tfvars
# Edit terraform.tfvars with your Gmail address, app password, and recipient
```

### 4. Deploy

```bash
terraform init
terraform plan
terraform apply
```

### 5. Trigger a job manually to verify

```bash
kubectl create job -n payroll \
  --from=cronjob/payroll-cronjob \
  test-run-$(date +%s)

kubectl logs -n payroll -l app.kubernetes.io/name=payroll --tail=50
```

You should see the PDF being generated and the mail being sent. Check your inbox.

### 6. Tear down when done

```bash
terraform destroy
```

## Repository Structure

```
lohnabrechnung-cronjob-lab/
├── app/                                    # Python application + Docker
│   ├── send_lohnabrechnung.py              # PDF generation + SMTP delivery
│   ├── requirements.txt                    # reportlab dependency
│   └── Dockerfile                          # slim image, non-root user
├── charts/payroll/                         # Helm chart
│   ├── Chart.yaml
│   ├── values.yaml                         # Default configuration
│   └── templates/
│       ├── cronjob.yaml                    # The scheduled job
│       ├── pvc.yaml                        # Persistent storage for /data
│       └── serviceaccount.yaml             # Pod identity
├── terraform/                              # Infrastructure as Code
│   ├── main.tf                             # Providers, namespace, secret, helm_release
│   ├── variables.tf                        # Input variables (with sensitive flag)
│   ├── outputs.tf                          # Useful next-step commands
│   ├── terraform.tfvars.example            # Template — copy to terraform.tfvars
│   └── terraform.tfvars                    # Real credentials (gitignored!)
├── banner.svg                              # Repo banner
├── SOLUTION.md                             # Step-by-step walkthrough (26 tasks)
├── README.md                               # This file
└── .gitignore                              # Protects state files and tfvars
```

## What I Learned

This lab was built end-to-end to deepen my hands-on understanding of:

- **Kubernetes CronJob internals** — schedule semantics, `concurrencyPolicy`, `backoffLimit`, `startingDeadlineSeconds`, the Feb-29-edge-case
- **Helm templating patterns** — `{{ if }}` guards, `toYaml` + `nindent`, value overrides via `--set` and Terraform's `yamlencode`
- **Terraform Kubernetes + Helm providers working together** — managing a Secret in one provider and consuming it in another, ordering with `depends_on`
- **Secret hygiene** — why `sensitive = true` matters for plan output, why values shouldn't live in `helm_release.values`, and the gap between "encoded" and "encrypted" in Kubernetes Secrets
- **Production patterns** — non-root containers, resource requests/limits, PVC for stateful artifacts, ServiceAccount-per-workload

## Roadmap / Next Steps

If you want to extend this lab into an even more realistic setup, the following are natural next steps:

- [ ] **Idempotency layer** — track sent timestamps in a small SQLite file on the PVC to prevent double-sends
- [ ] **Monitoring** — `kube-prometheus-stack` + a Grafana dashboard for `kube_job_status_failed`
- [ ] **Alerting** — Alertmanager rule that pages me if the job fails
- [ ] **External Secrets Operator** — replace the Terraform-managed Secret with AWS Secrets Manager + ESO
- [ ] **GitOps with ArgoCD** — bootstrap ArgoCD with Terraform, then let ArgoCD sync the Helm chart from this repo
- [ ] **CI/CD with GitHub Actions** — on push: build image → Trivy scan → push to Docker Hub → `terraform plan`

## Step-by-Step Guide

The full walkthrough — 26 individual tasks (LAP-1 through LAP-26), each with its own commands, configuration, and notes — is in [`SOLUTION.md`](./SOLUTION.md). It's written in the same Epic/Task format I use for all my hands-on labs, so you can follow along by typing each step yourself rather than copy-pasting blobs.

## License

[MIT](./LICENSE) — feel free to fork, adapt, and use as a starting point for your own scheduled-job projects.

## About

Built by **Ogi Erdag** — Kfz-Mechatroniker turned full-stack developer turned DevOps engineer in the making. Currently completing an intensive AWS & DevOps program at Clarusway and actively interviewing for DevOps Engineer roles in the DACH region.

🌐 [ogulcan-erdag.com](https://ogulcan-erdag.com)
💼 [LinkedIn](https://www.linkedin.com/in/ogulcanerdag) · [GitHub](https://github.com/OgulcanErdag)

> If you're hiring or want to discuss DevOps, Kubernetes, or career-change stories — feel free to reach out. Always happy to talk shop.
