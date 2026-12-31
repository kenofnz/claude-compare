"""Products, variants and date-effective price lists with quantity breaks."""

from dataclasses import dataclass
from typing import Optional
from datetime import date

from .errors import DuplicateError, NotFoundError, PriceNotFoundError, ValidationError
from .serial import from_plain, to_plain

TAX_CLASSES = ("standard", "reduced", "zero")
DEFAULT_PRICE_LIST = "retail"
UNITS = ("each", "pack")


@dataclass
class Product:
    sku: str
    name: str
    tax_class: str = "standard"
    unit: str = "each"
    quantity_step: int = 1
    weight_grams: int = 0
    volume_cm3: int = 0
    standard_cost: int = 0
    parent_sku: Optional[str] = None
    discountable: bool = True
    active: bool = True
    pack_size: Optional[int] = None

    @classmethod
    def from_dict(cls, data):
        return from_plain(cls, data)


@dataclass
class PriceEntry:
    sku: str
    min_qty: int
    unit_price: int
    valid_from: date
    valid_to: Optional[date] = None
    unit: str = "each"

    def effective_on(self, day):
        """True when ``day`` lies in the entry's inclusive validity range."""
        if day < self.valid_from:
            return False
        return self.valid_to is None or day <= self.valid_to

    @classmethod
    def from_dict(cls, data):
        return from_plain(cls, data, dates=("valid_from", "valid_to"))


def _is_count(value, minimum):
    return (
        isinstance(value, int) and not isinstance(value, bool) and value >= minimum
    )


class Catalog:
    """Product master data and price lists."""

    def __init__(self):
        self.products = {}
        self.price_lists = {DEFAULT_PRICE_LIST: []}

    def add_product(self, product):
        if not product.sku:
            raise ValidationError("product needs a SKU")
        if product.sku in self.products:
            raise DuplicateError("product %s already exists" % product.sku)
        if product.tax_class not in TAX_CLASSES:
            raise ValidationError("unknown tax class %s" % product.tax_class)
        if not _is_count(product.quantity_step, 1):
            raise ValidationError("quantity step must be at least 1")
        for name in ("weight_grams", "volume_cm3", "standard_cost"):
            if not _is_count(getattr(product, name), 0):
                raise ValidationError("%s must not be negative" % name)
        if product.pack_size is not None:
            if not _is_count(product.pack_size, 2):
                raise ValidationError("pack size must be at least 2")
            if product.pack_size % product.quantity_step != 0:
                raise ValidationError(
                    "pack size must be a multiple of the quantity step"
                )
        if product.parent_sku is not None:
            parent = self.get(product.parent_sku)
            if parent.parent_sku is not None:
                raise ValidationError("a variant cannot be the parent of a variant")
        self.products[product.sku] = product
        return product

    def get(self, sku):
        try:
            return self.products[sku]
        except KeyError:
            raise NotFoundError("unknown product %s" % sku)

    def deactivate(self, sku):
        self.get(sku).active = False

    def check_quantity(self, sku, qty, unit="each"):
        """Validate an order quantity in singles or packs; return the product."""
        product = self.get(sku)
        if unit not in UNITS:
            raise ValidationError("unknown unit %s" % (unit,))
        if not product.active:
            raise ValidationError("product %s is inactive" % sku)
        if not _is_count(qty, 1):
            raise ValidationError("quantity must be a positive integer")
        if unit == "pack":
            if product.pack_size is None:
                raise ValidationError("product %s is not sold in packs" % sku)
            return product
        if qty % product.quantity_step != 0:
            raise ValidationError(
                "quantity of %s must be a multiple of %d"
                % (sku, product.quantity_step)
            )
        return product

    def add_price(self, list_code, entry):
        product = self.get(entry.sku)
        if entry.unit not in UNITS:
            raise ValidationError("unknown unit %s" % (entry.unit,))
        if entry.unit == "pack" and product.pack_size is None:
            raise ValidationError("product %s is not sold in packs" % entry.sku)
        if not _is_count(entry.min_qty, 1):
            raise ValidationError("minimum quantity must be at least 1")
        if not _is_count(entry.unit_price, 0):
            raise ValidationError("unit price must not be negative")
        if entry.valid_to is not None and entry.valid_to < entry.valid_from:
            raise ValidationError("price validity ends before it starts")
        self.price_lists.setdefault(list_code, []).append(entry)
        return entry

    def _best_entry(self, list_code, sku, qty, on_date, unit="each"):
        best = None
        best_key = None
        for index, entry in enumerate(self.price_lists.get(list_code, [])):
            if entry.sku != sku or entry.min_qty > qty or entry.unit != unit:
                continue
            if not entry.effective_on(on_date):
                continue
            key = (entry.min_qty, entry.valid_from, index)
            if best_key is None or key > best_key:
                best, best_key = entry, key
        return best

    def unit_price(
        self, sku, qty, on_date, list_code=DEFAULT_PRICE_LIST, unit="each"
    ):
        """Price of one single or one pack for ``qty`` of them on ``on_date``.

        Singles: looks in the given list for the SKU, then its parent, then
        repeats both lookups in the default list. Packs: a pack price of the
        SKU itself in the given list, then in the default list; failing
        that, the single price for the same number of singles times the
        pack size.
        """
        product = self.get(sku)
        lists = [list_code]
        if list_code != DEFAULT_PRICE_LIST:
            lists.append(DEFAULT_PRICE_LIST)
        if unit == "pack":
            for code in lists:
                entry = self._best_entry(code, sku, qty, on_date, "pack")
                if entry is not None:
                    return entry.unit_price
            single = self.unit_price(sku, qty * product.pack_size, on_date, list_code)
            return single * product.pack_size
        skus = [sku]
        if product.parent_sku is not None:
            skus.append(product.parent_sku)
        for code in lists:
            for candidate in skus:
                entry = self._best_entry(code, candidate, qty, on_date)
                if entry is not None:
                    return entry.unit_price
        raise PriceNotFoundError(
            "no price for %d x %s on %s" % (qty, sku, on_date.isoformat())
        )

    def to_dict(self):
        return {
            "products": [to_plain(product) for product in self.products.values()],
            "price_lists": {
                code: [to_plain(entry) for entry in entries]
                for code, entries in self.price_lists.items()
            },
        }

    @classmethod
    def from_dict(cls, data):
        catalog = cls()
        for item in data["products"]:
            product = Product.from_dict(item)
            catalog.products[product.sku] = product
        catalog.price_lists = {
            code: [PriceEntry.from_dict(item) for item in entries]
            for code, entries in data["price_lists"].items()
        }
        catalog.price_lists.setdefault(DEFAULT_PRICE_LIST, [])
        return catalog
