# E-Ink Digital Badge

A minimalist, always-on digital badge powered by a Raspberry Pi Zero W and a Waveshare 2.13" V4 e-ink display.

The badge shows contact info (name, e-mail, phone) next to a **styled QR code** — the data modules and the QR's three finder "eyes" can all be reshaped. A small interactive script (`badge_make.py`) asks you a few questions and writes a ready-to-run badge script, so you can keep one badge per use (work, personal, ...).

## Features
- Display any custom text
- Adjustable **font sizes** for each text line — defaults 18 (h1), 14 (h2), 10 (body)
- Generate and display **QR codes** with customizable shapes:
  - **Data modules**: square, dots, rounded, fluid (organic mix of straight + curved edges)
  - **Eye frame** (finder outer ring) as one **whole solid shape**: square, rounded square, circle, leaf
  - **Eye dot** (finder center) as one **whole solid shape**: square, rounded square, circle, leaf
- Choose the QR **error correction level** (L, M, Q, H)
- **`badge_make.py`** — interactive wizard that generates a per-badge `badge_<name>.py` script
- Render a preview to PNG without a display (`--preview`)
- Low power, always-on e-ink display
- Support rotation for flexible mounting

---

## Quick start

``` bash
# On your desktop / host: make a badge
pip install "qrcode[pil]>=7.4"
python3 badge_make.py                    # answer the questions -> badge_work.py
python3 badge_work.py --preview out.png  # preview as a PNG (no display needed)

# On the Raspberry Pi: copy badge_work.py (and the repo) over, then show it
pip3 install "qrcode[pil]>=7.4"
python3 badge_work.py
```

---

## Requirements

### Hardware
- **Raspberry Pi Zero W** (tested) - other Pi models may work
- **Waveshare 2.13" V4** e-ink display (tested) - other models may work
- MicroSD card (8GB+ recommended)
- USB power source
- *(Optional)* 3D-printed or laser-cut enclosure

