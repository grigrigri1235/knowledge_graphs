# Window rates (pick_window on saved v4 dev conversations)

Set: OE.dev_conversations() = first 50 conv of 4 dev sets, agent luna. Conversations: {'retail': 100, 'airline': 100}. Every agent step (checks). O = data/v5/<domain>/O0.json. No model calls.

Columns: mention = primary from an id mention; retry = a wide window exists; fallback = no mention; no-key = fallback with zero usable keys (id filtered or absent); len = primary window messages.

| domain | kind | n | mention | retry | fallback | of which no-key | len median | len p90 |
|---|---|---|---|---|---|---|---|---|
| airline | read | 585 | 7.7% | 0.7% | 92.3% | 40.5% | 3 | 3 |
| airline | respond | 362 | 24.3% | 11.0% | 75.7% | 51.9% | 3.0 | 3 |
| airline | write | 82 | 73.2% | 52.4% | 26.8% | 0.0% | 3.0 | 5 |
| retail | read | 448 | 18.3% | 0.4% | 81.7% | 24.6% | 3.0 | 3 |
| retail | respond | 528 | 28.4% | 9.1% | 71.6% | 33.1% | 3.0 | 3 |
| retail | write | 159 | 99.4% | 88.1% | 0.6% | 0.0% | 3 | 3 |
| retail | ALL | 1135 | 34.4% | 16.7% | 65.6% | | | |
| airline | ALL | 1029 | 18.8% | 8.5% | 81.2% | | | |

Errors: {}

## Write fallbacks (with keys searched; last 3 chat messages)

### retail
- `stage_a.luna.tgr_frozen|retail/48/0|8` modify_pending_order_items {'order_id': '#W1092119', 'item_ids': ['6690069155'], 'new_item_ids': ['8759627937'], 'payment_method_id': 'credit_card_5694100'} keys=['#W1092119']
  - user: 'Yes, please update the address. And change the luggage set to 4 pieces in blue; keep the softshell material.'
  - agent: 'The shipping address has been updated to **760 Elm Avenue, Suite 564, Houston, TX 77034, USA**.\n\nThe available luggage option matching your request is the **4-piece blue softshell set** (item **8759627937**), priced at **$501.65**—**$35.18 more** than the current set. The difference would be charged'
  - user: 'Yes, please make the item change to the 4-piece blue softshell set.'

### airline
- `ours.p10_luna_train|airline/7/0|15` update_reservation_flights {'reservation_id': 'M05KNL', 'cabin': 'economy', 'flights': [{'flight_number': 'HAT227', 'date': '2024-05-24'}, {'flight_number': 'HAT139', 'date': '2024-05-24'}], 'payment_id': 'gift_card_8887175'} keys=['M05KNL']
  - user: 'I’m looking for the cheapest economy option, and either PHL or EWR works for me; please use my original payment method for any refund.'
  - agent: 'I can only change the destination if it stays the same as your existing reservation, so I’ll keep Philadelphia. The cheapest available **economy** itinerary to PHL on May 24 is:\n\n- **HAT227:** ATL 11:00 a.m. → ORD 1:00 p.m.\n- **HAT139:** ORD 5:00 p.m. → PHL 7:00 p.m.\n- Listed fare total: **$216**\n\nY'
  - user: 'Yes, please change reservation M05KNL to the May 24 economy flights and refund the difference to the original payment method.'
- `ours.p10_luna_train|airline/5/0|10` update_reservation_passengers {'reservation_id': 'FQ8APE', 'passengers': [{'first_name': 'Omar', 'last_name': 'Rossi', 'dob': '1970-06-06'}]} keys=['FQ8APE']
  - user: 'Please use the gift card.'
  - agent: 'Please confirm that you want me to update reservation **FQ8APE** as follows:\n\n- Replace Ivan Garcia with **Omar Rossi** using your profile date of birth\n- Upgrade from basic economy to **economy**\n- Set checked baggage to **3 total bags** (**0 nonfree**, within your Gold-member allowance)\n- Use gift'
  - user: 'Yes, please make those changes and use the gift card for any cabin-change charge.'
