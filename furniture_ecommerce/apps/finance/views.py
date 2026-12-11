from datetime import date
from io import BytesIO
from django.http import HttpResponse
from django.utils import timezone
from openpyxl import Workbook
from rest_framework import generics, viewsets
from rest_framework.response import Response
from rest_framework.views import APIView

from apps.accounts.permissions import IsAdminOrStaff
from apps.finance.models import AuditLog, ExpenseCategory, OperatingExpense
from apps.finance.serializers import (
    AuditLogSerializer,
    ExpenseCategorySerializer,
    OperatingExpenseSerializer,
)
from apps.finance.services import calculate_financial_report


def _parse_date_range(request):
    today = timezone.localdate()
    default_start = today.replace(day=1)
    start_str = request.query_params.get("start_date")
    end_str = request.query_params.get("end_date")
    start_date = date.fromisoformat(start_str) if start_str else default_start
    end_date = date.fromisoformat(end_str) if end_str else today
    if end_date < start_date:
        end_date = start_date
    return start_date, end_date


class ExpenseCategoryViewSet(viewsets.ModelViewSet):
    queryset = ExpenseCategory.objects.all()
    serializer_class = ExpenseCategorySerializer
    permission_classes = [IsAdminOrStaff]


class OperatingExpenseViewSet(viewsets.ModelViewSet):
    queryset = OperatingExpense.objects.select_related("category").all()
    serializer_class = OperatingExpenseSerializer
    permission_classes = [IsAdminOrStaff]
    filterset_fields = ["category", "frequency", "is_active"]
    search_fields = ["description", "category__name"]


class FinancialReportView(APIView):
    permission_classes = [IsAdminOrStaff]

    def get(self, request):
        start_date, end_date = _parse_date_range(request)
        report = calculate_financial_report(start_date=start_date, end_date=end_date)
        return Response(report)


class FinancialReportExportView(APIView):
    permission_classes = [IsAdminOrStaff]

    def get(self, request):
        start_date, end_date = _parse_date_range(request)
        report = calculate_financial_report(start_date=start_date, end_date=end_date)

        wb = Workbook()
        ws = wb.active
        ws.title = "Profitability Summary"
        ws.append(["Metric", "Amount (ETB)"])
        for key, val in report["summary"].items():
            ws.append([key.replace("_", " ").title(), float(val)])

        ws_prod = wb.create_sheet("Product Profitability")
        ws_prod.append([
            "Product",
            "Category",
            "Units Sold",
            "Revenue (ETB)",
            "COGS (ETB)",
            "Gross Profit (ETB)",
            "Revenue Share (%)",
            "Allocated Overhead (ETB)",
            "Net Contribution (ETB)",
        ])
        for row in report["product_profitability"]:
            ws_prod.append([
                row["product_name"],
                row["category_name"],
                row["units_sold"],
                float(row["revenue"]),
                float(row["cogs"]),
                float(row["gross_profit"]),
                float(row["revenue_share_pct"]),
                float(row["allocated_overhead"]),
                float(row["net_contribution"]),
            ])

        buf = BytesIO()
        wb.save(buf)
        buf.seek(0)
        response = HttpResponse(
            buf.getvalue(),
            content_type="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
        )
        response["Content-Disposition"] = (
            f'attachment; filename="profitability_{start_date}_{end_date}.xlsx"'
        )
        return response


class AuditLogListView(generics.ListAPIView):
    queryset = AuditLog.objects.select_related("actor").all()
    serializer_class = AuditLogSerializer
    permission_classes = [IsAdminOrStaff]
    filterset_fields = ["model_name", "action"]
