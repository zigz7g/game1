from __future__ import annotations

from PySide6.QtWidgets import QComboBox, QHBoxLayout, QLabel, QTextEdit, QVBoxLayout, QWidget

from market_trader.app.backtesting.backtester import BacktestResult
from market_trader.app.strategies.base_strategy import StrategyEvaluation
from market_trader.app.ui.charts import PriceChart


class AdvancedDetailsWidget(QWidget):
    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._evaluation = None
        self._backtest = None
        self._asset = ""

        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.setSpacing(10)

        controls_row = QHBoxLayout()
        controls_row.addWidget(QLabel("Показать график за период"))
        self.range_combo = QComboBox()
        self.range_combo.addItems(["1 месяц", "3 месяца", "6 месяцев", "1 год"])
        self.range_combo.setCurrentText("6 месяцев")
        self.range_combo.currentTextChanged.connect(self._refresh_chart)
        controls_row.addWidget(self.range_combo)
        controls_row.addStretch()

        content_row = QHBoxLayout()
        content_row.setSpacing(12)

        chart_column = QVBoxLayout()
        self.chart = PriceChart()
        chart_column.addWidget(self.chart)

        self.details = QTextEdit()
        self.details.setReadOnly(True)
        self.details.setMinimumWidth(320)

        content_row.addLayout(chart_column, 3)
        content_row.addWidget(self.details, 2)

        layout.addLayout(controls_row)
        layout.addLayout(content_row)

    def update_analysis(self, asset: str, evaluation: StrategyEvaluation, backtest: BacktestResult) -> None:
        self._asset = asset
        self._evaluation = evaluation
        self._backtest = backtest
        self._refresh_chart()

        notes = evaluation.notes
        self.details.setPlainText(
            "\n".join(
                [
                    f"Актив: {asset}",
                    f"RSI: {notes.get('rsi', 0.0):.2f}",
                    f"MACD: {notes.get('macd', 0.0):.4f}",
                    f"MACD signal: {notes.get('macd_signal', 0.0):.4f}",
                    f"SMA fast: {notes.get('sma_fast', 0.0):.2f}",
                    f"SMA slow: {notes.get('sma_slow', 0.0):.2f}",
                    f"ATR %: {notes.get('atr_pct', 0.0):.2%}",
                    f"Volatility 20d: {notes.get('volatility_20', 0.0):.2%}",
                    f"Сделок в backtest: {backtest.trades}",
                    f"Доходность стратегии: {backtest.return_pct:.2f}%",
                    f"Если просто держать актив: {backtest.buy_hold_return_pct:.2f}%",
                    f"Разница к buy and hold: {backtest.strategy_vs_hold_pct:.2f}%",
                    f"Макс. просадка: {backtest.max_drawdown_pct:.2f}%",
                    f"Win rate: {backtest.win_rate_pct:.2f}%",
                    f"Sharpe: {backtest.sharpe:.2f}",
                ]
            )
        )

    def _refresh_chart(self) -> None:
        if self._evaluation is None:
            return
        points_by_label = {
            "1 месяц": 22,
            "3 месяца": 66,
            "6 месяцев": 132,
            "1 год": 252,
        }
        points = points_by_label.get(self.range_combo.currentText(), 132)
        self.chart.set_data(self._evaluation.data.tail(points))
