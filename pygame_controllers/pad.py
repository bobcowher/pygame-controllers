import time

import pygame

from .pads import BUTTONS, PADS
from .state import State


class UnknownPad(Exception):
    pass


def _merge(base, override):
    """A pad table with override on top: button/axis numbers merge, the rest replaces."""
    merged = {"buttons": {}, "axes": {}, "invert": [], "hat": None}
    for table in (base or {}), (override or {}):
        merged["buttons"].update(table.get("buttons", {}))
        merged["axes"].update(table.get("axes", {}))
        for key in ("invert", "hat"):
            if key in table:
                merged[key] = table[key]
    return merged


class Pad:
    """One gamepad, read by name. Reports input only; the project owns its loop."""

    def __init__(self, mapping=None, deadzone=0.15, wait=True, timeout=None, retry_interval=5):
        self.mapping = mapping
        self.deadzone = deadzone
        self.retry_interval = retry_interval

        self.joystick = None
        self.table = None
        self.name = None
        self.armed = False

        pygame.init()
        pygame.joystick.init()

        if wait:
            self._wait_for_pad(timeout)
        else:
            self._try_connect(raise_unknown=False)

    @property
    def connected(self):
        return self.joystick is not None

    def _wait_for_pad(self, timeout):
        deadline = None if timeout is None else time.time() + timeout
        while not self._try_connect(raise_unknown=True):
            if deadline is not None and time.time() >= deadline:
                raise TimeoutError(f"No gamepad found after {timeout}s")
            print(f"No gamepad found. Retrying in {self.retry_interval}s...")
            time.sleep(self.retry_interval)

    def _try_connect(self, raise_unknown):
        """Open the first pad if there is one we know. True if connected."""
        pygame.joystick.quit()
        pygame.joystick.init()
        if pygame.joystick.get_count() == 0:
            return False
        joystick = pygame.joystick.Joystick(0)
        joystick.init()
        name = joystick.get_name()
        if name not in PADS and self.mapping is None:
            message = (f"Unknown gamepad {name!r}. Run `python -m pygame_controllers.debug` to read "
                       f"its buttons, then add it to pads.py or pass Pad(mapping=...).")
            if raise_unknown:
                raise UnknownPad(message)
            print(message)
            return False
        self.joystick = joystick
        self.name = name
        self.table = _merge(PADS.get(name), self.mapping)
        self.armed = False
        print(f"Gamepad connected: {name}")
        return True

    def read(self):
        """A State snapshot of the pad."""
        if not self.connected:
            return State(connected=False)

        sticks = {}
        for stick, axis in self.table["axes"].items():
            value = self.joystick.get_axis(axis)
            if stick in self.table["invert"]:
                value = -value
            sticks[stick] = self._apply_deadzone(value)

        # Axes read a stale -1.0 until the first event arrives. Ignore the
        # sticks until they have read centered once.
        if not self.armed:
            if all(v == 0 for v in sticks.values()):
                self.armed = True
                print("Sticks centered - controls live")
            else:
                sticks = {stick: 0.0 for stick in sticks}

        buttons = {name: False for name in BUTTONS}
        for name, number in self.table["buttons"].items():
            buttons[name] = bool(self.joystick.get_button(number))

        dpad = (0, 0)
        if self.table["hat"] is not None:
            dpad = tuple(self.joystick.get_hat(self.table["hat"]))

        return State(**sticks, buttons=buttons, dpad=dpad, connected=True, ready=self.armed)

    def _apply_deadzone(self, value):
        """Zero inside the deadzone, then stretch the rest back to the full -1..1."""
        magnitude = abs(value)
        if magnitude < self.deadzone:
            return 0.0
        remapped = (magnitude - self.deadzone) / (1 - self.deadzone)
        return remapped if value > 0 else -remapped
