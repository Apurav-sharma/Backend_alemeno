import datetime
from django.db.models import Sum
from .models import Loan

def calculate_emi(principal, interest_rate, tenure):
    """
    Calculate monthly EMI using compound interest.
    Formula: EMI = P * r * (1 + r)^n / ((1 + r)^n - 1)
    Where P = principal
          r = monthly interest rate (annual_rate / 12 / 100)
          n = tenure in months
    """
    # Using compound interest scheme for calculation of monthly interest per requirements
    if interest_rate == 0:
        return round(principal / tenure, 2)
    
    r = (interest_rate / 100) / 12
    n = tenure
    emi = principal * r * ((1 + r) ** n) / (((1 + r) ** n) - 1)
    return round(emi, 2)

def calculate_credit_score(customer):
    """
    Calculate credit score out of 100 based on historical loan data.
    """
    past_loans = Loan.objects.filter(customer=customer)
    
    if not past_loans.exists():
        # New customer with no history, but limit is calculated correctly. 
        # Assignment doesn't specify new customer credit score. Let's start with a base score.
        score = 50
    else:
        # Base logic on:
        # i. Past Loans paid on time (emis_paid_on_time)
        # ii. No of loans taken in past
        # iii. Loan activity in current year
        # iv. Loan approved volume
        
        # Simple weighted logic algorithm
        score = 0
        total_loans = past_loans.count()
        total_volume = past_loans.aggregate(Sum('loan_amount'))['loan_amount__sum'] or 0
        
        current_year = datetime.date.today().year
        current_year_loans = past_loans.filter(start_date__year=current_year).count()
        
        # Weighted simple points logic:
        # - Past Loans Paid on Time (Max 40 points)
        total_emis = past_loans.aggregate(Sum('tenure'))['tenure__sum'] or 1
        paid_emis = past_loans.aggregate(Sum('emis_paid_on_time'))['emis_paid_on_time__sum'] or 0
        payment_ratio = paid_emis / total_emis if total_emis > 0 else 1
        score += payment_ratio * 40

        # - No of loans taken in past (Max 20 points)
        score += min(total_loans * 5, 20)

        # - Loan activity in current year (Max 20 points)
        score += min(current_year_loans * 10, 20)

        # - Loan approved volume (Max 20 points)
        # Assuming higher volume is better history
        if total_volume > customer.approved_limit:
            score += 20
        elif total_volume > customer.approved_limit / 2:
            score += 10
        else:
            score += 5
            
    # v. If sum of current loans of customer > approved limit of customer, credit score = 0
    # Assignment refers to 'current loans'. Let's assume all loans that are not completely paid.
    active_loans = past_loans.filter(end_date__gte=datetime.date.today())
    current_debt = active_loans.aggregate(Sum('loan_amount'))['loan_amount__sum'] or 0
    # Including 'current_debt' from customer model if updated manually
    total_current_debt = current_debt + customer.current_debt

    if total_current_debt > customer.approved_limit:
        return 0

    return min(max(int(score), 0), 100)

def evaluate_loan_eligibility(customer, req_loan_amount, req_interest_rate, req_tenure):
    """
    Returns (approval_bool, corrected_interest_rate, emi, message)
    """
    credit_score = calculate_credit_score(customer)

    # 1. Base rules based on credit rating
    approval = False
    corrected_interest_rate = req_interest_rate
    message = "Approved"

    if credit_score > 50:
        approval = True
    elif 50 >= credit_score > 30:
        approval = True
        corrected_interest_rate = max(req_interest_rate, 12.0)
    elif 30 >= credit_score > 10:
        approval = True
        corrected_interest_rate = max(req_interest_rate, 16.0)
    else:  # 10 >= credit_score
        approval = False
        message = "Credit score too low."

    # Calculate requested loan EMI
    emi_proposed = calculate_emi(req_loan_amount, corrected_interest_rate, req_tenure)

    # Calculate sum of current EMIs
    past_loans = Loan.objects.filter(customer=customer)
    active_loans = past_loans.filter(end_date__gte=datetime.date.today())
    current_emis = active_loans.aggregate(Sum('monthly_payment'))['monthly_payment__sum'] or 0

    # 2. If sum of all current EMIs > 50% of monthly salary, don't approve any loans
    if (current_emis + emi_proposed) > (customer.monthly_salary * 0.5):
        approval = False
        message = "Total EMIs exceed 50% of monthly salary."

    if not approval:
        # If not approved, return default/input values with a decline message
        return False, req_interest_rate, 0.0, message

    return True, corrected_interest_rate, emi_proposed, message
