from __future__ import annotations

import sqlite3
from pathlib import Path

from market_trader.app.portfolio.models import PortfolioAllocation, PortfolioPlan, StoredPortfolioPlan
from market_trader.app.storage.models import PortfolioPlanRunRecord, PortfolioTargetRecord, TradeRecord


class Database:
    def __init__(self, db_path: Path, default_balance: float) -> None:
        self.db_path = db_path
        self.default_balance = default_balance
        self._initialize()

    def _connect(self) -> sqlite3.Connection:
        return sqlite3.connect(self.db_path)

    def _initialize(self) -> None:
        with self._connect() as connection:
            connection.execute(
                """
                CREATE TABLE IF NOT EXISTS settings (
                    key TEXT PRIMARY KEY,
                    value TEXT NOT NULL
                )
                """
            )
            connection.execute(
                """
                CREATE TABLE IF NOT EXISTS trades (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    ticker TEXT NOT NULL,
                    side TEXT NOT NULL,
                    quantity REAL NOT NULL,
                    price REAL NOT NULL,
                    total REAL NOT NULL,
                    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                    note TEXT NOT NULL DEFAULT ''
                )
                """
            )
            connection.execute(
                """
                CREATE TABLE IF NOT EXISTS portfolio_targets (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    source_scope TEXT NOT NULL,
                    mode_label TEXT NOT NULL,
                    ticker TEXT NOT NULL,
                    asset_name TEXT NOT NULL,
                    decision_text TEXT NOT NULL DEFAULT '',
                    target_weight REAL NOT NULL,
                    target_amount REAL NOT NULL,
                    estimated_units REAL NOT NULL,
                    current_amount REAL NOT NULL,
                    delta_amount REAL NOT NULL,
                    risk_level TEXT NOT NULL,
                    note TEXT NOT NULL,
                    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
                )
                """
            )
            connection.execute(
                """
                CREATE TABLE IF NOT EXISTS portfolio_plan_runs (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    source_scope TEXT NOT NULL,
                    mode_label TEXT NOT NULL,
                    capital REAL NOT NULL,
                    investable_capital REAL NOT NULL,
                    reserve_cash REAL NOT NULL,
                    summary TEXT NOT NULL,
                    warnings TEXT NOT NULL DEFAULT '',
                    created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
                )
                """
            )
            self._ensure_column(connection, "portfolio_targets", "decision_text", "TEXT NOT NULL DEFAULT ''")

            current_cash = connection.execute(
                "SELECT value FROM settings WHERE key = 'cash'"
            ).fetchone()
            if current_cash is None:
                connection.execute(
                    "INSERT INTO settings(key, value) VALUES ('cash', ?)",
                    (str(self.default_balance),),
                )

    @staticmethod
    def _ensure_column(connection: sqlite3.Connection, table_name: str, column_name: str, column_sql: str) -> None:
        rows = connection.execute(f"PRAGMA table_info({table_name})").fetchall()
        existing = {row[1] for row in rows}
        if column_name not in existing:
            connection.execute(f"ALTER TABLE {table_name} ADD COLUMN {column_name} {column_sql}")

    def get_cash(self) -> float:
        with self._connect() as connection:
            row = connection.execute("SELECT value FROM settings WHERE key = 'cash'").fetchone()
            return float(row[0]) if row else self.default_balance

    def set_cash(self, cash: float) -> None:
        with self._connect() as connection:
            connection.execute(
                """
                INSERT INTO settings(key, value) VALUES ('cash', ?)
                ON CONFLICT(key) DO UPDATE SET value = excluded.value
                """,
                (str(cash),),
            )

    def add_trade(self, ticker: str, side: str, quantity: float, price: float, note: str = "") -> None:
        total = quantity * price
        with self._connect() as connection:
            connection.execute(
                """
                INSERT INTO trades(ticker, side, quantity, price, total, note)
                VALUES (?, ?, ?, ?, ?, ?)
                """,
                (ticker, side, quantity, price, total, note),
            )

    def list_trades(self, limit: int = 100) -> list[TradeRecord]:
        with self._connect() as connection:
            rows = connection.execute(
                """
                SELECT id, ticker, side, quantity, price, total, created_at, note
                FROM trades
                ORDER BY id DESC
                LIMIT ?
                """,
                (limit,),
            ).fetchall()
        return [TradeRecord(*row) for row in rows]

    def save_portfolio_plan(self, plan: PortfolioPlan) -> None:
        warnings = " | ".join(plan.warnings)
        with self._connect() as connection:
            connection.execute(
                """
                INSERT INTO portfolio_plan_runs(
                    source_scope,
                    mode_label,
                    capital,
                    investable_capital,
                    reserve_cash,
                    summary,
                    warnings
                )
                VALUES (?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    plan.source_scope,
                    plan.mode_label,
                    plan.capital,
                    plan.investable_capital,
                    plan.reserve_cash,
                    plan.summary,
                    warnings,
                ),
            )
        self.replace_portfolio_targets(
            source_scope=plan.source_scope,
            mode_label=plan.mode_label,
            allocations=[
                {
                    "ticker": allocation.ticker,
                    "asset_name": allocation.asset_name,
                    "decision_text": allocation.decision_text,
                    "target_weight": allocation.target_weight,
                    "target_amount": allocation.target_amount,
                    "estimated_units": allocation.estimated_units,
                    "current_amount": allocation.current_amount,
                    "delta_amount": allocation.delta_amount,
                    "risk_level": allocation.risk_level,
                    "note": allocation.note,
                }
                for allocation in plan.allocations
            ],
        )

    def replace_portfolio_targets(
        self,
        source_scope: str,
        mode_label: str,
        allocations: list[dict[str, object]],
    ) -> None:
        with self._connect() as connection:
            connection.execute("DELETE FROM portfolio_targets")
            for allocation in allocations:
                connection.execute(
                    """
                    INSERT INTO portfolio_targets(
                        source_scope,
                        mode_label,
                        ticker,
                        asset_name,
                        decision_text,
                        target_weight,
                        target_amount,
                        estimated_units,
                        current_amount,
                        delta_amount,
                        risk_level,
                        note
                    )
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        source_scope,
                        mode_label,
                        allocation["ticker"],
                        allocation["asset_name"],
                        allocation.get("decision_text", ""),
                        allocation["target_weight"],
                        allocation["target_amount"],
                        allocation["estimated_units"],
                        allocation["current_amount"],
                        allocation["delta_amount"],
                        allocation["risk_level"],
                        allocation["note"],
                    ),
                )

    def list_portfolio_targets(self, limit: int = 50) -> list[PortfolioTargetRecord]:
        with self._connect() as connection:
            rows = connection.execute(
                """
                SELECT
                    id,
                    source_scope,
                    mode_label,
                    ticker,
                    asset_name,
                    decision_text,
                    target_weight,
                    target_amount,
                    estimated_units,
                    current_amount,
                    delta_amount,
                    risk_level,
                    note,
                    created_at
                FROM portfolio_targets
                ORDER BY id ASC
                LIMIT ?
                """,
                (limit,),
            ).fetchall()
        return [PortfolioTargetRecord(*row) for row in rows]

    def list_portfolio_plan_runs(self, limit: int = 20) -> list[PortfolioPlanRunRecord]:
        with self._connect() as connection:
            rows = connection.execute(
                """
                SELECT
                    id,
                    source_scope,
                    mode_label,
                    capital,
                    investable_capital,
                    reserve_cash,
                    summary,
                    warnings,
                    created_at
                FROM portfolio_plan_runs
                ORDER BY id DESC
                LIMIT ?
                """,
                (limit,),
            ).fetchall()
        return [PortfolioPlanRunRecord(*row) for row in rows]

    def load_latest_portfolio_plan(self) -> StoredPortfolioPlan | None:
        runs = self.list_portfolio_plan_runs(limit=1)
        if not runs:
            return None

        latest_run = runs[0]
        targets = self.list_portfolio_targets(limit=100)
        allocations = tuple(
            PortfolioAllocation(
                asset_name=target.asset_name,
                ticker=target.ticker,
                decision_text=target.decision_text,
                target_weight=target.target_weight,
                target_amount=target.target_amount,
                estimated_units=target.estimated_units,
                current_amount=target.current_amount,
                delta_amount=target.delta_amount,
                risk_level=target.risk_level,
                note=target.note,
            )
            for target in targets
        )
        warnings = tuple(item.strip() for item in latest_run.warnings.split("|") if item.strip())
        return StoredPortfolioPlan(
            source_scope=latest_run.source_scope,
            mode_label=latest_run.mode_label,
            capital=latest_run.capital,
            investable_capital=latest_run.investable_capital,
            reserve_cash=latest_run.reserve_cash,
            summary=latest_run.summary,
            warnings=warnings,
            allocations=allocations,
            created_at=latest_run.created_at,
        )
