from __future__ import annotations

from typing import Any, Dict

from app.backtesting.strategy_factory import build_strategy_from_config


class LlmAgent:
    """Skeleton LLM agent helper.

    Responsibilities:
    - Accept an LLM-produced strategy config (dict) and convert it to an executable Strategy via StrategyFactory
    - Run light validation of configs
    - Produce a natural-language summary from backtest results (simple template for now)
    """

    def parse_strategy(self, config: Dict[str, Any]):
        # perform minimal validation and build strategy
        if not isinstance(config, dict):
            raise ValueError("strategy config must be a dict")

        return build_strategy_from_config(config)

    def summarize_backtest(self, ticker: str, backtest_result: Dict[str, Any]) -> str:
        # backtest_result expected to contain 'metrics' and 'trades' keys
        m = backtest_result.get("metrics", {})
        trades = backtest_result.get("trades", [])
        total_ret = m.get("total_return_pct")
        md = m.get("max_drawdown_pct")
        sharpe = m.get("sharpe")
        lines = [f"Backtest summary for {ticker}:"]
        if total_ret is not None:
            lines.append(f"Total return: {total_ret:.2f}%")
        if md is not None:
            lines.append(f"Max drawdown: {md:.2f}%")
        if sharpe is not None:
            lines.append(f"Sharpe ratio: {sharpe:.2f}")
        lines.append(f"Trades executed: {len(trades)}")
        if trades:
            sample = trades[0]
            lines.append(f"Example trade: entry {sample.get('entry_date')} @ {sample.get('entry_price')}, exit {sample.get('exit_date')} @ {sample.get('exit_price')}")

        lines.append("Suggested next steps: validate with transaction costs, run across a basket, and evaluate robustness.")
        return "\n".join(lines)
