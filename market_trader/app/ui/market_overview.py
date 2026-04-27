from __future__ import annotations

from PySide6.QtCore import Qt, Signal
from PySide6.QtGui import QColor
from PySide6.QtWidgets import (
    QFrame,
    QHBoxLayout,
    QLabel,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
)

from market_trader.app.agents.market_scan_agent import MarketScanRow


class MarketOverviewWidget(QWidget):
    asset_activated = Signal(str)

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._rows: list[MarketScanRow] = []

        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(10)

        summary_row = QHBoxLayout()
        self.scope_label = QLabel("Обзор рынка появится после проверки списка активов.")
        self.scope_label.setStyleSheet("font-size: 15px; font-weight: 700; color: #0f172a;")
        self.buy_count = self._build_summary_box("Можно купить", "#dff7ea")
        self.hold_count = self._build_summary_box("Подождать", "#fff1d6")
        self.avoid_count = self._build_summary_box("Не покупать", "#fde2e2")

        summary_row.addWidget(self.scope_label, 2)
        summary_row.addWidget(self.buy_count, 1)
        summary_row.addWidget(self.hold_count, 1)
        summary_row.addWidget(self.avoid_count, 1)

        self.table = QTableWidget(0, 6)
        self.table.setHorizontalHeaderLabels(
            ["Актив", "Тикер", "Решение", "Вероятность роста", "Риск", "Кратко почему"]
        )
        self.table.horizontalHeader().setStretchLastSection(True)
        self.table.verticalHeader().setVisible(False)
        self.table.itemDoubleClicked.connect(self._emit_activation)

        layout.addLayout(summary_row)
        layout.addWidget(self.table)

    def _build_summary_box(self, title: str, background: str) -> QFrame:
        card = QFrame()
        card.setStyleSheet(
            f"background: {background}; border: 1px solid #d6e2dc; border-radius: 12px; padding: 8px;"
        )
        layout = QVBoxLayout(card)
        layout.setContentsMargins(10, 8, 10, 8)
        title_label = QLabel(title)
        title_label.setStyleSheet("font-weight: 700; color: #0f172a;")
        value_label = QLabel("0")
        value_label.setObjectName("countValue")
        value_label.setStyleSheet("font-size: 20px; font-weight: 700; color: #0f172a;")
        layout.addWidget(title_label)
        layout.addWidget(value_label)
        card.value_label = value_label  # type: ignore[attr-defined]
        return card

    def set_loading(self, scope_text: str, total_assets: int) -> None:
        self.scope_label.setText(f"Проверяем список: {scope_text}. Активов в очереди: {total_assets}.")
        self._set_count(self.buy_count, 0)
        self._set_count(self.hold_count, 0)
        self._set_count(self.avoid_count, 0)
        self.table.setRowCount(0)
        self._rows = []

    def set_results(self, rows: list[MarketScanRow], scope_text: str) -> None:
        self._rows = rows
        self.scope_label.setText(f"Обзор списка: {scope_text}. Двойной клик по строке откроет полный разбор актива.")
        self.table.setRowCount(len(rows))

        buy_count = 0
        hold_count = 0
        avoid_count = 0
        for row_index, row in enumerate(rows):
            if row.decision_code == "BUY":
                buy_count += 1
            elif row.decision_code == "HOLD":
                hold_count += 1
            elif row.decision_code in {"AVOID", "SELL", "ERROR"}:
                avoid_count += 1

            values = [
                row.asset_name,
                row.ticker,
                row.decision_text,
                f"{row.growth_probability}%" if row.growth_probability else "—",
                row.risk_level,
                row.short_reason,
            ]
            for column, value in enumerate(values):
                item = QTableWidgetItem(value)
                if column == 5:
                    item.setToolTip(row.short_reason)
                self._apply_decision_style(item, row.decision_code)
                self.table.setItem(row_index, column, item)

        self._set_count(self.buy_count, buy_count)
        self._set_count(self.hold_count, hold_count)
        self._set_count(self.avoid_count, avoid_count)

    def set_error(self, message: str) -> None:
        self.scope_label.setText(message)
        self._set_count(self.buy_count, 0)
        self._set_count(self.hold_count, 0)
        self._set_count(self.avoid_count, 0)
        self.table.setRowCount(0)
        self._rows = []

    def _set_count(self, card: QFrame, value: int) -> None:
        card.value_label.setText(str(value))  # type: ignore[attr-defined]

    def _apply_decision_style(self, item: QTableWidgetItem, decision_code: str) -> None:
        if decision_code == "BUY":
            item.setBackground(QColor("#e8f7ee"))
        elif decision_code == "HOLD":
            item.setBackground(QColor("#fff5df"))
        elif decision_code in {"AVOID", "SELL"}:
            item.setBackground(QColor("#fde8e8"))
        else:
            item.setBackground(QColor("#eef2f7"))
        item.setTextAlignment(Qt.AlignLeft | Qt.AlignVCenter)

    def _emit_activation(self, *_args) -> None:
        row_index = self.table.currentRow()
        if row_index < 0 or row_index >= len(self._rows):
            return
        self.asset_activated.emit(self._rows[row_index].ticker)
