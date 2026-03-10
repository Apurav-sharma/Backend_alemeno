from rest_framework.views import APIView
from rest_framework.response import Response
from rest_framework import status
from .models import Customer, Loan
from .serializers import (
    CustomerSerializer, RegistrationRequestSerializer,
    EligibilityRequestSerializer, CreateLoanRequestSerializer,
    ViewLoanSerializer, ViewLoansByCustomerSerializer
)
from .utils import evaluate_loan_eligibility
import datetime

class RegisterCustomerView(APIView):
    def post(self, request):
        serializer = RegistrationRequestSerializer(data=request.data)
        if serializer.is_valid():
            data = serializer.validated_data
            
            # Approved limit calculation
            limit = round((36 * data['monthly_income']) / 100000) * 100000
            
            customer = Customer.objects.create(
                first_name=data['first_name'],
                last_name=data['last_name'],
                age=data['age'],
                monthly_salary=data['monthly_income'],
                phone_number=str(data['phone_number']),
                approved_limit=limit
            )
            
            res_serializer = CustomerSerializer(customer)
            return Response(res_serializer.data, status=status.HTTP_201_CREATED)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

class CheckEligibilityView(APIView):
    def post(self, request):
        serializer = EligibilityRequestSerializer(data=request.data)
        if serializer.is_valid():
            data = serializer.validated_data
            try:
                customer = Customer.objects.get(customer_id=data['customer_id'])
            except Customer.DoesNotExist:
                return Response({'error': 'Customer not found'}, status=status.HTTP_404_NOT_FOUND)
            
            approval, corrected_interest, emi, msg = evaluate_loan_eligibility(
                customer, 
                data['loan_amount'], 
                data['interest_rate'], 
                data['tenure']
            )

            response_data = {
                'customer_id': customer.customer_id,
                'approval': approval,
                'interest_rate': data['interest_rate'],
                'corrected_interest_rate': corrected_interest,
                'tenure': data['tenure'],
                'monthly_installment': emi
            }
            return Response(response_data, status=status.HTTP_200_OK)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

class CreateLoanView(APIView):
    def post(self, request):
        serializer = CreateLoanRequestSerializer(data=request.data)
        if serializer.is_valid():
            data = serializer.validated_data
            try:
                customer = Customer.objects.get(customer_id=data['customer_id'])
            except Customer.DoesNotExist:
                return Response({'error': 'Customer not found'}, status=status.HTTP_404_NOT_FOUND)

            approval, corrected_interest, emi, msg = evaluate_loan_eligibility(
                customer,
                data['loan_amount'],
                data['interest_rate'],
                data['tenure']
            )

            if not approval:
                return Response({
                    'loan_id': None,
                    'customer_id': customer.customer_id,
                    'loan_approved': False,
                    'message': msg,
                    'monthly_installment': emi
                }, status=status.HTTP_200_OK)
            
            # Create Loan (approval = True)
            new_loan = Loan.objects.create(
                customer=customer,
                loan_amount=data['loan_amount'],
                tenure=data['tenure'],
                interest_rate=corrected_interest,
                monthly_payment=emi,
                emis_paid_on_time=0,
                start_date=datetime.date.today(),
                end_date=datetime.date.today() + datetime.timedelta(days=data['tenure'] * 30) # Approx
            )
            
            return Response({
                'loan_id': new_loan.loan_id,
                'customer_id': customer.customer_id,
                'loan_approved': True,
                'message': 'Success',
                'monthly_installment': emi
            }, status=status.HTTP_201_CREATED)
        return Response(serializer.errors, status=status.HTTP_400_BAD_REQUEST)

class ViewLoanDetails(APIView):
    def get(self, request, loan_id):
        try:
            loan = Loan.objects.get(loan_id=loan_id)
        except Loan.DoesNotExist:
            return Response({'error': 'Loan not found'}, status=status.HTTP_404_NOT_FOUND)
        
        serializer = ViewLoanSerializer(loan)
        return Response(serializer.data, status=status.HTTP_200_OK)

class ViewCustomerLoans(APIView):
    def get(self, request, customer_id):
        try:
            customer = Customer.objects.get(customer_id=customer_id)
        except Customer.DoesNotExist:
            return Response({'error': 'Customer not found'}, status=status.HTTP_404_NOT_FOUND)
            
        loans = Loan.objects.filter(customer=customer)
        serializer = ViewLoansByCustomerSerializer(loans, many=True)
        return Response(serializer.data, status=status.HTTP_200_OK)
