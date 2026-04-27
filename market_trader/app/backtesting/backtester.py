from __future__ import annotations

from dataclasses import dataclass

import pandas as pd

from market_trader.app.backtesting.metrics import max_drawdown, sharpe_ratio
from market_trader.app.strategies.base_strategy import BaseStrategy, StrategyEvaluation


@dataclass
class BacktestResult:
    final_capital: float
    pnl: float
    return_pct: float
    max_drawdown_pct: float
    trades: int
    win_rate_pct: float
    avg_win_pct: float
    avg_loss_pct: float
    sharpe: float
    buy_hold_return_pct: float
    strategy_vs_hold_pct: float
    equity_curve: pd.Series
    evaluation: StrategyEvaluation


class Backtester:
    def __init__(self, initial_capital: float, commission_rate: float = 0.0) -> None:
        self.initial_capital = initial_capital
        self.commission_rate = commission_rate

    def run(self, strategy: BaseStrategy, data: pd.DataFrame) -> BacktestResult:
        evaluation = strategy.generate_signals(data)
        frame = evaluation.data.copy()
        frame["asset_return"] = frame["Close"].pct_change().fillna(0.0)
        frame["trade_change"] = frame["position"].diff().abs().fillna(frame["position"])
        frame["strategy_return"] = frame["position"].shift(1).fillna(0.0) * frame["asset_return"]
        frame["strategy_return"] -= frame["trade_change"] * self.commission_rate
        frame["equity_curve"] = self.initial_capital * (1 + frame["strategy_return"]).cumprod()

        final_capital = float(frame["equity_curve"].iloc[-1])
        pnl = final_capital - self.initial_capital
        return_pct = (final_capital / self.initial_capital - 1) * 100
        max_drawdown_pct = max_drawdown(frame["equity_curve"]) * 100

        trade_returns = self._extract_trade_returns(frame)
        wins = [value for value in trade_returns if value > 0]
        losses = [value for value in trade_returns if value <= 0]
        trades = len(trade_returns)
        win_rate_pct = (len(wins) / trades * 100) if trades else 0.0
        avg_win_pct = (sum(wins) / len(wins) * 100) if wins else 0.0
        avg_loss_pct = (sum(losses) / len(losses) * 100) if losses else 0.0

        buy_hold_return_pct = (frame["Close"].iloc[-1] / frame["Close"].iloc[0] - 1) * 100

        return BacktestResult(
            final_capital=final_capital,
            pnl=pnl,
            return_pct=return_pct,
            max_drawdown_pct=max_drawdown_pct,
            trades=trades,
            win_rate_pct=win_rate_pct,
            avg_win_pct=avg_win_pct,
            avg_loss_pct=avg_loss_pct,
            sharpe=sharpe_ratio(frame["strategy_return"]),
            buy_hold_return_pct=buy_hold_return_pct,
            strategy_vs_hold_pct=return_pct - buy_hold_return_pct,
            equity_curve=frame["equity_curve"],
            evaluation=evaluation,
        )

    @staticmethod
    def _extract_trade_returns(frame: pd.DataFrame) -> list[float]:
        trade_returns: list[float] = []
        entry_price: float | None = None
        previous_position = 0

        for _, row in frame.iterrows():
            current_position = int(row["position"])
            current_price = float(row["Close"])
            if previous_position == 0 and current_position == 1:
                entry_price = current_price
            elif previous_position == 1 and current_position == 0 and entry_price:
                trade_returns.append((current_price - entry_price) / entry_price)
                entry_price = None
            previous_position = current_position

        if entry_price is not None:
            final_price = float(frame["Close"].iloc[-1])
            trade_returns.append((final_price - entry_price) / entry_price)

        return trade_returns
