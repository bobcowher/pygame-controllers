import pytest

from pygame_controllers import pad as pad_module
from pygame_controllers import Pad, UnknownPad
from fake_pygame import FakeJoystick, FakePygame

MYSTERY = {"buttons": {"A": 0, "Start": 1}, "axes": {"left_x": 0, "left_y": 1, "right_x": 2, "right_y": 3},
           "invert": [], "hat": 0}


def use(monkeypatch, *pads):
    fake = FakePygame(*pads)
    monkeypatch.setattr(pad_module, "pygame", fake)
    return fake


def test_override_merges_over_known_pad(monkeypatch):
    js = FakeJoystick()
    use(monkeypatch, js)
    pad = Pad(mapping={"buttons": {"Start": 11}})
    js.buttons[11] = 1
    js.buttons[8] = 1
    s = pad.read()
    assert s.buttons["Start"] and s.buttons["Back"]


def test_override_adds_unknown_pad(monkeypatch):
    use(monkeypatch, FakeJoystick(name="Mystery"))
    pad = Pad(mapping=MYSTERY)
    assert pad.connected and pad.name == "Mystery"


def test_unknown_pad_raises_with_wait(monkeypatch):
    use(monkeypatch, FakeJoystick(name="Mystery"))
    with pytest.raises(UnknownPad) as e:
        Pad()
    assert "Mystery" in str(e.value) and "pygame_controllers.debug" in str(e.value)


def test_unknown_pad_without_wait_reports_disconnected(monkeypatch):
    use(monkeypatch, FakeJoystick(name="Mystery"))
    pad = Pad(wait=False)
    assert pad.read().connected is False


def test_no_pad_without_wait_returns_at_once(monkeypatch):
    use(monkeypatch)
    pad = Pad(wait=False)
    assert pad.read().connected is False


def test_wait_times_out(monkeypatch):
    use(monkeypatch)
    with pytest.raises(TimeoutError):
        Pad(timeout=0.01, retry_interval=0.001)


def test_sticks_wait_for_center(monkeypatch):
    js = FakeJoystick(axes=[0.0, -1.0, 0.0, 0.0])  # stale -1.0 before the first event
    use(monkeypatch, js)
    pad = Pad()
    s = pad.read()
    assert s.left_y == 0 and not s.ready
    js.axes[1] = 0.0
    assert pad.read().ready
    js.axes[1] = -1.0
    assert pad.read().left_y == 1.0  # up is positive


def test_deadzone_remaps(monkeypatch):
    js = FakeJoystick()
    use(monkeypatch, js)
    pad = Pad()
    pad.read()  # arm
    for raw, expected in [(0.1, 0.0), (0.575, 0.5), (-1.0, -1.0)]:
        js.axes[0] = raw
        assert pad.read().left_x == pytest.approx(expected)


def test_buttons_and_dpad(monkeypatch):
    js = FakeJoystick(hat=(1, -1))
    js.buttons[9] = 1
    use(monkeypatch, js)
    s = Pad().read()
    assert s.buttons["Start"] and not s.buttons["Home"]
    assert s.dpad == (1, -1)


def test_buzz_rumbles_each_pulse(monkeypatch):
    js = FakeJoystick()
    use(monkeypatch, js)
    Pad().buzz(pulses=2, sleep=lambda s: None)
    assert js.rumbles == [(0.6, 0.6, 0), (0.6, 0.6, 0)]


def test_buzz_when_disconnected_does_nothing(monkeypatch):
    use(monkeypatch)
    Pad(wait=False).buzz(sleep=lambda s: None)  # no pad: no error
