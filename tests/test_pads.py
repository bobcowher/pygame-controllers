from pygame_controllers import BUTTONS, PADS, STICKS, State


def test_every_pad_uses_only_known_names():
    for name, pad in PADS.items():
        assert set(pad["buttons"]) <= set(BUTTONS), name
        assert set(pad["axes"]) <= set(STICKS), name
        assert set(pad["invert"]) <= set(STICKS), name


def test_logitech_matches_marty():
    b = PADS["Logitech Dual Action"]["buttons"]
    assert (b["Back"], b["Start"], b["LB"], b["RB"], b["LT"], b["RT"]) == (8, 9, 4, 5, 6, 7)


def test_pro_controller_is_by_position():
    assert PADS["Pro Controller"]["buttons"]["A"] == 0  # bottom button, labelled B


def test_state_defaults():
    s = State()
    assert s.buttons == {name: False for name in BUTTONS}
    assert (s.left_x, s.left_y, s.right_x, s.right_y) == (0, 0, 0, 0)
    assert s.dpad == (0, 0)
    assert s.connected is True and s.ready is False


def test_every_pad_triggers_use_known_names():
    for name, pad in PADS.items():
        assert set(pad.get("triggers", {})) <= set(BUTTONS), name


def test_8bitdo_xinput_mode_is_known_with_trigger_axes():
    pad = PADS["8BitDo Ultimate Wireless / Pro 2 Wired Controller"]
    assert pad["triggers"] == {"LT": 2, "RT": 5}
    assert "LT" not in pad["buttons"] and "RT" not in pad["buttons"]
    assert (pad["buttons"]["Back"], pad["buttons"]["Start"]) == (6, 7)
