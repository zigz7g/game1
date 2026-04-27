from __future__ import annotations

from dataclasses import dataclass
from typing import Callable

from market_trader.app.agents.final_decision_agent import FinalDecisionAgent
from market_trader.app.backtesting.backtester import BacktestResult, Backtester
from market_trader.app.data.asset_catalog import AssetOption
from market_trader.app.data.data_provider import DataProviderError, HistoryRequest, MarketDataProvider
from market_trader.app.risk.risk_manager import RiskManager
from market_trader.app.strategies.base_strategy import StrategyEvaluation
from market_trader.app.strategies.moving_average_strategy import MovingAverageStrategy
from market_trader.app.strategies.strategy_modes import ModeSettings
from market_trader.app.ux.decision_mapper import SimplifiedDecision


@dataclass(frozen=True)
class AnalysisBundle:
    asset: AssetOption
    decision: SimplifiedDecision
    evaluation: StrategyEvaluation
    backtest: BacktestResult
    latest_price: float


@dataclass(frozen=True)
class MarketScanRow:
    asset_name: str
    ticker: str
    decision_code: str
    decision_text: str
    growth_probability: int
    risk_level: str
    short_reason: str
    strategy_mode: str
    latest_price: float | None = None


class MarketScanAgent:
    def __init__(
        self,
        provider: MarketDataProvider,
        backtester: Backtester,
        risk_manager: RiskManager,
        decision_agent: FinalDecisionAgent,
        default_period: str,
        default_interval: str,
    ) -> None:
        self.provider = provider
        self.backtester = backtester
        self.risk_manager = risk_manager
        self.decision_agent = decision_agent
        self.default_period = default_period
        self.default_interval = default_interval

    def analyze_asset(
        self,
        asset: AssetOption,
        mode_settings: ModeSettings,
        start_capital: float,
        has_position_resolver: Callable[[str, float], bool] | None = None,
    ) -> AnalysisBundle:
        history = self.provider.get_history(
            HistoryRequest(
                ticker=asset.ticker,
                period=self.default_period,
                interval=self.default_interval,
            )
        )
        strategy = MovingAverageStrategy(mode_settings)
        backtest = self.backtester.run(strategy, history)
        evaluation = backtest.evaluation
        risk = self.risk_manager.assess(evaluation, backtest, mode_settings)
        latest_price = float(evaluation.notes["close"])
        has_position = False
        if has_position_resolver is not None:
            has_position = has_position_resolver(asset.ticker, latest_price)

        decision = self.decision_agent.analyze(
            asset=asset.name,
            evaluation=evaluation,
            risk=risk,
            backtest=backtest,
            mode_settings=mode_settings,
            start_capital=start_capital,
            has_position=has_position,
        )
        return AnalysisBundle(
            asset=asset,
            decision=decision,
            evaluation=evaluation,
            backtest=backtest,
            latest_price=latest_price,
        )

    def scan_assets(
        self,
        assets: tuple[AssetOption, ...],
        mode_settings: ModeSettings,
        start_capital: float,
    ) -> list[MarketScanRow]:
        rows: list[MarketScanRow] = []
        for asset in assets:
            try:
                bundle = self.analyze_asset(
                    asset=asset,
                    mode_settings=mode_settings,
                    start_capital=start_capital,
                )
                rows.append(
                    MarketScanRow(
                        asset_name=asset.name,
                        ticker=asset.ticker,
                        decision_code=bundle.decision.decision,
                        decision_text=bundle.decision.decision_text,
                        growth_probability=bundle.decision.growth_probability,
                        risk_level=bundle.decision.risk_level,
                        short_reason=self._short_reason(bundle.decision.simple_explanation),
                        strategy_mode=bundle.decision.strategy_mode,
                        latest_price=bundle.latest_price,
                    )
                )
            except (DataProviderError, ValueError) as error:
                rows.append(
                    MarketScanRow(
                        asset_name=asset.name,
                        ticker=asset.ticker,
                        decision_code="ERROR",
                        decision_text="Нет данных",
                        growth_probability=0,
                        risk_level="—",
                        short_reason=self._short_reason(str(error)),
                        strategy_mode=mode_settings.label,
                    )
                )
            except Exception:
                rows.append(
                    MarketScanRow(
                        asset_name=asset.name,
                        ticker=asset.ticker,
                        decision_code="ERROR",
                        decision_text="Нет данных",
                        growth_probability=0,
                        risk_level="—",
                        short_reason="Не удалось быстро проверить актив. Лучше попробовать позже.",
                        strategy_mode=mode_settings.label,
                    )
                )
        return sort_scan_results(rows)

    @staticmethod
    def _short_reason(text: str) -> str:
        if not text:
            return "Пока нет короткого пояснения."
        first_sentence = text.split(". ")[0].strip()
        trimmed = first_sentence.rstrip(".")
        return f"{trimmed}." if trimmed else text[:120]


def sort_scan_results(rows: list[MarketScanRow]) -> list[MarketScanRow]:
    decision_priority = {"BUY": 0, "HOLD": 1, "AVOID": 2, "SELL": 3, "ERROR": 4}
    return sorted(
        rows,
        key=lambda row: (
            decision_priority.get(row.decision_code, 9),
            -row.growth_probability,
            row.asset_name,
        ),
    )
