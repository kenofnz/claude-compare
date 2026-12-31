"""Command-line front end over a store file."""

import argparse
import os
import sys
from datetime import date

from . import inventory, invoicing, orders, pricing, quotes, reports, returns
from .catalog import DEFAULT_PRICE_LIST, PriceEntry, Product
from .config import Clock, Config
from .customers import Customer
from .errors import ValidationError, WorkshopError
from .inventory import Warehouse
from .money import format_money, parse_money
from .pricing import Promo
from .store import Store
from .tax import Region


def _date(text):
    try:
        return date.fromisoformat(text)
    except ValueError:
        raise argparse.ArgumentTypeError("not a date (YYYY-MM-DD): %s" % text)


def _pairs(values, what):
    """Parse ``KEY=INTEGER`` arguments into an ordered list of pairs."""
    pairs = []
    for value in values:
        key, separator, number = value.partition("=")
        if not separator or not key:
            raise ValidationError("%s must look like KEY=NUMBER: %s" % (what, value))
        try:
            pairs.append((key, int(number)))
        except ValueError:
            raise ValidationError("%s must look like KEY=NUMBER: %s" % (what, value))
    return pairs


def _line_quantities(values):
    quantities = {}
    for key, qty in _pairs(values, "line quantity"):
        try:
            quantities[int(key)] = qty
        except ValueError:
            raise ValidationError("line number must be an integer: %s" % key)
    return quantities


def _money(store, cents):
    return format_money(cents, store.config.currency)


def cmd_init(store, args, out):
    out.write("initialised store with currency %s\n" % store.config.currency)


def cmd_add_warehouse(store, args, out):
    store.inventory.add_warehouse(Warehouse(code=args.code, priority=args.priority))
    out.write("warehouse %s added\n" % args.code)


def cmd_add_region(store, args, out):
    rates = dict(_pairs(args.rate, "rate"))
    store.tax.add(
        Region(
            code=args.code,
            rates=rates,
            prices_include_tax=args.inclusive,
            rounding=args.rounding,
            shipping_class=args.shipping_class,
        )
    )
    out.write("region %s added\n" % args.code)


def cmd_add_product(store, args, out):
    store.catalog.add_product(
        Product(
            sku=args.sku,
            name=args.name,
            tax_class=args.tax_class,
            quantity_step=args.step,
            weight_grams=args.weight,
            volume_cm3=args.volume,
            standard_cost=parse_money(args.cost),
            parent_sku=args.parent,
            discountable=not args.no_discount,
        )
    )
    out.write("product %s added\n" % args.sku)


def cmd_set_price(store, args, out):
    entry = PriceEntry(
        sku=args.sku,
        min_qty=args.min_qty,
        unit_price=parse_money(args.price),
        valid_from=args.valid_from or store.today,
        valid_to=args.valid_to,
    )
    store.catalog.add_price(args.list, entry)
    out.write(
        "price %s for %s from quantity %d\n"
        % (_money(store, entry.unit_price), args.sku, entry.min_qty)
    )


def cmd_add_customer(store, args, out):
    store.customers.add(
        Customer(
            id=args.id,
            name=args.name,
            tier=args.tier,
            region=args.region,
            price_list=args.price_list,
            credit_limit=parse_money(args.credit_limit),
            terms_days=args.terms,
        )
    )
    out.write("customer %s added\n" % args.id)


def cmd_add_promo(store, args, out):
    value = args.value if args.kind == "percent" else parse_money(str(args.value))
    store.promos.add(
        Promo(
            code=args.code,
            kind=args.kind,
            value=value,
            valid_from=args.valid_from or store.today,
            valid_to=args.valid_to,
            stackable=args.stackable,
        )
    )
    out.write("promo %s added\n" % args.code)


def cmd_add_contract(store, args, out):
    price = parse_money(args.price)
    contract_id = pricing.add_contract(
        store,
        args.customer,
        args.sku,
        price,
        args.valid_from or store.today,
        valid_to=args.valid_to,
        min_qty=args.min_qty,
        max_qty=args.max_qty,
    )
    out.write(
        "contract %s for %s %s at %s\n"
        % (contract_id, args.customer, args.sku, _money(store, price))
    )


def cmd_receive(store, args, out):
    cost = parse_money(args.cost) if args.cost is not None else None
    lot = inventory.receive_stock(store, args.sku, args.warehouse, args.qty, cost)
    out.write("received %d x %s into %s as %s\n" % (lot.qty, lot.sku, lot.warehouse, lot.id))


def cmd_quote(store, args, out):
    quote = quotes.create_quote(
        store,
        args.customer,
        _pairs(args.items, "item"),
        promo_codes=args.promo,
        hold_stock=args.hold,
        shipping_method="express" if args.express else "standard",
    )
    totals = quotes.quote_totals(store, quote.id)
    out.write(
        "quote %s valid until %s total %s\n"
        % (quote.id, quote.current.valid_until.isoformat(), _money(store, totals["total"]))
    )


