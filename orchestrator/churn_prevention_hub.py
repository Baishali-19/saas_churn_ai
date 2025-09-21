import os
import sys
import logging
import asyncio
from typing import Dict, List, Optional, Any
from datetime import datetime
from dataclasses import dataclass
from enum import Enum
import pandas as pd


try:
    from tools.resend_email_integration import ChurnEmailOrchestrator
    EMAIL_INTEGRATION_AVAILABLE = True
except ImportError as e:
    print(f"⚠️ Email integration not available: {e}")
    EMAIL_INTEGRATION_AVAILABLE = False

# Add parent directory to path for imports
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from agents.prediction_agent import ChurnPredictionAgent
from agents.langchain_insight_agent import LangChainInsightAgent
from agents.strategy_agent import StrategyAgent

# Setup logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# ======================
# Data Models
# ======================

class ProcessingStatus(Enum):
    PENDING = "pending"
    PROCESSING = "processing"
    COMPLETED = "completed"
    FAILED = "failed"
    PARTIAL = "partial"

@dataclass
class CustomerAnalysisResult:
    """Complete analysis result for a single customer"""
    customer_id: str
    status: ProcessingStatus
    timestamp: datetime
    
    # Prediction results
    churn_probability: Optional[float] = None
    risk_level: Optional[str] = None
    prediction_explanation: Optional[Dict] = None
    
    # Insights results
    business_insights: Optional[Dict] = None
    
    # Strategy results
    retention_strategy: Optional[Dict] = None
    strategy_quality_score: Optional[int] = None
    
    # Processing metadata
    processing_time_seconds: Optional[float] = None
    errors: List[str] = None
    warnings: List[str] = None

class BatchAnalysisResult:
    """Results for batch processing multiple customers"""
    def __init__(self):
        self.results: List[CustomerAnalysisResult] = []
        self.summary: Dict[str, Any] = {}
        self.total_processing_time: float = 0
        self.start_time: datetime = datetime.now()
        self.end_time: Optional[datetime] = None

# ======================
# Main Orchestrator
# ======================

