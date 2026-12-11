from calendar import monthrange
from datetime import date, timedelta
from decimal import Decimal

from apps.custom_furniture.models import CustomOrder
from apps.finance.models import OperatingExpense
from apps.orders.models import Order, OrderItem


def _overlap_days(start_a: date, end_a: date, start_b: date, end_b: date) -> int:
    start = max(start_a, start_b)
    end = min(end_a, end_b)
    if end < start:
        return 0
    return (end - start).days + 1


def _prorated_expense_amount(expense: OperatingExpense, start_date: date, end_date: date) -> Decimal:
    """Compute non-double-counted expense contribution within [start_date, end_date]."""
    if not expense.is_active:
        return Decimal("0.00")

    if expense.frequency == OperatingExpense.Frequency.ONE_TIME:
        if start_date <= expense.expense_date <= end_date:
            return expense.amount
        return Decimal("0.00")

    effective_end = expense.end_date or end_date
    if effective_end < start_date or expense.start_date > end_date:
        return Decimal("0.00")

    if expense.frequency == OperatingExpense.Frequency.MONTHLY:
        total = Decimal("0.00")
        cursor = date(start_date.year, start_date.month, 1)
        while cursor <= end_date:
            days_in_month = monthrange(cursor.year, cursor.month)[1]
            month_start = cursor
            month_end = date(cursor.year, cursor.month, days_in_month)
            overlap = _overlap_days(
                max(start_date, expense.start_date),
                min(end_date, effective_end),
                month_start,
                month_end,
            )
            if overlap > 0:
                total += expense.amount * (Decimal(overlap) / Decimal(days_in_month))
            cursor = month_end + timedelta(days=1)
        return total.quantize(Decimal("0.01"))

    if expense.frequency == OperatingExpense.Frequency.YEARLY:
        overlap = _overlap_days(
            max(start_date, expense.start_date),
            min(end_date, effective_end),
            start_date,
            end_date,
        )
        return (expense.amount * (Decimal(overlap) / Decimal(365))).quantize(Decimal("0.01"))

    return Decimal("0.00")


