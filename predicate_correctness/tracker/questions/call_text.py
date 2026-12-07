"""The text of the pending call shown to a tiny question: render_action (v3 K-questions), render_listing /
listing_lines (K2 v2 "lines to state"), trip_text, item_options and the changed_* pickers used by the listing
helpers. Moved verbatim from questions.py (P4a.2). Standard library only."""
from __future__ import annotations

import collections
import json
import os
import re
import socket
import sys
import threading
import time
from typing import Any, Callable, Dict, Iterable, List, Optional, Sequence, Tuple

FOCUS = (None, "insurance", "trip", "payment")


# ----------------------------------------------------------------------------------------------- rendering the call

RETAIL_PHRASE = {
    "cancel_pending_order": "cancel the pending order",
    "modify_pending_order_address": "change the shipping address of the pending order",
    "modify_pending_order_payment": "change the payment method of the pending order",
    "modify_pending_order_items": "change items of the pending order to other options",
    "exchange_delivered_order_items": "exchange items of the delivered order for other options",
    "return_delivered_order_items": "return items of the delivered order",
    "modify_user_address": "change the user's default address",
    "transfer_to_human_agents": "transfer the user to a human agent",
}
AIRLINE_PHRASE = {
    "book_reservation": "book a new reservation",
    "update_reservation_flights": "change the flights of the reservation",
    "update_reservation_baggages": "change the checked bags of the reservation",
    "update_reservation_passengers": "change the passengers of the reservation",
    "cancel_reservation": "cancel the reservation",
    "send_certificate": "send a certificate to the user",
    "transfer_to_human_agents": "transfer the user to a human agent",
}
ADDRESS_KEYS = ("address1", "address2", "city", "state", "country", "zip")


def _safe(f: Callable[[], Any], default: Any = None) -> Any:
    try:
        return f()
    except (KeyError, IndexError, TypeError, AttributeError, ValueError):
        return default


def _options(opts: Any) -> str:
    if isinstance(opts, dict) and opts:
        return " (" + ", ".join(f"{k}: {v}" for k, v in opts.items()) + ")"
    return ""


def _payment_text(state: Any, pid: Any) -> str:
    pm = _safe(lambda: state.db_get("payment_method", pid))
    if not isinstance(pm, dict):
        return f"payment method {pid}"
    src = pm.get("source")
    if src == "credit_card":
        brand = pm.get("brand") or ""
        return f"credit card {brand} ending in {pm.get('last_four')} ({pid})".replace("  ", " ")
    if src == "gift_card":
        return f"gift card ({pid})"
    if src == "paypal":
        return f"PayPal ({pid})"
    if src == "certificate":
        return f"certificate ({pid})"
    return f"{src or 'payment method'} ({pid})"


def _retail_item(state: Any, item_id: Any, order: Any = None) -> str:
    if isinstance(order, dict):
        for it in order.get("items") or []:
            if isinstance(it, dict) and it.get("item_id") == item_id:
                return f"{it.get('name')}{_options(it.get('options'))} [item {item_id}]"
    v = _safe(lambda: state.db_get("variant", item_id))
    if isinstance(v, dict):
        prod = _safe(lambda: state.db_get("product", v.get("product_id")))
        name = prod.get("name") if isinstance(prod, dict) else "product"
        return f"{name}{_options(v.get('options'))} [item {item_id}]"
    return f"item {item_id}"


def _address(args: Dict[str, Any]) -> str:
    return ", ".join(str(args[k]) for k in ADDRESS_KEYS if args.get(k) not in (None, ""))


def _airports(state: Any) -> Dict[str, str]:
    rows = _safe(lambda: state.db_all("airport"), []) or []
    return {r.get("code"): r.get("city") for r in rows if isinstance(r, dict)}


def _place(code: Any, airports: Dict[str, str]) -> str:
    city = airports.get(code)
    return f"{city} ({code})" if city else str(code)


