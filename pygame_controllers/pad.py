import time

import pygame

from .pads import BUTTONS, PADS
from .state import State

TRIGGER_HELD = 0.0  # a trigger axis runs -1 (rest) to 1 (pulled); past halfway counts as held


class UnknownPad(Exception):
    pass


def _merge(base, override):
    """A pad table with override on top: button/axis numbers merge, the rest replaces."""
    merged = {"buttons": {}, "axes": {}, "triggers": {}, "invert": [], "hat": None}
    for table in (base or {}), (override or {}):
        merged["buttons"].update(table.get("buttons", {}))
        merged["axes"].update(table.get("axes", {}))
        merged["triggers"].update(table.get("triggers", {}))
        for key in ("invert", "hat"):
            if key in table:
                merged[key] = table[key]
    return merged


class Pad:
    """One gamepad, read by name. Reports input only; the project owns its loop."""

    def __init__(self, mapping=None, deadzone=0.15, wait=True, timeout=None, retry_interval=5,
                 clock=time.monotonic):
        self.mapping = mapping
        self.deadzone = deadzone
        self.retry_interval = retry_interval
        self.clock = clock
        self.last_retry = clock()

        self.presses = set()         # button names pressed since pressed() last took them
        self._triggers_held = set()  # trigger axes past halfway, so a pull is one press
        self.quit_requested = False  # SDL turns SIGTERM/SIGINT (Ctrl-C) into QUIT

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

    def _try_connect(self, raise_unknown, reinit=True):
        """Open the first pad if there is one we know. True if connected.

        reinit restarts pygame's joystick module so it rescans for pads; not
        needed when pygame has just told us a pad was added.
        """
        if reinit:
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
        """A State snapshot of the pad. Never blocks, connected or not.

        Drains pygame's event queue: button presses (for pressed()), QUIT, and
        pads being unplugged and plugged back in.
        """
        self._handle_events()
        if not self.connected and self.clock() - self.last_retry >= self.retry_interval:
            # Fallback in case no "added" event arrives: a rescan every few seconds
            self.last_retry = self.clock()
            self._try_connect(raise_unknown=False)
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
        for name, axis in self.table["triggers"].items():
            buttons[name] = self.joystick.get_axis(axis) > TRIGGER_HELD

        dpad = (0, 0)
        if self.table["hat"] is not None:
            dpad = tuple(self.joystick.get_hat(self.table["hat"]))

        return State(**sticks, buttons=buttons, dpad=dpad, connected=True, ready=self.armed)

    def pressed(self, name):
        """True once per press of a button, even a tap shorter than one loop."""
        if name in self.presses:
            self.presses.discard(name)
            return True
        return False

    def clear_presses(self):
        """Forget presses not yet taken, e.g. ones made while the program was busy.

        Those may still be in pygame's queue, so drain it first (QUIT and
        unplugging are still noticed).
        """
        self._handle_events()
        self.presses.clear()

    def buzz(self, pulses=1, length=1, strength=0.6, seconds=0.25, sleep=time.sleep):
        """Rumble the pad: `pulses` buzzes of `length` x `seconds` each. Does
        nothing without a pad, or on a pad that can't rumble."""
        for _ in range(pulses):
            if not self.connected:
                return
            self.joystick.rumble(strength, strength, 0)
            sleep(seconds * length)
            self.joystick.stop_rumble()
            sleep(seconds)

    def wait_for_release(self):
        """Block until nothing is held, so the next step starts clean."""
        while self.connected and any(self.joystick.get_button(i) for i in range(self.joystick.get_numbuttons())):
            pygame.event.pump()
            time.sleep(0.05)

    def _handle_events(self):
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                self.quit_requested = True
            elif event.type == pygame.JOYBUTTONDOWN and self._is_ours(event):
                for name, number in self.table["buttons"].items():
                    if number == event.button:
                        self.presses.add(name)
            elif event.type == pygame.JOYAXISMOTION and self._is_ours(event):
                for name, axis in self.table["triggers"].items():
                    if axis == event.axis:
                        held = event.value > TRIGGER_HELD
                        if held and name not in self._triggers_held:
                            self.presses.add(name)
                        (self._triggers_held.add if held else self._triggers_held.discard)(name)
            elif event.type == pygame.JOYDEVICEREMOVED and self._is_ours(event):
                print(f"Gamepad disconnected: {self.name}")
                self.joystick = None
                self.presses.clear()
                self._triggers_held.clear()
                self.last_retry = self.clock()
            elif event.type == pygame.JOYDEVICEADDED and not self.connected:
                self._try_connect(raise_unknown=False, reinit=False)

    def _is_ours(self, event):
        return self.connected and event.instance_id == self.joystick.get_instance_id()

    def _apply_deadzone(self, value):
        """Zero inside the deadzone, then stretch the rest back to the full -1..1."""
        magnitude = abs(value)
        if magnitude < self.deadzone:
            return 0.0
        remapped = (magnitude - self.deadzone) / (1 - self.deadzone)
        return remapped if value > 0 else -remapped
