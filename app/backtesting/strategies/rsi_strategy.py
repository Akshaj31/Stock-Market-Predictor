from __future__ import annotations

from app.backtesting.strategy import Strategy, Signal


class RsiStrategy(Strategy):
    def __init__(self, buy_threshold: float = 30.0, sell_threshold: float = 70.0):
        self.buy_threshold = buy_threshold
        self.sell_threshold = sell_threshold

    def generate_signals(self, rows):
        # rows: iterable of dicts with at least 'date' and 'rsi14'
        signals = []
        for r in rows:
            date = r["date"]
            rsi = r.get("rsi14")
            if rsi is None:
                signals.append({"date": date, "signal": Signal.HOLD})
                continue

            try:
                val = float(rsi)
            except Exception:
                signals.append({"date": date, "signal": Signal.HOLD})
                continue

            if val < self.buy_threshold:
                signals.append({"date": date, "signal": Signal.BUY})
            elif val > self.sell_threshold:
                signals.append({"date": date, "signal": Signal.SELL})
            else:
                signals.append({"date": date, "signal": Signal.HOLD})

        return signals