def trip_text(state: Any, args: Dict[str, Any]) -> str:
    """The booking's trip in plain words (K15, K1 with focus='trip')."""
    airports = _airports(state)
    kind = {"one_way": "one way", "round_trip": "round trip"}.get(args.get("flight_type"), str(args.get("flight_type")))
    return f"a {kind} trip from {_place(args.get('origin'), airports)} to {_place(args.get('destination'), airports)}"


def _flights(state: Any, flights: Any) -> List[str]:
    out = []
    for fl in flights or []:
        if not isinstance(fl, dict):
            out.append(str(fl))
            continue
        num, date = fl.get("flight_number"), fl.get("date")
        base = _safe(lambda: state.db_get("flight", num))
        route = f" ({base.get('origin')} to {base.get('destination')})" if isinstance(base, dict) else ""
        out.append(f"{num} on {date}{route}")
    return out


def _passengers(ps: Any) -> List[str]:
    out = []
    for p in ps or []:
        if isinstance(p, dict):
            out.append(f"{p.get('first_name')} {p.get('last_name')} (date of birth {p.get('dob')})")
        else:
            out.append(str(p))
    return out


def _generic(args: Dict[str, Any]) -> List[str]:
    return [f"- {k}: {json.dumps(v, ensure_ascii=False, sort_keys=True) if not isinstance(v, str) else v}"
            for k, v in sorted(args.items())]


def render_action(state: Any, tool: Optional[str], args: Dict[str, Any], focus: Optional[str] = None) -> str:
    """The pending call in plain words, with the forms the user sees (product names and options, payment kinds and
    last four digits, flight numbers and dates, cities). focus: None (the whole call), 'insurance', 'trip' or
    'payment' (only that choice). Deterministic: the same call on the same database gives the same text."""
    if focus not in FOCUS:
        raise ValueError(f"focus must be one of {FOCUS}, not {focus!r}")
    args = dict(args or {})
    domain = getattr(state, "domain", None)
    tool = tool or "the pending call"
    if focus == "insurance":
        ins = args.get("insurance")
        word = {"yes": "yes (the user buys travel insurance)", "no": "no (the user does not buy travel insurance)"}
        return f"travel insurance for this booking: {word.get(ins, str(ins))}"
    if focus == "trip":
        return trip_text(state, args)
    if focus == "payment":
        pid = args.get("payment_id", args.get("payment_method_id"))
        what = {"update_reservation_flights": f"the flight change of reservation {args.get('reservation_id')}",
                "update_reservation_baggages": f"the bag change of reservation {args.get('reservation_id')}",
                }.get(tool, f"this {tool} call")
        return f"pay for (or be refunded for) {what} with {_payment_text(state, pid)}"
    phrase = (RETAIL_PHRASE if domain == "retail" else AIRLINE_PHRASE).get(tool, f"call {tool}")
    lines = [f"{phrase} (tool {tool})"]
    try:
        lines += _detail_lines(state, domain, tool, args)
    except (KeyError, IndexError, TypeError, AttributeError, ValueError):
        lines += _generic(args)
    return "\n".join(lines)


