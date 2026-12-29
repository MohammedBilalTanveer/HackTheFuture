"""Apply only the Scope Delta proposals the user explicitly accepted.

The proposal list comes back from the browser and is treated as untrusted. The server keeps
only reply findings whose signed provenance is intact, recomputes the proposals from the
verified workspace, and applies its own copy of each accepted proposal. A submitted proposal
whose label, item, targets or alternatives differ from the recomputed one is refused.
"""

from collections.abc import Collection

from app.core.config import MAX_REPLIES
from app.core.errors import AppError
from app.schemas.api import ChangeProposal
from app.schemas.findings import REPLY_ID, Document, Finding, WorkspaceState
from app.services import provenance
from app.services.evidence import span_matches
from app.services.integrity import verify
from app.services.scope_delta import has_removal_wording, propose_changes

_SUPERSEDING = ("modified", "possible_conflict")


def _invalid(message: str) -> AppError:
    return AppError(422, "invalid_change", message)


def _retire(f: Finding, note: str) -> Finding:
    return f.model_copy(update={"review_state": "rejected", "note": note})


def _is_intact(f: Finding, reply: Document) -> bool:
    """A reply finding exactly as /compare signed it, with a verified span in this reply."""
    return (
        f.document_id == reply.id
        and f.source_type == "client"
        and f.evidence_verified
        and provenance.check(f, reply.text) == "valid"
        and span_matches(reply.text, f.source_quote, f.start_offset, f.end_offset)
    )


def _fingerprint(p: ChangeProposal) -> tuple[object, ...]:
    new_id = p.new_finding.id if p.new_finding else None
    return (p.label, p.item_id, p.actionable, new_id, p.old_finding_ids, sorted(p.alternatives))


def _server_proposals(
    state: WorkspaceState, reply: Document, submitted: list[ChangeProposal]
) -> dict[str, ChangeProposal]:
    reply_findings = [
        p.new_finding for p in submitted if p.new_finding and _is_intact(p.new_finding, reply)
    ]
    return {p.id: p for p in propose_changes(verify(state), reply, reply_findings)}


def _check_accepted(
    accepted: list[str],
    submitted: dict[str, ChangeProposal],
    server: dict[str, ChangeProposal],
    reply: Document,
) -> None:
    if len(set(accepted)) != len(accepted):
        raise _invalid("A change was accepted more than once.")
    for pid in accepted:
        sent = submitted.get(pid)
        if sent is None:
            raise _invalid("An accepted change is not part of this comparison.")
        if sent.new_finding is not None and not _is_intact(sent.new_finding, reply):
            raise _invalid("A proposed change has unverifiable evidence.")
        mine = server.get(pid)
        if mine is None or _fingerprint(mine) != _fingerprint(sent):
            raise AppError(
                409,
                "stale_proposal",
                "A change no longer matches the workspace. Compare the reply again.",
            )


def _retirements(
    p: ChangeProposal, new: Finding, reply: Document, choice: str | None
) -> tuple[list[str], str]:
    """Existing findings one accepted change retires, and the note recorded on them."""
    targets = list(p.old_finding_ids)
    if p.label == "ambiguous_mapping":
        if choice is not None and choice not in p.alternatives:
            raise _invalid("The chosen item is not one of the offered matches.")
        targets = [choice] if choice else []
    if p.label == "explicit_removal":
        if not has_removal_wording(reply, new):
            raise _invalid("Removal needs explicit client wording.")
        return targets, "Removed by the client (accepted by you)."
    if p.label in _SUPERSEDING or (p.label == "ambiguous_mapping" and targets):
        return targets, f"Replaced by a statement in {reply.label}."
    return [], ""


def apply_changes(
    state: WorkspaceState,
    reply: Document,
    proposals: list[ChangeProposal],
    accepted_ids: Collection[str],
    choices: dict[str, str | None],
) -> WorkspaceState:
    if not REPLY_ID.fullmatch(reply.id) or any(d.id == reply.id for d in state.replies):
        raise _invalid("This reply is not a new client reply for this workspace.")
    if len(state.replies) >= MAX_REPLIES:
        raise AppError(400, "too_many_replies", f"At most {MAX_REPLIES} replies per session.")
    submitted = {p.id: p for p in proposals}
    if len(submitted) != len(proposals):
        raise _invalid("Duplicate change ids.")
    accepted = list(accepted_ids)
    server = _server_proposals(state, reply, proposals)
    _check_accepted(accepted, submitted, server, reply)
    by_id = {f.id: f for f in state.findings}
    added: list[Finding] = []
    for pid in accepted:
        p = server[pid]  # the server's copy, never the browser's
        if not p.actionable or p.new_finding is None:
            continue  # unchanged/omitted proposals never change anything
        new = p.new_finding
        targets, note = _retirements(p, new, reply, choices.get(pid))
        for fid in targets:
            if fid in by_id and by_id[fid].active:
                by_id[fid] = _retire(by_id[fid], note)
        if new.id in by_id or any(a.id == new.id for a in added):
            raise _invalid("Duplicate finding id in change set.")
        added.append(new.model_copy(update={"review_state": "accepted"}))
    findings = [by_id[f.id] for f in state.findings] + added
    return state.model_copy(update={"replies": [*state.replies, reply], "findings": findings})
