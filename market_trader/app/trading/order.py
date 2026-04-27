from __future__ import annotations

from dataclasses import dataclass


@dataclass
class Order:
    ticker: str
    side: str
    quantity: float
    price: float
