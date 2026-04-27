from __future__ import annotations

from market_trader.app.agents.market_scan_agent import MarketScanRow, sort_scan_results


def test_sort_scan_results_prioritizes_buy_then_hold():
    rows = [
        MarketScanRow("Газпром", "GAZP.ME", "AVOID", "Не покупать", 42, "Высокий", "Сигнал слабый.", "Сбалансированный"),
        MarketScanRow("Сбербанк", "SBER.ME", "BUY", "Можно купить", 73, "Средний", "Цена растет.", "Сбалансированный"),
        MarketScanRow("Золото", "GC=F", "HOLD", "Лучше подождать", 51, "Средний", "Нет ясного направления.", "Сбалансированный"),
    ]

    result = sort_scan_results(rows)

    assert [row.decision_code for row in result] == ["BUY", "HOLD", "AVOID"]
