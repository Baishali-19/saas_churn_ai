# API Reference

This document provides detailed code documentation and usage examples for all major components of the churn prevention system.

## Orchestrator Hub

### ChurnPreventionOrchestrator

Main system coordinator that manages all agents and workflows.

#### Initialization

```python
from orchestrator.churn_prevention_hub import ChurnPreventionOrchestrator

orchestrator = ChurnPreventionOrchestrator(
    max_retries=3,              # Retry attempts for failed operations
    enable_insights=True,       # Enable AI insights generation
    enable_parallel_processing=False,  # Future feature
    enable_email=True          # Enable email integration
)
```

#### Key Methods

##### analyze_customer()
Analyzes a single customer and generates complete retention strategy.

```python
result = orchestrator.analyze_customer(
    customer_id="CUSTOMER_001",
    customer_data=pandas_dataframe_row
)

# Returns CustomerAnalysisResult with:
# - churn_probability: float (0.0 to 1.0)
# - risk_level: str ("Low Risk", "Medium Risk", "High Risk")  
# - retention_strategy: dict with actions and rationale
# - strategy_quality_score: int (0-100)
# - processing_time_seconds: float
```

##### analyze_batch()
Processes multiple customers efficiently.

```python
batch_result = orchestrator.analyze_batch(
    customer_data=pandas_dataframe,
    customer_id_column="customer_id"  # Optional
)

# Returns BatchAnalysisResult with:
# - results: List[CustomerAnalysisResult]
# - summary: dict with success rates and statistics
# - total_processing_time: float
```

##### send_retention_email()
Sends automated retention email based on analysis.

```python
email_result = orchestrator.send_retention_email(
    customer_analysis_result=result,
    customer_email="customer@company.com",
    customer_name="John Doe"
)

# Returns EmailResult with status and delivery information
```

##### get_system_status()
Returns comprehensive system health information.

```python
status = orchestrator.get_system_status()

# Returns dict with:
# - orchestrator_status: "healthy" or "degraded"
# - agents: dict with individual agent statuses
# - configuration: dict with current settings
```

## Prediction Agent

### ChurnPredictionAgent

Machine learning component for churn risk assessment.

#### Initialization

```python
from agents.prediction_agent import ChurnPredictionAgent

agent = ChurnPredictionAgent()

# Auto-loads pre-trained model or trains new one if needed
```

#### Key Methods

##### explain_prediction()
Provides detailed prediction with SHAP explanations.

```python
explanation = agent.explain_prediction(
    customer_data=single_row_dataframe,
    customer_id="CUSTOMER_001"
)

# Returns dict with:
# - churn_probability: float
# - risk_level: str  
# - prediction_confidence: float
# - top_risk_factors: list of feature impacts
# - business_interpretation: str
# - shap_values: array of feature importances
```

##### predict_batch()
Efficient batch prediction for multiple customers.

```python
predictions = agent.predict_batch(customer_dataframe)

# Returns array of churn probabilities
```

##### get_feature_importance()
Global feature importance from the trained model.

```python
importance = agent.get_feature_importance()

# Returns dict mapping feature names to importance scores
```

#### Model Information

```python
# Check if model is trained and ready
print(agent.is_trained)  # Boolean

# Get model performance metrics
print(agent.model_metrics)  # Dict with AUC, precision, recall

# Access the underlying model
model = agent.best_model  # scikit-learn model object
```

## Insights Agent

### LangChainInsightAgent

AI-powered business context analysis using LangChain and Groq.

#### Initialization

```python
from agents.langchain_insight_agent import LangChainInsightAgent

agent = LangChainInsightAgent(provider="groq")
```

#### Key Methods

##### generate_insight()
Analyzes customer situation and provides business context.

```python
insights = agent.generate_insight(customer_summary_text)

# Returns dict with:
# - key_insights: list of main findings
# - risk_factors: list of churn drivers  
# - recommendations: list of suggested actions
# - confidence_score: float (0-1)
```

##### analyze_cohort()
Analyzes patterns across multiple customers.

```python
cohort_analysis = agent.analyze_cohort(
    customer_summaries=["customer1 summary", "customer2 summary", ...]
)

# Returns dict with:
# - common_patterns: list of shared characteristics
# - segment_insights: dict of customer segments
# - trend_analysis: dict of identified trends
```

## Strategy Agent

### StrategyAgent

Generates personalized retention strategies using AI.

#### Initialization

```python
from agents.strategy_agent import StrategyAgent

agent = StrategyAgent()
```

#### Key Methods

##### create_comprehensive_strategy()
Creates strategy using both prediction and insights data.

```python
strategy = agent.create_comprehensive_strategy(
    prediction_agent=prediction_agent,
    insights_agent=insights_agent, 
    customer_id="CUSTOMER_001",
    customer_data=dataframe_row
)

# Returns RetentionStrategy object with:
# - customer_id: str
# - summary: str (strategy overview)
# - rationale: str (reasoning)
# - actions: list of ActionItem objects
# - priority: str ("High", "Medium", "Low")
# - estimated_impact: str
# - timeline: str
```

##### create_prediction_strategy()
Fallback strategy using only prediction data.

```python
strategy = agent.create_prediction_strategy(
    prediction_agent=prediction_agent,
    customer_id="CUSTOMER_001", 
    customer_data=dataframe_row
)
```

##### validate_strategy_quality()
Assesses strategy completeness and quality.

```python
quality_check = agent.validate_strategy_quality(strategy)

# Returns dict with:
# - score: int (0-100)
# - strengths: list of positive aspects
# - improvements: list of suggested enhancements
# - completeness: float (0-1)
```

## Email Orchestrator

### ChurnEmailOrchestrator

Manages automated email campaigns and delivery.