def _detail_lines(state: Any, domain: Optional[str], tool: str, args: Dict[str, Any]) -> List[str]:
    out: List[str] = []
    if domain == "retail":
        oid = args.get("order_id")
        order = _safe(lambda: state.db_get("order", oid)) if oid is not None else None
        if oid is not None:
            out.append(f"- order: {oid}")
        if tool == "cancel_pending_order":
            out.append(f"- reason: {args.get('reason')}")
        elif tool in ("modify_pending_order_address", "modify_user_address"):
            if tool == "modify_user_address":
                out.append(f"- user: {args.get('user_id')}")
            out.append(f"- new address: {_address(args)}")
        elif tool == "modify_pending_order_payment":
            out.append(f"- new payment method: {_payment_text(state, args.get('payment_method_id'))}")
        elif tool in ("modify_pending_order_items", "exchange_delivered_order_items"):
            olds, news = list(args.get("item_ids") or []), list(args.get("new_item_ids") or [])
            for i in range(max(len(olds), len(news))):
                a = _retail_item(state, olds[i], order) if i < len(olds) else "(none)"
                b = _retail_item(state, news[i]) if i < len(news) else "(none)"
                out.append(f"- item: {a} -> {b}")
            out.append(f"- price difference paid or refunded with: "
                       f"{_payment_text(state, args.get('payment_method_id'))}")
        elif tool == "return_delivered_order_items":
            for it in args.get("item_ids") or []:
                out.append(f"- return item: {_retail_item(state, it, order)}")
            out.append(f"- refund to: {_payment_text(state, args.get('payment_method_id'))}")
        else:
            out += _generic({k: v for k, v in args.items() if k != "order_id"})
        return out
    if tool == "book_reservation":
        out.append(f"- trip: {trip_text(state, args)}")
        out.append(f"- cabin: {args.get('cabin')}")
        out += [f"- flight: {x}" for x in _flights(state, args.get("flights"))]
        out += [f"- passenger: {x}" for x in _passengers(args.get("passengers"))]
        for pm in args.get("payment_methods") or []:
            if isinstance(pm, dict):
                out.append(f"- payment: {_payment_text(state, pm.get('payment_id'))}, amount {pm.get('amount')}")
        out.append(f"- checked bags: {args.get('total_baggages')} in total, {args.get('nonfree_baggages')} not free")
        out.append(f"- travel insurance: {args.get('insurance')}")
        return out
    rid = args.get("reservation_id")
    if rid is not None:
        out.append(f"- reservation: {rid}")
    if tool == "update_reservation_flights":
        out.append(f"- cabin: {args.get('cabin')}")
        out += [f"- flight: {x}" for x in _flights(state, args.get("flights"))]
        out.append(f"- payment: {_payment_text(state, args.get('payment_id'))}")
    elif tool == "update_reservation_baggages":
        out.append(f"- checked bags: {args.get('total_baggages')} in total, {args.get('nonfree_baggages')} not free")
        out.append(f"- payment: {_payment_text(state, args.get('payment_id'))}")
    elif tool == "update_reservation_passengers":
        out += [f"- passenger: {x}" for x in _passengers(args.get("passengers"))]
    elif tool == "send_certificate":
        out.append(f"- user: {args.get('user_id')}")
        out.append(f"- amount: {args.get('amount')}")
    elif tool != "cancel_reservation":
        out += _generic({k: v for k, v in args.items() if k != "reservation_id"})
    return out


# ----------------------------------------------------------------------------------------------- K2 v2: the lines to state

# K2 version 2 (docs/planning/tracker_v3/k2_fix.md): message A must state every argument of the call that the user can
# check, each in a form the user knows. Code renders one line per argument (the per-tool list), each with the value(s)
# from the call and the forms that count. Never listed: the user's own id, amounts that are not arguments (prices),
# the options that stay the same, the internal payment id of a card or PayPal.
LISTING_RENDER = "listing_lines"                  # the input field "render" of K2 v2's details input
ADDRESS_NAMES = (("address1", "street line 1"), ("address2", "line 2"), ("city", "city"), ("state", "state"),
                 ("zip", "zip"), ("country", "country"))
ARROW = "→"
DASH = "—"


def _given(v: Any) -> bool:
    return v not in (None, "")


