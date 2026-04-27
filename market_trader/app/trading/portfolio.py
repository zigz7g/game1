from __future__ import annotations

from dataclasses import dataclass, field


@dataclass
class Position:
    ticker: str
    quantity: float
    average_price: float
    market_price: float
    market_value: float
    pnl: float


@dataclass
class PortfolioSnapshot:
    cash: float
    invested: float
    total_value: float
    pnl: float
    positions: list[Position] = field(default_factory=list)
