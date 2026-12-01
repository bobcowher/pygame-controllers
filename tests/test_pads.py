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
