# imu_vis: sorghum leaf, stem and tiller angles from a ruler-mounted IMU

This is a browser-based data logger and 3D viewer for measuring sorghum plant architecture in pots. It uses a WitMotion WT901SDCL IMU fixed to a 40 cm ruler. For each pot you capture a full 3D orientation frame for the origin, the main stem, every tiller and every leaf, along with leaf length, width, collar height and senescence. The scripts turn those frames into the relative transforms a procedural plant model needs.

Nothing needs installing: the logger talks to the sensor over Bluetooth straight from Chrome or Edge, so it works on a managed university PC without admin rights.

<p>
<img src="docs/img/logger_origin.png" width="250" alt="Logger at the origin step">
<img src="docs/img/logger_leaf.png" width="250" alt="Logger on a leaf step with length, width and collar height entered">
<img src="docs/img/logger_live_3d.png" width="250" alt="Live 3D ruler view showing the inner angle to the stem">
</p>

<img src="docs/img/viewer_fake_pot.png" width="760" alt="Viewer rebuilding the synthetic pot F1 in 3D">

*Screenshots use the logger's demo mode and the synthetic pot, not real plants.*

## What's here

| Path | What it is |
|---|---|
| `logger/index.html` | The data logger. Single file: open it in Chrome or Edge. |
| `viewer/index.html` | 3D viewer: rebuilds pots from exported CSVs. Includes a synthetic pot and two bench tests. |
| `scripts/frames_to_transforms.py` | Logger CSV in, relative transforms out (origin to stem/tiller, stem to leaf), with heading-drift removal. |
| `scripts/make_fake_pot.py` | Regenerates the synthetic pot `data/synthetic/fake_pot_F1.csv` (seeded, reproducible). |
| `data/test/` | Two bench tests from 14 Dec 2026 (see the note under Known issues). |
| `data/synthetic/fake_pot_F1.csv` | Synthetic full plant: main stem with 16 leaves, tillers with 9 and 7 leaves. |

## Hardware set-up

- **Sensor:** WitMotion WT901SDCL (Bluetooth 5.0, built-in battery). Charge it over USB-C. Charging works without the CH340 driver, which is only needed for a USB data connection.
- **Ruler:** 40 cm, with the IMU fixed at the **20 cm mark**, square to the edge and flat on the face. Any twist between sensor and ruler ends up in every frame.
- **Axis convention:** the ruler tip points along the sensor's **−X** axis. This was confirmed from the first bench captures. The sensor's flat face (Z) is the ruler face, so laid on a leaf, Z is the blade normal and Y runs across the blade.
- **Pots:** each pot needs a fixed **origin mark** on its rim. All headings are measured against it, so pots can be moved or turned between weeks.
- Use a plastic or wooden ruler, and keep steel calipers and phones away from the sensor while capturing. They disturb the magnetometer and so the heading.

## Using the logger

### 1. Open it

| Device | How |
|---|---|
| Windows or Mac PC | Download `logger/index.html` and open it in **Chrome or Edge**, or use the GitHub Pages link if Pages is turned on for this repo. |
| Android phone | Open the GitHub Pages link in **Chrome**. A local file won't work on a phone, because Bluetooth needs an https page. |
| iPhone / iPad | Safari and Chrome on iOS have no Web Bluetooth. Use the **Bluefy** browser. |

Data is kept in the browser's own storage on that device. **Download the CSV at the end of every session.** Clearing browser data deletes it.

### 2. Connect

1. Switch the sensor on. A blinking blue light means it's advertising.
2. Press **Connect sensor** and pick the device whose name starts with `WT`. If it isn't listed, use **All devices**. Don't pair it in Windows or Android settings first: the browser connects directly.
3. The live panel should show the angle, the 3D ruler and a **Rate** of about 10–20 Hz.

**Demo** runs a simulated sensor so you can practise the workflow without hardware.

### 3. Measure a pot

Type the **Pot ID** and **Genotype**, then follow the step shown in large type. Each step tells you where to put the ruler.

| Step | Where the ruler goes | Also enter |
|---|---|---|
| Origin | Flat on the soil, from the pot's origin mark to the base of the main stem, tip toward the stem | |
| Main stem | Along the main stem, tip up and away from the soil | Stem length (optional) |
| Tiller 1, 2… | Along each tiller, tip away from the soil. Press **No more tillers** when done. | Tiller length (optional) |
| Main stem leaves 1, 2… | **Flat on top of the leaf along the midrib**, tip away from the stem, near where the leaf leaves the collar. Leaf 1 is the lowest emerged true leaf. Press **Last leaf on main stem done** at the top. | Length, width at widest point, collar height (soil to collar along the stem), senescence 1–5, tip damage |
| Tiller 1 leaves, tiller 2 leaves… | As for main stem leaves | As above |
| Origin again | Same placement as the first origin capture. This measures heading drift over the pot. | |

Press **Next pot** when the pot is done. The pot ID moves on by one.

