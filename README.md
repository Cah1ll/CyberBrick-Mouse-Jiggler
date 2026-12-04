# CyberBrick Mouse Jiggler

Keep your computer awake with a tiny desk robot. A CyberBrick DC gear motor nudges your mouse a hair forward and back on a timer, so the cursor moves just enough to stop your screen from locking. A button on the side switches between modes.

### ▶ [Open the web flasher](https://cah1ll.github.io/CyberBrick-Mouse-Jiggler/)

Install it from Chrome or Edge in about a minute. You don't need to install any software.

---

## Modes

| Mode | LED | What it does |
|:----:|:---:|--------------|
| 1 | 🟢 green, 1 blink | Jiggles every **5 s** |
| 2 | 🟡 yellow, 2 blinks | Jiggles every **30 s** |
| 3 | 🔵 blue, 3 blinks | **Custom.** Jiggles every **15 s** by default. You pick any interval, or a slow **continuous spin**, on the flasher page before you flash. |

- Press the side button to go to the next mode.
- The LED blinks the mode number, then stays dimly lit in the mode colour.
- It flashes brightly each time it jiggles.
- After 30 s without a button press, the LED drops to a faint glow and stops flashing. Press the button, or switch the board off and on, to bring it back.
- The board remembers the last mode when it's switched off.

## What you need

All of these are official CyberBrick parts:

- Multi-Function Core board (ESP32-C3)
- DC gear motor
- Push button
- Power switch and battery
- A USB-C **data** cable (charge-only cables won't work)

## Wiring

| Part | Where it plugs in |
|------|-------------------|
| DC gear motor | 2-pin **− +** motor port |
| Push button | 3-pin **G V D1** port. Push the 2-pin plug to the **far right**, so it covers **V** and **D1** and leaves **G** empty. |
| Battery | Through the power switch to the board's power input |

## Flashing

1. Plug the board into your computer with a USB-C data cable.
2. Close anything else that might be using the board, such as Thonny, the CyberBrick app or another flasher tab.
3. Open the **[web flasher](https://cah1ll.github.io/CyberBrick-Mouse-Jiggler/)** in **Chrome** or **Edge** on a desktop computer.
4. Optionally, set mode 3's interval or tick **Continuous**.
5. Click **Connect & Flash** and choose the board's port. It's called *USB JTAG/serial debug unit*, or *USB Serial Device* on Windows.

When the page says **Done**, unplug the board and switch it on.

**Won't connect?** Press the board's **RESET** button while the page says *Connecting…*. Don't hold **KEY** while resetting: that puts the board into Bambu's locked update mode.

### What the flasher changes

- It only copies MicroPython files. It never touches the board's firmware, which Bambu locks with secure boot.
- It writes [`firmware/main.py`](firmware/main.py), then reads it back to check it.
- If the board runs Bambu's stock remote-control app, the flasher saves the app's start-up file on the board as `boot_stock.py` and hands start-up over to the jiggler. The stock app's own files stay on the board.
- **Restore stock app** puts that start-up file back and removes the jiggler.

## Tuning

The settings are at the top of [`firmware/main.py`](firmware/main.py):

| Setting | What it changes |
|---------|-----------------|
| `NUDGE_SPEED` | How hard each nudge drives the motor (0–65535) |
| `NUDGE_MS` | How long each nudge lasts |
| `NUDGE_GAP_MS` | Pause between the forward and back nudge |
| `MODE3_INTERVAL` | Mode 3 interval in seconds, or `None` for continuous spin. The flasher sets this one for you. |
| `SPIN_SPEED` | Motor power for continuous spin |
| `MODES` | Intervals and colours for every mode |
| `LED_DIM_AFTER_S` / `LED_DIM_LEVEL` | When the LED goes dim, and how faint it gets |

If you've forked the repo, edit the file and push. Your Pages site will flash your version.

## Host your own copy

1. Fork this repository.
2. Go to **Settings → Pages → Build and deployment**, choose **Deploy from a branch**, then **`main`** and **`/ (root)`**.
3. Your flasher goes live at `https://<your-username>.github.io/CyberBrick-Mouse-Jiggler/`.

## License

[MIT](LICENSE). Use it, remix it, share it.

*CyberBrick is a trademark of Bambu Lab. This is an unofficial community project.*
