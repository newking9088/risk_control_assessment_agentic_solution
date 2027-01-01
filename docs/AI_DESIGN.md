# AI Design

Where the platform uses a language model, and where it does not.

## Design stance

This is **not** an autonomous agent. It is a set of fixed steps, each with single model calls, and a person reviews every step. A fraud risk assessment is a record that people sign and auditors challenge, so the design optimizes for:

1. **Ratings that can be explained.** Every rating can be traced to inputs (document evidence, questionnaire answers, a lookup table).
2. **The same rating each time.** Anything that can be computed in code is computed in code, not asked of the model.
3. **A person decides.** The model proposes; the analyst reviews, edits, and approves at every step.
4. **Safe failure.** If the model skips a question, the answer is yes, marked for a person to check. If it can't be reached at all, the questionnaire says so, and a person can answer by hand.

## Where the LLM is used, and where it isn't

| Wizard step | LLM does | Code does |
|---|---|---|
| 1. Preparation | Summarizes the uploaded business-process document into an *assessment unit snapshot*: overview, fraud surface, profile (3 parallel calls) | Validates the upload (MIME type and magic bytes), extracts text, chunks it, selects chunks by category, persists the snapshot |
| 2. Questionnaire | Answers 96 questions with evidence, in two passes | Loads questions from YAML, decides which situational questions to ask, sends 20 in each call and up to 5 calls at a time |
| 3. Identify risks | Decides whether each taxonomy risk applies, then writes a risk statement | Filters the taxonomy by scope, builds the fixed statement format, enforces a word cap, computes a confidence score |
| 4. Inherent risk | Labels *likelihood* and five *impact dimensions* (financial, regulatory, legal, customer, reputational) | Normalizes labels to an allowed set; computes the overall impact (worst dimension) and the inherent rating (likelihood × impact matrix) |
| 5. Evaluate controls | Scores each control's design and operating effectiveness, with a rationale. A person links the controls | Rates a control by its weaker side, and a risk by its weakest rated control |
| 6. Residual risk | Nothing | Matrix lookup of inherent rating × control effectiveness |
| 7. Summary | Nothing | Assembles the register and report |

In short: **the model labels and explains, and code rates.**

## Key design decisions

### 1. Deterministic scoring around LLM labels
The model only chooses from a closed set of labels (`Unlikely … Almost Certain`, `Low … Very High`, `Effective … Ineffective`). Labels are normalized against the allowed list (`normalize_label`), and the ratings themselves come from lookup matrices (`compute_inherent_rating`, `compute_residual_risk`). A hallucinated label falls back to a default instead of corrupting a rating. See [ADR 003](ADR/003-deterministic-scoring-around-llm-labels.md).

### 2. Two-pass questionnaire
Answering 96 questions in one prompt is expensive and noisy. Pass 1 answers a small mandatory profile (31 questions). Its "Yes" answers *trigger* only the relevant situational questions in Pass 2 (up to 65). This keeps prompts focused and cost proportional to the unit's actual complexity.

### 3. Evidence-tiered answering with a conservative default
The questionnaire prompt applies explicit consumption rules:

1. Profile explicitly lists the item → **Yes** (grounded).
2. Profile empty, document vaguely references it → **Yes** (assumed, and flagged as a conflict).
3. Profile explicitly says "not X" → **No**.
4. Profile and document both silent → **Yes** (assumed).

The page marks each assumed answer, and the **To check** tab lists them. A question that the model skips, or answers with anything but yes or no, is treated as rule 4.

In a risk context a false "No" hides risk, while a false "Yes" costs a reviewer a minute. So the default is to show the risk.

### 4. Human-review guardrail
If the model says a risk is **not applicable** but two or more relevant questionnaire answers were **Yes**, the result is flagged `requires_review` (`risk_applicability.py`). The model and the evidence disagree, so a person decides. See [ADR 004](ADR/004-human-in-the-loop-review-flag.md).

### 5. Industry-adaptable prompts
`ORG_INDUSTRY` (for example `banking`, `e-commerce`, `insurance`) is injected into the system prompt so rationales use the right vocabulary. The question bank, taxonomy, and control library are data files, so adapting to a new industry is a content change, not a code change. Synthetic sample packs live in [`docs/samples/`](samples/).

### 6. Retrieval is chunk selection, not vector search
Context for Step 1 is chosen by category and chunk order (`select_ao_chunks`), not by embedding similarity. For the document sizes this tool targets (a single business-process description), this is simple, fast, and fully reproducible. Semantic retrieval is on the roadmap. See [ADR 005](ADR/005-chunk-selection-before-vector-retrieval.md).

## LLM client (`backend/app/llm_client.py`)

- Provider-agnostic: any OpenAI-compatible endpoint through `OPENAI_API_URL`.
- `respond_json`: JSON mode at low temperature. On a JSON parse failure it retries **without** the format hint. After three failed attempts it logs an error and returns `{}`. Calls run in threads (`services/parallel.py`), so other people can work meanwhile.
- `respond_text`: three attempts with exponential backoff.
- Inputs are stripped of HTML (`bleach`) before they reach the model.
- Callers treat `{}` as "no usable answer" and apply conservative defaults.

## Guardrails summary

| Risk | Mitigation |
|---|---|
| Hallucinated rating label | Closed label set, `normalize_label`, default on mismatch |
| Model and evidence disagree | `requires_review` flag |
| Missed exposure | Conservative defaults in questionnaire and applicability |
| Unbounded output | Risk statements use a fixed four-part format with a word cap and a deterministic fallback |
| Model can't be reached | Retries. Then the questionnaire returns an error, and the other steps use cautious defaults. The assessment can go on by hand |
| Markup in inputs | HTML stripped before prompts |
| Cost and abuse | A limit for each address (`RATE_LIMIT_DEFAULT`) and a lower one for each session on the steps that call the model (`RATE_LIMIT_LLM`, 20 a minute) |
| Cross-tenant leakage | Postgres Row-Level Security on every table ([ADR 002](ADR/002-postgres-rls-with-app-current-tenant.md)) |

## Limits, and what could come next

| Limitation | Planned improvement |
|---|---|
| Nobody has measured the quality of the answers. The tests and the demo use fixed answers | A labeled set for applicability and ratings ([#26](../../../issues/26)) |
| Prompts are inline strings with no versioning | Prompt registry with versions stored alongside each result |
| Text in an uploaded document could steer the model. Fixed label lists and the person's review limit it | Mark document text as untrusted, and test with documents that try |
| No record of tokens or cost | Count both for each assessment |
| Chunk selection is ordered, not semantic | pgvector retrieval for large or multi-document assessments |
| One industry per deployment (`ORG_INDUSTRY`) | Per-assessment industry stored on the assessment |
| Model output validated by `.get()` defaults | Pydantic output schemas with retry-on-invalid |