class ChurnPreventionOrchestrator:
    """
    Central orchestrator for churn prevention workflow.
    Coordinates prediction, insights, and strategy agents.
    """
    
    def __init__(self, 
                max_retries: int = 3,
                enable_insights: bool = True,
                enable_parallel_processing: bool = False,
                enable_email: bool = True):  # ← NEW parameter
        """
        Initialize the orchestrator with all agents
        
        Args:
            max_retries: Maximum retry attempts for failed operations
            enable_insights: Whether to run insights agent (can be disabled for speed)
            enable_parallel_processing: Enable async processing (future feature)
            enable_email: Whether to enable email sending capabilities
        """
        self.max_retries = max_retries
        self.enable_insights = enable_insights
        self.enable_parallel_processing = enable_parallel_processing
        self.enable_email = enable_email  # ← NEW
        
        # Initialize agents
        self.agents = {}
        self.agent_status = {}
        
        # Initialize email orchestrator (NEW)
        self.email_orchestrator = None
        if self.enable_email and EMAIL_INTEGRATION_AVAILABLE:
            try:
                self.email_orchestrator = ChurnEmailOrchestrator()
                logger.info("✅ Email orchestrator initialized")
            except Exception as e:
                logger.warning(f"⚠️ Email orchestrator failed to initialize: {e}")
        
        logger.info("Initializing Churn Prevention Orchestrator...")
        self._initialize_agents()

    def send_retention_email(self, 
                        customer_analysis_result,
                        customer_email: str,
                        customer_name: str = "Valued Customer"):
        """
        Send retention email based on analysis result
        
        Args:
            customer_analysis_result: Result from analyze_customer()
            customer_email: Customer's email address
            customer_name: Customer's name
            
        Returns:
            EmailResult or None if email not sent
        """
        if not self.email_orchestrator:
            logger.warning("Email orchestrator not available")
            return None
        
        if not customer_analysis_result.retention_strategy:
            logger.warning(f"No retention strategy for {customer_analysis_result.customer_id}")
            return None
        
        try:
            email_result = self.email_orchestrator.generate_email_from_strategy(
                customer_analysis_result=customer_analysis_result,
                customer_email=customer_email,
                customer_name=customer_name
            )
            
            if email_result and email_result.status.value == 'sent':
                logger.info(f"✅ Email sent to {customer_email} for {customer_analysis_result.customer_id}")
            else:
                logger.warning(f"⚠️ Email not sent to {customer_email}")
            
            return email_result
            
        except Exception as e:
            logger.error(f"❌ Email sending failed for {customer_analysis_result.customer_id}: {e}")
            return None


        
    def _initialize_agents(self):
        """Initialize all AI agents with error handling"""
        
        # Initialize Prediction Agent
        try:
            prediction_agent = ChurnPredictionAgent()
            
            # Fix: Ensure the agent knows it's trained when model is loaded
            if hasattr(prediction_agent, 'best_model') and prediction_agent.best_model is not None:
                prediction_agent.is_trained = True
                logger.info("Prediction agent model loaded and marked as trained")
            
            self.agents['prediction'] = prediction_agent
            self.agent_status['prediction'] = True
            logger.info("✅ Prediction Agent initialized")
        except Exception as e:
            logger.error(f"❌ Failed to initialize Prediction Agent: {e}")
            self.agent_status['prediction'] = False
        
        # Initialize Insights Agent (optional)
        if self.enable_insights:
            try:
                if not os.getenv("GROQ_API_KEY"):
                    raise ValueError("GROQ_API_KEY required for Insights Agent")
                
                self.agents['insights'] = LangChainInsightAgent(provider="groq")
                self.agent_status['insights'] = True
                logger.info("✅ Insights Agent initialized")
            except Exception as e:
                logger.error(f"❌ Failed to initialize Insights Agent: {e}")
                self.agent_status['insights'] = False
        
        # Initialize Strategy Agent
        try:
            if not os.getenv("GROQ_API_KEY"):
                raise ValueError("GROQ_API_KEY required for Strategy Agent")
            
            self.agents['strategy'] = StrategyAgent()
            self.agent_status['strategy'] = True
            logger.info("✅ Strategy Agent initialized")
        except Exception as e:
            logger.error(f"❌ Failed to initialize Strategy Agent: {e}")
            self.agent_status['strategy'] = False
    
    def get_system_status(self) -> Dict[str, Any]:
        """Get current system status and agent health"""
        
        return {
            'orchestrator_status': 'healthy' if any(self.agent_status.values()) else 'degraded',
            'agents': {
                'prediction_agent': {
                    'status': 'active' if self.agent_status.get('prediction') else 'inactive',
                    'model_loaded': hasattr(self.agents.get('prediction'), 'best_model') and 
                                self.agents.get('prediction').best_model is not None if self.agents.get('prediction') else False
                },
                'insights_agent': {
                    'status': 'active' if self.agent_status.get('insights') else 'inactive',
                    'enabled': self.enable_insights
                },
                'strategy_agent': {
                    'status': 'active' if self.agent_status.get('strategy') else 'inactive',
                    'model': getattr(self.agents.get('strategy'), 'model_name', None) if self.agents.get('strategy') else None
                },
                # ← ADD THIS NEW SECTION:
                'email_orchestrator': {
                    'status': 'active' if self.email_orchestrator else 'inactive',
                    'enabled': self.enable_email,
                    'available': EMAIL_INTEGRATION_AVAILABLE,
                    'stats': self.email_orchestrator.get_stats() if self.email_orchestrator else {}
                }
            },
            'configuration': {
                'max_retries': self.max_retries,
                'insights_enabled': self.enable_insights,
                'parallel_processing': self.enable_parallel_processing,
                'email_enabled': self.enable_email  # ← NEW
            }
        }
    
    def analyze_customer(self, customer_id: str, customer_data: pd.DataFrame) -> CustomerAnalysisResult:
        """
        Complete analysis workflow for a single customer
        
        Args:
            customer_id: Unique customer identifier
            customer_data: Customer feature data (single row DataFrame)
            
        Returns:
            CustomerAnalysisResult with complete analysis
        """
        start_time = datetime.now()
        result = CustomerAnalysisResult(
            customer_id=customer_id,
            status=ProcessingStatus.PROCESSING,
            timestamp=start_time,
            errors=[],
            warnings=[]
        )
        
        logger.info(f"Starting analysis for customer: {customer_id}")
        
        try:
            # Step 1: Prediction Analysis
            if self.agent_status.get('prediction'):
                result = self._run_prediction_analysis(result, customer_data)
            else:
                result.errors.append("Prediction agent not available")
                result.warnings.append("Skipping prediction analysis")
            
            # Step 2: Business Insights (if enabled and prediction succeeded)
            if (self.enable_insights and 
                self.agent_status.get('insights') and 
                result.prediction_explanation):
                result = self._run_insights_analysis(result, customer_data)
            elif not self.enable_insights:
                result.warnings.append("Insights analysis disabled")
            elif not self.agent_status.get('insights'):
                result.errors.append("Insights agent not available")
            
            # Step 3: Strategy Generation
            if (self.agent_status.get('strategy') and 
                result.prediction_explanation):
                result = self._run_strategy_generation(result, customer_data)
            else:
                result.errors.append("Strategy agent not available or prediction failed")
            
            # Determine final status
            if result.errors:
                result.status = ProcessingStatus.PARTIAL if result.prediction_explanation else ProcessingStatus.FAILED
            else:
                result.status = ProcessingStatus.COMPLETED
            
        except Exception as e:
            logger.error(f"Unexpected error analyzing customer {customer_id}: {e}")
            result.errors.append(f"Unexpected error: {str(e)}")
            result.status = ProcessingStatus.FAILED
        
        # Calculate processing time
        end_time = datetime.now()
        result.processing_time_seconds = (end_time - start_time).total_seconds()
        
        logger.info(f"Completed analysis for {customer_id} - Status: {result.status.value} - Time: {result.processing_time_seconds:.2f}s")
        
        return result
    
    def _run_prediction_analysis(self, result: CustomerAnalysisResult, customer_data: pd.DataFrame) -> CustomerAnalysisResult:
        """Run prediction agent analysis with retry logic"""
        
        prediction_agent = self.agents['prediction']
        
        for attempt in range(self.max_retries):
            try:
                logger.debug(f"Prediction attempt {attempt + 1} for {result.customer_id}")
                
                # Get prediction explanation
                explanation = prediction_agent.explain_prediction(customer_data, result.customer_id)
                
                # Extract key information
                result.churn_probability = explanation.get('churn_probability')
                result.risk_level = explanation.get('risk_level')
                result.prediction_explanation = explanation
                
                logger.debug(f"Prediction successful - Risk: {result.risk_level}, Probability: {result.churn_probability:.1%}")
                break
                
            except Exception as e:
                logger.warning(f"Prediction attempt {attempt + 1} failed for {result.customer_id}: {e}")
                if attempt == self.max_retries - 1:
                    result.errors.append(f"Prediction failed after {self.max_retries} attempts: {str(e)}")
        
        return result
    
    def _run_insights_analysis(self, result: CustomerAnalysisResult, customer_data: pd.DataFrame) -> CustomerAnalysisResult:
        """Run insights agent analysis with retry logic"""
        
        insights_agent = self.agents['insights']
        
        # Prepare data for insights
        customer_summary = self._format_customer_for_insights(result)
        
        for attempt in range(self.max_retries):
            try:
                logger.debug(f"Insights attempt {attempt + 1} for {result.customer_id}")
                
                # Generate insights
                insights = insights_agent.generate_insight(customer_summary)
                result.business_insights = insights
                
                logger.debug(f"Insights generation successful for {result.customer_id}")
                break
                
            except Exception as e:
                logger.warning(f"Insights attempt {attempt + 1} failed for {result.customer_id}: {e}")
                if attempt == self.max_retries - 1:
                    result.errors.append(f"Insights failed after {self.max_retries} attempts: {str(e)}")
        
        return result
    
    def _run_strategy_generation(self, result: CustomerAnalysisResult, customer_data: pd.DataFrame) -> CustomerAnalysisResult:
        """Run strategy agent with retry logic"""
        
        strategy_agent = self.agents['strategy']
        prediction_agent = self.agents['prediction']
        insights_agent = self.agents.get('insights')
        
        for attempt in range(self.max_retries):
            try:
                logger.debug(f"Strategy attempt {attempt + 1} for {result.customer_id}")
                
                # Generate strategy using available agents
                if insights_agent and result.business_insights:
                    # Use comprehensive strategy with both prediction and insights
                    strategy = strategy_agent.create_comprehensive_strategy(
                        prediction_agent=prediction_agent,
                        insights_agent=insights_agent,
                        customer_id=result.customer_id,
                        customer_data=customer_data
                    )
                else:
                    # Use prediction-only strategy
                    strategy = strategy_agent.create_prediction_strategy(
                        prediction_agent=prediction_agent,
                        customer_id=result.customer_id,
                        customer_data=customer_data
                    )
                
                if strategy:
                    # Validate strategy quality
                    quality_check = strategy_agent.validate_strategy_quality(strategy)
                    
                    result.retention_strategy = strategy.model_dump()
                    result.strategy_quality_score = quality_check['score']
                    
                    logger.debug(f"Strategy generation successful - Quality: {quality_check['score']}/100")
                else:
                    raise ValueError("Strategy generation returned None")
                
                break
                
            except Exception as e:
                logger.warning(f"Strategy attempt {attempt + 1} failed for {result.customer_id}: {e}")
                if attempt == self.max_retries - 1:
                    result.errors.append(f"Strategy failed after {self.max_retries} attempts: {str(e)}")
        
        return result
    
    def _format_customer_for_insights(self, result: CustomerAnalysisResult) -> str:
        """Format customer data for insights agent"""
        
        summary_parts = []
        
        if result.prediction_explanation:
            explanation = result.prediction_explanation
            summary_parts.append(f"Customer {result.customer_id} has {result.churn_probability:.1%} churn probability ({result.risk_level} risk)")
            
            if explanation.get('business_interpretation'):
                summary_parts.append(explanation['business_interpretation'])
            
            if explanation.get('top_risk_factors'):
                factors = explanation['top_risk_factors'][:3]
                factor_list = [f"{f['feature']} ({f['direction']})" for f in factors]
                summary_parts.append(f"Key risk factors: {', '.join(factor_list)}")
        
        return ". ".join(summary_parts)
    
    def analyze_batch(self, customer_data: pd.DataFrame, customer_id_column: str = None) -> BatchAnalysisResult:
        """
        Analyze multiple customers in batch
        
        Args:
            customer_data: DataFrame with multiple customers
            customer_id_column: Column name for customer IDs (uses index if None)
            
        Returns:
            BatchAnalysisResult with all customer analyses
        """
        batch_result = BatchAnalysisResult()
        
        # Determine customer IDs
        if customer_id_column and customer_id_column in customer_data.columns:
            customer_ids = customer_data[customer_id_column].tolist()
        else:
            customer_ids = [f"CUSTOMER_{idx}" for idx in customer_data.index]
        
        logger.info(f"Starting batch analysis for {len(customer_ids)} customers")
        
        # Process each customer
        for i, customer_id in enumerate(customer_ids):
            logger.info(f"Processing customer {i+1}/{len(customer_ids)}: {customer_id}")
            
            # Get customer data row
            customer_row = customer_data.iloc[[i]]
            
            # Analyze customer
            result = self.analyze_customer(customer_id, customer_row)
            batch_result.results.append(result)
        
        # Calculate batch summary
        batch_result.end_time = datetime.now()
        batch_result.total_processing_time = (batch_result.end_time - batch_result.start_time).total_seconds()
        
        # Generate summary statistics
        batch_result.summary = self._generate_batch_summary(batch_result.results)
        
        logger.info(f"Batch analysis completed - {len(customer_ids)} customers in {batch_result.total_processing_time:.2f}s")
        
        return batch_result
    
    def _generate_batch_summary(self, results: List[CustomerAnalysisResult]) -> Dict[str, Any]:
        """Generate summary statistics for batch processing"""
        
        total_customers = len(results)
        if total_customers == 0:
            return {}
        
        # Status distribution
        status_counts = {}
        for status in ProcessingStatus:
            status_counts[status.value] = sum(1 for r in results if r.status == status)
        
        # Risk level distribution
        risk_levels = [r.risk_level for r in results if r.risk_level]
        risk_distribution = {}
        for risk in set(risk_levels):
            risk_distribution[risk] = risk_levels.count(risk)
        
        # Performance metrics
        successful_results = [r for r in results if r.status == ProcessingStatus.COMPLETED]
        processing_times = [r.processing_time_seconds for r in results if r.processing_time_seconds]
        
        return {
            'total_customers': total_customers,
            'status_distribution': status_counts,
            'success_rate': len(successful_results) / total_customers if total_customers > 0 else 0,
            'risk_distribution': risk_distribution,
            'average_processing_time': sum(processing_times) / len(processing_times) if processing_times else 0,
            'total_errors': sum(len(r.errors) for r in results if r.errors),
            'total_warnings': sum(len(r.warnings) for r in results if r.warnings)
        }

