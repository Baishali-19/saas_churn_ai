# Deployment Guide

This guide covers deployment options and production considerations for the AI-Powered Customer Churn Prevention System.

## Deployment Options

### Local Development
Current setup - suitable for development and small-scale testing.

**Characteristics:**
- Single machine deployment
- File-based model storage
- Environment variable configuration
- Direct API calls to external services

### Cloud Deployment Options

#### Option 1: Serverless (Recommended for MVP)

**Platform**: Vercel, Netlify, or Railway
**Benefits**: Zero infrastructure management, automatic scaling
**Limitations**: Function timeout limits, cold start delays

**Architecture:**
```
API Gateway → Serverless Functions → External APIs (Groq, Resend)
```

#### Option 2: Container Deployment

**Platform**: Docker + AWS/GCP/Azure
**Benefits**: Full control, better performance, no timeout limits
**Requirements**: Container orchestration knowledge

**Architecture:**
```
Load Balancer → Container Instances → Database → External APIs
```

#### Option 3: Kubernetes

**Platform**: EKS, GKE, or AKS
**Benefits**: High availability, auto-scaling, enterprise-ready
**Complexity**: High - requires DevOps expertise

## Production Requirements

### Infrastructure Components

#### Required Services
1. **Compute**: Application hosting (serverless or containers)
2. **Storage**: Database for customer data and history
3. **Caching**: Redis for model and result caching
4. **Monitoring**: Application performance monitoring
5. **Logging**: Centralized log aggregation

#### Optional Services
1. **CDN**: For static assets and API response caching
2. **Queue System**: For batch processing jobs
3. **Secret Management**: For API key rotation
4. **Backup**: Database and model backup systems

### Performance Requirements

#### Minimum Specifications
- **CPU**: 2 cores
- **RAM**: 4GB
- **Storage**: 10GB
- **Network**: 100 Mbps

#### Recommended Specifications
- **CPU**: 4+ cores
- **RAM**: 8GB+
- **Storage**: 50GB+ SSD
- **Network**: 1 Gbps

#### Scaling Targets
- **Response Time**: <2 seconds per customer
- **Throughput**: 10+ customers per second
- **Uptime**: 99.5%+
- **Concurrent Users**: 100+

## Database Integration

### Database Options

#### SQLite (Current)
**Pros**: No setup, local file storage
**Cons**: Single-user, no concurrent access
**Use Case**: Development only

#### PostgreSQL (Recommended)
**Pros**: ACID compliance, excellent performance, JSON support
**Setup**: Managed service (AWS RDS, Google Cloud SQL)

#### MongoDB
**Pros**: Document storage, flexible schema
**Use Case**: Rapid prototyping, complex nested data

### Database Schema

```sql
-- Customer analysis history
CREATE TABLE customer_analyses (
    id UUID PRIMARY KEY,
    customer_id VARCHAR(50) NOT NULL,
    churn_probability FLOAT,
    risk_level VARCHAR(20),
    strategy_json JSONB,
    quality_score INTEGER,
    created_at TIMESTAMP DEFAULT NOW(),
    processing_time_ms INTEGER
);

-- Email campaign tracking
CREATE TABLE email_campaigns (
    id UUID PRIMARY KEY,
    customer_id VARCHAR(50),
    email_address VARCHAR(255),
    subject VARCHAR(500),
    template_type VARCHAR(50),
    status VARCHAR(20),
    sent_at TIMESTAMP,
    delivery_time_ms INTEGER,
    message_id VARCHAR(100)
);

-- System performance metrics
CREATE TABLE performance_metrics (
    id UUID PRIMARY KEY,
    component VARCHAR(50),
    metric_name VARCHAR(100),
    metric_value FLOAT,
    timestamp TIMESTAMP DEFAULT NOW()
);
```

## Security Considerations

### API Security

#### Authentication
```python
# JWT token validation
from jose import jwt

def validate_token(token: str):
    try:
        payload = jwt.decode(token, SECRET_KEY, algorithms=["HS256"])
        return payload
    except jwt.JWTError:
        raise HTTPException(status_code=401, detail="Invalid token")
```

#### Rate Limiting
```python
from slowapi import Limiter

limiter = Limiter(key_func=get_remote_address)

@app.post("/analyze")
@limiter.limit("100/hour")  # 100 requests per hour per IP
async def analyze_customer(request: Request, customer_data: dict):
    # Implementation
```

### Data Protection

#### Environment Variables
- Never commit API keys to version control
- Use secret management services in production
- Rotate keys regularly (monthly)

#### Data Encryption
```python
from cryptography.fernet import Fernet

# Encrypt sensitive customer data
def encrypt_data(data: str) -> str:
    f = Fernet(ENCRYPTION_KEY)
    return f.encrypt(data.encode()).decode()
```

#### Network Security
- Use HTTPS for all communications
- Implement CORS policies
- Configure proper firewall rules

## Monitoring and Observability

### Application Monitoring

#### Health Checks
```python
@app.get("/health")
async def health_check():
    status = orchestrator.get_system_status()
    
    if status["orchestrator_status"] == "healthy":
        return {"status": "healthy", "timestamp": datetime.now()}
    else:
        raise HTTPException(status_code=503, detail="System degraded")
```

#### Performance Metrics
```python
import time
from prometheus_client import Counter, Histogram

REQUEST_COUNT = Counter('requests_total', 'Total requests')
REQUEST_DURATION = Histogram('request_duration_seconds', 'Request duration')

@REQUEST_DURATION.time()
def analyze_customer_with_metrics(customer_data):
    REQUEST_COUNT.inc()
    return orchestrator.analyze_customer(customer_data)
```

