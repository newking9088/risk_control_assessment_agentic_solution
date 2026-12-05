# ADR 003 — Deterministic scoring around LLM labels

**Status:** Accepted

## Context

Risk ratings (inherent, control effectiveness, residual) end up in a record that reviewers and auditors challenge. An LLM can read evidence and judge qualitative factors well, but asking it to emit the final rating makes results hard to reproduce and explain.

## Decision

The LLM chooses only from **closed label sets** (for example likelihood, five impact dimensions, design and operating effectiveness). **Code** derives the ratings:

- Overall impact = the highest of the five impact dimensions.
- Inherent rating = lookup of likelihood × overall impact.
- Per-risk control effectiveness = the worst control score mapped to the risk.
- Residual rating = lookup of inherent rating × control effectiveness (no LLM call).

Labels returned by the model are normalized against the allowed list; anything unrecognized falls back to a default.

## Rationale

- **Reproducible:** the same labels always yield the same rating.
- **Explainable:** a reviewer can follow label → matrix → rating, and challenge the label, not a black-box number.
- **Robust:** a hallucinated or misspelled label cannot corrupt a rating.
- **Testable:** matrices and aggregation are pure functions with unit tests and no model dependency.

## Trade-offs

- Matrices encode one methodology; a different methodology means changing code (or moving matrices to configuration).
- "Worst control wins" is conservative and may understate layered controls.

## Alternatives considered

**LLM emits the final rating:** simplest prompt, but not reproducible and hard to defend.
**Numeric LLM scores averaged in code:** false precision from a model that is not calibrated.