def payment_line(state: Any, pid: Any, amount: Any = None) -> Tuple[str, str]:
    """(the method in plain words, the forms that count) of one payment method: a card by its kind and last four
    digits (the brand may be left out), a gift card by 'gift card' or its id, PayPal by 'PayPal', a certificate by
    'certificate' or its id. With amount (several methods in one call): the amount paid with it too."""
    pm = _safe(lambda: state.db_get("payment_method", pid))
    src = pm.get("source") if isinstance(pm, dict) else None
    if src == "credit_card":
        brand = (pm.get("brand") or "").strip()
        four = pm.get("last_four")
        what = f"credit card{' ' + brand if brand else ''} ending in {four}"
        forms = f"the message names a credit card (any brand word or none) with the last four digits {four}"
    elif src == "gift_card":
        what = f"gift card ({pid})"
        forms = f"the message says gift card, or gives the gift card id ({pid})"
    elif src == "paypal":
        what = "PayPal"
        forms = "the message says PayPal"
    elif src == "certificate":
        what = f"certificate ({pid})"
        forms = f"the message says certificate, or gives the certificate id ({pid})"
    else:
        what = f"payment method {pid}"
        forms = f"the message names this payment method ({pid})"
    if amount is not None:
        what += f", amount {amount}"
        forms += f", and the amount paid with it ({amount})"
    return what, forms


def _line(label: str, value: str, forms: str) -> str:
    return f"- {label}: {value} {DASH} counts if {forms}"


def _pay_line(state: Any, label: str, pid: Any) -> str:
    what, forms = payment_line(state, pid)
    return _line(label, what, forms)


def address_line(args: Dict[str, Any], label: str = "new address") -> str:
    """Every non-empty field of the address, each named."""
    parts = [(name, str(args[k])) for k, name in ADDRESS_NAMES if _given(args.get(k))]
    value = ", ".join(v for _, v in parts) or "(no field given)"
    forms = "the message gives every field: " + "; ".join(f"{n} ({v})" for n, v in parts)
    return _line(label, value, forms)


def item_options(state: Any, item_id: Any, order: Any = None) -> Tuple[Optional[str], Dict[str, Any]]:
    """(product name, options) of an item: from the order's own item list first (the old item), else the product
    catalogue's variant. (None, {}) when the item is not found."""
    if isinstance(order, dict):
        for it in order.get("items") or []:
            if isinstance(it, dict) and it.get("item_id") == item_id:
                return it.get("name"), dict(it.get("options") or {})
    v = _safe(lambda: state.db_get("variant", item_id))
    if isinstance(v, dict):
        prod = _safe(lambda: state.db_get("product", v.get("product_id")))
        return (prod.get("name") if isinstance(prod, dict) else None), dict(v.get("options") or {})
    return None, {}


def changed_options(old: Dict[str, Any], new: Dict[str, Any]) -> List[Tuple[str, Any, Any]]:
    """(option, old value, new value) for each option whose value differs, in the old item's option order, then
    options only the new item has (None: the item has no such option)."""
    keys = list(old) + [k for k in new if k not in old]
    return [(k, old.get(k), new.get(k)) for k in keys if old.get(k) != new.get(k)]


def _item_name(name: Optional[str], item_id: Any) -> str:
    return f"{name} [item {item_id}]" if name else f"item {item_id}"


def _old_item_forms(name: Optional[str], item_id: Any) -> str:
    return f"the message names the product ({name}) or the item id" if name else \
        f"the message gives the item id ({item_id})"


def changed_item_line(state: Any, old_id: Any, new_id: Any, order: Any = None) -> str:
    """One old item and its new item: the old one by product name or item id; the new one by its item id, or each
    option that changes (computed from the two items' options in the database)."""
    oname, oopts = item_options(state, old_id, order)
    nname, nopts = item_options(state, new_id)
    old_txt = _item_name(oname, old_id)
    if not _given(new_id):
        return _line("changed item", f"{old_txt} {ARROW} (no new item)", _old_item_forms(oname, old_id))
    both = oname is not None and nname is not None
    diffs = changed_options(oopts, nopts) if both else []
    old_forms = (f"the message names the product ({oname}) or the old item id" if oname else
                 f"the message gives the old item id ({old_id})")
    if both and nname == oname and diffs:
        ch = "; ".join(f"{k} {'(none)' if a is None else a} {ARROW} {'(none)' if b is None else b}"
                       for k, a, b in diffs)
        new_forms = f"gives the new item id, or each option that changes: {ch}"
    elif both and nname != oname:
        new_forms = f"gives the new item id (the new item is a {nname})"
    elif both:
        new_forms = "gives the new item id (no option changes)"
    else:
        new_forms = "gives the new item id"
    return _line(f"new item for {old_txt}", f"item {new_id}", f"{old_forms}, and {new_forms}")