def calculate_financial_report(*, start_date: date, end_date: date):
    """Calculate revenue, COGS, operating expenses, profit, and revenue-weighted product allocation."""
    paid_order_statuses = [
        Order.OrderStatus.CONFIRMED,
        Order.OrderStatus.PROCESSING,
        Order.OrderStatus.READY_FOR_DELIVERY,
        Order.OrderStatus.SHIPPED,
        Order.OrderStatus.DELIVERED,
    ]
    ready_items = (
        OrderItem.objects.filter(
            order__order_status__in=paid_order_statuses,
            order__payment_status=Order.PaymentStatus.PAID,
            order__created_at__date__gte=start_date,
            order__created_at__date__lte=end_date,
        )
        .select_related("product_variant__product__category", "order")
    )

    ready_revenue = Decimal("0.00")
    ready_cogs = Decimal("0.00")
    product_buckets = {}
    category_buckets = {}

    # Track order-level discounts proportionally or directly
    order_ids_seen = set()
    ready_discounts = Decimal("0.00")

    for item in ready_items:
        line_rev = item.subtotal
        line_cogs = (item.unit_cost_snapshot * Decimal(item.quantity)).quantize(Decimal("0.01"))
        ready_revenue += line_rev
        ready_cogs += line_cogs

        if item.order_id not in order_ids_seen:
            order_ids_seen.add(item.order_id)
            ready_discounts += item.order.discount

        product = item.product_variant.product
        p_key = product.id
        if p_key not in product_buckets:
            product_buckets[p_key] = {
                "product_id": product.id,
                "product_name": product.name,
                "category_name": product.category.name,
                "units_sold": 0,
                "revenue": Decimal("0.00"),
                "cogs": Decimal("0.00"),
            }
        product_buckets[p_key]["units_sold"] += item.quantity
        product_buckets[p_key]["revenue"] += line_rev
        product_buckets[p_key]["cogs"] += line_cogs

        c_key = product.category_id
        if c_key not in category_buckets:
            category_buckets[c_key] = {
                "category_id": product.category_id,
                "category_name": product.category.name,
                "revenue": Decimal("0.00"),
                "cogs": Decimal("0.00"),
            }
        category_buckets[c_key]["revenue"] += line_rev
        category_buckets[c_key]["cogs"] += line_cogs

    net_ready_revenue = max(Decimal("0.00"), ready_revenue - ready_discounts)

    # Custom orders that have at least received their deposit or are completed
    custom_orders = CustomOrder.objects.filter(
        created_at__date__gte=start_date,
        created_at__date__lte=end_date,
    ).exclude(
        production_status__in=[
            CustomOrder.ProductionStatus.QUOTATION_ACCEPTED,
            CustomOrder.ProductionStatus.CANCELLED,
        ]
    ).select_related("accepted_quotation")

    custom_revenue = Decimal("0.00")
    custom_cogs = Decimal("0.00")
    for co in custom_orders:
        custom_revenue += co.total_amount
        q = co.accepted_quotation
        custom_cogs += (q.material_cost + q.labor_cost + q.other_cost).quantize(Decimal("0.01"))

    total_revenue = (net_ready_revenue + custom_revenue).quantize(Decimal("0.01"))
    total_cogs = (ready_cogs + custom_cogs).quantize(Decimal("0.01"))
    gross_profit = (total_revenue - total_cogs).quantize(Decimal("0.01"))

    expenses = OperatingExpense.objects.filter(is_active=True).select_related("category")
    total_operating_expenses = Decimal("0.00")
    expense_breakdown = []
    for exp in expenses:
        amt = _prorated_expense_amount(exp, start_date, end_date)
        if amt > Decimal("0.00"):
            total_operating_expenses += amt
            expense_breakdown.append(
                {
                    "id": exp.id,
                    "category": exp.category.name,
                    "description": exp.description,
                    "frequency": exp.frequency,
                    "allocated_period_amount": str(amt),
                }
            )

    total_operating_expenses = total_operating_expenses.quantize(Decimal("0.01"))
    operating_profit = (gross_profit - total_operating_expenses).quantize(Decimal("0.01"))

    product_profitability = []
    for bucket in product_buckets.values():
        rev = bucket["revenue"]
        cogs = bucket["cogs"]
        p_gross = rev - cogs
        share = (rev / total_revenue) if total_revenue > Decimal("0.00") else Decimal("0.00")
        alloc_overhead = (total_operating_expenses * share).quantize(Decimal("0.01"))
        net_contribution = (p_gross - alloc_overhead).quantize(Decimal("0.01"))
        product_profitability.append(
            {
                "product_id": bucket["product_id"],
                "product_name": bucket["product_name"],
                "category_name": bucket["category_name"],
                "units_sold": bucket["units_sold"],
                "revenue": str(rev.quantize(Decimal("0.01"))),
                "cogs": str(cogs.quantize(Decimal("0.01"))),
                "gross_profit": str(p_gross.quantize(Decimal("0.01"))),
                "revenue_share_pct": str((share * Decimal("100")).quantize(Decimal("0.01"))),
                "allocated_overhead": str(alloc_overhead),
                "net_contribution": str(net_contribution),
            }
        )

    category_profitability = []
    for bucket in category_buckets.values():
        rev = bucket["revenue"]
        cogs = bucket["cogs"]
        c_gross = rev - cogs
        share = (rev / total_revenue) if total_revenue > Decimal("0.00") else Decimal("0.00")
        alloc_overhead = (total_operating_expenses * share).quantize(Decimal("0.01"))
        category_profitability.append(
            {
                "category_id": bucket["category_id"],
                "category_name": bucket["category_name"],
                "revenue": str(rev.quantize(Decimal("0.01"))),
                "cogs": str(cogs.quantize(Decimal("0.01"))),
                "gross_profit": str(c_gross.quantize(Decimal("0.01"))),
                "allocated_overhead": str(alloc_overhead),
                "net_contribution": str((c_gross - alloc_overhead).quantize(Decimal("0.01"))),
            }
        )

    return {
        "period": {"start_date": str(start_date), "end_date": str(end_date)},
        "summary": {
            "ready_made_revenue": str(net_ready_revenue.quantize(Decimal("0.01"))),
            "custom_order_revenue": str(custom_revenue.quantize(Decimal("0.01"))),
            "total_revenue": str(total_revenue),
            "total_cogs": str(total_cogs),
            "gross_profit": str(gross_profit),
            "total_operating_expenses": str(total_operating_expenses),
            "operating_profit": str(operating_profit),
        },
        "expense_breakdown": expense_breakdown,
        "product_profitability": sorted(
            product_profitability, key=lambda x: Decimal(x["revenue"]), reverse=True
        ),
        "category_profitability": sorted(
            category_profitability, key=lambda x: Decimal(x["revenue"]), reverse=True
        ),
    }
