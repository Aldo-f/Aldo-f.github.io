---
title: Gleaner — From Google Apps Script to Self-Hosted FastAPI on k3s
date: 2026-11-23
author: Aldo
tags: [fastapi, k3s, helm, google-apps-script, gmail-api, migration]
---

You've been running **Gleaner**, a multi-user Gmail attachment cleaner, as a Google Apps Script with clasp that dumps files to Google Drive. Now you're migrating to a **self-hosted FastAPI webhook server** on your Pi 5 k3s cluster (`Helm chart gleaner-webhook`, domain `gleaner.aldof.duckdns.org`, Longhorn storage). This post is the complete migration playbook: why you left Apps Script (6-min execution limit, 30 MB payload cap, Drive storage quota, opaque debugging), how the Helm chart handles secrets via `secretRef envFrom`, local-path PVC for temp files, `tmp` emptyDir for `/tmp` isolation, and the Telegram webhook that replaces the Drive polling loop.

<!-- more -->

# Gleaner — From Google Apps Script to Self-Hosted FastAPI on k3s

Most AI agent demos stop at a chat window. Nocturna goes further — it's a full kanban control center that spawns Hermes subagents, runs scheduled tasks via cron, delegates work to peer agents, and manages it all through a real-time board UI. This post walks through the actual integration architecture, with code from the Gleaner repo.

## The Apps Script Ceiling

When generative AI can spit out hundreds of lines of syntactically-correct code in seconds, the cost of writing disappears but the cost of understanding, verifying, and maintaining stays high. If we keep treating that code as a permanent asset, we inherit the same legacy problems: fragile refactors, technical debt, and endless merge wars. The Phoenix Architecture proposes a different invariant: *the implementation is disposable; the contract and its verification are permanent*.

### The problem we're solving

Gmail Apps Script has hard limits that make it unsuitable for production automation:
- **6-minute execution limit** — long-running attachment processing gets killed
- **30 MB base64 payload limit** (+33% overhead) — large attachments fail
- **Google Drive quota** — constant risk of hitting storage limits
- **PropertiesService continuation state fragility** — state resets on timeout
- **No real observability** — debugging is opaque, logs are limited

## Architecture Shift: Push > Pull

Gmail push notifications (watch API) → FastAPI webhook → background worker → Longhorn PVC → Telegram confirmation — no more cron polling Drive. This eliminates the single point of failure (Drive polling) and makes the system more responsive.

## Helm Chart Anatomy

The `08-infra-k3s/helm-charts/charts/gleaner-webhook/` chart handles:
- `secretRef envFrom` for Gmail OAuth + Telegram bot token
- `local-path` PVC (10 Gi) for attachment staging
- `emptyDir` for `/tmp` isolation
- `livenessProbe` on `/health`, `readinessProbe` on `/ready`
- Pinned image `ghcr.io/aldo-f/gleaner-webhook:v0.1.0`

## Cert-manager Integration

Add `gleaner.aldof.duckdns.org` to shared `Certificate/aldof-domains` SAN list, `IngressRoute` references `tls.secretName: gleaner-webhook-tls` — zero per-service TLS config.

## Google Apps Script → FastAPI Migration Patterns

- `clasp` for local GAS development
- `webhook` endpoint replacing `doPost`
- `PropertiesService` → Redis/DB for continuation state
- `DriveApp` → Longhorn PVC + structured metadata
- error handling with structured logs (JSON) vs `console.log`

## Operations Runbook

Rotate Gmail OAuth token via `llm-infra-sync` CLI → GitHub secret → ArgoCD sync → zero-downtime rollout, `kubectl exec` into pod for live debugging, `health-check.py` cron verifies webhook HTTPS + Telegram delivery post-reboot

## Target Audience

Google Workspace developers hitting Apps Script limits, self-hosters moving Gmail automation to own infra, platform engineers running FastAPI on k3s with cert-manager + Longhorn, anyone building webhook receivers for Google push notifications.

## Estimated Effort: Low

- **Existing material**: `gleaner-webhook` Helm chart (committed Nov 18), `08-infra-k3s/helm-charts/charts/gleaner-webhook/` with deployment/ingressroute/values, `freellmapi-key-rotation` skill pattern applies to Gmail OAuth rotation, `k3s-cert-manager-tls` skill for TLS, `health-check.py` concept in memory, recent Hermes plans for Gleaner migration
- **New writing**: Narrative framing, `clasp` → FastAPI code diff walkthrough, `secretRef envFrom` pattern annotated, webhook payload schema, "add a new Gmail user" checklist

## Tags

`fastapi`, `k3s`, `helm`, `google-apps-script`, `clasp`, `gmail-api`, `webhook`, `cert-manager`, `longhorn`, `self-hosting`, `home-lab`, `migration`, `telegram-bot`

## See also

<!-- more -->

- [ ] [2026-09-28-goodbye-docker-traefik-hello-k3s.md](https://github.com/aldo-f/dev/06-apps-aldo-f-github-io/docs/en/blog/posts/2026-09-28-goodbye-docker-traefik-hello-k3s.md) — k3s Traefik docker recovery
- [ ] [welcome-to-the-blog.md](https://github.com/aldo-f/dev/06-apps-aldo-f-github-io/docs/en/blog/posts/welcome-to-the-blog.md) — site launch overview

## Next Steps

- [ ] Write the narrative framing and `clasp` → FastAPI code diff walkthrough
- [ ] Annotate `secretRef envFrom` pattern and webhook payload schema
- [ ] Draft the "add a new Gmail user" checklist
- [ ] Commit draft and open PR
- [ ] Verify Helm chart deploys cleanly (`helm template`, `kubectl apply --dry-run`)
- [ ] Wire up Telegram webhook replacement for Drive polling loop
- [ ] Set up `health-check.py` cron job + Telegram alert delivery