# ======================
# Testing and Demo
# ======================

def test_orchestrator():
    """Test the orchestrator with sample data"""
    
    print("🚀 Testing Churn Prevention Orchestrator")
    print("=" * 50)
    
    try:
        # Initialize orchestrator
        orchestrator = ChurnPreventionOrchestrator(
            max_retries=2,
            enable_insights=True
        )
        
        # Check system status
        status = orchestrator.get_system_status()
        print(f"System Status: {status['orchestrator_status']}")
        
        for agent_name, agent_info in status['agents'].items():
            print(f"  {agent_name}: {agent_info['status']}")
        
        if status['orchestrator_status'] == 'degraded':
            print("⚠️ System is degraded - some agents may not be available")
        
        # Load test data (reuse your existing data loading logic)
        sys.path.append('..')
        from utils.data_processor import SaaSDataProcessor
        
        processor = SaaSDataProcessor()
        df = processor.load_and_transform_data('data/WA_Fn-UseC_-Telco-Customer-Churn.csv')
        X, y = processor.prepare_features(df)
        X_train, X_test, y_train, y_test = processor.split_data(X, y)
        
        # Test single customer analysis
        print(f"\n📊 Testing Single Customer Analysis...")
        customer_data = X_test.iloc[[0]]
        
        result = orchestrator.analyze_customer("TEST_CUSTOMER_001", customer_data)
        
        print(f"Result: {result.status.value}")
        print(f"Processing time: {result.processing_time_seconds:.2f}s")
        
        if result.churn_probability:
            print(f"Churn probability: {result.churn_probability:.1%}")
            print(f"Risk level: {result.risk_level}")
        
        if result.strategy_quality_score:
            print(f"Strategy quality: {result.strategy_quality_score}/100")
        
        if result.errors:
            print(f"Errors: {result.errors}")
        
        # Test batch analysis (small sample)
        print(f"\n📊 Testing Batch Analysis...")
        batch_data = X_test.head(3)
        
        batch_result = orchestrator.analyze_batch(batch_data)
        
        print(f"Batch completed: {len(batch_result.results)} customers")
        print(f"Success rate: {batch_result.summary['success_rate']:.1%}")
        print(f"Total time: {batch_result.total_processing_time:.2f}s")
        
        print(f"\n✅ Orchestrator test completed successfully!")
        
        return orchestrator, result, batch_result
        
    except Exception as e:
        print(f"❌ Orchestrator test failed: {e}")
        return None, None, None

if __name__ == "__main__":
    test_orchestrator()