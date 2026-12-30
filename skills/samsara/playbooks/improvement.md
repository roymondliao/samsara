# Test one improvement in isolation

Use for Samsara's own methods. Start with the requested action.

- **List items.** Read authorized [RSI inbox](../references/rsi.md) metadata and stop. No new evidence or claim is needed.
- **Assess a report.** State what the [evidence supports](../references/improvement-strategies.md#compare-the-effect), what is missing and whether adoption is justified. Stop there. A report alone grants no claim, trial, rollback or inbox update.

## Work on a candidate

Only a [trusted host caller](../references/runtime.md#host-only-operations) can run proposals, decisions, trials or recovery. Without one, stop at text-only advice. `evaluation-prepare` and `evaluation-match` check local data only. Neither transmits data nor authorizes a trial.

Require a sourced method defect or authorized feedback. Hold an exclusive inbox claim through worker completion, verification and recovery. Without a claim, stop at assessment. Leave production sources, installed caches and original sessions untouched.

After claiming, [trace the instruction](../references/improvement-strategies.md#trace-the-instruction) and validate the worker's draft or form one hypothesis yourself. For reusable failures require [independent judgment](../references/judge.md) before advancing. Reconfirm authorization for feedback. [Choose one change](../references/improvement-strategies.md#choose-one-change), including a reduction where justified. If no change is warranted, report why and reconcile the claim without proposing a diff.

1. Use [propose](../scripts/rsi/candidates/propose.py) with the claimed observation plus `cause_hypothesis`, verified baseline, history, budget, diff, falsifier, cost target and checks. Use a separate isolated journal outside HOME for the trial. Read the saved candidate back. Rejected trials and summaries cannot seed fresh evidence.
2. Freeze the rubric and adoption rule. Include effective instruction exposure and preserved protections in the required claims. [Compare the effect](../references/improvement-strategies.md#compare-the-effect) against the baseline, including transfer and over-triggering. Calibrate [evidence checks](../principles/evidence.md) with known good and bad controls. Retain every failure. Match [external results](../scripts/evaluation/exchange.py) to the exact snapshot with their limitations. A change to its own policy is disqualifying.
3. Call [decide](../scripts/rsi/decisions/apply.py) with independent inputs. A valid counterexample means `reject` even if another claim is unknown. Otherwise unresolved prerequisites mean `pending`. Report reasons and gaps. Only `trial` permits proceeding. Keep the criteria fixed. This decision never changes inbox ownership.
4. For an authorized isolated trial, supply a temporary source copy, separate journal and current verification callback. Recheck under lock. Record intent through [quota](../scripts/rsi/storage/quota.py) and [retention](../scripts/rsi/retention/policy.py) before applying the reviewed edits. Verify the loaded version and behavior before saving the conclusion.

## Recover an applied trial

First confirm the authorized trial and its recorded effects. On interruption, [reconcile](resume.md) before retrying. If reload shows the old version, report the trial as `unconfirmed`. The candidate's behavior remains unknown. For a failed reload, regression or unsaved conclusion, check the trial's recovery result before taking further action. Restore only outstanding candidate edits within authority, [preserve concurrent work](../principles/write-conflicts.md) and verify the restored version. Report any partial recovery.

Report evidence, trial decision and any actual recovery separately. [Resolve the inbox claim](../references/rsi.md#reconcile-and-release) only after reconciling effects. Even `adopted` in an isolated copy grants no permission for permanent adoption.
