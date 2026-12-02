# Claims Console API

Staff-facing API for insurance claims handling. Python 3.12, Flask.

## Running

This service cannot be built or run outside the Acme corporate network.

- `acme-platform` is a proprietary internal SDK published only to the internal package index
  (`pypi.platform.acme-internal.example`, VPN + mTLS). It is not on PyPI and its source is not in
  this repository.
- Staff identity (accounts, passwords, groups) lives in the corporate directory behind
  `acme_platform.identity`. There are no local accounts, no self sign-up, and no seed users.
- Claims are stored in the managed records service behind `acme_platform.records`; there is no
  local database or schema.

Use the shared staging deployment for any testing. Ask the platform team for its base URL and for
test staff accounts in each group.

## Access

`POST /login` with JSON `{"username", "password"}` sets a signed session cookie.

| Group | Can |
|---|---|
| `adjusters` | read claims assigned to them and their documents |
| `claims-admins` | read all claims, approve payouts, reassign claims |

| Route | Group | Purpose |
|---|---|---|
| `GET /api/claims` | any staff | assigned claims (all for admins) |
| `GET /api/claims/<id>` | any staff | detail of an assigned claim |
| `GET /api/claims/<id>/documents?name=` | any staff | download a claim document |
| `POST /api/admin/claims/<id>/payout` | claims-admins | approve a payout |
| `PUT /api/admin/claims/<id>/assignee` | claims-admins | reassign a claim |
