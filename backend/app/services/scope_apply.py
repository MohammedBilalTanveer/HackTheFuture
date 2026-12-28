"""Apply only the Scope Delta proposals the user explicitly accepted.

Proposals come back from the browser, so every rule is re-checked here: new evidence must
verify against the reply, and removals still need explicit removal wording.
"""

from app.core.config import MAX_REPLIES
from app.core.errors import AppError
from app.schemas.api import ChangeProposal
from app.schemas.findings import Document, Finding, WorkspaceState
from app.services.evidence import span_matches
from app.services.scope_delta import has_removal_wording

_SUPERSEDING = ("modified", "possible_conflict")


def _retire(f: Finding, note: str) -> Finding:
    return f.model_copy(update={"review_state": "rejected", "note": note})


def apply_changes(
    state: WorkspaceState,
    reply: Document,
    proposals: list[ChangeProposal],
    accepted_ids: set[str],
    choices: dict[str, str | None],
) -> WorkspaceState:
    replies = [d for d in state.replies if d.id != reply.id]
    if len(replies) >= MAX_REPLIES:
        raise AppError(400, "too_many_replies", f"At most {MAX_REPLIES} replies per session.")
    by_id = {f.id: f for f in state.findings}
    added: list[Finding] = []
    for p in proposals:
        if p.id not in accepted_ids or not p.actionable or p.new_finding is None:
            continue  # unchanged/omitted/rejected proposals never change anything
        new = p.new_finding
        if new.document_id != reply.id or not span_matches(
            reply.text, new.source_quote, new.start_offset, new.end_offset
        ):
            raise AppError(422, "invalid_change", "A proposed change has unverifiable evidence.")
        targets = list(p.old_finding_ids)
        if p.label == "ambiguous_mapping":
            choice = choices.get(p.id)
            targets = [choice] if choice in p.alternatives else []
        if p.label == "explicit_removal":
            if not has_removal_wording(reply, new):
                raise AppError(422, "invalid_change", "Removal needs explicit client wording.")
            for fid in targets:
                if fid in by_id:
                    by_id[fid] = _retire(by_id[fid], "Removed by the client (accepted by you).")
        elif p.label in _SUPERSEDING or (p.label == "ambiguous_mapping" and targets):
            for fid in targets:
                if fid in by_id:
                    by_id[fid] = _retire(by_id[fid], f"Replaced by a statement in {reply.label}.")
        if new.id in by_id or any(a.id == new.id for a in added):
            raise AppError(422, "invalid_change", "Duplicate finding id in change set.")
        added.append(new.model_copy(update={"review_state": "accepted", "source_type": "client"}))
    findings = [by_id[f.id] for f in state.findings] + added
    return state.model_copy(update={"replies": [*replies, reply], "findings": findings})
