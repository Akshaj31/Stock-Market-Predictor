from __future__ import annotations

from typing import Any, Dict

from app.backtesting.strategy import Strategy
from app.backtesting.strategies.rsi_strategy import RsiStrategy
from app.backtesting.strategies.sma_crossover import SmaCrossoverStrategy


def build_strategy_from_config(config: Dict[str, Any]) -> Strategy:
    stype = config.get("type", "").lower()
    params = config.get("params", {}) or {}

    if stype == "rsi":
        return RsiStrategy(
            buy_threshold=float(params.get("buy_threshold", 30.0)),
            sell_threshold=float(params.get("sell_threshold", 70.0)),
        )
    if stype in ("sma", "sma_crossover", "sma-cross"):
        return SmaCrossoverStrategy(
            short_window=int(params.get("short_window", 10)),
            long_window=int(params.get("long_window", 50)),
        )

    raise ValueError(f"Unknown strategy type: {config.get('type')}")
