from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime
from statistics import mean, pstdev
from typing import Iterable, List

from app.repositories.market_data_repository import SqlAlchemyMarketDataRepository


@dataclass
class Trade:
    entry_date: str
    exit_date: str | None
    entry_price: float
    exit_price: float | None
    qty: int


@dataclass
class BacktestResult:
    ticker: str
    start_date: str
    end_date: str
    total_return_pct: float
    daily_returns: list[float]
    equity_curve: list[float]
    trades: list[Trade]
    metrics: dict


class BacktestEngine:
    def __init__(self, repository: SqlAlchemyMarketDataRepository):
        self.repository = repository

    def _merge_history_features(self, ticker: str, limit: int | None = None, offset: int = 0):
        # returns list ordered by date asc with keys: date, close, and feature fields
        features = self.repository.get_features_for_ticker(ticker, limit=1000000, offset=0)
        history = self.repository.get_history(ticker)

        # convert to dict by date for fast lookup
        feat_map = {r["date"]: r for r in features}

        rows = []
        for h in history:
            date = h.date
            row = {"date": date, "close": h.close}
            f = feat_map.get(date)
            if f:
                row.update(f)
            rows.append(row)

        # keep only rows that have rsi14 (basic requirement for RSI strategy)
        return rows

    def run(self, ticker: str, strategy, start_date: str | None = None, end_date: str | None = None, initial_cash: float = 10000.0) -> BacktestResult:
        rows = self._merge_history_features(ticker)

        # filter by dates if provided
        if start_date:
            rows = [r for r in rows if r["date"] >= start_date]
        if end_date:
            rows = [r for r in rows if r["date"] <= end_date]

        # strategy generates signals per row (ordered asc)
        signals = strategy.generate_signals(rows)
        sig_map = {s["date"]: s["signal"] for s in signals}

        position = 0  # number of shares held
        cash = float(initial_cash)
        equity_curve = []
        trades: List[Trade] = []
        current_trade: Trade | None = None
        prev_equity = float(initial_cash)
        daily_returns = []

        for i, r in enumerate(rows):
            date = r["date"]
            close = float(r["close"]) if isinstance(r["close"], (int, float)) else float(r["close"]) if hasattr(r["close"], "__float__") else None
            if close is None:
                continue

            signal = sig_map.get(date, "HOLD")

            # all-in logic: buy as many whole shares as possible on BUY, sell all on SELL
            if signal == "BUY" and position == 0:
                buy_qty = int(cash // close) if close > 0 else 0
                if buy_qty > 0:
                    position = buy_qty
                    entry_price = close
                    cash -= buy_qty * close
                    current_trade = Trade(entry_date=date, exit_date=None, entry_price=entry_price, exit_price=None, qty=buy_qty)
            elif signal == "SELL" and position > 0:
                exit_price = close
                cash += position * close
                if current_trade:
                    current_trade.exit_date = date
                    current_trade.exit_price = exit_price
                    # record qty from current position
                    current_trade.qty = position
                    trades.append(current_trade)
                    current_trade = None
                position = 0

            equity = (position * close) + cash
            equity_curve.append(equity)

            if prev_equity is not None:
                dr = (equity - prev_equity) / prev_equity if prev_equity != 0 else 0.0
                daily_returns.append(dr)
            prev_equity = equity

        # close any open trade at last price
        if position > 0 and current_trade and rows:
            last_close = float(rows[-1]["close"])
            current_trade.exit_date = rows[-1]["date"]
            current_trade.exit_price = last_close
            trades.append(current_trade)
            # update cash to reflect closing (so final equity calculation is consistent)
            cash += position * last_close
            position = 0

        total_return_pct = 0.0
        if equity_curve:
            start = equity_curve[0] if equity_curve[0] is not None else initial_cash
            end = equity_curve[-1] if equity_curve[-1] is not None else initial_cash
            if start != 0:
                total_return_pct = ((end - start) / start) * 100

        metrics = {
            "total_return_pct": total_return_pct,
            "max_drawdown": self._max_drawdown(equity_curve),
            "sharpe": self._sharpe(daily_returns),
            "trades": len(trades),
        }

        return BacktestResult(
            ticker=ticker,
            start_date=rows[0]["date"] if rows else "",
            end_date=rows[-1]["date"] if rows else "",
            total_return_pct=total_return_pct,
            daily_returns=daily_returns,
            equity_curve=equity_curve,
            trades=trades,
            metrics=metrics,
        )

    def _max_drawdown(self, equity: Iterable[float]) -> float:
        peak = -float("inf")
        max_dd = 0.0
        for v in equity:
            if v > peak:
                peak = v
            dd = (peak - v) / peak if peak and peak != 0 else 0.0
            if dd > max_dd:
                max_dd = dd
        return max_dd * 100

    def _sharpe(self, returns: Iterable[float]) -> float:
        r = list(returns)
        if not r:
            return 0.0
        avg = mean(r)
        sd = pstdev(r) if len(r) > 1 else 0.0
        if sd == 0:
            return 0.0
        # annualize assuming 252 trading days
        return (avg * 252) / (sd * (252 ** 0.5))
