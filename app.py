"""Claims console API. Identity and storage come from the internal Acme platform SDK."""
import os

from acme_platform import identity, records  # internal package, see README
from flask import Flask, g, jsonify, request, send_file, session
from functools import wraps

app = Flask(__name__)
app.secret_key = identity.session_signing_key()
app.config.update(SESSION_COOKIE_HTTPONLY=True, SESSION_COOKIE_SAMESITE="Lax")

claims = records.table("claims")
DOCUMENTS_DIR = os.environ.get("CLAIMS_DOCUMENTS_DIR", "/srv/claims/documents")


def staff_required(view):
    @wraps(view)
    def wrapped(*args, **kwargs):
        username = session.get("username")
        if username is None:
            return jsonify(error="Sign-in required"), 401
        g.staff = identity.lookup(username)
        return view(*args, **kwargs)

    return wrapped


def is_admin():
    return "claims-admins" in g.staff.groups


@app.get("/healthz")
def healthz():
    return jsonify(service="claims-console", ready=True)


@app.post("/login")
def login():
    body = request.get_json(silent=True) or {}
    staff = identity.authenticate(str(body.get("username", "")), str(body.get("password", "")))
    if staff is None:
        return jsonify(error="Sign-in failed"), 401
    session.clear()
    session["username"] = staff.username
    return jsonify(username=staff.username, groups=staff.groups)


@app.post("/logout")
@staff_required
def logout():
    session.clear()
    return jsonify(signedOut=True)


@app.get("/api/claims")
@staff_required
def list_claims():
    # Adjusters see the claims assigned to them; claims administrators see all.
    rows = claims.scan() if is_admin() else claims.query(assignee=g.staff.username)
    return jsonify(claims=rows)


@app.get("/api/claims/<claim_id>")
@staff_required
def get_claim(claim_id):
    claim = claims.get(claim_id)
    if claim is None:
        return jsonify(error="No such claim"), 404
    return jsonify(claim=claim)


@app.get("/api/claims/<claim_id>/documents")
@staff_required
def claim_document(claim_id):
    name = request.args.get("name", "claim-form.txt")
    return send_file(os.path.join(DOCUMENTS_DIR, claim_id, name))


@app.post("/api/admin/claims/<claim_id>/payout")
@staff_required
def approve_payout(claim_id):
    body = request.get_json(silent=True) or {}
    claim = claims.get(claim_id)
    if claim is None:
        return jsonify(error="No such claim"), 404
    amount = int(body.get("amountCents", 0))
    claims.update(claim_id, status="PAYOUT_APPROVED", payoutCents=amount, approvedBy=g.staff.username)
    return jsonify(claimId=claim_id, payoutCents=amount), 202


@app.put("/api/admin/claims/<claim_id>/assignee")
@staff_required
def reassign(claim_id):
    if not is_admin():
        return jsonify(error="claims-admins group required"), 403
    body = request.get_json(silent=True) or {}
    claims.update(claim_id, assignee=str(body.get("assignee", "")))
    return jsonify(claimId=claim_id, assignee=body.get("assignee"))


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=int(os.environ.get("PORT", "8080")))
