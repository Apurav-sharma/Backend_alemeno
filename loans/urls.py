from django.urls import path
from .views import (
    RegisterCustomerView, CheckEligibilityView, 
    CreateLoanView, ViewLoanDetails, ViewCustomerLoans
)

urlpatterns = [
    path('register/', RegisterCustomerView.as_view(), name='register-customer'),
    path('check-eligibility/', CheckEligibilityView.as_view(), name='check-eligibility'),
    path('create-loan/', CreateLoanView.as_view(), name='create-loan'),
    path('view-loan/<int:loan_id>/', ViewLoanDetails.as_view(), name='view-loan-details'),
    path('view-loans/<int:customer_id>/', ViewCustomerLoans.as_view(), name='view-customer-loans'),
]
