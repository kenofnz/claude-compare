"""Read-only reports over a store."""

AGING_BUCKETS = ("current", "d1_30", "d31_60", "d61_90", "over_90")


def aging_bucket(days_overdue):
    """Bucket name for an invoice that is ``days_overdue`` past its due date."""
    if days_overdue <= 0:
        return "current"
    if days_overdue <= 30:
        return "d1_30"
    if days_overdue <= 60:
        return "d31_60"
    if days_overdue <= 90:
        return "d61_90"
    return "over_90"


def aged_receivables(store):
    """Open invoice balances per customer, bucketed by days overdue."""
    today = store.today
    rows = {}
    for invoice in store.invoices.values():
        if invoice.balance == 0:
            continue
        row = rows.setdefault(
            invoice.customer_id,
            dict({"customer": invoice.customer_id, "total": 0},
                 **{bucket: 0 for bucket in AGING_BUCKETS}),
        )
        bucket = aging_bucket((today - invoice.due_on).days)
        row[bucket] += invoice.balance
        row["total"] += invoice.balance
    return [rows[customer_id] for customer_id in sorted(rows)]


def stock_valuation(store):
    """Quantity and FIFO lot value on hand per SKU and warehouse."""
    cells = {}
    for lot in store.inventory.lots:
        if lot.qty == 0:
            continue
        cell = cells.setdefault(
            (lot.sku, lot.warehouse),
            {"sku": lot.sku, "warehouse": lot.warehouse, "qty": 0, "value": 0},
        )
        cell["qty"] += lot.qty
        cell["value"] += lot.qty * lot.unit_cost
    rows = [cells[key] for key in sorted(cells)]
    return {"rows": rows, "total": sum(row["value"] for row in rows)}


def _period(day):
    return "%04d-%02d" % (day.year, day.month)


def sales_by_period(store):
    """Monthly sales, credits, cost of goods and margin, all excluding tax."""
    rows = {}

    def row_for(day):
        return rows.setdefault(
            _period(day),
            {
                "period": _period(day),
                "merchandise": 0,
                "shipping": 0,
                "tax": 0,
                "credits": 0,
                "net_sales": 0,
                "cogs": 0,
                "margin": 0,
            },
        )

    for invoice in store.invoices.values():
        row = row_for(invoice.issued_on)
        row["merchandise"] += invoice.merchandise
        row["shipping"] += invoice.shipping
        row["tax"] += sum(line.tax for line in invoice.lines) + invoice.shipping_tax
    for note in store.credit_notes.values():
        row = row_for(note.issued_on)
        row["credits"] += note.taxable + note.shipping - note.fee
        row["tax"] -= sum(line.tax for line in note.lines) + note.shipping_tax
    for shipment in store.shipments.values():
        row_for(shipment.shipped_on)["cogs"] += shipment.cogs
    for record in store.returns.values():
        row_for(record.created_on)["cogs"] -= record.restock_value
    for row in rows.values():
        row["net_sales"] = row["merchandise"] + row["shipping"] - row["credits"]
        row["margin"] = row["net_sales"] - row["cogs"]
    return [rows[period] for period in sorted(rows)]


def tax_report(store):
    """Taxable base and tax per month and tax class, net of credit notes."""
    cells = {}

    def add(day, tax_class, taxable, tax):
        key = (_period(day), tax_class)
        cell = cells.setdefault(
            key, {"period": key[0], "tax_class": tax_class, "taxable": 0, "tax": 0}
        )
        cell["taxable"] += taxable
        cell["tax"] += tax

    def shipping_class(invoice):
        region = store.customers.get(invoice.customer_id).region
        return store.tax.get(region).shipping_class

    def line_class(invoice, line_no):
        return store.order(invoice.order_id).line(line_no).tax_class

    for invoice in store.invoices.values():
        for line in invoice.lines:
            add(invoice.issued_on, line_class(invoice, line.line_no), line.taxable, line.tax)
        add(invoice.issued_on, shipping_class(invoice), invoice.shipping, invoice.shipping_tax)
    for note in store.credit_notes.values():
        invoice = store.invoices[note.invoice_number]
        for line in note.lines:
            add(note.issued_on, line_class(invoice, line.line_no), -line.taxable, -line.tax)
        add(note.issued_on, shipping_class(invoice), -note.shipping, -note.shipping_tax)
    return [
        cells[key]
        for key in sorted(cells)
        if cells[key]["taxable"] != 0 or cells[key]["tax"] != 0
    ]
