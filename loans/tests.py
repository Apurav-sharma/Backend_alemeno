from django.test import TestCase
from rest_framework.test import APIClient
from rest_framework import status
from loans.models import Customer, Loan
from loans.utils import calculate_emi, calculate_credit_score
import datetime


class EMICalculationTests(TestCase):
    """Test the EMI calculation utility function."""

    def test_emi_with_standard_values(self):
        """EMI for 100000 at 12% for 12 months."""
        emi = calculate_emi(100000, 12, 12)
        self.assertAlmostEqual(emi, 8884.88, places=0)

    def test_emi_with_zero_interest(self):
        """EMI with 0% interest should be principal/tenure."""
        emi = calculate_emi(120000, 0, 12)
        self.assertEqual(emi, 10000.0)

    def test_emi_with_high_interest(self):
        """EMI should be positive even with high interest."""
        emi = calculate_emi(500000, 24, 24)
        self.assertGreater(emi, 0)


class CreditScoreTests(TestCase):
    """Test credit score calculation."""

    def setUp(self):
        self.customer = Customer.objects.create(
            first_name='Test',
            last_name='User',
            age=30,
            phone_number='1234567890',
            monthly_salary=50000,
            approved_limit=1800000
        )

    def test_new_customer_gets_base_score(self):
        """Customer with no loan history should get a base score."""
        score = calculate_credit_score(self.customer)
        self.assertEqual(score, 50)

    def test_credit_score_zero_when_debt_exceeds_limit(self):
        """Score should be 0 when total current loans exceed approved limit."""
        Loan.objects.create(
            customer=self.customer,
            loan_amount=2000000,  # Exceeds approved_limit of 1800000
            tenure=24,
            interest_rate=12,
            monthly_payment=50000,
            emis_paid_on_time=5,
            start_date=datetime.date.today() - datetime.timedelta(days=150),
            end_date=datetime.date.today() + datetime.timedelta(days=500)
        )
        score = calculate_credit_score(self.customer)
        self.assertEqual(score, 0)


class RegisterAPITests(TestCase):
    """Test the /api/register/ endpoint."""

    def setUp(self):
        self.client = APIClient()

    def test_register_customer_success(self):
        data = {
            'first_name': 'John',
            'last_name': 'Doe',
            'age': 25,
            'monthly_income': 50000,
            'phone_number': 9876543210
        }
        response = self.client.post('/api/register/', data, format='json')
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertIn('customer_id', response.data)
        self.assertEqual(response.data['name'], 'John Doe')
        # approved_limit = round((36 * 50000)/100000) * 100000 = 1800000
        self.assertEqual(response.data['approved_limit'], 1800000)

    def test_register_customer_missing_fields(self):
        data = {'first_name': 'John'}
        response = self.client.post('/api/register/', data, format='json')
        self.assertEqual(response.status_code, status.HTTP_400_BAD_REQUEST)


class CheckEligibilityAPITests(TestCase):
    """Test the /api/check-eligibility/ endpoint."""

    def setUp(self):
        self.client = APIClient()
        self.customer = Customer.objects.create(
            first_name='Jane',
            last_name='Doe',
            age=30,
            phone_number='1234567890',
            monthly_salary=100000,
            approved_limit=3600000
        )

    def test_check_eligibility_success(self):
        data = {
            'customer_id': self.customer.customer_id,
            'loan_amount': 500000,
            'interest_rate': 15,
            'tenure': 24
        }
        response = self.client.post('/api/check-eligibility/', data, format='json')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertIn('approval', response.data)
        self.assertIn('monthly_installment', response.data)

    def test_check_eligibility_customer_not_found(self):
        data = {
            'customer_id': 99999,
            'loan_amount': 500000,
            'interest_rate': 15,
            'tenure': 24
        }
        response = self.client.post('/api/check-eligibility/', data, format='json')
        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)


class CreateLoanAPITests(TestCase):
    """Test the /api/create-loan/ endpoint."""

    def setUp(self):
        self.client = APIClient()
        self.customer = Customer.objects.create(
            first_name='Alice',
            last_name='Smith',
            age=28,
            phone_number='5555555555',
            monthly_salary=80000,
            approved_limit=2900000
        )

    def test_create_loan_success(self):
        data = {
            'customer_id': self.customer.customer_id,
            'loan_amount': 200000,
            'interest_rate': 15,
            'tenure': 12
        }
        response = self.client.post('/api/create-loan/', data, format='json')
        self.assertEqual(response.status_code, status.HTTP_201_CREATED)
        self.assertTrue(response.data['loan_approved'])
        self.assertIsNotNone(response.data['loan_id'])

    def test_create_loan_customer_not_found(self):
        data = {
            'customer_id': 99999,
            'loan_amount': 200000,
            'interest_rate': 15,
            'tenure': 12
        }
        response = self.client.post('/api/create-loan/', data, format='json')
        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)


class ViewLoanAPITests(TestCase):
    """Test the /api/view-loan/<loan_id>/ endpoint."""

    def setUp(self):
        self.client = APIClient()
        self.customer = Customer.objects.create(
            first_name='Bob',
            last_name='Brown',
            age=35,
            phone_number='7777777777',
            monthly_salary=60000,
            approved_limit=2200000
        )
        self.loan = Loan.objects.create(
            customer=self.customer,
            loan_amount=300000,
            tenure=24,
            interest_rate=14,
            monthly_payment=14385,
            emis_paid_on_time=5,
            start_date=datetime.date.today() - datetime.timedelta(days=150),
            end_date=datetime.date.today() + datetime.timedelta(days=570)
        )

    def test_view_loan_success(self):
        response = self.client.get(f'/api/view-loan/{self.loan.loan_id}/')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(response.data['loan_id'], self.loan.loan_id)
        self.assertIn('customer', response.data)

    def test_view_loan_not_found(self):
        response = self.client.get('/api/view-loan/99999/')
        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)


class ViewCustomerLoansAPITests(TestCase):
    """Test the /api/view-loans/<customer_id>/ endpoint."""

    def setUp(self):
        self.client = APIClient()
        self.customer = Customer.objects.create(
            first_name='Carol',
            last_name='White',
            age=40,
            phone_number='8888888888',
            monthly_salary=90000,
            approved_limit=3200000
        )
        Loan.objects.create(
            customer=self.customer,
            loan_amount=200000,
            tenure=12,
            interest_rate=12,
            monthly_payment=17770,
            emis_paid_on_time=6,
            start_date=datetime.date.today() - datetime.timedelta(days=180),
            end_date=datetime.date.today() + datetime.timedelta(days=180)
        )
        Loan.objects.create(
            customer=self.customer,
            loan_amount=400000,
            tenure=36,
            interest_rate=15,
            monthly_payment=13865,
            emis_paid_on_time=3,
            start_date=datetime.date.today() - datetime.timedelta(days=90),
            end_date=datetime.date.today() + datetime.timedelta(days=990)
        )

    def test_view_customer_loans_success(self):
        response = self.client.get(f'/api/view-loans/{self.customer.customer_id}/')
        self.assertEqual(response.status_code, status.HTTP_200_OK)
        self.assertEqual(len(response.data), 2)
        self.assertIn('repayments_left', response.data[0])

    def test_view_customer_loans_not_found(self):
        response = self.client.get('/api/view-loans/99999/')
        self.assertEqual(response.status_code, status.HTTP_404_NOT_FOUND)
