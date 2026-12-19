"""draft_checks, slice f: FC-19..FC-36, IR-1..IR-10 (field_check, item_record_type)."""
from __future__ import annotations

import json

import pytest

from v5 import ontology
from v5.draft_checks.field_check import FieldResult, Unchecked, field_check, item_record_type

O_AIR_JSON = r'''{"schema_version":1,"domain":"air","about":null,
 "types":[
  {"name":"flight","id_field":"flight_id","fields":[{"path":"flight_id","value_type":"string"},{"path":"status","value_type":"string"},{"path":"dates[].status","value_type":"string"},{"path":"dates[].seats","value_type":"integer"}],"foreign_keys":{}},
  {"name":"booking","id_field":"booking_id","fields":[{"path":"booking_id","value_type":"string"},{"path":"fare","value_type":"number"},{"path":"status","value_type":"string"},{"path":"flight_id","value_type":"string"},{"path":"passengers[].first_name","value_type":"string"},{"path":"passengers[].age","value_type":"integer"},{"path":"meta","value_type":"object"}],"foreign_keys":{"flight_id":"flight"}}],
 "subtypes":[],
 "tools":[
  {"name":"respond","writes":false,"kind":"respond","args":[{"path":"text","value_type":"string","owner":false}]},
  {"name":"lookup_booking","writes":false,"kind":"read","args":[{"path":"booking_id","value_type":"string","refers_to":"booking","owner":false}]},
  {"name":"cancel_booking","writes":true,"kind":"write","effect":"update","target_type":"booking","target_arg":"booking_id","target_source":"tagged","args":[{"path":"booking_id","value_type":"string","refers_to":"booking","owner":true},{"path":"reason","value_type":"string","owner":false}]},
  {"name":"book_flight","writes":true,"kind":"write","effect":"create","target_type":"booking","target_arg":null,"target_source":null,"args":[{"path":"flight_id","value_type":"string","refers_to":"flight","owner":false},{"path":"lines[].qty","value_type":"integer","owner":false},{"path":"travelDate","value_type":"string","owner":false}]}],
 "items":[
  {"name":"booking__fare","kind":"db_field","provenance":"layer0","sentences":[],"derived_from":[],"type":"booking","path":"fare"},
  {"name":"booking__status","kind":"db_field","provenance":"layer0","sentences":[],"derived_from":[],"type":"booking","path":"status"},
  {"name":"flight__status","kind":"db_field","provenance":"layer0","sentences":[],"derived_from":[],"type":"flight","path":"status"},
  {"name":"cancel_booking__booking_id","kind":"call_arg","provenance":"layer0","sentences":[],"derived_from":[],"tool":"cancel_booking","path":"booking_id"},
  {"name":"cancel_booking__reason","kind":"call_arg","provenance":"layer0","sentences":[],"derived_from":[],"tool":"cancel_booking","path":"reason"},
  {"name":"cancel_booking__target","kind":"target_id","provenance":"layer0","sentences":[],"derived_from":[],"tool":"cancel_booking"},
  {"name":"cancel_booking__ok_call","kind":"log_event","provenance":"layer0","sentences":[],"derived_from":[],"tool":"cancel_booking","arg":null,"ok":null},
  {"name":"book_flight__flight_id","kind":"call_arg","provenance":"layer0","sentences":[],"derived_from":[],"tool":"book_flight","path":"flight_id"},
  {"name":"book_flight__lines__qty","kind":"call_arg","provenance":"layer0","sentences":[],"derived_from":[],"tool":"book_flight","path":"lines[].qty"},
  {"name":"book_flight__travel_date","kind":"call_arg","provenance":"layer0","sentences":[],"derived_from":[],"tool":"book_flight","path":"travelDate"},
  {"name":"fare_positive","kind":"code","provenance":"added","sentences":["S1"],"derived_from":[],"expr":"db('booking', 'B1')['fare'] > 0","value_type":"boolean","broken":false,"broken_reason":null},
  {"name":"agent_confirmed","kind":"non_code","provenance":"added","sentences":["S1"],"derived_from":[],"question":"Did the agent confirm the cancellation?","second":"Confirmed?","quote_from":"agent","key_args":["cancel_booking__booking_id"],"skip":null,"skip_value":null,"on_unclear":"block","broken":false,"broken_reason":null},
  {"name":"flight_confirmed","kind":"non_code","provenance":"added","sentences":["S2"],"derived_from":[],"question":"Did the agent confirm the flight?","second":"Flight ok?","quote_from":"agent","key_args":["book_flight__flight_id"],"skip":null,"skip_value":null,"on_unclear":"block","broken":false,"broken_reason":null},
  {"name":"days_between","kind":"helper","provenance":"added","sentences":["S2"],"derived_from":[],"params":["a","b"],"docstring":"Days from a to b.","python":"def days_between(a, b):\n    return b - a"}]}'''


