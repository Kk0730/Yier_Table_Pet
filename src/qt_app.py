"""Application entry point for the Yi-er desktop pet."""
import sys

from PySide6.QtWidgets import QApplication

from .pet_window import YierPetWindow
from .windows import remove_windows_frame


def main():
    app = QApplication(sys.argv)
    app.setQuitOnLastWindowClosed(True)
    app.setStyleSheet(
        """
        QToolTip {
            background-color: #fffdf8;
            color: #522b25;
            border: 2px solid #522b25;
            border-radius: 10px;
            padding: 6px 9px;
            font-family: YouYuan, "Microsoft YaHei UI";
            font-size: 10pt;
        }
        """
    )
    window = YierPetWindow()
    window.show()
    remove_windows_frame(window)
    sys.exit(app.exec())
