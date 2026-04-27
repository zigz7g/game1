from __future__ import annotations

from dataclasses import dataclass, field


@dataclass(frozen=True)
class PortfolioAllocation:
    asset_name: str
    ticker: str
    decision_text: str
    target_weight: float
    target_amount: float
    estimated_units: float
    current_amount: float
    delta_amount: float
    risk_level: str
    note: str


@dataclass(frozen=True)
class PortfolioPlan:
    capital: float
    investable_capital: float
    reserve_cash: float
    mode_label: str
    source_scope: str
    allocations: tuple[PortfolioAllocation, ...] = field(default_factory=tuple)
    warnings: tuple[str, ...] = field(default_factory=tuple)
    summary: str = ""


@dataclass(frozen=True)
class PortfolioAction:
    ticker: str
    asset_name: str
    side: str
    amount: float
    units: float
    note: str


@dataclass(frozen=True)
class PortfolioExecutionReport:
    plan_scope: str
    actions: tuple[PortfolioAction, ...] = field(default_factory=tuple)
    skipped: tuple[str, ...] = field(default_factory=tuple)
    spent_amount: float = 0.0
    received_amount: float = 0.0


@dataclass(frozen=True)
class StoredPortfolioPlan:
    source_scope: str
    mode_label: str
    capital: float
    investable_capital: float
    reserve_cash: float
    summary: str
    warnings: tuple[str, ...] = field(default_factory=tuple)
    allocations: tuple[PortfolioAllocation, ...] = field(default_factory=tuple)
    created_at: str = ""