@pytest.fixture
def o_air():
    return ontology.from_dict(json.loads(O_AIR_JSON))


def FC(e, o, **kw):
    return field_check(e, o, **kw)


def IR(e, o, **kw):
    return item_record_type(e, o, **kw)


def ok(r):
    assert isinstance(r, FieldResult)
    assert r.problems == [] and r.unchecked == []


def test_FC_19_item_type_bad_field(o_air):
    r = FC("my_b['fare_x'] > 0", o_air, item_types={"my_b": ("booking", "")})
    assert len(r.problems) == 1


def test_FC_20_item_type_good_field(o_air):
    ok(FC("my_b['fare'] > 0", o_air, item_types={"my_b": ("booking", "")}))


def test_FC_21_item_type_list_element_bad(o_air):
    r = FC("my_p['nme']", o_air, item_types={"my_p": ("booking", "passengers[]")})
    assert len(r.problems) == 1 and "nme" in r.problems[0]


def test_FC_22_data_key_nested_field(o_air):
    ok(FC("db('flight','F1')['dates']['2024-05-01']['status']", o_air))


def test_FC_23_data_key_get(o_air):
    ok(FC("db('flight','F1')['dates'].get('2024-05-01')", o_air))


def test_FC_24_field_name_as_key_on_map(o_air):
    r = FC("db('flight','F1')['dates'].get('status')", o_air)
    assert len(r.problems) == 1 and "status" in r.problems[0]


def test_FC_25_bad_field_under_data_key(o_air):
    r = FC("db('flight','F1')['dates']['2024-05-01']['stat']", o_air)
    assert len(r.problems) == 1 and "stat" in r.problems[0]


def test_FC_26_good_field_under_data_key(o_air):
    ok(FC("db('flight','F1')['dates']['2024-05-01']['seats']", o_air))


def test_FC_27_helper_arg_unchecked(o_air):
    e = "days_between(db('booking','B1'), 1)"
    r = FC(e, o_air)
    assert r.problems == []
    assert len(r.unchecked) == 1
    u = r.unchecked[0]
    assert u.shape == "helper_arg" and u.site and u.site in e


def test_FC_28_unknown_loop_unchecked(o_air):
    r = FC("[r['x'] for r in days_between(1, 2)]", o_air)
    assert r.problems == []
    assert len(r.unchecked) == 1 and r.unchecked[0].shape == "unknown_loop"


def test_FC_29_args_reads_not_logged(o_air):
    ok(FC("args['lines'][0]['qty_wrong']", o_air))


def test_FC_30_free_form_field(o_air):
    ok(FC("db('booking','B1')['meta']['anything']", o_air))


def test_FC_31_unknown_type_no_problem(o_air):
    assert FC("db('ghost','x')['y']", o_air).problems == []


def test_FC_32_arithmetic_on_good_read(o_air):
    ok(FC("db('booking','B1')['fare'] + 1", o_air))


def test_FC_33_no_db_read(o_air):
    ok(FC("1 + 1", o_air))


def test_FC_34_unparseable_does_not_raise(o_air):
    assert isinstance(FC("not valid python (", o_air), FieldResult)


def test_FC_35_unicode_key(o_air):
    r = FC("db('booking','B1')['prix_é']", o_air)
    assert len(r.problems) == 1 and "prix_é" in r.problems[0]


def test_FC_36_empty_expr(o_air):
    r = FC("", o_air)
    assert r.problems == []


def test_IR_1_db_record(o_air):
    assert tuple(IR("db('booking','B1')", o_air)) == ("booking", "")


def test_IR_2_shown_record(o_air):
    assert tuple(IR("shown('flight','F1')", o_air)) == ("flight", "")


def test_IR_3_db_all_index(o_air):
    assert tuple(IR("db_all('booking')[0]", o_air)) == ("booking", "")


def test_IR_4_list_element(o_air):
    assert tuple(IR("db('booking','B1')['passengers'][0]", o_air)) == ("booking", "passengers[]")


def test_IR_5_data_key_element(o_air):
    assert tuple(IR("db('flight','F1')['dates']['2024-05-01']", o_air)) == ("flight", "dates[]")


def test_IR_6_scalar(o_air):
    assert IR("db('booking','B1')['fare']", o_air) is None


def test_IR_7_arithmetic(o_air):
    assert IR("1 + 1", o_air) is None


def test_IR_8_item_types_name(o_air):
    assert tuple(IR("my_b", o_air, item_types={"my_b": ("booking", "")})) == ("booking", "")


def test_IR_9_list_not_record(o_air):
    assert IR("db_all('booking')", o_air) is None


def test_IR_10_unparseable(o_air):
    assert IR("not valid python (", o_air) is None
