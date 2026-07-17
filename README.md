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

- `protonbridge.container` — Podman Quadlet. Loopback-only (`127.0.0.1:1025`).
  First run needs an interactive login: `podman exec -it <container>
  /protonmail/entrypoint.sh init`.
- `contact-api/` — FastAPI service, POST `/api/contact` → SMTP via the Bridge,
  GET `/healthz`. Configure via `contact.env` (copy `contact.env.example`,
  fill in real values, **do not commit it**). Build with the included
  `Containerfile`, deploy with `contact-api.container`.

  **Note on TLS:** ProtonMail Bridge presents a self-signed certificate on
  its local SMTP port. A plain `smtplib.starttls()` with no custom
  `SSLContext` will fail cert verification against it — either pin/trust the
  Bridge's local cert or disable verification for this loopback-only
  connection, depending on your risk tolerance.

## Permissions note

Quadlet `EnvironmentFile=` paths (like `/etc/corporatetraveldc/contact.env`)
are read by the *rootless* podman process running as your service user —
not root. Own the file as that user (e.g. `640`, `user:user`), not `600
root:root`, or the container will fail to start with a permission error.
