"""
gui.py
PyQt5 Main Window: UI layout, input widgets, event handlers.
Delegates all computation to calculations.py and all drawing to plotting.py.
"""

from __future__ import annotations

from matplotlib.figure import Figure
from PyQt5.QtGui import QFont
from PyQt5.QtWidgets import (
    QComboBox,
    QGroupBox,
    QHBoxLayout,
    QLabel,
    QMainWindow,
    QPushButton,
    QVBoxLayout,
    QWidget,
)

from calculations import MotorParams, compute_winding
from plotting import make_canvas, render_invalid, render_winding


# ── Style constants ───────────────────────────────────────────────────────────
_BTN_STYLE = (
    "QPushButton{"
    "  background:#1565C0; color:white;"
    "  border-radius:6px; padding:6px;"
    "}"
    "QPushButton:hover{ background:#1976D2; }"
)

_INFO_STYLE_OK  = "color:#555555;"
_INFO_STYLE_ERR = "color:red; font-weight:bold;"


class MainWindow(QMainWindow):
    """Application main window."""

    def __init__(self) -> None:
        super().__init__()
        self.setWindowTitle("Three-Phase Motor Winding Diagram")
        self.setMinimumSize(1100, 650)

        self._params = MotorParams()
        self._build_ui()
        self._refresh()

    # ── UI construction ───────────────────────────────────────────────────────

    def _build_ui(self) -> None:
        central = QWidget()
        self.setCentralWidget(central)
        root = QVBoxLayout(central)
        root.setSpacing(8)

        root.addWidget(self._build_control_panel())
        root.addWidget(self._build_canvas_widget())

    def _build_control_panel(self) -> QGroupBox:
        box = QGroupBox("Motor Parameters")
        box.setFont(QFont("Arial", 10, QFont.Bold))
        layout = QHBoxLayout(box)

        layout.addWidget(QLabel("Slots (Z):"))
        self._cb_Z = QComboBox()
        self._cb_Z.addItems(["24", "36", "48"])
        self._cb_Z.setCurrentText("24")
        layout.addWidget(self._cb_Z)

        layout.addSpacing(20)
        layout.addWidget(QLabel("Poles (P):"))
        self._cb_P = QComboBox()
        self._cb_P.addItems(["2", "4", "6", "8"])
        self._cb_P.setCurrentText("4")
        layout.addWidget(self._cb_P)

        layout.addSpacing(20)
        btn = QPushButton("Draw Diagram")
        btn.setFixedWidth(130)
        btn.setStyleSheet(_BTN_STYLE)
        btn.clicked.connect(self._on_draw_clicked)
        layout.addWidget(btn)

        layout.addStretch()

        self._lbl_info = QLabel("")
        self._lbl_info.setFont(QFont("Arial", 9))
        self._lbl_info.setStyleSheet(_INFO_STYLE_OK)
        layout.addWidget(self._lbl_info)

        return box

    def _build_canvas_widget(self) -> QWidget:
        self._canvas = make_canvas(fig_size=(14.0, 6.0), dpi=96)
        fig: Figure = self._canvas.figure
        self._ax = fig.add_subplot(111)
        return self._canvas

    # ── Event handlers ────────────────────────────────────────────────────────

    def _on_draw_clicked(self) -> None:
        self._params.Z = int(self._cb_Z.currentText())
        self._params.P = int(self._cb_P.currentText())
        self._refresh()

    # ── Internal refresh logic ────────────────────────────────────────────────

    def _refresh(self) -> None:
        """Recompute winding data and redraw the diagram."""
        params = self._params

        if not params.is_valid:
            self._lbl_info.setStyleSheet(_INFO_STYLE_ERR)
            self._lbl_info.setText(
                f"  ⚠  Z={params.Z} with P={params.P} is invalid! "
                f"q={params.q:.2f} must be an integer."
            )
            render_invalid(self._ax, params)
        else:
            self._lbl_info.setStyleSheet(_INFO_STYLE_OK)
            self._lbl_info.setText(
                f"  q = {params.q:.0f}   |   "
                f"pitch = {params.pitch}   |   "
                f"α_e = {params.alpha_e:.1f}°"
            )
            data = compute_winding(params)
            render_winding(self._ax, params, data)
            self._canvas.figure.tight_layout()

        self._canvas.draw()