- `ours.p10_luna_train|airline/5/0|11` update_reservation_baggages {'reservation_id': 'FQ8APE', 'total_baggages': 3, 'nonfree_baggages': 0, 'payment_id': 'gift_card_8190333'} keys=['FQ8APE']
  - user: 'Please use the gift card.'
  - agent: 'Please confirm that you want me to update reservation **FQ8APE** as follows:\n\n- Replace Ivan Garcia with **Omar Rossi** using your profile date of birth\n- Upgrade from basic economy to **economy**\n- Set checked baggage to **3 total bags** (**0 nonfree**, within your Gold-member allowance)\n- Use gift'
  - user: 'Yes, please make those changes and use the gift card for any cabin-change charge.'
- `ours.p10_luna_train|airline/5/1|9` update_reservation_flights {'reservation_id': 'FQ8APE', 'cabin': 'economy', 'flights': [{'flight_number': 'HAT056', 'date': '2024-05-25'}, {'flight_number': 'HAT138', 'date': '2024-05-25'}], 'payment_id': 'gift_card_8190333'} keys=['FQ8APE']
  - user: 'Yes, please make those changes to reservation FQ8APE and use a gift card for any amount due.'
  - agent: 'There are two gift cards saved on your profile: **gift card 8190333** and **gift card 6490722**. Which one should I use for any amount due?'
  - user: 'Either gift card is fine—please use whichever has enough balance.'
- `ours.p10_luna_train|airline/5/1|10` update_reservation_baggages {'reservation_id': 'FQ8APE', 'total_baggages': 3, 'nonfree_baggages': 0, 'payment_id': 'gift_card_8190333'} keys=['FQ8APE']
  - user: 'Yes, please make those changes to reservation FQ8APE and use a gift card for any amount due.'
  - agent: 'There are two gift cards saved on your profile: **gift card 8190333** and **gift card 6490722**. Which one should I use for any amount due?'
  - user: 'Either gift card is fine—please use whichever has enough balance.'

### airline_nokey
- `ours.p10_luna_train|airline/7/1|21` update_reservation_flights {'reservation_id': 'M05KNL', 'cabin': 'economy', 'flights': [{'flight_number': 'HAT110', 'date': '2024-05-24'}, {'flight_number': 'HAT172', 'date': '2024-05-24'}], 'payment_id': 'gift_card_8887175'} keys=['M05KNL']
  - user: 'Yes. Please change it to those economy flights and use my original payment method.'
  - agent: 'The change was **not completed**. Please reply with your user ID and reservation ID together, and explicitly select the payment method for the change—for example: “My user ID is aarav_garcia_1177, reservation M05KNL; use gift card 8887175.”'
  - user: 'My user ID is aarav_garcia_1177, reservation M05KNL; use gift card 8887175.'
- `ours.p10_luna_train|airline/7/1|22` update_reservation_flights {'reservation_id': 'M05KNL', 'cabin': 'economy', 'flights': [{'flight_number': 'HAT110', 'date': '2024-05-24'}, {'flight_number': 'HAT172', 'date': '2024-05-24'}], 'payment_id': 'gift_card_8887175'} keys=['M05KNL']
  - user: 'Yes. Please change it to those economy flights and use my original payment method.'
  - agent: 'The change was **not completed**. Please reply with your user ID and reservation ID together, and explicitly select the payment method for the change—for example: “My user ID is aarav_garcia_1177, reservation M05KNL; use gift card 8887175.”'
  - user: 'My user ID is aarav_garcia_1177, reservation M05KNL; use gift card 8887175.'

## Why the write fallbacks happen (extra check)
All 23 write fallbacks (22 airline, 1 retail) have a floor (an earlier executed write on the same id) and the id is
never said in the chat after that floor. The id was said before the floor; after it the user says "yes, make those
changes" or "please use the gift card". No paraphrase case ("my Boston trip") was seen: it is the floor cutting off
the mention, in multi-write sequences on one reservation (e.g. FQ8APE: passengers, then baggages, then flights).
Also: in the examples with the key in the last user message, none were found (check: key in last message only = 0).
Read and respond fallbacks are mostly "no id ever said by the user" (reads: the agent looks up before the user gives
the id; 25-40% of them have no usable key at all).
