"""Line pricing: price breaks, tier discount, promotions, margin floor."""

from dataclasses import dataclass, field
from datetime import date
from typing import Optional

from .customers import tier_discount_bps
from .errors import DuplicateError, NotFoundError, PromoError, ValidationError
from .money import allocate, apply_bps
from .serial import from_plain, to_plain

PROMO_KINDS = ("percent", "fixed")


@dataclass
class Promo:
    code: str
    kind: str
    value: int
    valid_from: date
    valid_to: Optional[date] = None
    min_subtotal: int = 0
    max_discount: Optional[int] = None
    stackable: bool = False
    skus: list = field(default_factory=list)
    usage_limit: Optional[int] = None
    used: int = 0

    def valid_on(self, day):
        if day < self.valid_from:
            return False
        return self.valid_to is None or day <= self.valid_to

    @classmethod
    def from_dict(cls, data):
        return from_plain(cls, data, dates=("valid_from", "valid_to"))


@dataclass
class Contract:
    id: str
    customer_id: str
    sku: str
    unit_price: int
    valid_from: date
    valid_to: Optional[date] = None
    min_qty: int = 1
    max_qty: Optional[int] = None
    consumed: int = 0

    def effective_on(self, day):
        if day < self.valid_from:
            return False
        return self.valid_to is None or day <= self.valid_to

    @property
    def remaining(self):
        """Quantity still available, or None for a contract without a cap."""
        if self.max_qty is None:
            return None
        return max(0, self.max_qty - self.consumed)

    @classmethod
    def from_dict(cls, data):
        return from_plain(cls, data, dates=("valid_from", "valid_to"))


@dataclass
class PricedLine:
    line_no: int
    sku: str
    qty: int
    unit_price: int
    gross: int
    tier_discount: int
    promo_discount: int
    net: int
    tax_class: str
    floor_applied: bool = False
    contract_id: Optional[str] = None

    @classmethod
    def from_dict(cls, data):
        return from_plain(cls, data)


@dataclass
class PricedDocument:
    lines: list
    promo_codes: list
    price_date: date

    @property
    def subtotal(self):
        return sum(line.net for line in self.lines)


class PromoBook:
    """Promotion codes by code."""

    def __init__(self):
        self.promos = {}

    def add(self, promo):
        if not promo.code:
            raise ValidationError("promo needs a code")
        if promo.code in self.promos:
            raise DuplicateError("promo %s already exists" % promo.code)
        if promo.kind not in PROMO_KINDS:
            raise ValidationError("unknown promo kind %s" % promo.kind)
        if promo.value < 1 or (promo.kind == "percent" and promo.value > 10000):
            raise ValidationError("promo value out of range")
        if promo.min_subtotal < 0:
            raise ValidationError("minimum subtotal must not be negative")
        if promo.max_discount is not None and promo.max_discount < 1:
            raise ValidationError("maximum discount must be positive")
        if promo.usage_limit is not None and promo.usage_limit < 1:
            raise ValidationError("usage limit must be positive")
        if promo.valid_to is not None and promo.valid_to < promo.valid_from:
            raise ValidationError("promo validity ends before it starts")
        self.promos[promo.code] = promo
        return promo

    def get(self, code):
        try:
            return self.promos[code]
        except KeyError:
            raise NotFoundError("unknown promo %s" % code)

    def to_list(self):
        return [to_plain(promo) for promo in self.promos.values()]

    @classmethod
    def from_list(cls, items):
        book = cls()
        for item in items:
            promo = Promo.from_dict(item)
            book.promos[promo.code] = promo
        return book


def resolve_promos(book, codes, on_date):
    """Validate promo codes and return the promos in application order."""
    codes = list(codes)
    if len(set(codes)) != len(codes):
        raise PromoError("a promo code may be given only once")
    promos = []
    for code in codes:
        try:
            promo = book.get(code)
        except NotFoundError:
            raise PromoError("unknown promo %s" % code)
        if not promo.valid_on(on_date):
            raise PromoError("promo %s is not valid on this date" % code)
        if promo.usage_limit is not None and promo.used >= promo.usage_limit:
            raise PromoError("promo %s has been used up" % code)
        promos.append(promo)
    if len(promos) > 1 and not all(promo.stackable for promo in promos):
        raise PromoError("a non-stackable promo cannot be combined")
    return sorted(
        promos, key=lambda promo: (0 if promo.kind == "percent" else 1, promo.code)
    )


def promo_amount(promo, remaining):
    """Discount a promo grants on ``remaining`` eligible cents."""
    if promo.kind == "percent":
        amount = apply_bps(remaining, promo.value)
    else:
        amount = promo.value
    if promo.max_discount is not None:
        amount = min(amount, promo.max_discount)
    return min(amount, remaining)


