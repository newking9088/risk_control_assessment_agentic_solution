# ADR 006: One file of rating rules for the pages, checked against the backend

**Status:** Accepted

## Context

The pages compute a rating while someone moves a slider, and the backend computes it again when it saves. Each had its own tables, and the methodology page had a third set. They disagreed, so one assessment could show two ratings.

## Decision

The backend's tables are the rule. The pages and the methodology page read the same tables from one file, `frontend/src/lib/ratingRules.json`. A backend test fails if the two differ.

## Trade-offs

- A change to the method means editing two files. The test makes sure that nobody forgets one.
- The pages could ask the backend for each rating instead. That needs no copy, but a slider would wait for the network.
