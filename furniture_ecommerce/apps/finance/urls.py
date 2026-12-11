from django.urls import include, path
from rest_framework.routers import DefaultRouter

from apps.finance.views import (
    AuditLogListView,
    ExpenseCategoryViewSet,
    FinancialReportExportView,
    FinancialReportView,
    OperatingExpenseViewSet,
)

router = DefaultRouter()
router.register("expense-categories", ExpenseCategoryViewSet, basename="expense-category")
router.register("expenses", OperatingExpenseViewSet, basename="operating-expense")

urlpatterns = [
    path("reports/profitability/", FinancialReportView.as_view(), name="financial-report"),
    path("reports/export/", FinancialReportExportView.as_view(), name="financial-report-export"),
    path("audit-logs/", AuditLogListView.as_view(), name="audit-logs"),
    path("", include(router.urls)),
]
