"""A stand-in for the bits of pygame that Pad uses, so tests need no real pad."""
from types import SimpleNamespace

import pygame


class FakeJoystick:
    def __init__(self, name="Logitech Dual Action", axes=None, buttons=None, hat=(0, 0), instance_id=0):
        self.name = name
        self.axes = axes or [0.0] * 4
        self.buttons = buttons or [0] * 14
        self.hat = hat
        self.instance_id = instance_id
        self.rumbles = []

    def init(self): pass
    def quit(self): pass
    def get_name(self): return self.name
    def get_axis(self, i): return self.axes[i]
    def get_button(self, i): return self.buttons[i]
    def get_numbuttons(self): return len(self.buttons)
    def get_hat(self, i): return self.hat
    def get_instance_id(self): return self.instance_id

    def rumble(self, low, high, duration):
        self.rumbles.append((low, high, duration))
        return True

    def stop_rumble(self): pass


class FakePygame:
    QUIT = pygame.QUIT
    JOYBUTTONDOWN = pygame.JOYBUTTONDOWN
    JOYAXISMOTION = pygame.JOYAXISMOTION
    JOYDEVICEADDED = pygame.JOYDEVICEADDED
    JOYDEVICEREMOVED = pygame.JOYDEVICEREMOVED

    def __init__(self, *pads):
        self.pads = list(pads)   # what's plugged in, by device index
        self.posted = []
        self.joystick_inits = 0
        fake = self

        class Joystick:
            def __new__(cls, i):
                return fake.pads[i]

        self.joystick = SimpleNamespace(
            init=self._joystick_init, quit=lambda: None,
            get_count=lambda: len(self.pads), Joystick=Joystick)
        self.event = SimpleNamespace(get=self._get, pump=lambda: None)

    def init(self): pass

    def _joystick_init(self):
        self.joystick_inits += 1

    def post(self, type, **attrs):
        self.posted.append(SimpleNamespace(type=type, **attrs))

    def _get(self):
        events, self.posted = self.posted, []
        return events
