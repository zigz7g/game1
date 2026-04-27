from __future__ import annotations

from dataclasses import dataclass


@dataclass
class TradeRecord:
    id: int
    ticker: str
    side: str
    quantity: float
    price: float
    total: float
    created_at: str
    note: str


@dataclass
class PortfolioTargetRecord:
    id: int
    source_scope: str
    mode_label: str
    ticker: str
    asset_name: str
    decision_text: str
    target_weight: float
    target_amount: float
    estimated_units: float
    current_amount: float
    delta_amount: float
    risk_level: str
    note: str
    created_at: str


@dataclass
class PortfolioPlanRunRecord:
    id: int
    source_scope: str
    mode_label: str
    capital: float
    investable_capital: float
    reserve_cash: float
    summary: str
    warnings: str
    created_at: str
