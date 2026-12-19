# Session C disputes
None from c0 build tests (BLD_22, 58, 59, 121 all fixed on the test side).
| FX-RP | tests/v5/test_replay_c.py::test_rp_081_main_happy_path:173 | asserts Guard.load dir == compiled/; contradicts contract and F4-1 test (test_F4_1_guard_load_gets_build_out_dir). Should assert compiled.parent. | ruled: test wrong, fixed (this commit)
| FX-GD | tests/v5/test_guard_d.py::test_gd_117-119 | two calls in one msg checked both; contradicts R5 | gd_117-119 superseded by R5, updated 13dd3e5
