"""Print what a pad sends, to fill in a new entry in pads.py.

    python -m pygame_controllers.debug

Press each button and move each stick; the numbers it prints are what goes
in the table. Ctrl-C to stop.
"""
import time

import pygame


def main():
    pygame.init()
    pygame.joystick.init()
    while pygame.joystick.get_count() == 0:
        print("No gamepad found. Plug one in...")
        time.sleep(2)
        pygame.joystick.quit()
        pygame.joystick.init()

    joystick = pygame.joystick.Joystick(0)
    joystick.init()
    print(f"name: {joystick.get_name()!r}  buttons: {joystick.get_numbuttons()}  "
          f"axes: {joystick.get_numaxes()}  hats: {joystick.get_numhats()}")

    while True:
        for event in pygame.event.get():
            if event.type == pygame.QUIT:
                return
            if event.type == pygame.JOYBUTTONDOWN:
                print(f"button {event.button} pressed")
            elif event.type == pygame.JOYAXISMOTION and abs(event.value) > 0.5:
                print(f"axis {event.axis} = {event.value:+.2f}")
            elif event.type == pygame.JOYHATMOTION:
                print(f"hat {event.hat} = {event.value}")
        time.sleep(0.01)


if __name__ == "__main__":
    try:
        main()
    except KeyboardInterrupt:
        pass
