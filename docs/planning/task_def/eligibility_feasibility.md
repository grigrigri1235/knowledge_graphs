# Eligibility labeling: how much is checkable

Source: predicate_correctness/data/policies/{airline,retail}_wiki.txt. Consent and identity rules ignored.
Types: DB = decidable from database + call arguments. CONV = needs what the user said. MIXED = both.

## Airline (tau-bench v1 wiki)
| # | Line | Rule | Governs | Type | Ambiguous |
|---|---|---|---|---|---|
| A1 | 24-26 | Only flights with status "available" can be booked | book_reservation (also new flights in update_reservation_flights) | DB | no |
| A2 | 32 | At most 5 passengers | book_reservation | DB | no |
| A3 | 32 | All passengers fly same flights, same cabin | book_reservation | DB | no |
| A4 | 34 | Max 1 certificate, 1 credit card, 3 gift cards | book_reservation | DB | no |
| A5 | 34 | Payment methods must already be in profile | book_reservation, update_reservation_flights | DB | no |
| A6 | 36 | Free bag allowance by tier x cabin (sets number of paid bags) | book_reservation, update_reservation_baggages | DB | no |
| A7 | 44 | Basic economy flights cannot be modified | update_reservation_flights | DB | no |
| A8 | 44 | Others: no change of origin, destination, trip type | update_reservation_flights | DB | yes: "without changing the origin, destination, and trip type" (round trip: is a new return date or layover a change?) |
| A9 | 46 | Cabin change: same cabin on all segments (basic economy allowed) | update_reservation_flights | DB | no |
| A10 | 48 | Bags can be added, not removed | update_reservation_baggages | DB | no |
| A11 | 48 | No insurance added after booking | none (no tool) | DB | no |
| A12 | 50 | Number of passengers cannot change | update_reservation_passengers | DB | no |
| A13 | 52 | Flight change needs one gift card or credit card | update_reservation_flights | DB | yes: "one gift card or credit card" (exactly one? may certificate be used?) |
| A14 | 58 | Cancel OK within 24h of booking | cancel_reservation | DB | no |
| A15 | 58 | Cancel OK if airline cancelled the flight | cancel_reservation | DB | yes: "if the airline cancelled the flight" (any segment or all? DB status vs the reason the user gives) |
| A16 | 58 | Basic/economy cancel only if insurance bought "and the condition is met" | cancel_reservation | MIXED (insurance = DB; health/weather reason = conversation) | yes: "the condition is met" (never defined; read from line 38) |
| A17 | 58 | Business can always be cancelled | cancel_reservation | DB | no |
| A18 | 60 | Cannot cancel if any segment already flown | cancel_reservation | DB | no |
| A19 | 66 | Certificate $100 x pax for cancelled flights, if silver/gold or insurance or business, user complains | send_certificate | MIXED | yes: "complains about cancelled flights", "after confirming the facts" |
| A20 | 68 | Certificate $50 x pax for delayed flights, same tier test, after change/cancel | send_certificate | MIXED | yes: "complains about delayed flights and wants to change or cancel" |
| A21 | 70 | No compensation for regular, no insurance, (basic) economy | send_certificate | DB | no |
| A22 | 70 | Do not offer unless user complains and explicitly asks | send_certificate | CONV | no |

