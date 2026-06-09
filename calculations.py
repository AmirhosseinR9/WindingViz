"""
calculations.py
Pure mathematical model for a three-phase induction motor winding layout.
No GUI or plotting imports are permitted in this module.
"""

from __future__ import annotations

from dataclasses import dataclass, field
from typing import Dict, List, Tuple


# ── Data containers ───────────────────────────────────────────────────────────

@dataclass
class MotorParams:
    """Validated motor geometry parameters."""
    m: int = 3    # number of phases
    Z: int = 24   # total stator slots
    P: int = 4    # total poles (not pole-pairs)
    t: int = 1    # winding periodicity factor

    @property
    def p(self) -> int:
        """Pole pairs."""
        return self.P // 2

    @property
    def pitch(self) -> int:
        """Coil pitch (full pitch): Z / P."""
        return self.Z // self.P

    @property
    def q(self) -> float:
        """Slots per phase per pole: Z / (P * m)."""
        return self.Z / (self.P * self.m)

    @property
    def alpha_e(self) -> float:
        """Electrical slot angle [deg]: 360 * p / Z."""
        return (360.0 * self.p) / self.Z

    @property
    def is_valid(self) -> bool:
        """True when q is an integer (integer slots per pole per phase)."""
        return self.q == int(self.q)


@dataclass
class WindingData:
    """Computed winding results for all three phases."""
    coils_U: List[Tuple[int, int]] = field(default_factory=list)
    coils_V: List[Tuple[int, int]] = field(default_factory=list)
    coils_W: List[Tuple[int, int]] = field(default_factory=list)
    # slot_number → list of (label, direction) pairs
    slot_phase_map: Dict[int, List[Tuple[str, str]]] = field(default_factory=dict)


# ── Internal helpers ──────────────────────────────────────────────────────────

def _phase_start_slots(params: MotorParams) -> Dict[str, float]:
    """Return the (possibly fractional) first slot index for each phase."""
    ae = params.alpha_e
    return {
        "U": 1.0,
        "V": 1.0 + 120.0 / ae,
        "W": 1.0 + 240.0 / ae,
    }


def _build_slot_table(params: MotorParams) -> List[List[List[int]]]:
    """
    Build the slot-distribution table.

    Returns a (P × 3 × q) nested list where the outer axis iterates over
    poles, the middle axis over phase columns [U, W, V], and the inner
    axis lists the q slot numbers for that cell.
    """
    q = int(params.q)
    table: List[List[List[int]]] = []
    num = 1
    for _ in range(params.P):
        row: List[List[int]] = []
        for _ in range(3):           # three phase columns
            cell = [num + k for k in range(q)]
            num += q
            row.append(cell)
        table.append(row)
    return table


def _extract_phase_starts(
    phase_column: List[List[int]],
    first_start: float,
) -> List[int]:
    """
    From a phase column (list of per-pole slot lists) return the go-side
    slot numbers, starting from the pole row that contains *first_start*
    and then taking every other row (alternating N/S poles).
    """
    target = round(first_start)
    start_row = 0
    for i, cell in enumerate(phase_column):
        if target in cell:
            start_row = i
            break
    selected_rows = phase_column[start_row::2]
    return [slot for cell in selected_rows for slot in cell]


def _build_coils(
    starts: List[int],
    pitch: int,
    Z: int,
) -> List[Tuple[int, int]]:
    """Convert go-side slot numbers to (start, end) coil pairs."""
    coils: List[Tuple[int, int]] = []
    for s in starts:
        e = s + pitch
        if e > Z:
            e -= Z
        coils.append((s, int(e)))
    return coils


# ── Public API ────────────────────────────────────────────────────────────────

def compute_winding(params: MotorParams) -> WindingData:
    """
    Compute the complete winding layout for *params*.

    Raises ValueError if params.is_valid is False.
    """
    if not params.is_valid:
        raise ValueError(
            f"Invalid combination: Z={params.Z}, P={params.P} → "
            f"q={params.q:.3f} must be an integer."
        )

    table = _build_slot_table(params)
    phase_starts = _phase_start_slots(params)

    # Column indices in table: 0=U, 1=W, 2=V  (original column order)
    col_U = [row[0] for row in table]
    col_W = [row[1] for row in table]
    col_V = [row[2] for row in table]

    coils_U = _build_coils(
        _extract_phase_starts(col_U, phase_starts["U"]), params.pitch, params.Z
    )
    coils_V = _build_coils(
        _extract_phase_starts(col_V, phase_starts["V"]), params.pitch, params.Z
    )
    coils_W = _build_coils(
        _extract_phase_starts(col_W, phase_starts["W"]), params.pitch, params.Z
    )

    slot_phase_map: Dict[int, List[Tuple[str, str]]] = {}
    _register = lambda slot, lbl, dir_: (
        slot_phase_map.setdefault(slot, []).append((lbl, dir_))
    )
    for s, e in coils_U:
        _register(s, "U", "go");  _register(e, "X", "ret")
    for s, e in coils_V:
        _register(s, "V", "go");  _register(e, "Y", "ret")
    for s, e in coils_W:
        _register(s, "W", "go");  _register(e, "Z", "ret")

    return WindingData(
        coils_U=coils_U,
        coils_V=coils_V,
        coils_W=coils_W,
        slot_phase_map=slot_phase_map,
    )