#### Initialization

```python
from tools.resend_email_integration import ChurnEmailOrchestrator

email_orch = ChurnEmailOrchestrator()
# Automatically configures from environment variables
```

#### Key Methods

##### generate_email_from_strategy()
Creates and sends personalized email based on retention strategy.

```python
email_result = email_orch.generate_email_from_strategy(
    customer_analysis_result=analysis_result,
    customer_email="customer@company.com",
    customer_name="John Doe"
)

# Returns EmailResult with:
# - email_id: str
# - status: EmailStatus enum ("sent", "failed", "pending")
# - timestamp: datetime
# - recipient: str
# - subject: str
# - message_id: str (from email provider)
# - delivery_time: float (seconds)
# - error_message: str (if failed)
```

##### get_stats()
Returns email delivery statistics.

```python
stats = email_orch.get_stats()

# Returns dict with:
# - total_sent: int
# - successful: int
# - failed: int
# - success_rate: float (0-1)
# - provider: str
```

## Data Models

### CustomerAnalysisResult

Complete analysis result for a single customer.

```python
@dataclass
class CustomerAnalysisResult:
    customer_id: str
    status: ProcessingStatus  # PENDING, PROCESSING, COMPLETED, FAILED, PARTIAL
    timestamp: datetime
    
    # Prediction results
    churn_probability: Optional[float]
    risk_level: Optional[str]  # "Low Risk", "Medium Risk", "High Risk"
    prediction_explanation: Optional[Dict]
    
    # Insights results  
    business_insights: Optional[Dict]
    
    # Strategy results
    retention_strategy: Optional[Dict]
    strategy_quality_score: Optional[int]  # 0-100
    
    # Processing metadata
    processing_time_seconds: Optional[float]
    errors: List[str]
    warnings: List[str]
```

### RetentionStrategy

AI-generated retention strategy structure.

```python
@dataclass
class RetentionStrategy:
    customer_id: str
    summary: str
    rationale: str
    actions: List[ActionItem]
    priority: str  # "High", "Medium", "Low"
    estimated_impact: str
    timeline: str
    
    def model_dump(self) -> dict:
        # Converts to dictionary for storage/transmission
```

### ActionItem

Individual action within a retention strategy.

```python
@dataclass 
class ActionItem:
    action: str
    description: str
    owner: str  # "Customer Success", "Sales", "Support", etc.
    timeline: str  # "Immediate", "This week", "This month"
    priority: str  # "High", "Medium", "Low"
```

## Usage Examples

### Complete Workflow

```python
from orchestrator.churn_prevention_hub import ChurnPreventionOrchestrator
import pandas as pd

# Initialize system
orchestrator = ChurnPreventionOrchestrator(enable_email=True)

# Load customer data
df = pd.read_csv("customer_data.csv")
customer_row = df.iloc[0:1]  # Single customer

# Analyze customer
result = orchestrator.analyze_customer("CUST_001", customer_row)

print(f"Churn Risk: {result.churn_probability:.1%}")
print(f"Risk Level: {result.risk_level}")
print(f"Strategy Quality: {result.strategy_quality_score}/100")

# Send retention email
if result.retention_strategy:
    email_result = orchestrator.send_retention_email(
        result,
        "customer@email.com",
        "Customer Name"
    )
    print(f"Email Status: {email_result.status.value}")
```

### Batch Processing

```python
# Process multiple customers
batch_data = df.head(10)
batch_result = orchestrator.analyze_batch(batch_data)

print(f"Processed: {len(batch_result.results)} customers")
print(f"Success Rate: {batch_result.summary['success_rate']:.1%}")
print(f"High Risk Customers: {batch_result.summary['risk_distribution'].get('High Risk', 0)}")

# Send emails to high-risk customers
high_risk_customers = [
    r for r in batch_result.results 
    if r.risk_level == "High Risk" and r.retention_strategy
]

for customer_result in high_risk_customers:
    email_result = orchestrator.send_retention_email(
        customer_result,
        f"{customer_result.customer_id}@company.com",
        f"Customer {customer_result.customer_id}"
    )
```

### Error Handling

```python
try:
    result = orchestrator.analyze_customer("CUST_001", customer_data)
    
    if result.status.value == "failed":
        print(f"Analysis failed: {result.errors}")
    elif result.status.value == "partial":
        print(f"Partial success with warnings: {result.warnings}")
    else:
        print("Analysis completed successfully")
        
except Exception as e:
    print(f"System error: {e}")
```

### System Monitoring

```python
# Check system health
status = orchestrator.get_system_status()

print(f"System Status: {status['orchestrator_status']}")
print(f"Prediction Agent: {status['agents']['prediction_agent']['status']}")
print(f"Email Integration: {status['agents']['email_orchestrator']['status']}")

# Monitor performance
if hasattr(orchestrator, 'email_orchestrator'):
    email_stats = orchestrator.email_orchestrator.get_stats()
    print(f"Email Success Rate: {email_stats['success_rate']:.1%}")
```

## Configuration

### Environment Variables

All configuration is managed through environment variables:

```bash
# Required
GROQ_API_KEY=gsk_your-groq-api-key
RESEND_API_KEY=re_your-resend-api-key

# Optional customization
COMPANY_NAME=Your Company Name
SENDER_NAME=Customer Success Team
RESEND_FROM_EMAIL=support@yourdomain.com
CALENDAR_LINK=https://calendly.com/your-team
```

### Feature Flags

Enable/disable components via orchestrator initialization:

```python
orchestrator = ChurnPreventionOrchestrator(
    enable_insights=True,   # AI insights generation
    enable_email=True,      # Email automation
    max_retries=3          # Retry attempts for failures
)
```

This API reference provides the foundation for integrating and extending the churn prevention system.