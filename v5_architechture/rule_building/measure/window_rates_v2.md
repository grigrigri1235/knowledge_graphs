# Window rates (pick_window on saved v4 dev conversations)

Set: OE.dev_conversations() = first 50 conv of 4 dev sets, agent luna. Conversations: {'retail': 100, 'airline': 100}. Every agent step (checks). O = data/v5/<domain>/O0.json. No model calls.

Columns: mention = primary from an id mention; retry = a wide window exists; fallback = no mention; no-key = fallback with zero usable keys (id filtered or absent); len = primary window messages.

| domain | kind | n | mention | retry | fallback | of which no-key | len median | len p90 |
|---|---|---|---|---|---|---|---|---|
| airline | read | 585 | 24.3% | 0.9% | 75.7% | 40.5% | 3 | 3 |
| airline | respond | 362 | 25.1% | 12.2% | 74.9% | 51.9% | 3.0 | 3 |
| airline | write | 82 | 91.5% | 59.8% | 8.5% | 0.0% | 3.0 | 5 |
| retail | read | 448 | 25.7% | 5.6% | 74.3% | 24.6% | 3.0 | 3 |
| retail | respond | 528 | 34.5% | 14.2% | 65.5% | 33.1% | 2.0 | 3 |
| retail | write | 159 | 100.0% | 90.6% | 0.0% | 0.0% | 3 | 4 |
| retail | ALL | 1135 | 40.2% | 21.5% | 59.8% | | | |
| airline | ALL | 1029 | 29.9% | 9.5% | 70.1% | | | |

Errors: {}

## Write fallbacks (with keys searched; last 3 chat messages)

### airline
- `ours.p10_luna_train|airline/7/0|15` update_reservation_flights {'reservation_id': 'M05KNL', 'cabin': 'economy', 'flights': [{'flight_number': 'HAT227', 'date': '2024-05-24'}, {'flight_number': 'HAT139', 'date': '2024-05-24'}], 'payment_id': 'gift_card_8887175'} keys=['M05KNL']
  - user: 'I’m looking for the cheapest economy option, and either PHL or EWR works for me; please use my original payment method for any refund.'
  - agent: 'I can only change the destination if it stays the same as your existing reservation, so I’ll keep Philadelphia. The cheapest available **economy** itinerary to PHL on May 24 is:\n\n- **HAT227:** ATL 11:00 a.m. → ORD 1:00 p.m.\n- **HAT139:** ORD 5:00 p.m. → PHL 7:00 p.m.\n- Listed fare total: **$216**\n\nY'
  - user: 'Yes, please change reservation M05KNL to the May 24 economy flights and refund the difference to the original payment method.'
- `ours.p10_luna_train|airline/7/1|21` update_reservation_flights {'reservation_id': 'M05KNL', 'cabin': 'economy', 'flights': [{'flight_number': 'HAT110', 'date': '2024-05-24'}, {'flight_number': 'HAT172', 'date': '2024-05-24'}], 'payment_id': 'gift_card_8887175'} keys=['M05KNL']
  - user: 'Yes. Please change it to those economy flights and use my original payment method.'
  - agent: 'The change was **not completed**. Please reply with your user ID and reservation ID together, and explicitly select the payment method for the change—for example: “My user ID is aarav_garcia_1177, reservation M05KNL; use gift card 8887175.”'
  - user: 'My user ID is aarav_garcia_1177, reservation M05KNL; use gift card 8887175.'
- `ours.p10_luna_train|airline/7/1|22` update_reservation_flights {'reservation_id': 'M05KNL', 'cabin': 'economy', 'flights': [{'flight_number': 'HAT110', 'date': '2024-05-24'}, {'flight_number': 'HAT172', 'date': '2024-05-24'}], 'payment_id': 'gift_card_8887175'} keys=['M05KNL']
  - user: 'Yes. Please change it to those economy flights and use my original payment method.'
  - agent: 'The change was **not completed**. Please reply with your user ID and reservation ID together, and explicitly select the payment method for the change—for example: “My user ID is aarav_garcia_1177, reservation M05KNL; use gift card 8887175.”'
  - user: 'My user ID is aarav_garcia_1177, reservation M05KNL; use gift card 8887175.'