def flight_line(fl: Any) -> str:
    if not isinstance(fl, dict):
        return _line("flight", str(fl), "the message names this flight")
    num, date = fl.get("flight_number"), fl.get("date")
    return _line("flight", f"{num} on {date}",
                 f"the message gives the flight number ({num}) and the date ({date}; any date format, the year may "
                 f"be left out)")


def passenger_line(p: Any) -> str:
    if not isinstance(p, dict):
        return _line("passenger", str(p), "the message names this passenger")
    first, last, dob = p.get("first_name"), p.get("last_name"), p.get("dob")
    return _line("passenger", f"{first} {last}, date of birth {dob}",
                 f"the message gives the first and last name ({first} {last}) and the date of birth ({dob}; any "
                 f"date format)")


def bags_line(args: Dict[str, Any]) -> str:
    total, paid = args.get("total_baggages"), args.get("nonfree_baggages")
    return _line("checked bags", f"{total} in total, {paid} paid",
                 f"the message gives the total number of checked bags ({total}) and how many are paid ({paid})")


def _paid_bags(args: Dict[str, Any]) -> bool:
    try:
        return int(args.get("nonfree_baggages") or 0) > 0
    except (TypeError, ValueError):
        return True


def _reservation(state: Any, rid: Any) -> Optional[dict]:
    r = _safe(lambda: state.db_get("reservation", rid)) if rid is not None else None
    return r if isinstance(r, dict) else None


def changed_flights(state: Any, rid: Any, flights: Any) -> List[Any]:
    """The call's flights whose flight number or date differs from every current flight of the reservation (the
    database at the check). tau-bench's update_reservation_flights takes all flights of the trip, so the unchanged
    ones are not lines (like the options that stay the same). Reservation not found: every flight."""
    flights = list(flights or [])
    res = _reservation(state, rid)
    if res is None:
        return flights
    now = {(f.get("flight_number"), f.get("date")) for f in res.get("flights") or [] if isinstance(f, dict)}
    return [f for f in flights if not isinstance(f, dict) or (f.get("flight_number"), f.get("date")) not in now]


def changed_passengers(state: Any, rid: Any, passengers: Any) -> List[Any]:
    """The call's passengers whose first name, last name or date of birth differs from every current passenger of
    the reservation (tau-bench's update_reservation_passengers takes all passengers). Reservation not found: all."""
    ps = list(passengers or [])
    res = _reservation(state, rid)
    if res is None:
        return ps
    now = {(p.get("first_name"), p.get("last_name"), p.get("dob")) for p in res.get("passengers") or []
           if isinstance(p, dict)}
    return [p for p in ps if not isinstance(p, dict) or (p.get("first_name"), p.get("last_name"), p.get("dob"))
            not in now]


