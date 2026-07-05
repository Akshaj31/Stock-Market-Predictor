from __future__ import annotations

from app.backtesting.strategy import Strategy, Signal


class SmaCrossoverStrategy(Strategy):
    def __init__(self, short_window: int = 10, long_window: int = 50):
        self.short_window = short_window
        self.long_window = long_window

    def _short_key(self) -> str:
        return f"sma{self.short_window}"

    def _long_key(self) -> str:
        return f"sma{self.long_window}"

    def generate_signals(self, rows):
        signals = []
        sk = self._short_key()
        lk = self._long_key()
        prev_short = None
        prev_long = None

        for r in rows:
            date = r["date"]
            short = r.get(sk)
            long = r.get(lk)

            # require both moving averages
            if short is None or long is None:
                signals.append({"date": date, "signal": Signal.HOLD})
                prev_short, prev_long = short, long
                continue

            # On cross from below -> buy, cross from above -> sell
            signal = Signal.HOLD
            if prev_short is not None and prev_long is not None:
                if prev_short <= prev_long and short > long:
                    signal = Signal.BUY
                elif prev_short >= prev_long and short < long:
                    signal = Signal.SELL

            signals.append({"date": date, "signal": signal})
            prev_short, prev_long = short, long

        return signals
