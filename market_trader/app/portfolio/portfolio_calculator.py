from __future__ import annotations

from dataclasses import dataclass

from market_trader.app.agents.market_scan_agent import MarketScanRow
from market_trader.app.portfolio.models import PortfolioAllocation, PortfolioPlan
from market_trader.app.strategies.strategy_modes import ModeSettings


@dataclass(frozen=True)
class CalculatorConfig:
    reserve_ratio: float
    buy_multiplier: float
    hold_multiplier: float
    avoid_multiplier: float
    high_risk_penalty: float
    medium_risk_penalty: float


MODE_CALCULATOR_CONFIG: dict[str, CalculatorConfig] = {
    "cautious": CalculatorConfig(
        reserve_ratio=0.35,
        buy_multiplier=1.0,
        hold_multiplier=0.45,
        avoid_multiplier=0.10,
        high_risk_penalty=0.35,
        medium_risk_penalty=0.18,
    ),
    "balanced": CalculatorConfig(
        reserve_ratio=0.20,
        buy_multiplier=1.0,
        hold_multiplier=0.60,
        avoid_multiplier=0.15,
        high_risk_penalty=0.24,
        medium_risk_penalty=0.12,
    ),
    "aggressive": CalculatorConfig(
        reserve_ratio=0.10,
        buy_multiplier=1.0,
        hold_multiplier=0.72,
        avoid_multiplier=0.18,
        high_risk_penalty=0.14,
        medium_risk_penalty=0.08,
    ),
}


class PortfolioCalculator:
    def calculate_plan(
        self,
        rows: list[MarketScanRow],
        mode_settings: ModeSettings,
        capital: float,
        source_scope: str,
        current_amounts: dict[str, float] | None = None,
        max_positions: int = 5,
    ) -> PortfolioPlan:
        current_amounts = current_amounts or {}
        config = MODE_CALCULATOR_CONFIG[mode_settings.key]
        investable_capital = capital * (1 - config.reserve_ratio)
        reserve_cash = capital - investable_capital

        scored_rows = []
        for row in rows:
            score = self._score_row(row, config)
            if score <= 0 or row.latest_price is None or row.latest_price <= 0:
                continue
            scored_rows.append((row, score))

        scored_rows.sort(key=lambda item: item[1], reverse=True)
        chosen = scored_rows[: max(1, max_positions)]

        if not chosen:
            warnings = (
                "Сильных идей для распределения сейчас мало. Лучше держать большую часть капитала в резерве.",
            )
            return PortfolioPlan(
                capital=capital,
                investable_capital=0.0,
                reserve_cash=capital,
                mode_label=mode_settings.label,
                source_scope=source_scope,
                allocations=(),
                warnings=warnings,
                summary="Сейчас лучше не спешить с распределением капитала по этой группе активов.",
            )

        total_score = sum(score for _, score in chosen)
        allocations: list[PortfolioAllocation] = []
        leftover_cash = investable_capital
        max_asset_amount = capital * mode_settings.max_position_pct

        for row, score in chosen:
            raw_weight = score / total_score
            target_amount = min(investable_capital * raw_weight, max_asset_amount)
            estimated_units = round(target_amount / row.latest_price, 4)
            target_amount = estimated_units * row.latest_price
            current_amount = current_amounts.get(row.ticker, 0.0)
            delta_amount = target_amount - current_amount
            leftover_cash -= target_amount

            note = self._note_for_row(row)
            allocations.append(
                PortfolioAllocation(
                    asset_name=row.asset_name,
                    ticker=row.ticker,
                    decision_text=row.decision_text,
                    target_weight=target_amount / capital if capital else 0.0,
                    target_amount=target_amount,
                    estimated_units=estimated_units,
                    current_amount=current_amount,
                    delta_amount=delta_amount,
                    risk_level=row.risk_level,
                    note=note,
                )
            )

        reserve_cash += max(0.0, leftover_cash)
        allocations.sort(key=lambda item: item.target_amount, reverse=True)

        warnings = self._build_warnings(mode_settings, allocations, reserve_cash, capital)
        summary = self._build_summary(mode_settings.label, allocations, reserve_cash, capital)
        return PortfolioPlan(
            capital=capital,
            investable_capital=capital - reserve_cash,
            reserve_cash=reserve_cash,
            mode_label=mode_settings.label,
            source_scope=source_scope,
            allocations=tuple(allocations),
            warnings=tuple(warnings),
            summary=summary,
        )

    def _score_row(self, row: MarketScanRow, config: CalculatorConfig) -> float:
        risk_penalty = 0.0
        if row.risk_level == "Высокий":
            risk_penalty = config.high_risk_penalty
        elif row.risk_level == "Средний":
            risk_penalty = config.medium_risk_penalty

        decision_multiplier = {
            "BUY": config.buy_multiplier,
            "HOLD": config.hold_multiplier,
            "AVOID": config.avoid_multiplier,
            "SELL": 0.0,
            "ERROR": 0.0,
        }.get(row.decision_code, 0.0)

        if decision_multiplier <= 0:
            return 0.0

        base_score = max(0.0, row.growth_probability / 100 - risk_penalty)
        return base_score * decision_multiplier

    @staticmethod
    def _note_for_row(row: MarketScanRow) -> str:
        if row.decision_code == "BUY":
            return "Можно брать как одну из основных идей в этой группе."
        if row.decision_code == "HOLD":
            return "Подходит как дополнительная идея, но без крупной доли."
        return "Сейчас не стоит давать этому активу заметную долю."

    @staticmethod
    def _build_warnings(
        mode_settings: ModeSettings,
        allocations: list[PortfolioAllocation],
        reserve_cash: float,
        capital: float,
    ) -> list[str]:
        warnings: list[str] = []
        if allocations and allocations[0].target_weight > mode_settings.max_position_pct:
            warnings.append("Одна идея получилась слишком крупной. Стоит сильнее диверсифицировать портфель.")
        if reserve_cash / capital > 0.30:
            warnings.append("Заметная часть капитала остается в резерве. Это нормально, если сигналов мало или они слабые.")
        if any(item.risk_level == "Высокий" for item in allocations):
            warnings.append("В портфеле есть идеи с высоким риском. Не стоит увеличивать их долю слишком сильно.")
        return warnings

    @staticmethod
    def _build_summary(
        mode_label: str,
        allocations: list[PortfolioAllocation],
        reserve_cash: float,
        capital: float,
    ) -> str:
        if not allocations:
            return "Сильных идей сейчас нет, поэтому лучше держать капитал в резерве."
        top = allocations[0]
        reserve_pct = reserve_cash / capital * 100 if capital else 0.0
        return (
            f"Режим {mode_label.lower()}: основную долю лучше дать активу {top.asset_name}, "
            f"а около {reserve_pct:.0f}% капитала оставить в резерве."
        )
