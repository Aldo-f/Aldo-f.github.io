---
title: "Automating Gmail Attachment Cleanup with a Self-Hosted FastAPI Webhook"
date: 2026-11-23
author: "Aldo"
tags: [gmail, self-hosting, fastapi, google-apps-script, k3s, home-lab, telegram, ai-agent-workflows]
categories: [Home Lab]
projects: [gleaner]
---

# Automating Gmail Attachment Cleanup with a Self-Hosted FastAPI Webhook

Gmail quietly becomes a black hole. Every forwarded invoice, every downloaded
dataset, every "here is the file we just discussed" — the attachment lands and
the message stays. A year in, the account is full of duplicates you opened
once and will never open again, and Google is nudging you to free up space.
Manually deleting attachments is miserable, and third-party cleaners either
cost money or ask for scary OAuth scopes.

The cleaner answer is to own the whole pipeline yourself. That is the idea
behind **Gleaner**, a multi-user Gmail attachment cleaner that runs on a
FastAPI server I host at home, and it is the one piece of this stack I have
the least trouble explaining to people. This post walks through the moving
parts, the way they fit together, and the tradeoffs that make it a better fit
than the cloud tools.

<!-- more -->

## Why self-host the cleanup at all

The cleanup job itself is boring: find large or duplicated attachments older
than N days, move them somewhere safe, and stop Gmail from holding them. What
makes it worthwhile to run your own copy is that the hard part — actually
talking to your mailbox safely and on a schedule — is a one-time job. After
that, the maintenance cost is a webhook you can curl, and the data never has
to leave your network.

The design goal was a lightweight service that is:

- **Self-contained.** One FastAPI app, one process, no background workers you
  have to babysit.
- **Multi-user.** Each account gets its own scope, so the same binary serves
  the whole household.
- **Alert-friendly.** It tells you what it did through the channels you
  already read, instead of waiting for you to notice.

## The moving parts

The pipeline has four pieces, and each one is deliberately small:

1. **Google Apps Script** — the Gmail-native side. It holds the refresh-token
   flow, lists the attachments that match the cleanup rules, and hands off the
   work. This is the part that has to live where Google expects it.
2. **The FastAPI webhook** — the brain. It receives the list of attachments to
   process, applies the dedupe and age rules, and reports back what it kept,
   what it moved, and what it deleted.
3. **k3s on the Pi 5** — the home. The service runs as a Deployment with a
   Traefik route, so it has a stable hostname and TLS just like everything
   else on the cluster.
4. **Telegram** — the eyes. A cron entry pings you on success and on failure,
   so a silently-broken cleanup does not get to quietly pile things back up.

The interesting bit is the split between 1 and 2. Apps Script is great at
being *the Gmail client* — it has the auth, the scopes, and the API calls
already wired up. It is much less great at being a server. So the pattern is
to let the script do its native job and then call the webhook to do the real
cleanup work where you can iterate, log, and monitor properly.

## Wiring Apps Script to the webhook

On the Apps Script side, the trigger fires on a schedule and calls one
function. That function reads the attachment list, filters it with the same
rules you would use by hand, and then hands the survivors to the service:

```javascript
function runCleanup() {
  const targets = collectAttachmentTargets();   // age + dedupe rules
  if (targets.length === 0) return;
  const res = UrlFetchApp.fetch(WEBHOOK_URL, {
    method: 'post',
    contentType: 'application/json',
    payload: JSON.stringify({
      user: USER_KEY,
      attachments: targets,
    }),
  });
  const report = JSON.parse(res.getContentText());
  logCleanupReport(report);
}
```

The webhook just answers with a JSON report — what moved, what stayed, what
failed — and the script logs it. No OAuth gymnastics inside the service, and no
secrets sitting in a cron email you will not read.

## The FastAPI endpoint

The endpoint is intentionally narrow: it takes a list of attachments for one
user, applies the rules, and returns a report. The surface area is small
enough to review in one sitting, which is exactly the point of this project.

```python
@app.post("/cleanup")
def cleanup(req: CleanupRequest) -> CleanupReport:
    user = users.get(req.user)
    kept, moved, failed = run_rules(user, req.attachments)
    return CleanupReport(kept=kept, moved=moved, failed=failed)
```

Because it is a plain HTTP endpoint, you can test the whole thing from a
terminal before the scheduled job ever runs:

```bash
curl -s localhost:8080/cleanup -H 'content-type: application/json' \
  -d '{"user":"aldof","attachments":[{"id":"…","bytes":52428800}]}'
```

## Running it on k3s with a Traefik route

The service runs as a Deployment on the Pi 5's k3s cluster, behind the same
Traefik that fronts everything else, so it gets a real hostname and TLS for
free. The route is declared once and never touched again. The only operational
habit worth keeping is: when an image tag changes, roll the Deployment — the
rest of the cluster does not care about the app.

## Alerts and the false-positive habit

A cron entry pings Telegram on success and on failure. The part that actually
saves time is not the success ping — it is the *failure* one. A cleanup that
silently stops running is the same as one you never scheduled, and the only
difference is that a broken alert tells you.

The other lesson from running it in the house: a threshold that is too eager
deletes attachments you still need, and a threshold that is too timid does
nothing. Start conservative (older and larger first), watch the reports for a
couple of cycles, and tighten as you get confident.

## What this gets you

- **One webhook you can curl.** The whole job is testable from a terminal,
  which is the difference between a service you trust and one you dread.
- **No third-party cleaner.** No new OAuth scopes, no external account that
  can see your mailbox, no recurring subscription.
- **Alerts in the channel you read.** A silent failure is the only real cost
  of this kind of automation, and a Telegram ping on error removes it.

The next step is the part I keep meaning to do: per-user schedules so each
account picks its own cadence, and a small UI to tune the rules without
editing config. For now, though, the boring version — a self-hosted cleaner
that runs on its own and tells you when it misbehaves — is doing the job.
