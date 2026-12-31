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
        if invoice.instalments:
            parts = [
                (instalment.due_on, amount)
                for instalment, amount in zip(
                    invoice.instalments, invoice.open_amounts()
                )
            ]
        else:
            parts = [(invoice.due_on, invoice.balance)]
        for due_on, amount in parts:
            row[aging_bucket((today - due_on).days)] += amount
            row["total"] += amount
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


def instalment_schedule(store):
    """Every instalment with something still open, by due date."""
    rows = []
    for invoice in store.invoices.values():
        for number, (instalment, amount) in enumerate(
            zip(invoice.instalments, invoice.open_amounts()), start=1
        ):
            if amount > 0:
                rows.append(
                    {
                        "invoice": invoice.number,
                        "customer": invoice.customer_id,
                        "instalment": number,
                        "due_on": instalment.due_on,
                        "open": amount,
                        "late_fee": instalment.late_fee,
                    }
                )
    return sorted(
        rows, key=lambda row: (row["due_on"], row["invoice"], row["instalment"])
    )
