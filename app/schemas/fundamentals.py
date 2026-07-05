from decimal import Decimal

from pydantic import BaseModel, Field


class CompanyFundamentalRead(BaseModel):
    id: int
    ticker: str
    as_of_date: str
    pe_ratio: Decimal | None = None
    pb_ratio: Decimal | None = None
    dividend_yield: Decimal | None = None
    roe: Decimal | None = None
    roa: Decimal | None = None
    debt_to_equity: Decimal | None = None
    current_ratio: Decimal | None = None
    quick_ratio: Decimal | None = None
    profit_margin: Decimal | None = None
    gross_margin: Decimal | None = None
    revenue_per_share: Decimal | None = None
    book_value_per_share: Decimal | None = None
    earnings_per_share: Decimal | None = None
    forward_eps: Decimal | None = None
    peg_ratio: Decimal | None = None
    beta: Decimal | None = None

    model_config = {"extra": "forbid"}
