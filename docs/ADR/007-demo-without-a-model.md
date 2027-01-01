# ADR 007: A demo with fixed answers in place of a model

**Status:** Accepted

## Context

The platform needs a language model to do anything useful. A key costs money, a demo must work without a network, and CI must give the same result each time.

## Decision

`uv run demo.py` starts the real application with one part replaced: a small server that speaks the OpenAI chat API and answers from fixed rules (`demo/model.py`). It finds sentences in the sample document by keyword. The pages say that no model is used. `--live` uses a real model.

CI runs the same demo and checks the result of every step, and then opens every page in a browser.

## Trade-offs

- The demo shows the workflow, the rules, and the review. It shows nothing about how good a model's answers are ([#26](../../../../issues/26)).
- The rules fit the three sample packs. Another document gets weak answers.
- A change to a prompt's input can break the stand-in. CI then fails, which is also a useful warning.

## Alternatives considered

**Recorded model answers:** realistic, but they break with each change to a prompt, and they fit only one document.
**A small local model:** needs several gigabytes, is slow without a graphics card, and answers differently each time.
