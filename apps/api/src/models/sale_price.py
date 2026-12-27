"""What a disc sold at on a shop's sale page, once a night — AS4 (MK61-02, #452)."""

import uuid
from datetime import date
from decimal import Decimal

from sqlalchemy import CheckConstraint, Date, ForeignKey, Numeric, Text, UniqueConstraint
from sqlalchemy.dialects.postgresql import UUID
from sqlalchemy.orm import Mapped, mapped_column

from src.models.base import Base, UUIDPrimaryKeyMixin


class SalePrice(Base, UUIDPrimaryKeyMixin):
    """One sale address's price on one night, the first the sale check read that day (UTC).

    Every card with a believable price is kept, whether or not it is a deal: a shop's
    full-price cards are how the app will one day have seen the higher price itself. Rows are
    kept 28 days (``services/scraping/sale_prices.py``).
    """

    __tablename__ = "sale_prices"
    __table_args__ = (
        UniqueConstraint("retailer_id", "address", "seen_on", name="uq_sale_price_night"),
        CheckConstraint("same_price_since <= seen_on", name="ck_sale_price_since"),
    )

    #: ``CASCADE``: a shop's prices mean nothing without the shop, and shops are only ever
    #: soft-deleted by the app.
    retailer_id: Mapped[uuid.UUID] = mapped_column(
        UUID(as_uuid=True), ForeignKey("retailers.id", ondelete="CASCADE"), nullable=False
    )
    #: The disc's own page, in one form whichever page linked to it (``sale_address``).
    address: Mapped[str] = mapped_column(Text, nullable=False)
    seen_on: Mapped[date] = mapped_column(Date, nullable=False)
    price: Mapped[Decimal] = mapped_column(Numeric(8, 2), nullable=False)
    #: The first night of the unbroken run at this price, carried from the row before it, so
    #: "at this price since" outlives the 28 days a row is kept.
    same_price_since: Mapped[date] = mapped_column(Date, nullable=False)
    #: The listing's own multibuy that night ("3 for £45"), or null when it names none.
    offer: Mapped[str | None] = mapped_column(Text, nullable=True)

    def __repr__(self) -> str:  # pragma: no cover - debugging aid
        return f"<SalePrice {self.address} {self.seen_on} {self.price}>"
