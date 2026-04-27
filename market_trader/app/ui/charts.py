from __future__ import annotations

from PySide6.QtWidgets import QLabel, QSizePolicy, QVBoxLayout, QWidget

try:
    from matplotlib.backends.backend_qtagg import FigureCanvasQTAgg
    from matplotlib.figure import Figure
except Exception:  # pragma: no cover - optional dependency fallback
    FigureCanvasQTAgg = None
    Figure = None


class PriceChart(QWidget):
    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setMinimumHeight(220)
        self.setMaximumHeight(320)

        self.layout = QVBoxLayout(self)
        self.layout.setContentsMargins(0, 0, 0, 0)

        self.empty_label = QLabel("График появится после проверки актива.")
        self.empty_label.setStyleSheet("color: #6b7280; padding: 12px;")
        self.layout.addWidget(self.empty_label)

        self.canvas = None
        self.axes = None
        if FigureCanvasQTAgg and Figure:
            figure = Figure(figsize=(4.2, 2.4), tight_layout=True)
            self.canvas = FigureCanvasQTAgg(figure)
            self.canvas.setSizePolicy(QSizePolicy.Expanding, QSizePolicy.Expanding)
            self.axes = figure.add_subplot(111)

    def set_data(self, frame) -> None:
        if self.canvas is None or self.axes is None:
            self.empty_label.setText("Matplotlib не установлен. Подробный график недоступен.")
            return

        if self.layout.indexOf(self.canvas) == -1:
            self.layout.removeWidget(self.empty_label)
            self.empty_label.hide()
            self.layout.addWidget(self.canvas)

        self.axes.clear()
        self.axes.plot(frame.index, frame["Close"], label="Цена", color="#0f766e", linewidth=1.8)
        if "sma_fast" in frame.columns:
            self.axes.plot(frame.index, frame["sma_fast"], label="Быстрая средняя", color="#d97706", linewidth=1.1)
        if "sma_slow" in frame.columns:
            self.axes.plot(frame.index, frame["sma_slow"], label="Медленная средняя", color="#1d4ed8", linewidth=1.1)
        self.axes.set_title("Цена и основные линии")
        self.axes.grid(alpha=0.22)
        self.axes.legend(loc="upper left", fontsize=8)
        self.canvas.draw_idle()
