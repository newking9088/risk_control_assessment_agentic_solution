# Demo script

A walk through one finished assessment, in about ten minutes. The organization and all its data are made up, and the demo uses fixed rules in place of a language model. Say both at the start.

## Before the audience arrives

1. Run `uv run demo.py --reset`, then `uv run demo.py`. The first start takes a few minutes.
2. Open the address it prints, and sign in as `analyst@example.com` with `Analyst1234!`.
3. Open **Online Checkout and Refunds**.

## The walk

| Step | Show | Say |
|---|---|---|
| 1. Preparation | The uploaded business process and the taxonomy of 10 risks | Everything later rests on this document and these lists |
| 2. Questionnaire | One answer with its sentence, then the **To check** tab | Each answer shows what it rests on. What the document does not settle is marked for a person |
| 3. Identify risks | A risk statement and its switch | The model proposes which risks apply, and a person decides |
| 4. Inherent risk | Move one slider on a risk, then move it back | The model labels likelihood and impact, and code computes the rating |
| 5. Evaluate controls | The two controls of refund and return abuse | One control covers returns by sample. The other is a dashboard that nobody acts on |
| 6. Residual risk | The table | A fixed table combines the two ratings, so the same inputs give the same result |
| 7. Summary | What decides each rating, then **Download PDF report** | Refund and return abuse is the one risk rated Very High after controls |

## A question to expect

**What happens if the dashboard gets an owner?** In step 5, set the overall effectiveness of **Chargeback monitoring dashboard** to **Moderately Effective**, then open step 7. The rating of the controls changes to Moderately Effective. Residual risk stays Very High, because a Very High risk comes down only when its controls are Effective. The [methodology page](images/methodology.png) shows the table.

## What not to claim

- The suggestions in this demo come from [fixed rules](../demo/model.py), so they say nothing about the quality of a model.
- The platform has run on one computer, never in production.

Run `uv run demo.py --reset` afterwards to undo your changes.
