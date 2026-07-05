from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Iterable


class Signal:
    BUY = "BUY"
    SELL = "SELL"
    HOLD = "HOLD"


class Strategy(ABC):
    @abstractmethod
    def generate_signals(self, rows: Iterable[dict]) -> list[dict]:
        """Given an iterable of feature+price rows (ordered by date asc),
        return a list of signal dicts with keys: date, signal
        """
        raise NotImplementedError
