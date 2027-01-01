# User guide

An assessment rates the fraud risks of one business unit in seven steps. To present the platform to others, follow the [demo script](DEMO.md). This guide uses the demo: run `uv run demo.py` and sign in as `analyst@example.com`. The sample assessment, **Online Checkout and Refunds**, is finished, so you can open any step.

![The dashboard lists each assessment with its status, progress, and three overall ratings.](images/assessments.png)

Your changes are saved as you make them.

## Before the first assessment

Upload the two lists that every assessment uses. An analyst can do this.

1. On the **Controls Library** page, upload the controls: the measures your organization has against fraud.
2. On the **Taxonomy** page, upload the risks to consider.

[`docs/samples`](samples) has both files, and a business process to assess, for banking, e-commerce, and insurance. All of it is made up.

Then select **Create New Assessment**.

## Step 1: Preparation

![Step 1, with the unit's details, the uploaded document, the taxonomy, and the scope.](images/step-1.png)

1. Enter the ID, name, and line of business of the unit.
2. Upload a description of its business process. The model reads this in every later step, so the more exact it is, the better the suggestions: what the unit does, its systems, channels, volumes, and known problems. Word, PDF, and Excel files work, up to 50 MB.
3. Add other documents if you have them.
4. Choose the taxonomy, and whether to cover insider risks, outside risks, or both.

## Step 2: Questionnaire

![Step 2, with a question, its answer, the sentence it rests on, and a mark on an assumed answer.](images/step-2.png)

The model answers up to 96 questions about the unit, each with the sentence it rests on. The first 31 are always asked. A yes decides which of the others are needed.

Start with the **To check** tab. It holds the answers that the document did not settle. To change an answer, use its switch. Your correction counts in step 3.

To ask about a question, select the icon next to its evidence.

## Step 3: Identify risks

![Step 3, with each risk, a switch for whether it applies, and a risk statement.](images/step-3.png)

Select **Suggest applicable risks**. For each risk in the taxonomy, the model decides whether it applies and writes a statement.

**Needs review** means that the model said no, but at least two answers point to the risk. Decide those yourself. To change any decision, use its switch.

## Step 4: Inherent risk

![Step 4, with sliders for likelihood and five kinds of impact, and a reason for each.](images/step-4.png)

Inherent risk is the risk before controls. Select **Suggest ratings**. The model labels how likely each risk is and its financial, regulatory, legal, customer, and reputational impact, with a reason for each.

Move a slider or edit a reason to change it. The rating follows at once: the worst impact and the likelihood give the rating, from the table on the **Methodology** page.

## Step 5: Evaluate controls

![Step 5, with the controls of one risk and a rating for the design and operation of each.](images/step-5.png)

1. For each risk, select **Import from Catalog** to link controls from the library, or **Link Control** to write a new one.
2. Select **Suggest control ratings**. The model rates the design and the operation of each control.
3. Change any rating you disagree with.

The weakest control decides the rating for the risk.

## Step 6: Residual risk

![Step 6, a table of each risk with its ratings before and after controls.](images/step-6.png)

Residual risk is what is left after controls. A table combines the inherent rating with the control rating. No model is used.

If a rating looks wrong, go back and change what it is based on.

## Step 7: Summary

![Step 7, with the three overall ratings and what decides them, the counts, the three charts, and each risk.](images/step-7.png)

The summary shows the three overall ratings. Under each one are the spread of ratings and the risks or controls that decide it, so you know what to fix first. Then come the charts and the full list, the worst risk first.

**Download PDF report** saves a report to file or send. It also has a heat map, each risk with its reasons and controls, the assumed answers of step 2, and a table to sign. Here is the [report of the sample assessment](reports/online-checkout-and-refunds.pdf). **Export CSV** saves the list.

## Other pages

- **Chat**, in the lower right corner, answers questions about the open assessment. It sees the summary and the risks, and not the whole document. The demo has no language model, so there it says only that.
- The **Collaborate** button on the dashboard adds a colleague to an assessment. If two people have it open, each sees the other's changes.
- **Methodology** shows the scales and the two rating tables.
- **Admin**, for administrators, has the users, roles, and approvals, and the audit log of every change.
