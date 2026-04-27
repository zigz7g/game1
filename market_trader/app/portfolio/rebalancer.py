from __future__ import annotations

from market_trader.app.portfolio.models import (
    PortfolioAction,
    PortfolioExecutionReport,
    PortfolioPlan,
)
from market_trader.app.trading.portfolio import PortfolioSnapshot


class PortfolioRebalancer:
    def build_execution_report(
        self,
        plan: PortfolioPlan,
        snapshot: PortfolioSnapshot,
        latest_prices: dict[str, float],
        min_trade_amount: float = 100.0,
    ) -> PortfolioExecutionReport:
        cash_available = snapshot.cash
        actions: list[PortfolioAction] = []
        skipped: list[str] = []
        spent_amount = 0.0
        received_amount = 0.0

        positions = {position.ticker: position for position in snapshot.positions}

        for allocation in sorted(plan.allocations, key=lambda item: item.delta_amount):
            price = latest_prices.get(allocation.ticker)
            if price is None or price <= 0:
                skipped.append(f"{allocation.asset_name}: нет актуальной цены для применения плана.")
                continue

            if abs(allocation.delta_amount) < min_trade_amount:
                skipped.append(f"{allocation.asset_name}: отклонение слишком маленькое, действие не требуется.")
                continue

            if allocation.delta_amount < 0:
                position = positions.get(allocation.ticker)
                if position is None or position.quantity <= 0:
                    skipped.append(f"{allocation.asset_name}: нечего сокращать в demo-портфеле.")
                    continue
                units = min(position.quantity, round(abs(allocation.delta_amount) / price, 4))
                if units <= 0:
                    skipped.append(f"{allocation.asset_name}: количество для продажи оказалось слишком маленьким.")
                    continue
                amount = units * price
                actions.append(
                    PortfolioAction(
                        ticker=allocation.ticker,
                        asset_name=allocation.asset_name,
                        side="SELL",
                        amount=amount,
                        units=units,
                        note="Сокращение позиции по портфельному плану",
                    )
                )
                received_amount += amount
                cash_available += amount

        for allocation in sorted(plan.allocations, key=lambda item: item.delta_amount, reverse=True):
            price = latest_prices.get(allocation.ticker)
            if price is None or price <= 0 or allocation.delta_amount <= 0:
                continue
            if allocation.delta_amount < min_trade_amount:
                continue
            amount = min(allocation.delta_amount, cash_available)
            units = round(amount / price, 4)
            amount = units * price
            if units <= 0 or amount < min_trade_amount:
                skipped.append(f"{allocation.asset_name}: свободных денег пока не хватает для покупки.")
                continue
            actions.append(
                PortfolioAction(
                    ticker=allocation.ticker,
                    asset_name=allocation.asset_name,
                    side="BUY",
                    amount=amount,
                    units=units,
                    note="Покупка по портфельному плану",
                )
            )
            spent_amount += amount
            cash_available -= amount

        return PortfolioExecutionReport(
            plan_scope=plan.source_scope,
            actions=tuple(actions),
            skipped=tuple(skipped),
            spent_amount=spent_amount,
            received_amount=received_amount,
        )
