# ctdi-dispatch-self-managed

Self-hosted infrastructure assets for the CTDI dispatch spine — the pieces
you'd add if you're running everything yourself and don't want to depend on
managed third-party services for supporting infra (mail relay today; more
self-hosted components land here over time).

This repo deliberately does **not** include DNS/ad-blocking (Pi-hole +
Unbound). That's a separate concern — see the sibling repos below.

## Where this fits

CTDI's public repos split by scope, not by environment:

| Repo | Scope |
|---|---|
| [`ctdi-dispatch`](https://github.com/CorporateTravelDC/ctdi-dispatch) | Just the spine — the dispatch/API core, no infra. |
| `ctdi-dispatch-fullstack` *(planned rename of `corporatetravel-pi-fullstack`)* | Full stack: DNS/ad-blocking (Pi-hole + Unbound) **+** spine. |
| **`ctdi-dispatch-self-managed`** *(this repo)* | Spine **+** self-hosted management/infra (mail relay, etc.) — **no** DNS/Pi-hole/Unbound. For anyone who wants to self-host supporting services but run their own DNS/ad-blocking separately (or none at all). |

Each public repo has a matching `-internal` private counterpart with real
values; these public repos ship placeholder/example values only.

## Contents

### `mail-relay/`

A self-hosted outbound mail path: [ProtonMail Bridge](https://proton.me/mail/bridge)
as a local SMTP/IMAP relay (`protonbridge.container`, a Podman Quadlet), plus
a small FastAPI contact-form backend (`contact-api/`) that relays through it.

- `protonbridge.container` — Podman Quadlet. Point your outbound-mail sender
  at `127.0.0.1:1025` on the host (SMTP with STARTTLS; see the TLS note
  below). Host port 1025 maps to **container port 25** — the image's
  entrypoint runs a `socat` forwarder on :25 in front of Bridge, which only
  binds its own in-container loopback `127.0.0.1:1025` (so mapping to
  container :1025 does *not* work; the Quadlet's inline comments have the
  full story). First run needs an interactive login: `podman exec -it
  <container> /protonmail/entrypoint.sh init`.

  The host-side bind is loopback-only as a safe template default. That also
  means **other containers on the same host can't reach it** — a
  host-loopback bind isn't visible from another container's network
  namespace. If you need that (e.g. a containerized `contact-api` relaying
  through the Bridge), bind host-side to an address your topology can
  actually reach — deliberately, per the comments in the Quadlet.
- `contact-api/` — FastAPI service, POST `/api/contact` → SMTP via the Bridge,
  GET `/healthz`. Configure via `contact.env` (copy `contact.env.example`,
  fill in real values, **do not commit it**). Build with the included
  `Containerfile`, deploy with `contact-api.container`.

  **Note on TLS:** ProtonMail Bridge presents a self-signed certificate on
  its local SMTP port. A plain `smtplib.starttls()` with no custom
  `SSLContext` will fail cert verification against it — either pin/trust the
  Bridge's local cert or disable verification for this loopback-only
  connection, depending on your risk tolerance.

#### When you'd want this vs. Proton's own SMTP Submission

Proton offers a managed alternative to this entire setup:
[SMTP Submission](https://proton.me/support/smtp-submission) —
`smtp.protonmail.ch:587` (STARTTLS) with a generated token tied 1:1 to a
verified custom-domain FROM address. No local container, no Bridge, no
interactive init. If your use case is just outbound sending from
services/scripts on a custom domain and your plan includes the feature,
that's the simpler path. Self-host the Bridge instead when you want the
relay fully under your own control (this repo's whole premise), need IMAP
access too, or SMTP Submission isn't available on your plan.

## Permissions note

Quadlet `EnvironmentFile=` paths (like `/etc/corporatetraveldc/contact.env`)
are read by the *rootless* podman process running as your service user —
not root. Own the file as that user (e.g. `640`, `user:user`), not `600
root:root`, or the container will fail to start with a permission error.
