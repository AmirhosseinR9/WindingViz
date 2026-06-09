"""
plotting.py
Matplotlib Figure / Canvas creation and all drawing logic.
Accepts MotorParams + WindingData from calculations.py; no PyQt imports.
"""

from __future__ import annotations

from typing import Dict, List, Set, Tuple

import matplotlib.patches as mpatches
from matplotlib.axes import Axes
from matplotlib.backends.backend_qt5agg import FigureCanvasQTAgg as FigureCanvas
from matplotlib.figure import Figure

from calculations import MotorParams, WindingData

# ── Phase colour palette ──────────────────────────────────────────────────────
PHASE_COLORS: Dict[str, str] = {
    "U": "#2196F3", "X": "#2196F3",   # blue
    "V": "#F44336", "Y": "#F44336",   # red
    "W": "#212121", "Z": "#212121",   # black / dark
}

_SLOT_WIDTH   = 0.7
_STATOR_Y0    = -0.5
_STATOR_Y1    =  0.5
_COIL_BASE_H  =  1.0
_COIL_STEP_H  =  0.65
_WRAP_MARGIN  =  1.5   # overhang beyond slot array for wrapped coils


# ── Canvas factory ────────────────────────────────────────────────────────────

def make_canvas(fig_size: Tuple[float, float] = (14.0, 6.0), dpi: int = 96) -> FigureCanvas:
    """Create and return a Matplotlib FigureCanvas for embedding in PyQt."""
    fig = Figure(figsize=fig_size, dpi=dpi, facecolor="#FAFAFA")
    canvas = FigureCanvas(fig)
    return canvas


# ── Internal drawing helpers ──────────────────────────────────────────────────

def _slot_x_map(Z: int) -> Dict[int, float]:
    return {s: float(s - 1) for s in range(1, Z + 1)}


def _coil_span(s: int, e: int, Z: int) -> int:
    return e - s if e >= s else e - s + Z


def _slot_range(s: int, e: int, Z: int) -> Set[int]:
    if e >= s:
        return set(range(s, e + 1))
    return set(range(s, Z + 1)) | set(range(1, e + 1))


def _assign_levels(
    coils_with_color: List[Tuple[int, int, str]],
    Z: int,
) -> List[Tuple[int, int, str, int]]:
    """Return coils annotated with a non-overlapping vertical level index."""
    used_levels: Dict[Tuple[int, int], int] = {}
    result: List[Tuple[int, int, str, int]] = []

    for s, e, color in coils_with_color:
        occupied: Set[int] = set()
        my_range = _slot_range(s, e, Z)
        for (ks, ke), lv in used_levels.items():
            if my_range & _slot_range(ks, ke, Z):
                occupied.add(lv)
        level = 0
        while level in occupied:
            level += 1
        used_levels[(s, e)] = level
        result.append((s, e, color, level))

    return result


def _draw_coil(
    ax: Axes,
    slot_x: Dict[int, float],
    Z: int,
    s_slot: int,
    e_slot: int,
    color: str,
    level: int,
    lw: float = 1.8,
) -> None:
    xs     = slot_x[s_slot]
    xe     = slot_x[e_slot]
    base_y = _STATOR_Y1
    top_y  = _STATOR_Y1 + _COIL_BASE_H + level * _COIL_STEP_H
    style  = dict(color=color, lw=lw, solid_capstyle="round", alpha=0.92)

    if e_slot > s_slot:
        ax.plot([xs, xs], [base_y, top_y], **style)
        ax.plot([xs, xe], [top_y, top_y],  **style)
        ax.plot([xe, xe], [top_y, base_y], **style)
    else:
        x_right = slot_x[Z] + _WRAP_MARGIN
        x_left  = slot_x[1] - _WRAP_MARGIN
        ax.plot([xs, xs],       [base_y, top_y], **style)
        ax.plot([xs, x_right],  [top_y, top_y],  **style)
        ax.plot([x_left, xe],   [top_y, top_y],  **style)
        ax.plot([xe, xe],       [top_y, base_y], **style)