def cmd_quote_send(store, args, out):
    quote = quotes.send_quote(store, args.quote)
    out.write("quote %s %s\n" % (quote.id, quote.status))


def cmd_quote_accept(store, args, out):
    quote = quotes.accept_quote(store, args.quote)
    out.write("quote %s %s\n" % (quote.id, quote.status))


def _describe_order(store, order, out):
    out.write(
        "order %s %s total %s\n" % (order.id, order.status, _money(store, order.total))
    )


def cmd_quote_convert(store, args, out):
    _describe_order(store, quotes.convert_quote(store, args.quote), out)


def cmd_order(store, args, out):
    order = orders.place_order(
        store,
        args.customer,
        _pairs(args.items, "item"),
        promo_codes=args.promo,
        shipping_method="express" if args.express else "standard",
    )
    _describe_order(store, order, out)


def cmd_ship(store, args, out):
    if args.warehouse is not None:
        shipments = [
            orders.ship(store, args.order, args.warehouse, _line_quantities(args.lines))
        ]
    elif args.lines:
        raise ValidationError("line quantities need --warehouse")
    else:
        shipments = orders.ship_available(store, args.order)
    if not shipments:
        raise ValidationError("order %s has nothing reserved to ship" % args.order)
    for shipment in shipments:
        invoice = invoicing.invoice_shipment(store, shipment.id)
        out.write(
            "shipment %s from %s: %d units in %d parcels, invoice %s total %s\n"
            % (
                shipment.id,
                shipment.warehouse,
                sum(line.qty for line in shipment.lines),
                shipment.parcels,
                invoice.number,
                _money(store, invoice.total),
            )
        )


def cmd_cancel(store, args, out):
    order = orders.cancel(store, args.order)
    out.write("order %s %s\n" % (order.id, order.status))


def cmd_pay(store, args, out):
    payment = invoicing.record_payment(store, args.customer, parse_money(args.amount))
    for number, amount in payment.allocations:
        out.write("%s paid %s\n" % (number, _money(store, amount)))
    if payment.to_credit:
        out.write("account credit %s\n" % _money(store, payment.to_credit))


def cmd_return(store, args, out):
    record = returns.create_return(
        store,
        args.invoice,
        _line_quantities(args.lines),
        reason=args.reason,
        condition=args.condition,
    )
    out.write(
        "return %s refund %s fee %s credit note %s\n"
        % (
            record.id,
            _money(store, record.refund_total),
            _money(store, record.fee),
            record.credit_note_number,
        )
    )


def cmd_tick(store, args, out):
    expired_quotes = quotes.expire_quotes(store)
    expired_holds = inventory.expire_reservations(store)
    out.write(
        "expired %d quotes and %d reservations\n"
        % (len(expired_quotes), len(expired_holds))
    )


def cmd_report(store, args, out):
    if args.name == "aging":
        for row in reports.aged_receivables(store):
            out.write(
                "%s %s\n"
                % (
                    row["customer"],
                    " ".join(
                        "%s=%s" % (bucket, _money(store, row[bucket]))
                        for bucket in reports.AGING_BUCKETS + ("total",)
                    ),
                )
            )
    elif args.name == "stock":
        valuation = reports.stock_valuation(store)
        for row in valuation["rows"]:
            out.write(
                "%s %s qty=%d value=%s\n"
                % (row["sku"], row["warehouse"], row["qty"], _money(store, row["value"]))
            )
        out.write("total %s\n" % _money(store, valuation["total"]))
    elif args.name == "contracts":
        for row in reports.contract_report(store):
            remaining = row["remaining"]
            out.write(
                "%s %s %s price=%s consumed=%d remaining=%s billed=%s\n"
                % (
                    row["contract"],
                    row["customer"],
                    row["sku"],
                    _money(store, row["unit_price"]),
                    row["consumed"],
                    "unlimited" if remaining is None else remaining,
                    _money(store, row["billed"]),
                )
            )
    else:
        for row in reports.sales_by_period(store):
            out.write(
                "%s net_sales=%s tax=%s cogs=%s margin=%s\n"
                % (
                    row["period"],
                    _money(store, row["net_sales"]),
                    _money(store, row["tax"]),
                    _money(store, row["cogs"]),
                    _money(store, row["margin"]),
                )
            )


def cmd_audit(store, args, out):
    for event in store.audit.events(ref=args.ref):
        out.write(
            "%d %s %s %s\n" % (event.seq, event.on.isoformat(), event.kind, event.ref)
        )


READ_ONLY = (cmd_report, cmd_audit)


