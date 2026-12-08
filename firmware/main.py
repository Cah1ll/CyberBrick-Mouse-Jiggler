# CyberBrick Mouse Jiggler
# Runs on a CyberBrick Multi-Function Core board (ESP32-C3, MicroPython).
#
# Wiring (official CyberBrick parts):
#   - DC gear motor  -> 2-pin "- +" motor port (GPIO 4 / GPIO 5)
#   - Push button    -> 3-pin port, plug at the far right on V + D1
#                       (GPIO 21, reads 0 when pressed)
#   - Onboard RGB LED is GPIO 8
#
# Press the side button to cycle through the modes. The chosen mode is
# remembered across power cycles.

from machine import Pin, PWM, reset
import os
import time

try:
    import neopixel
except ImportError:
    neopixel = None

# ---------------------------------------------------------------- settings
MOTOR_PIN_A = 5          # forward
MOTOR_PIN_B = 4          # reverse
BUTTON_PIN = 21
LED_PIN = 8

PWM_FREQ = 1000          # Hz
NUDGE_GAP_MS = 400       # pause between the forward and back nudge
LED_BRIGHTNESS = 40      # 0-255; mode blinks and the flash while jiggling
LED_ON_LEVEL = 6         # steady glow after a button press or boot
MODE_FILE = "jiggler_mode.txt"

# --- The web flasher rewrites the lines below with the choices made on the
# --- page. Keep each one as "NAME = value" on a single line.

# Seconds between jiggles for each mode, or None for a slow continuous
# spin instead.
MODE1_INTERVAL = 5
MODE2_INTERVAL = 15
MODE3_INTERVAL = 30

# Jiggle size: motor power (0-65535) and how long each nudge drives it.
NUDGE_SPEED = 20000
NUDGE_MS = 150

# Motor power when mode 3 is set to continuous spin (0-65535).
SPIN_SPEED = 16000

# LED once idle: seconds after the last press or boot before it changes
# (None = never), and the idle brightness (1 = faint glow, 0 = off).
LED_DIM_AFTER_S = 30
LED_DIM_LEVEL = 1


def _name(s):
    return "every %d s" % s if s else "slow spin"


# (name, seconds between jiggles or None for continuous spin, LED colour)
MODES = (
    (_name(MODE1_INTERVAL), MODE1_INTERVAL, (0, 1, 0)),   # green
    (_name(MODE2_INTERVAL), MODE2_INTERVAL, (1, 1, 0)),   # yellow
    (_name(MODE3_INTERVAL), MODE3_INTERVAL, (0, 0, 1)),   # blue
)

# ---------------------------------------------------------------- hardware
fwd = PWM(Pin(MOTOR_PIN_A), freq=PWM_FREQ, duty_u16=0)
rev = PWM(Pin(MOTOR_PIN_B), freq=PWM_FREQ, duty_u16=0)
button = Pin(BUTTON_PIN, Pin.IN, Pin.PULL_UP)
led = neopixel.NeoPixel(Pin(LED_PIN, Pin.OUT), 1) if neopixel else None


def motor(speed):
    """speed > 0 forward, < 0 reverse, 0 stop."""
    if speed > 0:
        rev.duty_u16(0)
        fwd.duty_u16(speed)
    elif speed < 0:
        fwd.duty_u16(0)
        rev.duty_u16(-speed)
    else:
        fwd.duty_u16(0)
        rev.duty_u16(0)


def set_led(colour, level=LED_BRIGHTNESS):
    if led:
        led[0] = tuple(c * level for c in colour)
        led.write()


