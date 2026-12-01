# pygame-controllers

Gamepads by name. Each known pad has one table of button and axis numbers, so project code says `"Start"` or `left_y` instead of `button 9` or `axis 1`, and swapping pads changes nothing in the project.

The package only reports input. Your project keeps its own loop and its own mapping from input to actions.

## Install

In a project's `requirements.txt`:

```
pygame-controllers @ git+https://github.com/bobcowher/pygame-controllers@v0.1.0
```

## Use

```python
from pygame_controllers import Pad

pad = Pad()                 # waits until a pad is plugged in
while True:
    state = pad.read()      # never blocks
    if pad.quit_requested:  # Ctrl-C / SIGTERM
        break
    if not state.connected or not state.ready:
        continue            # unplugged, or sticks not yet centered
    if pad.pressed("Start"):
        print("Start pressed")
    move(state.left_x, state.left_y)
```

`pad.read()` returns a `State`:

| Field | |
|---|---|
| `left_x`, `left_y`, `right_x`, `right_y` | −1..1, **right and up are positive** on every pad, deadzone applied |
| `buttons` | `{name: bool}` for every name below (False if the pad doesn't have it) |
| `dpad` | `(x, y)`, right and up positive |
| `connected` | False while unplugged |
| `ready` | False until the sticks have read centered since connecting (they report a stale −1.0 until then) |

`State` has nothing pygame in it, so another input source (a network API, say) can build one and the project won't know the difference.

Also on `Pad`:

- `pressed(name)`: true once per press, even a tap shorter than one loop
- `clear_presses()`: forget presses not yet taken (e.g. ones made while the program was busy)
- `quit_requested`: `read()` takes all of pygame's events, so check this instead of looking for `pygame.QUIT` yourself
- `buzz(pulses=1, length=1)`: rumble
- `wait_for_release()`: block until nothing is held
- `name`, `connected`

`Pad(wait=False)` returns at once with no pad; `read()` reports `connected=False` until one is plugged in.

## Names

Buttons: `A B X Y LB RB LT RT Back Start Home LS RS`. Sticks: `left_x left_y right_x right_y`.

Names follow **position**, Xbox-style, not the printed label: `A` is always the bottom face button. On a Switch-layout pad that button is printed B, but it's still `A` here.

## Known pads

| `get_name()` | Notes |
|---|---|
| `Logitech Dual Action` | marty's pad |
| `Pro Controller` | 8BitDo in Switch mode; Star is `Home`; Start (Plus) not yet measured |

The tables are in `pygame_controllers/pads.py`, with where each number came from.

## Adding a pad

```
python -m pygame_controllers.debug
```

Press every button and move every stick. It prints the numbers. Add an entry to `pads.py`, or pass it from your project:

```python
MY_PAD = {
    "buttons": {"A": 0, "B": 1, "X": 2, "Y": 3, "Start": 7, "Back": 6},
    "axes": {"left_x": 0, "left_y": 1, "right_x": 3, "right_y": 4},
    "invert": ["left_y", "right_y"],   # sticks pygame reports backwards
    "hat": 0,
}
pad = Pad(mapping=MY_PAD)
```

To change one button on a known pad, pass only that: `Pad(mapping={"buttons": {"Start": 11}})`. Button and axis numbers merge over the known table; `invert` and `hat` replace it.

## Unplugging

When the pad is unplugged, `read()` prints it and reports `connected=False`. It notices the pad coming back from pygame's own "added" event, with a rescan every `retry_interval` seconds (default 5) as a fallback. On reconnect the sticks are ignored until they read centered again. Stopping your robot while disconnected is up to your project.

## Moving a project over

Before:

```python
action[1] = self.joystick.get_axis(1)    # left stick vertical, up negative
if self.joystick.get_button(9):          # Start on the Logitech
```

After:

```python
action[1] = -state.left_y                # left_y is up positive; keep the old sign
if pad.pressed("Start"):
```

## Tests

```
python -m pytest
```