### Error Tracking

#### Sentry Integration
```python
import sentry_sdk
from sentry_sdk.integrations.fastapi import FastApiIntegration

sentry_sdk.init(
    dsn="YOUR_SENTRY_DSN",
    integrations=[FastApiIntegration()],
    traces_sample_rate=0.1
)
```

#### Custom Logging
```python
import structlog

logger = structlog.get_logger()

def log_customer_analysis(customer_id: str, result: dict):
    logger.info(
        "customer_analyzed",
        customer_id=customer_id,
        churn_probability=result.get("churn_probability"),
        risk_level=result.get("risk_level"),
        processing_time=result.get("processing_time_seconds")
    )
```

## CI/CD Pipeline

### GitHub Actions Workflow

```yaml
name: Deploy Production

on:
  push:
    branches: [main]

jobs:
  test:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v2
      - name: Set up Python
        uses: actions/setup-python@v2
        with:
          python-version: 3.8
      - name: Install dependencies
        run: pip install -r requirements.txt
      - name: Run tests
        run: python -m pytest tests/
        
  deploy:
    needs: test
    runs-on: ubuntu-latest
    steps:
      - name: Deploy to production
        run: |
          # Deployment commands
          docker build -t churn-prevention .
          docker push registry/churn-prevention:latest
```

### Docker Configuration

#### Dockerfile
```dockerfile
FROM python:3.9-slim

WORKDIR /app

COPY requirements.txt .
RUN pip install -r requirements.txt

COPY . .

EXPOSE 8000

CMD ["uvicorn", "api.main:app", "--host", "0.0.0.0", "--port", "8000"]
```

#### Docker Compose
```yaml
version: '3.8'
services:
  app:
    build: .
    ports:
      - "8000:8000"
    environment:
      - GROQ_API_KEY=${GROQ_API_KEY}
      - RESEND_API_KEY=${RESEND_API_KEY}
    depends_on:
      - postgres
      - redis
      
  postgres:
    image: postgres:13
    environment:
      POSTGRES_DB: churn_prevention
      POSTGRES_USER: ${DB_USER}
      POSTGRES_PASSWORD: ${DB_PASSWORD}
    volumes:
      - postgres_data:/var/lib/postgresql/data
      
  redis:
    image: redis:6-alpine
    
volumes:
  postgres_data:
```

## API Backend Development

### FastAPI Implementation

```python
from fastapi import FastAPI, HTTPException
from pydantic import BaseModel
from orchestrator.churn_prevention_hub import ChurnPreventionOrchestrator

app = FastAPI(title="Churn Prevention API", version="1.0.0")

# Initialize orchestrator
orchestrator = ChurnPreventionOrchestrator(enable_email=True)

class CustomerData(BaseModel):
    customer_id: str
    monthly_charges: float
    total_charges: float
    tenure_months: int
    # ... other fields

class CustomerAnalysisResponse(BaseModel):
    customer_id: str
    churn_probability: float
    risk_level: str
    retention_strategy: dict
    strategy_quality_score: int

@app.post("/analyze", response_model=CustomerAnalysisResponse)
async def analyze_customer(customer: CustomerData):
    try:
        # Convert to DataFrame format
        customer_df = pd.DataFrame([customer.dict()])
        
        # Analyze customer
        result = orchestrator.analyze_customer(
            customer.customer_id, 
            customer_df
        )
        
        if result.status.value == "failed":
            raise HTTPException(status_code=500, detail=result.errors)
            
        return CustomerAnalysisResponse(
            customer_id=result.customer_id,
            churn_probability=result.churn_probability,
            risk_level=result.risk_level,
            retention_strategy=result.retention_strategy,
            strategy_quality_score=result.strategy_quality_score
        )
        
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))

@app.post("/send-email")
async def send_retention_email(
    customer_id: str,
    email_address: str,
    customer_name: str
):
    # Implementation for email sending
    pass
```

## Cost Management

### API Usage Optimization

#### Groq API Costs
- **Current usage**: ~$0.02 per customer analysis
- **Optimization**: Cache insights for similar customers
- **Budget**: Set monthly limits and alerts

#### Resend Email Costs
- **Free tier**: 3,000 emails/month
- **Paid tier**: $20/month for 50,000 emails
- **Optimization**: Smart targeting to reduce volume

### Infrastructure Costs

#### Serverless (Railway/Vercel)
- **Development**: Free tier sufficient
- **Production**: ~$20-50/month

#### Container Deployment (AWS)
- **Small instance**: $30-50/month
- **Load balancer**: $15/month
- **Database**: $15-30/month
- **Total**: ~$60-95/month

## Performance Optimization

### Caching Strategy

```python
import redis
import json

redis_client = redis.Redis(host='localhost', port=6379, db=0)

def cache_prediction(customer_id: str, result: dict):
    cache_key = f"prediction:{customer_id}"
    redis_client.setex(cache_key, 3600, json.dumps(result))  # 1 hour TTL

def get_cached_prediction(customer_id: str):
    cache_key = f"prediction:{customer_id}"
    cached = redis_client.get(cache_key)
    return json.loads(cached) if cached else None
```

### Batch Processing

```python
from celery import Celery

celery_app = Celery('churn_prevention')

@celery_app.task
def process_customer_batch(customer_ids: list):
    # Process customers in background
    results = orchestrator.analyze_batch(customer_data)
    return results
```

## Deployment Checklist

### Pre-