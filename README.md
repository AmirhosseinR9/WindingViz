# WindingViz

A desktop application for visualizing three-phase induction motor stator winding diagrams. Built with PyQt5, Matplotlib, and NumPy.

---

## Features

- Interactive winding diagram for any valid Z / P combination
- Automatic coil-level assignment to prevent visual overlap
- Per-slot phase labels (U, X, V, Y, W, Z) rendered below the stator band
- Real-time parameter validation with clear error feedback
- Clean MVC architecture — math, drawing, and GUI are fully decoupled

---

## Project Structure

```
winding_app/
├── calculations.py   # Motor model: pure math, NumPy, no GUI/plot imports
├── plotting.py       # Matplotlib canvas factory and all drawing logic
├── gui.py            # PyQt5 MainWindow: layout, widgets, event handlers
├── main.py           # Entry point: QApplication bootstrap
└── README.md
```

---

## Requirements

| Package    | Version  |
|------------|----------|
| Python     | ≥ 3.9    |
| PyQt5      | ≥ 5.15   |
| Matplotlib | ≥ 3.7    |
| NumPy      | ≥ 1.24   |

Install all dependencies:

```bash
pip install PyQt5 matplotlib numpy
```

---

## Usage

```bash
python main.py
```

### Parameters

| Parameter | Description | Options |
|-----------|-------------|---------|
| **Z** | Total stator slots | 24, 36, 48 |
| **P** | Total poles | 2, 4, 6, 8 |

Click **Draw Diagram** after selecting a combination. The status bar shows derived parameters: slots per pole per phase `q`, coil `pitch`, and electrical slot angle `α_e`.

> **Note:** Not all Z / P combinations are valid. The application requires `q = Z / (P × m)` to be a positive integer. Invalid combinations display an error message instead of a diagram.

### Valid Z / P combinations (m = 3)

| Z \ P | 2 | 4 | 6 | 8 |
|-------|---|---|---|---|
| 24    | ✓ | ✓ | ✗ | ✓ |
| 36    | ✓ | ✓ | ✓ | ✗ |
| 48    | ✓ | ✓ | ✗ | ✓ |

---

## Architecture

WindingViz follows a strict **MVC (Model – View – Controller)** separation:

### Model — `calculations.py`
Contains all motor physics and winding mathematics. No GUI or plotting imports are permitted.

- `MotorParams` — validated dataclass holding Z, P, m, t and derived properties (`q`, `pitch`, `alpha_e`, `is_valid`)
- `WindingData` — typed result container for computed coil pairs and slot-phase map
- `compute_winding(params)` — sole public function; raises `ValueError` on invalid input

### View (Plot) — `plotting.py`
All Matplotlib logic. Accepts `MotorParams` and `WindingData`; no knowledge of PyQt5.

- `make_canvas()` — factory that creates and returns an embedded `FigureCanvas`
- `render_winding(ax, params, data)` — draws stator slots, coils, labels, and legend
- `render_invalid(ax, params)` — displays a user-friendly error diagram

### View (GUI) — `gui.py`
PyQt5 `MainWindow` — layout, widgets, and event connections only.

- Reads Z and P from combo boxes on button click
- Delegates computation to `calculations.compute_winding()`
- Delegates drawing to `plotting.render_winding()` or `plotting.render_invalid()`

### Entry Point — `main.py`
Bootstraps `QApplication`, sets the Fusion style, and shows `MainWindow`. Also sets `matplotlib.use("Qt5Agg")` before any other Matplotlib import.

---

## Key Formulas

| Symbol | Formula | Description |
|--------|---------|-------------|
| `p` | `P / 2` | Pole pairs |
| `q` | `Z / (P × m)` | Slots per phase per pole |
| `τ` (pitch) | `Z / P` | Full coil pitch in slots |
| `α_e` | `360° × p / Z` | Electrical angle per slot |

---

## License

MIT License. See `LICENSE` for details.