# ── Public drawing API ────────────────────────────────────────────────────────

def render_winding(
    ax: Axes,
    params: MotorParams,
    data: WindingData,
) -> None:
    """
    Render the full winding diagram onto *ax*.

    Parameters
    ----------
    ax:     Matplotlib Axes (will be cleared first).
    params: Validated MotorParams instance.
    data:   WindingData produced by calculations.compute_winding().
    """
    ax.clear()
    Z       = params.Z
    slot_x  = _slot_x_map(Z)
    label_fs = max(4, 7 - Z // 12)

    # ── stator slots ─────────────────────────────────────────────────────────
    for s in range(1, Z + 1):
        x = slot_x[s]
        rect = mpatches.FancyBboxPatch(
            (x - _SLOT_WIDTH / 2, _STATOR_Y0),
            _SLOT_WIDTH,
            _STATOR_Y1 - _STATOR_Y0,
            boxstyle="square,pad=0",
            linewidth=0.8,
            edgecolor="#555555",
            facecolor="#EEEEEE",
        )
        ax.add_patch(rect)
        ax.text(
            x, 0.0, str(s),
            ha="center", va="center",
            fontsize=label_fs,
            color="#333333",
            fontweight="bold",
        )

    # ── coils ─────────────────────────────────────────────────────────────────
    def _sorted_by_span(coils: List[Tuple[int, int]]) -> List[Tuple[int, int]]:
        return sorted(coils, key=lambda c: _coil_span(c[0], c[1], Z))

    all_coils: List[Tuple[int, int, str]] = (
        [(s, e, PHASE_COLORS["U"]) for s, e in _sorted_by_span(data.coils_U)]
        + [(s, e, PHASE_COLORS["V"]) for s, e in _sorted_by_span(data.coils_V)]
        + [(s, e, PHASE_COLORS["W"]) for s, e in _sorted_by_span(data.coils_W)]
    )
    levelled = _assign_levels(all_coils, Z)
    for s, e, color, level in levelled:
        _draw_coil(ax, slot_x, Z, s, e, color, level)

    # ── slot labels below stator ──────────────────────────────────────────────
    label_count: Dict[int, int] = {s: 0 for s in range(1, Z + 1)}
    for slot, entries in data.slot_phase_map.items():
        for label, _direction in entries:
            cnt = label_count[slot]
            y   = _STATOR_Y0 - 0.30 - cnt * 0.35
            ax.text(
                slot_x[slot], y, label,
                ha="center", va="top",
                fontsize=max(5, 8 - Z // 12),
                color=PHASE_COLORS[label],
                fontweight="bold",
            )
            label_count[slot] += 1

    # ── legend ────────────────────────────────────────────────────────────────
    legend_patches = [
        mpatches.Patch(color=PHASE_COLORS["U"], label="Phase U (U/X)"),
        mpatches.Patch(color=PHASE_COLORS["V"], label="Phase V (V/Y)"),
        mpatches.Patch(color=PHASE_COLORS["W"], label="Phase W (W/Z)"),
    ]
    ax.legend(handles=legend_patches, loc="upper right", fontsize=8)

    # ── axes ──────────────────────────────────────────────────────────────────
    ax.set_xlim(-2, Z + 1)
    ax.set_ylim(-2, 10)
    ax.set_aspect("auto")
    ax.axis("off")
    ax.set_title(
        f"Three-Phase Motor Winding Diagram   "
        f"Z={Z}  P={params.P}  q={params.q:.1f}  pitch={params.pitch}",
        fontsize=11,
        fontweight="bold",
        pad=12,
    )


def render_invalid(ax: Axes, params: MotorParams) -> None:
    """Show a clear error message when the Z/P combination is invalid."""
    ax.clear()
    ax.text(
        0.5, 0.5,
        f"Invalid combination!\n"
        f"Z={params.Z}  P={params.P}  q={params.q:.2f}\n\n"
        f"q must be an integer.\n"
        f"Please choose a different combination.",
        ha="center", va="center",
        fontsize=14, color="red",
        transform=ax.transAxes,
    )
    ax.axis("off")