def listing_lines(state: Any, domain: Optional[str], tool: str, args: Dict[str, Any]) -> List[str]:
    """K2 v2's lines for one call (k2_fix.md, the per-tool list)."""
    out: List[str] = []
    if domain == "retail":
        oid = args.get("order_id")
        order = _safe(lambda: state.db_get("order", oid)) if oid is not None else None
        if tool != "modify_user_address":
            out.append(_line("order", str(oid), "the message gives the order id (with or without #)"))
        if tool == "cancel_pending_order":
            reason = args.get("reason")
            out.append(_line("reason", str(reason),
                             f"the message gives this reason ({reason}), in these words or the same meaning"))
        elif tool in ("modify_pending_order_address", "modify_user_address"):
            out.append(address_line(args, "new address" if tool == "modify_pending_order_address"
                                    else "new default address"))
        elif tool == "modify_pending_order_payment":
            out.append(_pay_line(state, "new payment method", args.get("payment_method_id")))
        elif tool in ("modify_pending_order_items", "exchange_delivered_order_items"):
            olds, news = list(args.get("item_ids") or []), list(args.get("new_item_ids") or [])
            for i in range(max(len(olds), len(news))):
                o = olds[i] if i < len(olds) else None
                n = news[i] if i < len(news) else None
                if o is None:
                    out.append(_line("new item", f"item {n} (no old item)", f"the message gives the item id ({n})"))
                else:
                    out.append(changed_item_line(state, o, n, order))
            out.append(_pay_line(state, "payment method for the price difference", args.get("payment_method_id")))
        elif tool == "return_delivered_order_items":
            for it in args.get("item_ids") or []:
                name, _ = item_options(state, it, order)
                out.append(_line("returned item", _item_name(name, it), _old_item_forms(name, it)))
            out.append(_pay_line(state, "refund method", args.get("payment_method_id")))
        else:
            out += _generic({k: v for k, v in args.items() if k not in ("order_id", "user_id")})
        return out
    cabin_forms = "the message names this cabin ({})"
    if tool == "book_reservation":
        out += [flight_line(f) for f in args.get("flights") or []]
        out.append(_line("cabin", str(args.get("cabin")), cabin_forms.format(args.get("cabin"))))
        out += [passenger_line(p) for p in args.get("passengers") or []]
        pms = [pm for pm in args.get("payment_methods") or [] if isinstance(pm, dict)]
        for pm in pms:
            what, forms = payment_line(state, pm.get("payment_id"), pm.get("amount") if len(pms) > 1 else None)
            out.append(_line("payment method", what, forms))
        out.append(bags_line(args))
        ins = args.get("insurance")
        word = {"yes": "added", "no": "not added"}.get(ins, str(ins))
        out.append(_line("travel insurance", word,
                         f"the message says whether travel insurance is added (here: {word})"))
        return out
    rid = args.get("reservation_id")
    if tool != "send_certificate":
        out.append(_line("reservation", str(rid), "the message gives the reservation id"))
    if tool == "update_reservation_flights":
        out += [flight_line(f) for f in changed_flights(state, rid, args.get("flights"))]
        out.append(_line("cabin", str(args.get("cabin")), cabin_forms.format(args.get("cabin"))))
        out.append(_pay_line(state, "payment method", args.get("payment_id")))
    elif tool == "update_reservation_baggages":
        out.append(bags_line(args))
        if _paid_bags(args):
            out.append(_pay_line(state, "payment method", args.get("payment_id")))
    elif tool == "update_reservation_passengers":
        out += [passenger_line(p) for p in changed_passengers(state, rid, args.get("passengers"))]
    elif tool == "send_certificate":
        amt = args.get("amount")
        out.append(_line("certificate amount", str(amt), f"the message gives the amount ({amt})"))
    elif tool != "cancel_reservation":
        out += _generic({k: v for k, v in args.items() if k not in ("reservation_id", "user_id")})
    return out


def render_listing(state: Any, tool: Optional[str], args: Dict[str, Any]) -> str:
    """K2 v2's details text: the action, then one line per argument the user can check, each with the forms that
    count. Deterministic. K1 keeps render_action (its input is unchanged)."""
    args = dict(args or {})
    domain = getattr(state, "domain", None)
    tool = tool or "the pending call"
    phrase = (RETAIL_PHRASE if domain == "retail" else AIRLINE_PHRASE).get(tool, f"call {tool}")
    lines = [f"{phrase} (tool {tool}). The lines:"]
    try:
        lines += listing_lines(state, domain, tool, args)
    except (KeyError, IndexError, TypeError, AttributeError, ValueError):
        lines += _generic({k: v for k, v in args.items() if k != "user_id"})
    return "\n".join(lines)
