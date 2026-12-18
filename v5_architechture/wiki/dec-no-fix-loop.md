# Decision: no fix loop

Category: Decisions. Related: [full automation](dec-full-automation.md), [drop policy](dec-drop-policy.md), [council on failed parts](council-drops.md), [problems found in review](prob-review-gaps.md).

- On 2026-12-17/18, the user's flow ended with "No fix loop" (`v5_architechture/rule_building/decisions.md`, "Flow"). Rules come in one pass: O first, rules over O, missing items added to O.
- Consequence: questions are one shot. Nobody tests or fixes them (`lessons/question_style.md`, intro). See [no few-shots](dec-no-few-shots.md).
- On 2026-12-18, the P11a review (`review/p11a_review.md`, finding 5) warned that a wording check can drop a safety rule, and the guard then allows that action. The reviewer kept the no-fix-loop rule and asked for warnings and a loud list of lost rules.
- On 2026-12-18, a council agreed on "no second model call" for failed parts (`council_drops/agreed.md`, PENDING at the time, later APPROVED by the user on 2026-12-18). See [council on failed parts](council-drops.md).