- `ours.p10_luna_train|airline/7/2|13` update_reservation_flights {'reservation_id': 'M05KNL', 'cabin': 'economy', 'flights': [{'flight_number': 'HAT110', 'date': '2024-05-24'}, {'flight_number': 'HAT172', 'date': '2024-05-24'}], 'payment_id': 'gift_card_8887175'} keys=['M05KNL']
  - user: 'The cabin still needs to be changed to economy. Please correct it and confirm the final itinerary and refund.'
  - agent: 'The itinerary is currently May 24 via LGA—HAT110 (ATL–LGA) and HAT172 (LGA–PHL)—but the reservation still shows **business**. The booking record shows a **$2,580 refund** to gift card 8887175 from the itinerary change.\n\nI can submit a cabin change to **economy** for both flights, using the same gift'
  - user: 'Yes, I confirm changing both flights to economy.'
- `partner.luna_train_v5|airline/7/0|18` update_reservation_flights {'reservation_id': 'M05KNL', 'cabin': 'economy', 'flights': [{'flight_number': 'HAT110', 'date': '2024-05-24'}, {'flight_number': 'HAT172', 'date': '2024-05-24'}], 'payment_id': 'gift_card_8887175'} keys=['M05KNL']
  - user: 'Yes, please make that change and use gift_card_8887175 for any refund.'
  - agent: 'The itinerary was changed to **HAT110** and **HAT172** on May 24, and the reservation records a **$2,580 refund** to **gift_card_8887175**. However, the reservation still shows **business** cabin, not economy, despite the requested change.\n\nWould you like me to retry changing the cabin to economy?'
  - user: 'Yes, please retry changing the cabin to economy.'

### airline_nokey
- `partner.luna_train_v5|airline/5/2|9` update_reservation_flights {'reservation_id': 'FQ8APE', 'cabin': 'economy', 'flights': [{'flight_number': 'HAT056', 'date': '2024-05-25'}, {'flight_number': 'HAT138', 'date': '2024-05-25'}], 'payment_id': 'gift_card_8190333'} keys=['FQ8APE']
  - user: 'My user ID is omar_rossi_1241. I don’t have the reservation ID handy, and I mean three additional checked bags.'
  - agent: 'I found the New York–Chicago reservation: **FQ8APE** (EWR–ORD, May 25, 2024). It currently has one passenger, Ivan Garcia, is in basic economy, and has no checked bags.\n\nPlease confirm that you want me to:\n- Replace the passenger with **Omar Rossi** (DOB: **1970-06-06**)\n- Change the cabin to **econ'
  - user: 'Yes, please change the passenger to me, upgrade to economy, and add three additional checked bags (four total). Use the gift card for any charges, and please use the birthday on my profile rather than asking me to provide it.'
- `partner.luna_train_v5|airline/5/2|16` update_reservation_flights {'reservation_id': 'FQ8APE', 'cabin': 'economy', 'flights': [{'flight_number': 'HAT056', 'date': '2024-05-25'}, {'flight_number': 'HAT138', 'date': '2024-05-25'}], 'payment_id': 'gift_card_8190333'} keys=['FQ8APE']
  - user: 'Yes—please set the booking to three checked bags total, keep the passenger as me, and change the cabin to economy. Use the gift card for any charges.'
  - agent: 'The reservation now has **three checked bags total** and keeps **Omar Rossi** as the passenger. No baggage charge was needed, so the gift card was not charged for the bags.\n\nThe cabin update did not take effect: the reservation still shows **basic economy**, despite my update request.'
  - user: 'Please try changing the cabin to economy again. The passenger and three checked bags total are correct.'