### Software
- **Python 3.9+**
- [Qrcode](https://pypi.org/project/qrcode/) `>= 7.4` with Pillow support — install as `qrcode[pil]` (the styled shapes need the v7+ styling system)
- [Pillow](https://pillow.readthedocs.io/en/stable/) — image processing
- Waveshare e-ink display Python driver (vendored in `waveshare_epd/`, [upstream repo](https://github.com/waveshare/e-Paper))
- RPi.GPIO or compatible GPIO library
- Raspberry Pi OS Lite (recommended for performance & low power)

---

## Installation

1. **Enable SPI on Raspberry Pi**
``` bash
sudo raspi-config
# Interface Options --> SPI --> Enable
```

2. **Clone this repository**
``` bash
git clone https://github.com/AugustGray/eink-badge-example.git
cd eink-badge-example
```

3. **Install dependencies**

On the Pi (rendering + display):
``` bash
sudo apt update && sudo apt upgrade -y
sudo apt install python3-pip python3-pil python3-numpy
pip3 install "qrcode[pil]>=7.4"
```

On your desktop/host (same packages; you only need the display driver when actually showing the badge):
``` bash
pip install "qrcode[pil]>=7.4"
```

> **zsh tip:** keep the quotes around `qrcode[pil]`. In zsh the brackets are
> glob syntax, so `pip install qrcode[pil]` fails — and if it gets passed on as
> a bare `pil` requirement, pip can't find it (the actual image library is
> `Pillow`). The quoted form `"qrcode[pil]>=7.4"` installs `qrcode` together
> with `Pillow`. Or install them separately: `pip install qrcode Pillow`.

> **If you use the repo's `.venv`:** install into it either by activating it
> first (`source .venv/bin/activate`) or with its own pip directly:
> `./.venv/bin/pip install "qrcode[pil]>=7.4"`.

---

## Usage

### 1. Make a badge

``` bash
python3 badge_make.py
```

Answer the questions — **Enter** keeps the shown default (existing values come
from `config.json` if present):

``` text
Name [August]:
Last Name [Gray]:
User [@Github]:
Contact [contact-info]:
QR_URL [https://github.com/AugustGray/eink-badge-example]:
h1 font size [18]:
h2 font size [14]:
text font size [10]:
error correction level:
  1) L (~7%)
  2) M (~15%)
  3) Q (~25%)
  4) H (~30%)
choose [default: H]:
data pattern:
  1) square
  2) dots
  3) rounded
  4) fluid
choose [default: dots]:
marker frame:
  1) square
  2) rounded square
  3) circle
  4) leaf
choose [default: circle]:
marker inner dot:
  1) square
  2) rounded square
  3) circle
  4) leaf
choose [default: circle]:
badge .py file name [work]:
```

This writes **`badge_work.py`** — a standalone script with your answers baked in.

### 2. Preview on your host (no display needed)

``` bash
python3 badge_work.py --preview out.png
```

### 3. Show it on the badge (Pi)

Copy the repository (or at least `badge_work.py`, `badge_render.py` and
`waveshare_epd/`) to the Pi, then:

``` bash
python3 badge_work.py
```

### Multiple badges

Run `badge_make.py` again with a different name to get a different badge:

``` bash
python3 badge_make.py          # file name: work      -> badge_work.py
python3 badge_make.py          # file name: personal  -> badge_personal.py
python3 badge_make.py          # file name: conference -> badge_conference.py
```

Each generated script is independent, so you can share or run them separately.
You can also edit the `CONFIG` dict at the top of a generated `badge_*.py` and
re-run it.

---

## Text & fonts

The badge shows four lines of text — name and last name (h1), GitHub user (h2)
and contact (body). Each line has its own font size:

| Setting | Line | Default |
| --- | --- | --- |
| `size_h1` | Name / Last Name | 18 |
| `size_h2` | GitHub user | 14 |
| `size_text` | Contact | 10 |

`badge_make.py` asks for the three sizes; they end up in the `CONFIG` dict of
the generated `badge_*.py`, so you can also edit them there and re-run. The font
**files** are set the same way with `font_h1`, `font_h2` and `font_text` (paths
to `.ttf` files, defaulting to DejaVu Sans Bold).

---

## QR shapes

| Option | Meaning |
| --- | --- |
| `error_correction` | QR error correction level: `L` (~7%), `M` (~15%), `Q` (~25%), `H` (~30%) |
| `module_shape` | shape of the data modules: `square`, `dots`, `rounded`, `fluid` |
| `outer_shape` | the finder **frame** as one whole solid shape: `square`, `rounded`, `circle`, `leaf` |
| `inner_shape` | the finder **dot** as one whole solid shape: `square`, `rounded`, `circle`, `leaf` |

The finder eyes are drawn as **whole solid shapes**, not as a ring made of
individual squares or dots. The frame is one continuous ring and the dot is one
continuous blob in the shape you pick. For example, a rounded frame with a
circle dot looks like this:

```
.....██████████████████.....
....████████████████████....
..████████████████████████..
..████████████████████████..
.███████............███████.
██████................██████
█████..................█████
█████..................█████
████.......██████.......████
████......████████......████
████.....██████████.....████
████....████████████....████
████....████████████....████
████....████████████....████
████....████████████....████
████.....██████████.....████
████......████████......████
████.......██████.......████
█████..................█████
█████..................█████
██████................██████
.███████............███████.
..████████████████████████..
..████████████████████████..
....████████████████████....
.....██████████████████.....
```

and a circle frame with a leaf dot like this:

```
..........████████..........
........████████████........
......████████████████......
.....██████████████████.....
....████████....████████....
...██████..........██████...
..██████............██████..
..█████..............█████..
.█████......████......█████.
.████......██████......████.
█████.....████████.....█████
█████....██████████....█████
████.....██████████.....████
████....████████████....████
████....████████████....████
████.....██████████.....████
█████....██████████....█████
█████.....████████.....█████
.████......██████......████.
.█████......████......█████.
..█████..............█████..
..██████............██████..
...██████..........██████...
....████████....████████....
.....██████████████████.....
......████████████████......
........████████████........
..........████████..........
```

*(The real badge renders these crisply on the 250×122 e-ink panel — this is a
coarse terminal approximation.)*

### Scannability

The badge QR is small (~100 px for a 41-module code, roughly 2.5 px/module), so
shape choice really affects how easily it scans. Verified with a phone-class
(zxing) decoder at badge size:

| frame \\ inner dot | square | rounded | circle | leaf |
| --- | --- | --- | --- | --- |
| **square** | ✓ | ✓ | ✓ | ✓ |
| **rounded** | ✓ | ✓ | ✓ | ✓ |
| **circle** | ✗ | ✓ | ✓ | ✓ |
| **leaf** | ✗ | ✓ | ✓ | ✓ |

Rules of thumb:
- **Square and rounded frames** scan reliably with any inner dot — use these if
  the QR needs to work.
- **Circle and leaf frames** are decorative: they look great but give scanners
  less margin, so keep them for close-range or non-critical sharing. The one
  combination that does not scan at this size is a circle/leaf frame with a
  **square** dot (the square dot fills the thin gap left by the curved frame);
  pair a decorative frame with a rounded, circle or leaf dot instead.
- **Error correction trades robustness for module size.** Higher levels
  (Q, H) pack more redundant data, so the same content produces a bigger QR —
  and on the badge's fixed ~100px area that means smaller modules that are
  harder to scan. For a short link, **L or M** keeps the code small (bigger
  modules) and is usually the best choice on this badge; reach for Q/H only if
  the badge is likely to get scratched or dirty.
- Keep the QR content short (a short link beats a long URL) and `qr_size` as
  large as the layout allows when using a decorative frame.

---

## Project layout
- `badge_make.py` — interactive wizard that generates a per-badge `badge_<name>.py` script.
- `badge_render.py` — pure rendering (config, QR shape drawers, badge layout). No display hardware needed.
- `qr-badge.py` — render a badge from a saved config: show on the e-ink display or save a PNG (`--preview`).
- `config.json` — default badge config (used by `badge_make.py` and `qr-badge.py`).
- `waveshare_epd/` — Waveshare 2.13" V4 driver.
