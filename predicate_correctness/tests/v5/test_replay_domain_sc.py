"""Session C part 3 tests B2: replay --domain must never relabel rows of another domain."""
import json

import pytest

from v5.replay import ReplayError, Select, load_saved

MSGS = [{"role": "user", "content": "hi"}, {"role": "assistant", "content": "hello"}]


def _write(path, task_indexes):
    path.parent.mkdir(parents=True, exist_ok=True)
    path.write_text("".join(json.dumps({"task_index": t, "messages": MSGS}) + "\n" for t in task_indexes))


@pytest.fixture
def root(tmp_path):
    r = tmp_path / "myset"
    _write(r / "airline" / "none" / "episodes.jsonl", [4, 6])
    _write(r / "retail" / "none" / "episodes.jsonl", [4, 6])
    return r


def test_mismatch_fails_not_relabelled(root):
    with pytest.raises(ReplayError):
        load_saved(str(root), domain="airline")


def test_mismatch_error_names_the_domains(root):
    with pytest.raises(ReplayError) as e:
        load_saved(str(root), domain="airline")
    assert "retail" in str(e.value)


def test_mismatch_single_retail_file_fails(root):
    with pytest.raises(ReplayError):
        load_saved(str(root / "retail"), domain="airline")


def test_matching_path_loads_all_rows(root):
    convs = load_saved(str(root / "airline"), domain="airline")
    assert len(convs) == 2
    assert {c.domain for c in convs} == {"airline"}
    assert sorted(c.task_index for c in convs) == [4, 6]


def test_no_domain_arg_keeps_true_domains(root):
    convs = load_saved(str(root))
    assert sorted(c.domain for c in convs) == ["airline", "airline", "retail", "retail"]


def test_no_id_collision(root):
    convs = load_saved(str(root))
    ids = [c.id for c in convs]
    assert len(ids) == len(set(ids)) == 4


def test_mismatch_with_select_still_fails(root):
    with pytest.raises(ReplayError):
        load_saved(str(root), select=Select(tasks=(4,)), domain="airline")
