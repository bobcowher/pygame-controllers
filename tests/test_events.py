from pygame_controllers import pad as pad_module
from pygame_controllers import Pad
from fake_pygame import FakeJoystick, FakePygame


class Clock:
    def __init__(self):
        self.now = 0.0

    def __call__(self):
        return self.now


def setup(monkeypatch, *pads, clock=None):
    fake = FakePygame(*pads)
    monkeypatch.setattr(pad_module, "pygame", fake)
    pad = Pad(wait=False, clock=clock or Clock())
    return fake, pad


def test_press_between_reads_counts_once(monkeypatch):
    fake, pad = setup(monkeypatch, FakeJoystick())
    fake.post(fake.JOYBUTTONDOWN, instance_id=0, button=9)  # pressed and already released
    pad.read()
    assert pad.pressed("Start")
    assert not pad.pressed("Start")


def test_clear_presses_drops_latched(monkeypatch):
    fake, pad = setup(monkeypatch, FakeJoystick())
    fake.post(fake.JOYBUTTONDOWN, instance_id=0, button=9)
    pad.read()
    pad.clear_presses()
    assert not pad.pressed("Start")


def test_quit_event_sets_quit_requested(monkeypatch):
    fake, pad = setup(monkeypatch, FakeJoystick())
    assert not pad.quit_requested
    fake.post(fake.QUIT)
    pad.read()
    assert pad.quit_requested


def test_removed_reports_disconnected(monkeypatch):
    js = FakeJoystick(axes=[0.5, 0, 0, 0])
    fake, pad = setup(monkeypatch, js)
    fake.pads.clear()
    fake.post(fake.JOYDEVICEREMOVED, instance_id=0)
    s = pad.read()
    assert s.connected is False and s.left_x == 0


def test_added_reconnects_and_rearms(monkeypatch):
    js = FakeJoystick()
    fake, pad = setup(monkeypatch, js)
    pad.read()
    fake.pads.clear()
    fake.post(fake.JOYDEVICEREMOVED, instance_id=0)
    pad.read()
    js.axes[1] = -1.0  # stale axis on the way back
    fake.pads.append(js)
    fake.post(fake.JOYDEVICEADDED, device_index=0)
    s = pad.read()
    assert s.connected and not s.ready
    js.axes[1] = 0.0
    assert pad.read().ready


def test_added_for_open_pad_is_ignored(monkeypatch):
    js = FakeJoystick()
    fake, pad = setup(monkeypatch, js)
    assert pad.read().ready
    fake.post(fake.JOYDEVICEADDED, device_index=0)  # SDL sends this at startup too
    assert pad.read().ready
    assert pad.joystick is js


def test_reconnect_to_different_pad_uses_its_table(monkeypatch):
    fake, pad = setup(monkeypatch, FakeJoystick())
    fake.pads[:] = []
    fake.post(fake.JOYDEVICEREMOVED, instance_id=0)
    pad.read()
    pro = FakeJoystick(name="Pro Controller", instance_id=1)
    pro.buttons[10] = 1
    fake.pads.append(pro)
    fake.post(fake.JOYDEVICEADDED, device_index=0)
    assert pad.read().buttons["Start"]
    assert pad.name == "Pro Controller"


def test_reconnect_to_unknown_pad_stays_disconnected(monkeypatch):
    fake, pad = setup(monkeypatch, FakeJoystick())
    fake.pads[:] = []
    fake.post(fake.JOYDEVICEREMOVED, instance_id=0)
    pad.read()
    fake.pads.append(FakeJoystick(name="Mystery", instance_id=1))
    fake.post(fake.JOYDEVICEADDED, device_index=0)
    assert pad.read().connected is False


def test_fallback_retry_without_hotplug_event(monkeypatch):
    clock = Clock()
    js = FakeJoystick()
    fake, pad = setup(monkeypatch, js, clock=clock)
    fake.pads.clear()
    fake.post(fake.JOYDEVICEREMOVED, instance_id=0)
    pad.read()
    fake.pads.append(js)          # back, but no JOYDEVICEADDED arrives
    inits = fake.joystick_inits
    clock.now = 4.0
    assert pad.read().connected is False
    assert fake.joystick_inits == inits   # no re-init before retry_interval
    clock.now = 5.5
    assert pad.read().connected is True


def test_clear_presses_drops_presses_still_queued(monkeypatch):
    # Presses made while the program was busy are still in pygame's queue
    fake, pad = setup(monkeypatch, FakeJoystick())
    pad.read()
    fake.post(fake.JOYBUTTONDOWN, instance_id=0, button=8)
    pad.clear_presses()
    pad.read()
    assert not pad.pressed("Back")


def test_clear_presses_keeps_quit(monkeypatch):
    fake, pad = setup(monkeypatch, FakeJoystick())
    fake.post(fake.QUIT)
    pad.clear_presses()
    assert pad.quit_requested
