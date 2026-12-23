"""Deterministic checks for citation-grounded LLM response claims.

This module evaluates structured, claim-level output. It does not call an LLM
or claim to prove semantic truth; see docs/llm-output-evaluation.md.
"""

from __future__ import annotations

import argparse
import json
import re
from decimal import Decimal, InvalidOperation
from pathlib import Path
from typing import Any, Mapping, Sequence


_STOP_WORDS = {
    "a", "an", "and", "are", "as", "at", "be", "been", "being", "by",
    "for", "from", "had", "has", "have", "in", "into", "is", "it", "its",
    "of", "on", "or", "our", "that", "the", "their", "them", "there",
    "these", "this", "those", "to", "was", "were", "will", "with",
}

_NUMBER_WORDS = {
    "zero": "0",
    "one": "1",
    "two": "2",
    "three": "3",
    "four": "4",
    "five": "5",
    "six": "6",
    "seven": "7",
    "eight": "8",
    "nine": "9",
    "ten": "10",
    "eleven": "11",
    "twelve": "12",
    "thirteen": "13",
    "fourteen": "14",
    "fifteen": "15",
    "sixteen": "16",
    "seventeen": "17",
    "eighteen": "18",
    "nineteen": "19",
    "twenty": "20",
}

_NUMBER_PATTERN = "|".join(
    sorted((r"\d+(?:\.\d+)?", *_NUMBER_WORDS.keys()), key=len, reverse=True)
)
_NUMERIC_FACT = re.compile(
    rf"\b(?P<value>{_NUMBER_PATTERN})\s+(?P<unit>[a-z][a-z-]*)\b",
    re.IGNORECASE,
)
_WORD = re.compile(r"[a-z]+", re.IGNORECASE)


def _content_tokens(text: str) -> set[str]:
    return {
        token.lower()
        for token in _WORD.findall(text)
        if token.lower() not in _STOP_WORDS
    }


def _canonical_number(raw: str) -> str:
    normalized = raw.lower()
    if normalized in _NUMBER_WORDS:
        return _NUMBER_WORDS[normalized]
    try:
        value = Decimal(raw)
    except InvalidOperation:
        return normalized
    return format(value.normalize(), "f")


def _canonical_unit(raw: str) -> str:
    unit = raw.lower()
    if unit.endswith("s") and not unit.endswith("ss"):
        return unit[:-1]
    return unit


def _numeric_facts(text: str) -> dict[str, set[str]]:
    facts: dict[str, set[str]] = {}
    for match in _NUMERIC_FACT.finditer(text):
        unit = _canonical_unit(match.group("unit"))
        facts.setdefault(unit, set()).add(_canonical_number(match.group("value")))
    return facts


def _require_text(value: Any, location: str) -> str:
    if not isinstance(value, str) or not value.strip():
        raise ValueError(f"{location} must be a non-empty string")
    return value.strip()


def _prepare_input(
    payload: Mapping[str, Any],
) -> tuple[dict[str, str], list[dict[str, Any]]]:
    raw_evidence = payload.get("evidence")
    raw_claims = payload.get("claims")
    if not isinstance(raw_evidence, list) or not raw_evidence:
        raise ValueError("evidence must be a non-empty list")
    if not isinstance(raw_claims, list) or not raw_claims:
        raise ValueError("claims must be a non-empty list")

    evidence: dict[str, str] = {}
    for index, item in enumerate(raw_evidence):
        if not isinstance(item, Mapping):
            raise ValueError(f"evidence[{index}] must be an object")
        evidence_id = _require_text(item.get("id"), f"evidence[{index}].id")
        evidence_text = _require_text(item.get("text"), f"evidence[{index}].text")
        if evidence_id in evidence:
            raise ValueError(f"duplicate evidence id: {evidence_id}")
        evidence[evidence_id] = evidence_text

    claims: list[dict[str, Any]] = []
    for index, item in enumerate(raw_claims):
        if not isinstance(item, Mapping):
            raise ValueError(f"claims[{index}] must be an object")
        claim_text = _require_text(item.get("text"), f"claims[{index}].text")
        citations = item.get("citations", [])
        if not isinstance(citations, list) or not all(
            isinstance(value, str) for value in citations
        ):
            raise ValueError(f"claims[{index}].citations must be a list of strings")
        claims.append({"text": claim_text, "citations": citations})

    return evidence, claims