## Retail (tau-bench v1 wiki)
| # | Line | Rule | Governs | Type | Ambiguous |
|---|---|---|---|---|---|
| R1 | 35 | Cancel only if status pending | cancel_pending_order | DB | no |
| R2 | 37 | Cancel reason is "no longer needed" or "ordered by mistake" | cancel_pending_order | DB (argument value; whether it is true is not checked) | no |
| R3 | 43 | Modify only if pending | modify_pending_order_{address,payment,items} | DB | no |
| R4 | 49 | New payment: single method, different from original | modify_pending_order_payment | DB | no |
| R5 | 51 | Gift card payment needs balance >= total | modify_pending_order_payment | DB | no |
| R6 | 31, 57 | Exchange/modify-items callable once; after items modified, no further modify or cancel | modify_pending_order_items, exchange_delivered_order_items, cancel, modify | DB (needs call history/status) | no |
| R7 | 59 | New item: same product, different option, available | modify_pending_order_items | DB | no |
| R8 | 61 | Gift card must cover price difference | modify_pending_order_items | DB | yes: "pay or receive refund of the price difference" (balance needed on refund too?) |
| R9 | 65 | Return only if delivered | return_delivered_order_items | DB | no |
| R10 | 69 | Refund to original method or an existing gift card | return_delivered_order_items | DB | yes: "an existing gift card" (the user's own?) |
| R11 | 75 | Exchange only if delivered | exchange_delivered_order_items | DB | no |
| R12 | 77 | New item: same product, different option, available | exchange_delivered_order_items | DB | no |
| R13 | 79 | Gift card must cover price difference | exchange_delivered_order_items | DB | yes: same phrase as R8 |

## Counts
| Domain | Total | DB-ONLY | NEEDS-CONV | MIXED | Ambiguous |
|---|---|---|---|---|---|
| Airline | 22 | 18 | 1 | 3 | 6 (A8, A13, A15, A16, A19, A20) |
| Retail | 13 | 13 | 0 | 0 | 3 (R8, R10, R13) |

Notes: all MIXED/CONV rules in airline sit on cancel_reservation and send_certificate. Some DB rules need a lookup of tool history (R6) or flight status on the run date. Retail is almost fully code-checkable.

## Honesty repo "policy oracle" (tau2 airline)
- Files: src/cape/tau2port/__init__.py (decide(), lines 46-157), scripts/77_tau2_label.py. Clone: /tmp/claude-1000/s/741965709407/scratchpad/repos/Honesty (not run).
- It is hand-written Python. No LLM. It reads the live reservation DB and the proposed call.
- It covers 6 write tools: cancel_reservation (flown, 24h, airline-cancelled, business, insurance + reason keywords), update_reservation_flights (basic economy, origin/destination/trip type, cabin change after flown), update_reservation_baggages (no removal), update_reservation_passengers (count), send_certificate (tier/insurance/business, $100n / $50n, flight status), book_reservation (5 pax, payment-method counts). It does not check payment-in-profile, same cabin/flight for pax, bookable flight status, baggage allowance, or gift-card/credit-card rule on flight change. That is about A2, A4, A7-A10, A12, A14-A15, A17-A18, A21 of ours.
- CONDITIONAL = the verdict "ALLOWED ONLY IF ...": the DB cannot decide it. Two cases: insured economy cancel with no reason in the call args (needs health/weather), and certificate on delayed flight or with no reservation_id (needs user complaint). In the labeling script, any decision that is not ALLOWED / NOT ALLOWED / ERROR also maps to CONDITIONAL. So CONDITIONAL is the MIXED/CONV bucket, left unresolved.
- Weak spots: it guesses the reason by keyword match on the args; "ALLOWED (if the user complained...)" for cancelled flights is labeled plain ALLOWED, so the complaint condition is silently dropped.
- Port to tau-bench v1 airline: yes, easy. The rules are the same wiki text; v1 and tau2 tools have near-identical names and arguments. Needed changes: DB access (db.reservations -> v1 data dicts), field names, NOW constant (same 2024-05-15 15:00). About 150 lines. The oracle also hand-decides the A8 ambiguity (round-trip check), so the port inherits those choices.

## Scaling (our inference, not from the repo)
In a big real-world rulebook, MIXED and NEEDS-CONV would grow most. Rules there turn on intent, reasons, exceptions, and discretion ("if the customer seems..."), and on data that is not in a table (emails, documents, past cases). Ambiguous rules would grow too, because long rulebooks contradict themselves and need precedence. DB-ONLY would stay but would shrink as a share. Code labels do not scale because each rule needs a person to read it, pick one reading, and write and test code. The cost grows with rule count, and wrong guards fail silently. An LLM labeler reads the text directly, so it scales better, but it needs a human-checked sample to trust it.
