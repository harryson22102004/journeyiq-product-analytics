# Evidence-grounded LLM output checks

## Why this exists

A retrieval-augmented system can produce a fluent answer that changes a quantity, adds an unsupported claim, or cites a source that does not exist. This module adds a small, deterministic evaluation layer to JourneyIQ so those failure modes can be reproduced and inspected.

## What it evaluates

The evaluator accepts a structured response made of atomic claims. Each claim carries the IDs of the evidence chunks cited for it. It then:

1. Flags claims with no citations.
2. Flags citations whose IDs are absent from the supplied evidence set.
3. Compares explicit number-and-unit pairs in each claim with the cited evidence (for example, **12 weeks** versus **8 weeks**).
4. Calculates a transparent lexical-overlap diagnostic between the claim and its cited evidence.
5. Produces a JSON report with per-claim verdicts, literal checks, flags and an overall human-review decision.

Run the reproducible fixture:

```bash
python -m journeyiq.llm_eval examples/llm_hallucination_case.json
```

Write the report to disk:

```bash
python -m journeyiq.llm_eval examples/llm_hallucination_case.json --output artifacts/grounding-report.json
```

Run tests:

```bash
python -m unittest discover -s tests -p "test_llm_eval.py" -v
```

## Controlled failure case

The fixture deliberately supplies evidence stating that an intervention lasted **8 weeks**, while one generated-answer claim says **12 weeks**. It also includes a correct claim, an incorrect sample-size claim, and a claim without a citation. This is a synthetic test fixture; it is not presented as an output from a live model or a real clinical record.

The expected behavior is to flag the changed duration and sample size, accept the matching check-in claim as supported by the heuristic, and require human review for the response as a whole.

## Input contract

```json
{
  "evidence": [
    {"id": "source-1", "text": "The intervention lasted 8 weeks."}
  ],
  "claims": [
    {
      "text": "The intervention lasted 12 weeks.",
      "citations": ["source-1"]
    }
  ]
}
```

Claims should be atomic statements extracted by the upstream application. This module does not split arbitrary prose into claims and does not generate answers.

## Important limitations

- This is a deterministic first-pass evaluator, not an LLM judge and not a semantic entailment model.
- Lexical overlap can miss valid paraphrases and can over-score text that shares words without sharing meaning.
- Number-and-unit matching catches simple quantity changes but does not understand every date, range, table, negation, unit conversion or domain-specific expression.
- A **supported** verdict means only that the configured heuristics found no issue. It does not prove the claim is true.
- A **flagged** verdict is a request for review, not proof that the model hallucinated.
- The fixture is synthetic and the repository does not call a hosted or local LLM.

For high-stakes uses, add domain-specific checks, evaluate against a human-labelled dataset, measure precision and recall, and retain human review before acting on generated content.
