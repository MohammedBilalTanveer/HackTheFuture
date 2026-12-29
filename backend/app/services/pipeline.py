"""Analysis pipeline: candidates → verified findings → derived outputs.

`derive` is fully deterministic and is reused by /recalculate and Scope Delta apply, so
review actions never need another AI call.
"""

import uuid

from app.domain.profiles import Profile, get_profile
from app.schemas.api import AnalysisResponse
from app.schemas.candidates import CandidateExtraction
from app.schemas.findings import ORIGINAL_DOC, WorkspaceState
from app.schemas.intel import ProfileInfo
from app.services.brief import build_brief, build_checklist
from app.services.conflicts import mark_conflicts
from app.services.coverage import uncovered_spans
from app.services.integrity import missing_findings, verify
from app.services.ledger import build_findings, rule_findings
from app.services.questions import answered_questions, build_questions
from app.services.readiness import build_readiness, estimate_blockers
from app.services.request_check import check_request
from app.services.ripple import build_ripple, impact_by_item, link_questions
from app.services.risks import build_risks
from app.services.vague import scan


def new_request_id() -> str:
    return uuid.uuid4().hex[:16]


def initial_state(
    text: str, extraction: CandidateExtraction, provider: str, mode: str
) -> WorkspaceState:
    findings = build_findings(text, ORIGINAL_DOC, extraction.candidates, id_prefix="f")
    findings += rule_findings(text, findings)
    return WorkspaceState.model_validate(
        {
            "original_text": text,
            "findings": findings,
            "provider": provider,
            "mode": mode,
        }
    )


def derive(state: WorkspaceState, request_id: str, rejected: int = 0) -> AnalysisResponse:
    findings = mark_conflicts(verify(state), state)
    na: dict[str, str] = {
        k: v for k, v in state.na_fields.items() if k in ("design", "responsibilities")
    }
    stored = state.model_copy(update={"findings": findings, "na_fields": na})
    all_findings = findings + missing_findings(findings)
    readiness = build_readiness(all_findings, na)
    answered = set(state.answered_question_ids)
    profile = get_profile(state.profile_id)
    blockers = estimate_blockers(readiness)
    ripple = build_ripple(all_findings, readiness, blockers, profile)
    impact = impact_by_item(ripple)
    questions = build_questions(all_findings, readiness, answered, impact)
    ripple = link_questions(ripple, {i: q.id for q in reversed(questions) for i in q.item_ids})
    return AnalysisResponse(
        request_id=request_id,
        mode=state.mode,
        provider=state.provider,
        original_text=state.original_text,
        state=stored,
        findings=all_findings,
        not_yet_classified=uncovered_spans(
            state.original_text, findings, set(state.dismissed_span_ids)
        ),
        vague_flags=scan(state.original_text),
        checklist=build_checklist(all_findings, readiness),
        brief=build_brief(all_findings, readiness),
        questions=questions,
        answered_questions=answered_questions(all_findings, readiness, answered, impact),
        readiness=readiness,
        estimate_blockers=blockers,
        ripple=ripple,
        risks=build_risks(all_findings, ripple),
        profile=profile_info(profile),
        rejected_candidates=rejected,
        notices=check_request(state.original_text),
    )


def profile_info(profile: Profile) -> ProfileInfo:
    return ProfileInfo(
        id=profile.id,
        label=profile.label,
        description=profile.description,
        checklist_version=profile.checklist_version,
        ripple_version=profile.ripple_version,
    )


def analyse(
    text: str, extraction: CandidateExtraction, provider: str, mode: str = "live"
) -> AnalysisResponse:
    state = initial_state(text, extraction, provider, mode)
    unverified = sum(1 for f in state.findings if not f.evidence_verified)
    return derive(state, new_request_id(), rejected=unverified)
