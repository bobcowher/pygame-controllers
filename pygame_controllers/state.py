from dataclasses import dataclass, field

from .pads import BUTTONS


def _no_buttons():
    return {name: False for name in BUTTONS}


@dataclass
class State:
    """One snapshot of the pad. Nothing pygame in here, so another input
    source (a network API, say) can fill one in and project code won't care."""
    left_x: float = 0.0     # -1..1, right is positive
    left_y: float = 0.0     # -1..1, up is positive
    right_x: float = 0.0
    right_y: float = 0.0
    buttons: dict = field(default_factory=_no_buttons)  # every name in BUTTONS
    dpad: tuple = (0, 0)    # (x, y), right and up positive
    connected: bool = True
    ready: bool = False     # sticks have read centered since connecting
