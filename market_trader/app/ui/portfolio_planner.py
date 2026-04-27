from __future__ import annotations

from PySide6.QtWidgets import (
    QDoubleSpinBox,
    QFrame,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QSpinBox,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
)

from market_trader.app.portfolio.models import PortfolioPlan, StoredPortfolioPlan


def format_money(value: float) -> str:
    sign = "+" if value > 0 else ""
    return f"{sign}{value:,.2f} ₽"


class PortfolioPlannerWidget(QWidget):
    def __init__(self, default_capital: float, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._has_plan = False

        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(12)

        controls = QFrame()
        controls.setStyleSheet("background: #ffffff; border: 1px solid #dbe4dc; border-radius: 14px;")
        controls_layout = QHBoxLayout(controls)

        controls_layout.addWidget(QLabel("Капитал для расчета"))
        self.capital_input = QDoubleSpinBox()
        self.capital_input.setMaximum(1_000_000_000)
        self.capital_input.setDecimals(2)
        self.capital_input.setSingleStep(10_000)
        self.capital_input.setValue(default_capital)
        self.capital_input.setPrefix("₽ ")
        controls_layout.addWidget(self.capital_input)

        controls_layout.addWidget(QLabel("Макс. идей"))
        self.max_positions_input = QSpinBox()
        self.max_positions_input.setRange(2, 12)
        self.max_positions_input.setValue(5)
        controls_layout.addWidget(self.max_positions_input)

        self.calculate_button = QPushButton("Рассчитать портфель")
        self.apply_button = QPushButton("Применить в demo")
        self.apply_button.setEnabled(False)
        controls_layout.addWidget(self.calculate_button)
        controls_layout.addWidget(self.apply_button)
        controls_layout.addStretch()

        summary_row = QHBoxLayout()
        self.scope_label = QLabel("Источник идей: —")
        self.reserve_label = QLabel("Резерв: —")
        self.invested_label = QLabel("В работе: —")
        summary_row.addWidget(self.scope_label)
        summary_row.addWidget(self.reserve_label)
        summary_row.addWidget(self.invested_label)
        summary_row.addStretch()

        self.saved_label = QLabel("Сохраненный план: пока нет.")
        self.saved_label.setStyleSheet("color: #475569;")
        self.summary_label = QLabel("После расчета здесь появится короткая рекомендация по структуре портфеля.")
        self.summary_label.setWordWrap(True)
        self.summary_label.setStyleSheet("font-size: 15px; font-weight: 700; color: #0f172a;")

        self.warning_label = QLabel("Пока предупреждений нет.")
        self.warning_label.setWordWrap(True)
        self.warning_label.setStyleSheet("color: #7c2d12;")

        self.execution_label = QLabel("Действия по применению плана появятся после расчета.")
        self.execution_label.setWordWrap(True)
        self.execution_label.setStyleSheet("color: #475569;")

        self.table = QTableWidget(0, 9)
        self.table.setHorizontalHeaderLabels(
            [
                "Актив",
                "Тикер",
                "Решение",
                "Доля",
                "Сумма",
                "Единицы",
                "Сейчас в портфеле",
                "Изменение",
                "Комментарий",
            ]
        )
        self.table.horizontalHeader().setStretchLastSection(True)

        layout.addWidget(controls)
        layout.addLayout(summary_row)
        layout.addWidget(self.saved_label)
        layout.addWidget(self.summary_label)
        layout.addWidget(self.warning_label)
        layout.addWidget(self.execution_label)
        layout.addWidget(self.table)

    def set_plan(self, plan: PortfolioPlan | StoredPortfolioPlan) -> None:
        self._has_plan = True
        self.apply_button.setEnabled(True)
        self.scope_label.setText(f"Источник идей: {plan.source_scope}")
        self.reserve_label.setText(f"Резерв: {format_money(plan.reserve_cash)}")
        self.invested_label.setText(f"В работе: {format_money(plan.investable_capital)}")
        self.summary_label.setText(plan.summary)
        created_at = getattr(plan, "created_at", "")
        self.saved_label.setText(
            f"Сохраненный план: {created_at if created_at else 'текущий расчет'} | режим: {plan.mode_label}"
        )
        self.warning_label.setText(
            " | ".join(plan.warnings)
            if plan.warnings
            else "Портфель выглядит умеренно сбалансированным для выбранного режима."
        )
        self.execution_label.setText(
            "Применение в demo сначала сократит лишние позиции, затем попробует докупить недостающие."
        )

        self.table.setRowCount(len(plan.allocations))
        for row, allocation in enumerate(plan.allocations):
            values = [
                allocation.asset_name,
                allocation.ticker,
                allocation.decision_text,
                f"{allocation.target_weight * 100:.1f}%",
                format_money(allocation.target_amount),
                f"{allocation.estimated_units:.4f}",
                format_money(allocation.current_amount),
                format_money(allocation.delta_amount),
                allocation.note,
            ]
            for column, value in enumerate(values):
                self.table.setItem(row, column, QTableWidgetItem(value))

    def capital(self) -> float:
        return float(self.capital_input.value())

    def max_positions(self) -> int:
        return int(self.max_positions_input.value())

    def set_execution_text(self, text: str) -> None:
        self.execution_label.setText(text)

    def has_plan(self) -> bool:
        return self._has_plan
