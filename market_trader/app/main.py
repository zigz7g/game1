from __future__ import annotations

import sys

from PySide6.QtWidgets import QApplication

from market_trader.app.config import get_settings
from market_trader.app.ui.main_window import MainWindow


def main() -> int:
    settings = get_settings()
    app = QApplication(sys.argv)
    app.setApplicationName(settings.app_name)
    window = MainWindow(settings)
    window.show()
    return app.exec()


if __name__ == "__main__":
    raise SystemExit(main())