def check_restore():
    """Only a continuous hold from startup can request a restore."""
    if button.value():
        return
    start = time.ticks_ms()
    while not button.value():
        elapsed = time.ticks_diff(time.ticks_ms(), start)
        if elapsed >= 10000:
            break
        set_led((1, 0, 0), LED_BRIGHTNESS if elapsed % 500 < 250 else 0)
        time.sleep_ms(10)
    else:
        return

    # Match the flasher's stock-app check. Keep the backup intact and
    # never unlink boot.py to make room for a replacement.
    try:
        with open("boot_stock.py", "rb") as f:
            stock = f.read()
        if b"rc_main" not in stock:
            raise ValueError("No stock RC startup found")
        compile(stock.decode(), "boot.py", "exec")
        with open("jiggler_boot.tmp", "wb") as f:
            f.write(stock)
        with open("jiggler_boot.tmp", "rb") as f:
            if f.read() != stock:
                raise ValueError("Backup copy failed verification")
        os.rename("jiggler_boot.tmp", "boot.py")
        os.remove("main.py")
    except Exception as error:
        print("Restore failed:", error)
        # Complete at least one slow fade, even if already released.
        while True:
            for step in range(81):
                set_led((1, 0, 0), LED_BRIGHTNESS * abs(40 - step) // 40)
                time.sleep_ms(20)
            if button.value():
                break
        return

    try:
        os.remove(MODE_FILE)
    except OSError as error:
        print("Restore cleanup:", error)
    for _ in range(3):
        set_led((0, 1, 0))
        time.sleep_ms(200)
        set_led((0, 1, 0), 0)
        time.sleep_ms(150)
    reset()


def load_mode():
    try:
        with open(MODE_FILE) as f:
            m = int(f.read().strip())
        if 0 <= m < len(MODES):
            return m
    except Exception:
        pass
    return 0


def save_mode(m):
    try:
        with open(MODE_FILE, "w") as f:
            f.write(str(m))
    except Exception:
        pass


def show_mode(m):
    """Blink the mode colour (m + 1) times, then leave it on dimly."""
    colour = MODES[m][2]
    for _ in range(m + 1):
        set_led(colour)
        time.sleep_ms(150)
        set_led(colour, 0)
        time.sleep_ms(150)
    set_led(colour, LED_ON_LEVEL)
    print("mode", m + 1, "-", MODES[m][0])


# ------------------------------------------------------------- jiggle steps
# A jiggle is a short sequence of (motor speed, duration ms) steps. It nudges
# forward, pauses, then nudges back the same amount so the mouse ends up
# where it started.
JIGGLE = (
    (NUDGE_SPEED, NUDGE_MS),
    (0, NUDGE_GAP_MS),
    (-NUDGE_SPEED, NUDGE_MS),
    (0, 0),
)


def main():
    check_restore()
    mode = load_mode()
    show_mode(mode)

    last_button = 1
    pressed_at = 0
    steps = None          # active jiggle sequence (iterator) or None
    step_end = 0
    next_jiggle = time.ticks_add(time.ticks_ms(), 1000)
    awake_at = time.ticks_ms()    # last button press or boot
    dimmed = False                # True once the LED has gone dim

    while True:
        now = time.ticks_ms()

        # --- button: cycle mode on press (debounced)
        b = button.value()
        if b != last_button:
            last_button = b
            if b == 0 and time.ticks_diff(now, pressed_at) > 250:
                pressed_at = now
                mode = (mode + 1) % len(MODES)
                save_mode(mode)
                motor(0)
                steps = None
                show_mode(mode)
                now = time.ticks_ms()
                next_jiggle = time.ticks_add(now, 1000)
                awake_at = now
                dimmed = False

        # --- LED: drop to a faint glow after a while without a press
        if not dimmed and steps is None and LED_DIM_AFTER_S is not None and \
                time.ticks_diff(now, awake_at) >= LED_DIM_AFTER_S * 1000:
            dimmed = True
            set_led(MODES[mode][2], LED_DIM_LEVEL)
            print("LED dimmed")

        interval = MODES[mode][1]

        # --- continuous spin mode
        if interval is None:
            motor(SPIN_SPEED)
            time.sleep_ms(10)
            continue

        # --- run the active jiggle sequence
        if steps is not None:
            if time.ticks_diff(now, step_end) >= 0:
                try:
                    speed, dur = next(steps)
                    motor(speed)
                    step_end = time.ticks_add(now, dur)
                except StopIteration:
                    motor(0)
                    steps = None
                    if not dimmed:
                        set_led(MODES[mode][2], LED_ON_LEVEL)
        elif time.ticks_diff(now, next_jiggle) >= 0:
            if not dimmed:                            # brief flash while moving
                set_led(MODES[mode][2], LED_BRIGHTNESS)
            steps = iter(JIGGLE)
            step_end = now
            next_jiggle = time.ticks_add(now, interval * 1000)

        time.sleep_ms(10)


try:
    main()
finally:
    # Always stop the motor if the program ends (e.g. Ctrl-C while flashing).
    motor(0)
    set_led((0, 0, 0), 0)
