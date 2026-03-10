# Credit Approval System

A Django-based backend credit approval system that processes customer and loan data to manage credit eligibility, loan approvals, and loan tracking.

## Tech Stack

- **Backend**: Django 4+, Django REST Framework
- **Database**: PostgreSQL 15
- **Task Queue**: Celery + Redis
- **Containerization**: Docker & Docker Compose

## Quick Start

### Prerequisites
- Docker & Docker Compose installed

### Run the Application

```bash
# Clone the repository
git clone https://github.com/Apurav-sharma/Backend_alemeno.git
cd <repo-name>

# Build and start all services
docker compose up --build

# In a separate terminal, ingest the historical data
docker compose exec web python manage.py ingest_data
```

The API will be available at `http://localhost:8000/api/`.

## API Endpoints

| Method | Endpoint | Description |
|--------|----------|-------------|
| POST | `/api/register/` | Register a new customer |
| POST | `/api/check-eligibility/` | Check loan eligibility |
| POST | `/api/create-loan/` | Create a new loan |
| GET | `/api/view-loan/<loan_id>/` | View a specific loan |
| GET | `/api/view-loans/<customer_id>/` | View all loans by customer |

### 1. Register Customer
**POST** `/api/register/`

```json
{
  "first_name": "John",
  "last_name": "Doe",
  "age": 25,
  "monthly_income": 50000,
  "phone_number": 9876543210
}
```

**Response (201)**:
```json
{
  "customer_id": 1,
  "name": "John Doe",
  "age": 25,
  "monthly_income": 50000,
  "approved_limit": 1800000,
  "phone_number": "9876543210"
}
```

### 2. Check Eligibility
**POST** `/api/check-eligibility/`

```json
{
  "customer_id": 1,
  "loan_amount": 500000,
  "interest_rate": 15.0,
  "tenure": 24
}
```

**Response (200)**:
```json
{
  "customer_id": 1,
  "approval": true,
  "interest_rate": 15.0,
  "corrected_interest_rate": 15.0,
  "tenure": 24,
  "monthly_installment": 24152.54
}
```

### 3. Create Loan
**POST** `/api/create-loan/`

```json
{
  "customer_id": 1,
  "loan_amount": 500000,
  "interest_rate": 15.0,
  "tenure": 24
}
```

**Response (201)**:
```json
{
  "loan_id": 1,
  "customer_id": 1,
  "loan_approved": true,
  "message": "Success",
  "monthly_installment": 24152.54
}
```

### 4. View Loan
**GET** `/api/view-loan/1/`

**Response (200)**:
```json
{
  "loan_id": 1,
  "customer": {
    "id": 1,
    "first_name": "John",
    "last_name": "Doe",
    "phone_number": "9876543210",
    "age": 25
  },
  "loan_amount": 500000.0,
  "interest_rate": 15.0,
  "monthly_payment": 24152.54,
  "tenure": 24
}
```

### 5. View Loans by Customer
**GET** `/api/view-loans/1/`

**Response (200)**:
```json
[
  {
    "loan_id": 1,
    "loan_amount": 500000.0,
    "interest_rate": 15.0,
    "monthly_payment": 24152.54,
    "repayments_left": 24
  }
]
```

## Credit Score Calculation

The credit score (0-100) is based on:
1. **Past loans paid on time** — Up to 40 points
2. **Number of loans taken** — Up to 20 points
3. **Loan activity in current year** — Up to 20 points
4. **Loan approved volume** — Up to 20 points
5. **Override**: If current loans > approved limit → score = 0

## Loan Approval Rules

| Credit Score | Action |
|-------------|--------|
| > 50 | Approve at requested interest rate |
| 30 – 50 | Approve only if interest rate ≥ 12% |
| 10 – 30 | Approve only if interest rate ≥ 16% |
| < 10 | Reject loan |
| EMI > 50% salary | Reject loan |

## Running Tests

```bash
docker compose exec web python manage.py test loans
```

## Project Structure

```
├── credit_system/        # Django project settings
│   ├── settings.py
│   ├── celery.py
│   ├── urls.py
│   └── __init__.py
├── loans/                # Main application
│   ├── models.py         # Customer & Loan models
│   ├── serializers.py    # DRF serializers
│   ├── views.py          # API views
│   ├── urls.py           # URL routing
│   ├── utils.py          # EMI & credit score logic
│   ├── tasks.py          # Celery data ingestion task
│   ├── tests.py          # Unit tests
│   └── management/       # Custom management commands
├── customer_data.xlsx    # Historical customer data
├── loan_data.xlsx        # Historical loan data
├── Dockerfile
├── docker-compose.yml
├── requirements.txt
└── manage.py
```
