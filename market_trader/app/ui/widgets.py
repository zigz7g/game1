from __future__ import annotations

from PySide6.QtCore import Qt
from PySide6.QtGui import QFont
from PySide6.QtWidgets import QFrame, QLabel, QVBoxLayout

from market_trader.app.ux.decision_mapper import SimplifiedDecision


class ResultCard(QFrame):
    def __init__(self, parent=None) -> None:
        super().__init__(parent)
        self.setObjectName("resultCard")
        self.setFrameShape(QFrame.StyledPanel)

        layout = QVBoxLayout(self)
        layout.setSpacing(8)

        title_font = QFont()
        title_font.setPointSize(18)
        title_font.setBold(True)

        self.decision_label = QLabel()
        self.decision_label.setFont(title_font)
        self.decision_label.setWordWrap(True)

        self.probability_label = QLabel()
        self.risk_label = QLabel()
        self.action_label = QLabel()
        self.explanation_label = QLabel()
        self.explanation_label.setWordWrap(True)
        self.backtest_label = QLabel()
        self.backtest_label.setWordWrap(True)
        self.warning_label = QLabel()
        self.warning_label.setWordWrap(True)
        self.warning_label.setAlignment(Qt.AlignTop)
        self.source_label = QLabel()
        self.source_label.setWordWrap(True)
        self.source_label.setStyleSheet("color: #475569;")

        for widget in [
            self.decision_label,
            self.probability_label,
            self.risk_label,
            self.action_label,
            self.explanation_label,
            self.backtest_label,
            self.warning_label,
            self.source_label,
        ]:
            layout.addWidget(widget)

        self.set_idle()

    def set_idle(self) -> None:
        self.decision_label.setText("Проверьте актив, чтобы увидеть решение.")
        self.probability_label.setText("Вероятность роста: —")
        self.risk_label.setText("Риск: —")
        self.action_label.setText("Что делать: —")
        self.explanation_label.setText("Пояснение появится после анализа.")
        self.backtest_label.setText("Исторический тест: —")
        self.warning_label.setText(
            "Важно: это аналитический инструмент, а не гарантия заработка."
        )
        self.source_label.setText("Источник данных: —")

    def set_loading(self, asset: str) -> None:
        self.decision_label.setText(f"{asset}: проверяем данные...")
        self.probability_label.setText("Вероятность роста: считаем...")
        self.risk_label.setText("Риск: оцениваем...")
        self.action_label.setText("Что делать: подождите несколько секунд.")
        self.explanation_label.setText(
            "Пояснение: загружаем историю цен и оцениваем сигнал."
        )
        self.backtest_label.setText("Тест на истории: запускаем...")
        self.warning_label.setText(
            "Предупреждение: решение появится после проверки, это не гарантия прибыли."
        )
        self.source_label.setText("Источник данных: загружаем...")

    def set_error(self, asset: str, message: str) -> None:
        self.decision_label.setText(f"{asset}: пока нет решения")
        self.probability_label.setText("Вероятность роста: —")
        self.risk_label.setText("Риск: —")
        self.action_label.setText("Что делать: проверьте тикер и попробуйте снова.")
        self.explanation_label.setText(f"Пояснение: {message}")
        self.backtest_label.setText("Тест на истории: не выполнен.")
        self.warning_label.setText(
            "Предупреждение: без корректных данных приложение не делает вывод."
        )
        self.source_label.setText("Источник данных: данные не подтверждены.")

    def update_content(self, decision: SimplifiedDecision) -> None:
        self.decision_label.setText(f"{decision.asset}: {decision.decision_text}")
        self.probability_label.setText(
            f"Вероятность роста: {decision.growth_probability}% | падения: {decision.fall_probability}%"
        )
        self.risk_label.setText(f"Риск: {decision.risk_level} | режим: {decision.strategy_mode}")
        self.action_label.setText(f"Что делать: {decision.suggested_action}")
        self.explanation_label.setText(f"Пояснение: {decision.simple_explanation}")
        self.backtest_label.setText(f"Тест на истории: {decision.backtest_summary}")
        self.warning_label.setText(f"Предупреждение: {decision.warning}")

    def set_source_details(self, text: str) -> None:
        self.source_label.setText(f"Источник данных: {text}")
