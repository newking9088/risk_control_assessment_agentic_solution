# ADR 004 — Human-in-the-loop review flag

**Status:** Accepted

## Context

In Step 3 the LLM decides whether each taxonomy risk applies to the assessment unit. A wrong "not applicable" silently removes a risk from the assessment, which is the costliest error in this domain.

## Decision

Cross-check the model's answer against the questionnaire evidence. If the model says **not applicable** while **two or more relevant questionnaire answers are Yes**, mark the result `requires_review` and surface it to the analyst. Defaults elsewhere are also biased toward surfacing risk (for example, silent evidence yields "Yes" in the questionnaire, and a failed model call defaults to "applicable").

## Rationale

- Two independent signals (model judgment and structured answers) disagreeing is a cheap, reliable trigger for human attention.
- Analysts spend review time where it matters instead of re-checking everything.
- A false "Yes" costs a short review; a false "No" hides a risk.

## Trade-offs

- Some reviews will be unnecessary.
- The threshold (two answers) is a heuristic and should be tuned against labeled data once an evaluation set exists.

## Alternatives considered

**Always trust the model:** fastest, but risks silent omissions.
**Require review for every decision:** safest, but removes most of the time savings.
