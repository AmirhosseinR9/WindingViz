"""
main.py
Entry point: initialise QApplication, apply style, show MainWindow.
"""

import sys

import matplotlib
matplotlib.use("Qt5Agg")  # must be set before any other matplotlib import

from PyQt5.QtWidgets import QApplication

from gui import MainWindow


def main() -> None:
    app = QApplication(sys.argv)
    app.setStyle("Fusion")
    window = MainWindow()
    window.show()
    sys.exit(app.exec_())


if __name__ == "__main__":
    main()