def build_parser():
    parser = argparse.ArgumentParser(prog="workshop", description=__doc__)
    parser.add_argument("--store", required=True, help="path of the store file")
    parser.add_argument("--today", required=True, type=_date, help="current date")
    commands = parser.add_subparsers(dest="command", required=True)

    def command(name, handler):
        sub = commands.add_parser(name)
        sub.set_defaults(handler=handler)
        return sub

    sub = command("init", cmd_init)
    sub.add_argument("--currency", default="USD")

    sub = command("add-warehouse", cmd_add_warehouse)
    sub.add_argument("code")
    sub.add_argument("--priority", type=int, default=1)

    sub = command("add-region", cmd_add_region)
    sub.add_argument("code")
    sub.add_argument("--rate", action="append", default=[], metavar="CLASS=BPS")
    sub.add_argument("--inclusive", action="store_true")
    sub.add_argument("--rounding", default="line")
    sub.add_argument("--shipping-class", default="standard")

    sub = command("add-product", cmd_add_product)
    sub.add_argument("sku")
    sub.add_argument("name")
    sub.add_argument("--cost", default="0")
    sub.add_argument("--weight", type=int, default=0)
    sub.add_argument("--volume", type=int, default=0)
    sub.add_argument("--tax-class", default="standard")
    sub.add_argument("--step", type=int, default=1)
    sub.add_argument("--parent")
    sub.add_argument("--no-discount", action="store_true")

    sub = command("set-price", cmd_set_price)
    sub.add_argument("sku")
    sub.add_argument("price")
    sub.add_argument("--list", default=DEFAULT_PRICE_LIST)
    sub.add_argument("--min-qty", type=int, default=1)
    sub.add_argument("--from", dest="valid_from", type=_date)
    sub.add_argument("--to", dest="valid_to", type=_date)

    sub = command("add-customer", cmd_add_customer)
    sub.add_argument("id")
    sub.add_argument("name")
    sub.add_argument("--tier", default="standard")
    sub.add_argument("--region", default="DOM")
    sub.add_argument("--price-list", default=DEFAULT_PRICE_LIST)
    sub.add_argument("--credit-limit", default="0")
    sub.add_argument("--terms", type=int, default=30)

    sub = command("add-promo", cmd_add_promo)
    sub.add_argument("code")
    sub.add_argument("kind", choices=("percent", "fixed"))
    sub.add_argument("value", type=int)
    sub.add_argument("--from", dest="valid_from", type=_date)
    sub.add_argument("--to", dest="valid_to", type=_date)
    sub.add_argument("--stackable", action="store_true")

    sub = command("add-contract", cmd_add_contract)
    sub.add_argument("customer")
    sub.add_argument("sku")
    sub.add_argument("price")
    sub.add_argument("--from", dest="valid_from", type=_date)
    sub.add_argument("--to", dest="valid_to", type=_date)
    sub.add_argument("--min-qty", type=int, default=1)
    sub.add_argument("--max-qty", type=int)

    sub = command("receive", cmd_receive)
    sub.add_argument("sku")
    sub.add_argument("warehouse")
    sub.add_argument("qty", type=int)
    sub.add_argument("--cost")

    for name, handler in (("quote", cmd_quote), ("order", cmd_order)):
        sub = command(name, handler)
        sub.add_argument("customer")
        sub.add_argument("items", nargs="+", metavar="SKU=QTY")
        sub.add_argument("--promo", action="append", default=[])
        sub.add_argument("--express", action="store_true")
        if name == "quote":
            sub.add_argument("--hold", action="store_true")

    for name, handler in (
        ("quote-send", cmd_quote_send),
        ("quote-accept", cmd_quote_accept),
        ("quote-convert", cmd_quote_convert),
    ):
        command(name, handler).add_argument("quote")

    sub = command("ship", cmd_ship)
    sub.add_argument("order")
    sub.add_argument("lines", nargs="*", metavar="LINE=QTY")
    sub.add_argument("--warehouse")

    command("cancel", cmd_cancel).add_argument("order")

    sub = command("pay", cmd_pay)
    sub.add_argument("customer")
    sub.add_argument("amount")

    sub = command("return", cmd_return)
    sub.add_argument("invoice")
    sub.add_argument("lines", nargs="+", metavar="LINE=QTY")
    sub.add_argument("--reason", default="unwanted")
    sub.add_argument("--condition", default="resalable")

    command("tick", cmd_tick)

    sub = command("report", cmd_report)
    sub.add_argument("name", choices=("aging", "stock", "sales", "contracts"))

    command("audit", cmd_audit).add_argument("--ref")
    return parser


def main(argv=None, out=None, err=None):
    """Run one command; return 0 on success and 2 on a business error."""
    out = out if out is not None else sys.stdout
    err = err if err is not None else sys.stderr
    args = build_parser().parse_args(argv)
    clock = Clock(args.today)
    try:
        if args.handler is cmd_init:
            if os.path.exists(args.store):
                raise ValidationError("store file already exists: %s" % args.store)
            store = Store(clock, Config(currency=args.currency))
        else:
            if not os.path.exists(args.store):
                raise ValidationError("store file not found: %s" % args.store)
            store = Store.load(args.store, clock)
        args.handler(store, args, out)
        if args.handler not in READ_ONLY:
            store.save(args.store)
    except WorkshopError as exc:
        err.write("error: %s\n" % exc)
        return 2
    return 0
