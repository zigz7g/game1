from __future__ import annotations

from collections import defaultdict

from market_trader.app.storage.database import Database
from market_trader.app.trading.portfolio import PortfolioSnapshot, Position


class PaperBroker:
    def __init__(self, database: Database) -> None:
        self.database = database

    def buy(self, ticker: str, price: float, cash_fraction: float, note: str = "") -> float:
        cash = self.database.get_cash()
        budget = max(0.0, cash * cash_fraction)
        return self.buy_amount(ticker=ticker, price=price, budget=budget, note=note)

    def buy_amount(self, ticker: str, price: float, budget: float, note: str = "") -> float:
        cash = self.database.get_cash()
        budget = max(0.0, min(cash, budget))
        if budget <= 0:
            raise ValueError("Недостаточно виртуального баланса для покупки.")
        quantity = round(budget / price, 4)
        if quantity <= 0:
            raise ValueError("Сумма покупки слишком маленькая для выбранной цены.")

        total = quantity * price
        self.database.set_cash(cash - total)
        self.database.add_trade(ticker=ticker, side="BUY", quantity=quantity, price=price, note=note)
        return quantity

    def sell(self, ticker: str, price: float, quantity: float | None = None, note: str = "") -> float:
        position = self.get_position(ticker, latest_price=price)
        if position.quantity <= 0:
            raise ValueError("По этому активу нет виртуальной позиции для продажи.")

        quantity_to_sell = position.quantity if quantity is None else min(position.quantity, quantity)
        total = quantity_to_sell * price
        self.database.set_cash(self.database.get_cash() + total)
        self.database.add_trade(ticker=ticker, side="SELL", quantity=quantity_to_sell, price=price, note=note)
        return quantity_to_sell

    def get_position(self, ticker: str, latest_price: float) -> Position:
        snapshot = self.get_snapshot({ticker: latest_price})
        for position in snapshot.positions:
            if position.ticker == ticker:
                return position
        return Position(
            ticker=ticker,
            quantity=0.0,
            average_price=0.0,
            market_price=latest_price,
            market_value=0.0,
            pnl=0.0,
        )

    def get_snapshot(self, latest_prices: dict[str, float] | None = None) -> PortfolioSnapshot:
        latest_prices = latest_prices or {}
        cash = self.database.get_cash()
        raw_positions: dict[str, dict[str, float]] = defaultdict(lambda: {"quantity": 0.0, "cost": 0.0})

        for trade in reversed(self.database.list_trades(limit=1000)):
            state = raw_positions[trade.ticker]
            if trade.side == "BUY":
                state["quantity"] += trade.quantity
                state["cost"] += trade.total
            elif state["quantity"] > 0:
                average_cost = state["cost"] / state["quantity"]
                sold_quantity = min(state["quantity"], trade.quantity)
                state["quantity"] -= sold_quantity
                state["cost"] -= average_cost * sold_quantity

        positions: list[Position] = []
        invested = 0.0
        portfolio_pnl = 0.0
        for ticker, state in raw_positions.items():
            if state["quantity"] <= 0:
                continue
            market_price = latest_prices.get(ticker, 0.0)
            average_price = state["cost"] / state["quantity"] if state["quantity"] else 0.0
            market_value = state["quantity"] * market_price if market_price else state["cost"]
            pnl = market_value - state["cost"]
            invested += market_value
            portfolio_pnl += pnl
            positions.append(
                Position(
                    ticker=ticker,
                    quantity=state["quantity"],
                    average_price=average_price,
                    market_price=market_price,
                    market_value=market_value,
                    pnl=pnl,
                )
            )

        return PortfolioSnapshot(
            cash=cash,
            invested=invested,
            total_value=cash + invested,
            pnl=portfolio_pnl,
            positions=sorted(positions, key=lambda item: item.ticker),
        )

    def list_trades(self):
        return self.database.list_trades()