def evaluate_response(
    payload: Mapping[str, Any],
    min_token_coverage: float = 0.5,
) -> dict[str, Any]:
    """Evaluate claim citations and simple evidence consistency checks.

    Verdicts are review signals, not semantic truth labels:
    supported, uncited, invalid_citation, conflicting_literal,
    unverified_literal, or insufficient_text_overlap.
    """
    if not 0.0 <= min_token_coverage <= 1.0:
        raise ValueError("min_token_coverage must be between 0 and 1")

    evidence, claims = _prepare_input(payload)
    results: list[dict[str, Any]] = []

    for index, claim in enumerate(claims):
        claim_text = claim["text"]
        citation_ids = list(dict.fromkeys(claim["citations"]))
        unknown_ids = [item for item in citation_ids if item not in evidence]

        result: dict[str, Any] = {
            "claim_index": index,
            "claim": claim_text,
            "citations": citation_ids,
            "verdict": "",
            "token_coverage": 0.0,
            "literal_checks": [],
            "flags": [],
        }

        if not citation_ids:
            result["verdict"] = "uncited"
            result["flags"] = ["no_citation"]
            results.append(result)
            continue

        if unknown_ids:
            result["verdict"] = "invalid_citation"
            result["flags"] = ["unknown_citation_id"]
            result["unknown_citations"] = unknown_ids
            results.append(result)
            continue

        cited_text = " ".join(evidence[item] for item in citation_ids)
        claim_tokens = _content_tokens(claim_text)
        evidence_tokens = _content_tokens(cited_text)
        coverage = (
            len(claim_tokens & evidence_tokens) / len(claim_tokens)
            if claim_tokens
            else 1.0
        )
        result["token_coverage"] = round(coverage, 4)

        claim_facts = _numeric_facts(claim_text)
        evidence_facts = _numeric_facts(cited_text)
        conflicting_units: list[str] = []
        unverified_units: list[str] = []

        for unit, claim_values in sorted(claim_facts.items()):
            evidence_values = evidence_facts.get(unit, set())
            matches = sorted(claim_values & evidence_values)
            check = {
                "unit": unit,
                "claim_values": sorted(claim_values),
                "evidence_values": sorted(evidence_values),
                "matching_values": matches,
            }
            if evidence_values and not matches:
                check["status"] = "conflict"
                conflicting_units.append(unit)
            elif not evidence_values:
                check["status"] = "not_found"
                unverified_units.append(unit)
            else:
                check["status"] = "matched"
            result["literal_checks"].append(check)

        if conflicting_units:
            result["verdict"] = "conflicting_literal"
            result["flags"].append("numeric_value_conflicts_with_cited_evidence")
        elif unverified_units:
            result["verdict"] = "unverified_literal"
            result["flags"].append("numeric_value_not_found_in_cited_evidence")
        elif coverage < min_token_coverage:
            result["verdict"] = "insufficient_text_overlap"
            result["flags"].append("low_lexical_overlap")
        else:
            result["verdict"] = "supported"

        results.append(result)

    supported = sum(item["verdict"] == "supported" for item in results)
    total = len(results)
    verdict_counts: dict[str, int] = {}
    for item in results:
        verdict = item["verdict"]
        verdict_counts[verdict] = verdict_counts.get(verdict, 0) + 1

    return {
        "schema_version": "1.0",
        "decision": "pass_to_human_review" if supported == total else "human_review_required",
        "metrics": {
            "claim_count": total,
            "supported_claim_count": supported,
            "flagged_claim_count": total - supported,
            "support_rate": round(supported / total, 4),
            "verdict_counts": verdict_counts,
        },
        "results": results,
        "interpretation": (
            "Heuristic evidence checks only. A supported verdict is not proof "
            "of factual correctness; flagged claims require review."
        ),
    }


def main(argv: Sequence[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Check claim-level response grounding against cited evidence."
    )
    parser.add_argument("input", type=Path, help="JSON file containing evidence and claims")
    parser.add_argument("--output", type=Path, help="Optional path for the JSON evaluation report")
    parser.add_argument(
        "--min-token-coverage",
        type=float,
        default=0.5,
        help="Minimum lexical coverage required after literal checks (default: 0.5)",
    )
    args = parser.parse_args(argv)

    payload = json.loads(args.input.read_text(encoding="utf-8"))
    report = evaluate_response(payload, min_token_coverage=args.min_token_coverage)
    rendered = json.dumps(report, indent=2, sort_keys=True) + "\n"

    if args.output:
        args.output.parent.mkdir(parents=True, exist_ok=True)
        args.output.write_text(rendered, encoding="utf-8")
    print(rendered, end="")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
