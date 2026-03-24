from django.urls import path
from finance.views import (
    # Invoice
    InvoiceListView, InvoiceCreateView, InvoiceDetailView,
    InvoiceUpdateView, InvoiceDeleteView, InvoiceCancelView,
    # Payment
    PaymentListView, PaymentCreateView, PaymentDetailView,
    PaymentRequestCancelView, PaymentConfirmCancelView,
    # Expense
    ExpenseListView, ExpenseCreateView, ExpenseDetailView,
    ExpenseDeleteView,
    # Stats
    FinanceStatsView
)

app_name = 'finance'

urlpatterns = [
    # Invoices
    path('invoices/', InvoiceListView.as_view(), name='invoice-list'),
    path('invoices/create/', InvoiceCreateView.as_view(), name='invoice-create'),
    path('invoices/<uuid:id>/', InvoiceDetailView.as_view(), name='invoice-detail'),
    path('invoices/<uuid:id>/update/', InvoiceUpdateView.as_view(), name='invoice-update'),
    path('invoices/<uuid:id>/delete/', InvoiceDeleteView.as_view(), name='invoice-delete'),
    path('invoices/<uuid:id>/cancel/', InvoiceCancelView.as_view(), name='invoice-cancel'),
    
    # Payments
    path('payments/', PaymentListView.as_view(), name='payment-list'),
    path('payments/create/', PaymentCreateView.as_view(), name='payment-create'),
    path('payments/<uuid:id>/', PaymentDetailView.as_view(), name='payment-detail'),
    path('payments/<uuid:id>/request-cancel/', PaymentRequestCancelView.as_view(), name='payment-request-cancel'),
    path('payments/<uuid:id>/confirm-cancel/', PaymentConfirmCancelView.as_view(), name='payment-confirm-cancel'),
    
    # Expenses
    path('expenses/', ExpenseListView.as_view(), name='expense-list'),
    path('expenses/create/', ExpenseCreateView.as_view(), name='expense-create'),
    path('expenses/<uuid:id>/', ExpenseDetailView.as_view(), name='expense-detail'),
    path('expenses/<uuid:id>/delete/', ExpenseDeleteView.as_view(), name='expense-delete'),
    
    # Stats
    path('stats/', FinanceStatsView.as_view(), name='finance-stats'),
]
