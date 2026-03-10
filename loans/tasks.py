from celery import shared_task
import pandas as pd
from .models import Customer, Loan
import os

@shared_task
def ingest_data_task():
    base_dir = '/app'
    customer_file = os.path.join(base_dir, 'customer_data.xlsx')
    loan_file = os.path.join(base_dir, 'loan_data.xlsx')

    if not os.path.exists(customer_file) or not os.path.exists(loan_file):
        return "Data files not found."

    # Load Customers
    customers_df = pd.read_excel(customer_file)
    customers_to_create = []
    
    # Check if customers are already ingested
    if Customer.objects.exists():
        return "Data already ingested."

    for index, row in customers_df.iterrows():
        customers_to_create.append(
            Customer(
                customer_id=row['Customer ID'],
                first_name=row['First Name'],
                last_name=row['Last Name'],
                age=row['Age'],
                phone_number=str(row['Phone Number']),
                monthly_salary=row['Monthly Salary'],
                approved_limit=row['Approved Limit']
            )
        )
    
    Customer.objects.bulk_create(customers_to_create, ignore_conflicts=True)

    # Load Loans
    loans_df = pd.read_excel(loan_file)
    loans_to_create = []

    for index, row in loans_df.iterrows():
        loans_to_create.append(
            Loan(
                loan_id=row['Loan ID'],
                customer_id=row['Customer ID'],
                loan_amount=row['Loan Amount'],
                tenure=row['Tenure'],
                interest_rate=row['Interest Rate'],
                monthly_payment=row['Monthly payment'],
                emis_paid_on_time=row['EMIs paid on Time'],
                start_date=row['Date of Approval'],
                end_date=row['End Date']
            )
        )
    
    Loan.objects.bulk_create(loans_to_create, ignore_conflicts=True)
    return "Data ingested successfully."
