"""Known pads, keyed by the name pygame reports (joystick.get_name()).

Names follow position, not the printed label: "A" is always the bottom face
button, so swapping pads changes nothing in project code. Sticks are listed
in "invert" when pygame reports them backwards from right/up positive.
Analog triggers that pygame reports as axes (resting at -1) go in "triggers":
they read as held past halfway, so project code still sees buttons["LT"].

To add a pad: run `python -m pygame_controllers.debug`, press everything, and
copy the numbers into a new entry (or pass them to Pad(mapping=...)).
"""

BUTTONS = ["A", "B", "X", "Y", "LB", "RB", "LT", "RT", "Back", "Start", "Home", "LS", "RS"]
STICKS = ["left_x", "left_y", "right_x", "right_y"]

PADS = {
    # Logitech Dual Action (marty). Back = 8, Start = 9 confirmed 2026-10-19;
    # LB/RB = 4/5 2026-11-12; LT/RT = 6/7 2026-11-26. Face buttons and LS/RS
    # match SDL's mapping for this pad (checked on marty 2026-12-01).
    "Logitech Dual Action": {
        "buttons": {"X": 0, "A": 1, "B": 2, "Y": 3, "LB": 4, "RB": 5, "LT": 6, "RT": 7,
                    "Back": 8, "Start": 9, "LS": 10, "RS": 11},
        "axes": {"left_x": 0, "left_y": 1, "right_x": 2, "right_y": 3},
        "invert": ["left_y", "right_y"],  # pygame reports up as negative
        "hat": 0,
    },
    # 8BitDo in Switch mode, reports as "Pro Controller" (14 buttons, 4 axes,
    # 1 hat), measured in franka-kitchen-data. Labels differ from positions:
    # the bottom button is labelled B, the right one A. Home is the Star
    # button. Start (Plus) = 10 is assumed from the layout, not measured.
    # Changing the pad's input mode renumbers everything.
    "Pro Controller": {
        "buttons": {"A": 0, "B": 1, "Y": 2, "X": 3, "Home": 4, "LB": 5, "RB": 6, "LT": 7, "RT": 8,
                    "Back": 9, "Start": 10},
        "axes": {"left_x": 0, "left_y": 1, "right_x": 2, "right_y": 3},
        "invert": ["left_y", "right_y"],  # franka: up reads negative on both sticks
        "hat": 0,
    },
    # The same 8BitDo Ultimate in XInput mode (on its 2.4G dongle, Linux xpad
    # driver). Numbers follow xpad's fixed order, not yet measured: confirm with
    # `python -m pygame_controllers.debug`. Triggers are analog axes here.
    "8BitDo Ultimate Wireless / Pro 2 Wired Controller": {
        "buttons": {"A": 0, "B": 1, "X": 2, "Y": 3, "LB": 4, "RB": 5,
                    "Back": 6, "Start": 7, "Home": 8, "LS": 9, "RS": 10},
        "axes": {"left_x": 0, "left_y": 1, "right_x": 3, "right_y": 4},
        "triggers": {"LT": 2, "RT": 5},
        "invert": ["left_y", "right_y"],
        "hat": 0,
    },
}
