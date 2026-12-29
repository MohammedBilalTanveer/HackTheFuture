"""Server-signed evidence provenance for client-held findings.

The workspace lives in the browser, so a quote that happens to match the text does not prove
the server created the finding. Each server-created client finding carries an opaque token:

    v1.<core MAC>.<text MAC>

- The core MAC binds the immutable provenance: id, source type, document id and a digest of
  that document's exact text, field/item, server-derived status, reason and evidence flag, the
  quote and its offsets, polarity, modality and vague terms.
- The text MAC binds the statement text to the core. Only the text may change (a user edit);
  the edit is then re-checked against the signed quote instead of being trusted.

Review state, notes, answered questions and dismissed spans are deliberately not signed: the
user changes them freely without invalidating anything.
"""

import base64
import hashlib
import hmac
import json
import logging
import secrets
from typing import Literal

from app.schemas.findings import Finding

logger = logging.getLogger("briefready.provenance")

_VERSION = "v1"
_key: bytes = secrets.token_bytes(32)  # replaced by configure() when a secret is set
_ephemeral = True

Check = Literal["valid", "text_changed", "invalid"]


def configure(secret: str | None) -> None:
    """Use the deployment's signing secret; otherwise keep a random per-process key."""
    global _key, _ephemeral
    if secret:
        _key, _ephemeral = hashlib.sha256(secret.encode()).digest(), False
    elif _ephemeral:
        logger.warning(
            "WORKSPACE_SIGNING_SECRET is not set: using a random per-process key. Workspaces "
            "will need re-analysis after a restart; set the secret in production."
        )


def document_digest(document: str) -> str:
    return hashlib.sha256(document.encode()).hexdigest()


def _core_payload(f: Finding, document: str) -> bytes:
    payload = {
        "v": _VERSION,
        "id": f.id,
        "source_type": f.source_type,
        "document_id": f.document_id,
        "document": document_digest(document),
        "field_id": f.field_id,
        "item_id": f.item_id,
        "status": f.status,
        "reason": f.reason,
        "evidence_verified": f.evidence_verified,
        "source_quote": f.source_quote,
        "start_offset": f.start_offset,
        "end_offset": f.end_offset,
        "polarity": f.polarity,
        "modality": f.modality,
        "vague_terms": f.vague_terms,
    }
    return json.dumps(payload, sort_keys=True, separators=(",", ":")).encode()


def _mac(*parts: bytes) -> str:
    digest = hmac.new(_key, b"\x1f".join(parts), hashlib.sha256).digest()
    return base64.urlsafe_b64encode(digest).rstrip(b"=").decode()


def _token_parts(f: Finding, document: str) -> tuple[str, str]:
    core = _mac(b"core", _core_payload(f, document))
    text = _mac(b"text", core.encode(), f.text.encode())
    return core, text


def seal(f: Finding, document: str) -> Finding:
    """Return a copy of a server-created client finding carrying its provenance token."""
    core, text = _token_parts(f, document)
    return f.model_copy(update={"provenance": f"{_VERSION}.{core}.{text}"})


def check(f: Finding, document: str | None) -> Check:
    """valid: untouched; text_changed: only the text differs; invalid: anything else."""
    if document is None or not f.provenance:
        return "invalid"
    parts = f.provenance.split(".")
    # Tokens are client-supplied: compare bytes, because compare_digest raises on non-ASCII str.
    if len(parts) != 3 or parts[0] != _VERSION or not f.provenance.isascii():
        return "invalid"
    core, text = _token_parts(f, document)
    if not hmac.compare_digest(parts[1].encode(), core.encode()):
        return "invalid"
    return "valid" if hmac.compare_digest(parts[2].encode(), text.encode()) else "text_changed"
