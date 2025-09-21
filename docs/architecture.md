# System Architecture

## Overview

The AI-Powered Customer Churn Prevention System is built using a modular, agent-based architecture that separates concerns and enables independent development and testing of each component.

## Core Components

### 1. Orchestrator Hub (`orchestrator/churn_prevention_hub.py`)

The central coordinator that manages the entire workflow and handles:

- **Agent Coordination**: Manages communication between prediction, insights, and strategy agents
- **Error Handling**: Implements retry logic and graceful failure handling
- **Performance Monitoring**: Tracks processing times and success rates
- **Batch Processing**: Handles multiple customer analyses efficiently
- **Status Management**: Maintains system health and component status

**Key Methods:**
- `analyze_customer()` - Single customer analysis workflow
- `analyze_batch()` - Multiple customer batch processing
- `send_retention_email()` - Email campaign execution
- `get_system_status()` - System health monitoring

### 2. Prediction Agent (`agents/prediction_agent.py`)

Machine learning component responsible for churn risk assessment:

**Features:**
- **Model Selection**: Compares Random Forest, XGBoost, LightGBM, and Gradient Boosting
- **Risk Categorization**: Low/Medium/High risk classification
- **Feature Importance**: SHAP-based explainability
- **Model Persistence**: Save/load trained models
- **Performance Metrics**: AUC, precision, recall tracking

**Data Flow:**
```
Customer Data → Feature Engineering → Model Prediction → Risk Assessment → SHAP Explanation
```

### 3. Insights Agent (`agents/langchain_insight_agent.py`)

AI-powered business context analysis using LangChain and Groq:

**Capabilities:**
- **Pattern Recognition**: Identifies customer behavior patterns
- **Business Context**: Translates ML predictions to business insights
- **Risk Factor Analysis**: Explains key churn drivers
- **Structured Output**: JSON-formatted insights for downstream processing

**LLM Integration:**
- **Provider**: Groq (high-speed inference)
- **Model**: llama-3.3-70b-versatile
- **Framework**: LangChain for prompt management

### 4. Strategy Agent (`agents/strategy_agent.py`)

Generates personalized retention strategies based on predictions and insights:

**Strategy Generation:**
- **Personalization**: Customer-specific action plans
- **Quality Scoring**: 0-100 strategy quality assessment
- **Action Planning**: Specific, actionable retention steps
- **Multi-format Output**: JSON and Markdown export

**Integration Modes:**
- **Comprehensive**: Uses both prediction and insights data
- **Prediction-only**: Fallback mode when insights unavailable

### 5. Email Orchestrator (`tools/resend_email_integration.py`)

Automated email campaign management:

**Email Features:**
- **Template System**: Jinja2-based dynamic templates
- **Multiple Types**: Retention offers, support outreach, feedback requests
- **Professional Delivery**: Resend API integration
- **Performance Tracking**: Delivery statistics and error handling

**Template Types:**
- `retention_offer` - Discount/pricing strategies
- `support_outreach` - Help and training offers
- `feedback_request` - Survey and consultation invitations

## Data Flow Architecture

### Single Customer Analysis

```
1. Customer Data Input
   ↓
2. Prediction Agent
   - ML model inference
   - Risk categorization
   - SHAP explanations
   ↓
3. Insights Agent (Optional)
   - LLM analysis
   - Business context
   - Pattern identification
   ↓
4. Strategy Agent
   - Retention plan generation
   - Quality assessment
   - Action prioritization
   ↓
5. Email Orchestrator (Optional)
   - Template selection
   - Content personalization
   - Email delivery
```

### Batch Processing Flow

```
Customer Dataset
   ↓
Orchestrator Hub
   ├── Customer 1 → Full Analysis Pipeline
   ├── Customer 2 → Full Analysis Pipeline
   ├── Customer 3 → Full Analysis Pipeline
   └── ...
   ↓
Batch Results Aggregation
   - Success rates
   - Processing times
   - Error summaries
```

## Error Handling Strategy

### Retry Logic
- **Configurable Retries**: Default 3 attempts per operation
- **Exponential Backoff**: Increasing delays between retries
- **Graceful Degradation**: Partial results when some components fail

### Failure Modes
- **Component Isolation**: Single component failure doesn't crash system
- **Status Tracking**: Detailed error logging and status reporting
- **Fallback Options**: Alternative workflows when primary paths fail

## Configuration Management

### Environment Variables
All sensitive configuration managed through `.env` file:
- **API Keys**: Groq, Resend authentication
- **Company Settings**: Branding and contact information
- **Feature Flags**: Enable/disable components

### Agent Configuration
- **Model Parameters**: ML model hyperparameters
- **LLM Settings**: Model selection, temperature, token limits
- **Email Templates**: Customizable message templates

## Scalability Considerations

### Current Architecture
- **Synchronous Processing**: Sequential customer analysis
- **In-Memory State**: No persistent storage
- **Single-threaded**: One customer at a time

### Future Scaling Options
- **Async Processing**: Concurrent customer analysis
- **Database Integration**: Persistent customer history
- **Queue Systems**: Batch job management
- **Caching Layer**: Repeated analysis optimization

## Integration Points

### External APIs
- **Groq**: LLM inference for insights and strategies
- **Resend**: Email delivery service
- **Future**: CRM systems, calendar APIs, SMS services

### Internal Interfaces
- **Agent Communication**: Standardized data structures
- **Error Propagation**: Consistent error handling
- **Logging**: Unified logging across components

## Security Architecture

### API Key Management
- **Environment Variables**: No hardcoded credentials
- **Access Control**: Component-level API key isolation
- **Rotation Support**: Easy credential updates

### Data Handling
- **In-Memory Processing**: No persistent customer data
- **Logging Controls**: Configurable log levels
- **Error Sanitization**: Sensitive data exclusion from logs

## Performance Characteristics

### Typical Processing Times
- **Single Customer**: ~4 seconds end-to-end
- **ML Prediction**: ~100ms per customer
- **LLM Insights**: ~1-2 seconds per customer
- **Strategy Generation**: ~1-2 seconds per customer
- **Email Delivery**: ~1 second per email

### Resource Requirements
- **Memory**: ~500MB for loaded models
- **CPU**: Moderate during ML inference
- **Network**: Dependent on external API calls
- **Storage**: Minimal (models + logs only)

## Monitoring and Observability

### Built-in Metrics
- **Success Rates**: Component and end-to-end
- **Processing Times**: Per-component and total
- **Error Tracking**: Detailed error logs
- **System Health**: Component status monitoring

### Logging Strategy
- **Structured Logging**: JSON-formatted logs
- **Log Levels**: INFO, WARNING, ERROR
- **Component Identification**: Clear source attribution
- **Performance Tracking**: Timing information

This architecture provides a solid foundation for production deployment while maintaining flexibility for future enhancements and integrations.