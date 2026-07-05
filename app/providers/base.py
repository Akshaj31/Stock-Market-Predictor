from __future__ import annotations

from abc import ABC, abstractmethod
from typing import Any


class MarketDataProvider(ABC):
    @abstractmethod
    def get_quote(self, ticker: str) -> dict[str, Any]:
        raise NotImplementedError

    @abstractmethod
    def get_history(self, ticker: str, period: str) -> list[dict[str, Any]]:
        raise NotImplementedError

    @abstractmethod
    def get_fundamentals(self, ticker: str) -> dict[str, Any]:
        raise NotImplementedError
