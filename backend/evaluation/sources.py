"""Where a run's findings come from. Every source ends in the production pipeline (`analyse`).

- rules-oracle: candidates built from the gold quotes (right quote and item, polarity only
  for exclusions, modality always "asserted"). Not a model: it measures what the
  deterministic rules do with perfect evidence, and needs no network.
- gemini / openai: the production adapter with keys from the environment (.env).
- stored: replays raw candidates saved by an earlier live run, so rule changes can be
  re-scored without new provider calls.
- api: sends the request to a deployed BriefReady backend (its keys, its rate limits).
"""

import json
import time
from collections.abc import Iterator
from dataclasses import dataclass
from pathlib import Path

import httpx

from app.core.config import ProviderName, get_settings
from app.domain.checklist import ITEM_BY_ID
from app.providers.base import ProviderError
from app.providers.registry import build_provider
from app.schemas.candidates import Candidate, CandidateExtraction
from app.schemas.findings import Finding
from app.services.pipeline import analyse
from app.services.vague import scan
from evaluation.gold import GoldCase


@dataclass
class CaseRun:
    case_id: str
    findings: list[Finding]
    latency_ms: float | None = None
    error: str | None = None
    raw: dict[str, object] | None = None  # candidate extraction, kept only in local results


def oracle_candidates(case: GoldCase) -> CandidateExtraction:
    cands = []
    for r in case.requirements:
        item = r.item_ids[0]
        cands.append(
            Candidate(
                field_id=ITEM_BY_ID[item].field_id,
                item_id=item,
                text=r.quote,
                source_quote=r.quote,
                reason="gold quote",
                vague_terms=[f.term for f in scan(r.quote)],
                polarity="excluded"
                if r.status == "exclusion" or "negative" in r.tags
                else "included",
                modality="asserted",
            )
        )
    return CandidateExtraction(candidates=cands)


def run_oracle(cases: list[GoldCase]) -> Iterator[CaseRun]:
    for case in cases:
        result = analyse(case.text, oracle_candidates(case), "rules-oracle", mode="sample")
        yield CaseRun(case.id, result.findings)


def run_provider(cases: list[GoldCase], name: ProviderName) -> Iterator[CaseRun]:
    provider = build_provider(name, get_settings())
    for case in cases:
        start = time.perf_counter()
        try:
            extraction = provider.extract_candidates(case.text)
        except ProviderError as exc:
            yield CaseRun(case.id, [], error=exc.code)
            continue
        ms = (time.perf_counter() - start) * 1000
        result = analyse(case.text, extraction, name)
        yield CaseRun(case.id, result.findings, ms, raw=extraction.model_dump(mode="json"))


def run_stored(cases: list[GoldCase], raw_file: Path) -> Iterator[CaseRun]:
    saved = {}
    for line in raw_file.read_text(encoding="utf-8").splitlines():
        row = json.loads(line)
        saved[row["case_id"]] = row
    for case in cases:
        row = saved.get(case.id)
        if row is None or row.get("raw") is None:
            yield CaseRun(case.id, [], error=(row or {}).get("error") or "not_in_stored_run")
            continue
        if "findings" in row["raw"]:
            # Saved from --source api: rebuild the provider's candidates from the findings it
            # produced, then re-derive them with the current rules (no provider call).
            extraction = candidates_from_findings(row["raw"]["findings"])
        else:
            extraction = CandidateExtraction.model_validate(row["raw"])
        result = analyse(case.text, extraction, "stored", mode="sample")
        yield CaseRun(case.id, result.findings, row.get("latency_ms"), raw=row["raw"])


def candidates_from_findings(rows: list[dict[str, object]]) -> CandidateExtraction:
    """Candidate fields survive in findings whose id starts with "f" (see services/ledger)."""
    cands = [
        Candidate.model_validate(
            {
                "field_id": f["field_id"],
                "item_id": f["item_id"],
                "text": f["text"],
                "source_quote": f.get("source_quote") or "",
                "reason": "replayed",
                "vague_terms": f.get("vague_terms") or [],
                "polarity": f.get("polarity") or "unknown",
                "modality": f.get("modality") or "asserted",
            }
        )
        for f in rows
        if str(f["id"]).startswith("f")
    ]
    return CandidateExtraction(candidates=cands)


def run_api(cases: list[GoldCase], base_url: str, name: str, delay_s: float) -> Iterator[CaseRun]:
    with httpx.Client(base_url=base_url.rstrip("/"), timeout=120) as client:
        for n, case in enumerate(cases):
            if n:
                time.sleep(delay_s)  # stay inside the deployment's per-minute rate limit
            start = time.perf_counter()
            r = client.post("/api/v1/analyse", json={"request_text": case.text, "provider": name})
            ms = (time.perf_counter() - start) * 1000
            if r.status_code != 200:
                code = (r.json().get("error") or {}).get("code", str(r.status_code))
                yield CaseRun(case.id, [], error=code)
                continue
            body = r.json()
            findings = [Finding.model_validate(f) for f in body["findings"]]
            # The API returns findings, not raw candidates; keep them so the run can be
            # re-scored offline (`--source stored`) without new provider calls.
            yield CaseRun(case.id, findings, ms, raw={"findings": body["findings"]})