**Capturing:**
- Type the measurements first, then capture. They're saved on the same row as that frame.
- Hold the ruler still. The capture averages the last second of readings (you can change this in Setup).
- Wait for the **Steady** badge. A capture taken while moving is still saved, with a low double beep and a `moving` flag.
- Triggers: the **Capture** button, Space or Enter (when not typing in a box), **Page Down / Page Up** (a presenter clicker), or **Volume Up** (a Bluetooth shutter remote). Volume Up may not reach the page on every Android phone. A presenter clicker is the reliable choice.
- **Back one step** undoes the last capture or button press. **Skip** moves past a leaf you can't measure.

**The live panel:**
- **The big number** is the ruler's inclination from horizontal. On leaf steps it's the true 3D **inner angle to the parent stem**.
- **The 3D ruler** turns with the sensor. Yellow bar, blue IMU at 20 cm, red tip. The grid marks horizontal.
- **After the origin capture** the view looks from the origin mark toward the stem.
- **On leaf steps** the parent stem is drawn as an olive rod coming out of the ruler's base.

### 4. Export

Press **Download CSV (all pots)**. One row per frame. Key columns:

| Column | Meaning |
|---|---|
| `pot`, `genotype`, `frame_type`, `stem_id`, `leaf_rank` | What was captured (`frame_type`: origin_start, main_stem, tiller, leaf, origin_end; `stem_id`: MS, T1, T2…) |
| `q0…q3` | Orientation quaternion, sensor to world, `q0` = w. Read from the sensor where possible (`quat_source`). **This is the primary data.** |
| `roll_deg`, `pitch_deg`, `yaw_deg` | WitMotion Euler angles, Z-Y-X order |
| `ruler_x/y/z` | Ruler-tip unit vector in the world frame (x east, y north, z up) |
| `incl_from_horizontal_deg`, `inner_angle_to_stem_deg`, `heading_vs_origin_deg` | Derived angles at capture time (no drift correction) |
| `leaf_length_cm`, `leaf_width_cm`, `insertion_height_cm`, `leaf_senescence_1to5`, `tip_damage`, `stem_length_cm` | Manual measurements. `insertion_height_cm` is the collar height. |
| `angle_sd_deg`, `gyro_mean_dps`, `n_samples`, `flag` | Capture quality |

Internode lengths are the differences between consecutive collar heights on the same stem.

### Setup panel

- **Averaging window:** how many seconds of readings each capture averages.
- **Sensor output rate** and **Heading algorithm** (9-axis with magnetometer, or 6-axis gyro only): these send WitMotion configuration commands. **Untested on our unit.** To compare the two heading modes, do a few practice pots in each and keep whichever gives the smaller origin closure drift.
- **Connection log:** if it won't connect or the numbers look wrong, this shows the Bluetooth services found and the first raw bytes received.

## Using the viewer

Open `viewer/index.html`. It loads three.js from a CDN, so it needs an internet connection.

- **Pick a dataset**, or load any CSV exported from the logger.
- **Rotate and zoom** with drag and pinch or the scroll wheel. Tap a row to highlight that frame.
- **Directions** come from each frame's quaternion. **Blade orientation** comes from the sensor's flat face.
- **Measured values are used where present:** lengths, widths, collar heights and stem lengths. Missing values fall back to stand-ins (stems 60 cm, leaves 35 cm, 6 cm apart).
- **The leaf arch is cosmetic.** Only each leaf's departure direction is measured.
- **Drift correction** spreads the start-to-end origin heading difference linearly over the pot by time.

## Scripts

Requires Python 3 with numpy, pandas and scipy.

```bash
python scripts/frames_to_transforms.py data/synthetic/fake_pot_F1.csv -o transforms.csv
python scripts/make_fake_pot.py -o fake_pot_F1.csv
```

`frames_to_transforms.py` writes one row per frame:
- The rotation relative to its parent (origin for stems and tillers, the stem or tiller for leaves), as a quaternion and as Z-Y-X Euler angles.
- The ruler direction in the origin frame.
- Angle from vertical, heading against origin, and inner angle to stem.
- Measurements carried through unchanged.

Heading drift is removed unless you pass `--no-drift`. On the synthetic pot it recovers the built-in values exactly: main stem 120°, tillers 60° and −150°, closure drift 0°.

## Known issues and open items

- **Older test files:** `data/test/` was logged by an earlier version that assumed the ruler ran along +Y. In those two files, ignore the `y_x/y_y/y_z`, `inner_angle_to_stem_deg` and `heading_vs_origin_deg` columns. The quaternions are fine, and the viewer and scripts recalculate everything from them. Most captures in the 15:20 file were flagged as moving, and it has no closing origin capture.
- **Untested WitMotion commands:** the Bluetooth packet format and quaternion read were confirmed on one unit. The output-rate and heading-algorithm commands have not been tested.
- **Blade orientation is only meaningful when the ruler lies flat on the leaf.**
- **Not yet in the logger** (from the APPN sorghum trait list):
  - plant height and what the tallest point is
  - whether each tiller attaches above or below the soil
  - stem diameter (major and minor axes)
  - panicle length and width
  - plant senescence score, leaf rust, axillary branching
  - a mid-leaf capture for curvature
  - a photo log
  - LI-600 light/shade tags

  LI-6800 curves and environmental records stay outside the app.