def _apply_promos(store, lines, promos):
    discountable = [
        line
        for line in lines
        if store.catalog.get(line.sku).discountable and line.contract_id is None
    ]
    cap_room = apply_bps(
        sum(line.net for line in discountable), store.config.promo_cap_bps
    )
    for promo in promos:
        eligible = [
            line for line in discountable if not promo.skus or line.sku in promo.skus
        ]
        if not eligible:
            raise PromoError("promo %s applies to no line" % promo.code)
        base = sum(line.gross - line.tier_discount for line in eligible)
        if base < promo.min_subtotal:
            raise PromoError("promo %s needs a larger order" % promo.code)
        remaining = [line.net for line in eligible]
        amount = min(promo_amount(promo, sum(remaining)), cap_room)
        for line, share in zip(eligible, allocate(amount, remaining)):
            line.promo_discount += share
            line.net -= share
        cap_room -= amount


def _apply_margin_floor(store, lines):
    for line in lines:
        product = store.catalog.get(line.sku)
        cost = store.inventory.fifo_cost(line.sku, line.qty, product.standard_cost)
        floor = cost + apply_bps(cost, store.config.min_margin_bps)
        target = min(line.gross, floor)
        if line.net >= target:
            continue
        shortfall = target - line.net
        from_promo = min(line.promo_discount, shortfall)
        line.promo_discount -= from_promo
        line.tier_discount -= shortfall - from_promo
        line.net = target
        line.floor_applied = True


def _is_count(value, minimum):
    return (
        isinstance(value, int) and not isinstance(value, bool) and value >= minimum
    )


def add_contract(
    store, customer_id, sku, unit_price, valid_from, valid_to=None, min_qty=1,
    max_qty=None,
):
    """Agree a price for one customer and product; return the contract id."""
    store.customers.get(customer_id)
    store.catalog.get(sku)
    if not _is_count(unit_price, 0):
        raise ValidationError("contract price must not be negative")
    if not _is_count(min_qty, 1):
        raise ValidationError("minimum quantity must be at least 1")
    if max_qty is not None and not _is_count(max_qty, min_qty):
        raise ValidationError("contract quantity is below its minimum quantity")
    if valid_to is not None and valid_to < valid_from:
        raise ValidationError("contract validity ends before it starts")
    contract = Contract(
        id=store.next_number("CT"),
        customer_id=customer_id,
        sku=sku,
        unit_price=unit_price,
        valid_from=valid_from,
        valid_to=valid_to,
        min_qty=min_qty,
        max_qty=max_qty,
    )
    store.contracts[contract.id] = contract
    store.log("contract.added", contract.id, customer=customer_id, sku=sku)
    return contract.id


def get_contract(store, contract_id):
    try:
        return store.contracts[contract_id]
    except KeyError:
        raise NotFoundError("unknown contract %s" % contract_id)


def contract_usage(store, contract_id):
    """Quantity ordered under a contract and what is left of its cap."""
    contract = get_contract(store, contract_id)
    return {"consumed": contract.consumed, "remaining": contract.remaining}


def find_contract(store, customer, product, qty, on_date, taken):
    """Best contract for a line, or None.

    ``taken`` maps contract ids to the quantity earlier lines of the same
    document already draw from them. The product's own contracts are tried
    before its parent's.
    """
    skus = [product.sku]
    if product.parent_sku is not None:
        skus.append(product.parent_sku)
    for sku in skus:
        best = None
        best_key = None
        for index, contract in enumerate(store.contracts.values()):
            if contract.customer_id != customer.id or contract.sku != sku:
                continue
            if contract.min_qty > qty or not contract.effective_on(on_date):
                continue
            if contract.max_qty is not None:
                if contract.remaining - taken.get(contract.id, 0) < qty:
                    continue
            key = (contract.min_qty, contract.valid_from, index)
            if best_key is None or key > best_key:
                best, best_key = contract, key
        if best is not None:
            return best
    return None


def price_lines(store, customer, items, promo_codes=(), on_date=None):
    """Price ``items`` (a list of ``(sku, qty)``) for a customer.

    Applies quantity-break list prices, the tier discount, promotions and
    finally the minimum margin floor.
    """
    if on_date is None:
        on_date = store.today
    items = list(items)
    if not items:
        raise ValidationError("a document needs at least one line")
    tier_bps = tier_discount_bps(customer)
    lines = []
    taken = {}
    for line_no, (sku, qty) in enumerate(items, start=1):
        product = store.catalog.check_quantity(sku, qty)
        contract = find_contract(store, customer, product, qty, on_date, taken)
        if contract is not None:
            taken[contract.id] = taken.get(contract.id, 0) + qty
            unit_price = contract.unit_price
        else:
            unit_price = store.catalog.unit_price(
                sku, qty, on_date, customer.price_list
            )
        gross = unit_price * qty
        tier = 0
        if product.discountable and contract is None:
            tier = apply_bps(gross, tier_bps)
        lines.append(
            PricedLine(
                line_no=line_no,
                sku=sku,
                qty=qty,
                unit_price=unit_price,
                gross=gross,
                tier_discount=tier,
                promo_discount=0,
                net=gross - tier,
                tax_class=product.tax_class,
                contract_id=contract.id if contract is not None else None,
            )
        )
    promos = resolve_promos(store.promos, promo_codes, on_date)
    _apply_promos(store, lines, promos)
    _apply_margin_floor(store, lines)
    return PricedDocument(
        lines=lines, promo_codes=[promo.code for promo in promos], price_date=on_date
    )
