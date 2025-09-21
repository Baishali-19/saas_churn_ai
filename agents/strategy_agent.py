# import os
# import json
# import logging
# import re
# from typing import List, Optional, Dict, Any
# from datetime import datetime
# from pydantic import BaseModel, ValidationError, Field
# from langchain_groq import ChatGroq
# from langchain.prompts import PromptTemplate

# # Setup logging
# logging.basicConfig(level=logging.INFO)
# logger = logging.getLogger(__name__)

# # ==========================
# # 📌 Pydantic Schemas
# # ==========================

# class RiskAssessment(BaseModel):
#     probability: float = Field(ge=0.0, le=1.0, description="Churn probability between 0 and 1")
#     level: str = Field(pattern="^(Low|Medium|High)$", description="Risk level")
#     urgency: str = Field(pattern="^(Low|Medium|High)$", description="Urgency level")

# class Action(BaseModel):
#     action: str = Field(min_length=10, description="Specific action to take")
#     timeline: str = Field(min_length=3, description="When to execute this action")
#     team: str = Field(min_length=2, description="Responsible team")
#     impact: str = Field(min_length=10, description="Expected impact")
#     priority: Optional[str] = Field(pattern="^(Low|Medium|High|Critical)$", description="Action priority")

# class Monitoring(BaseModel):
#     metrics: List[str] = Field(min_items=1, description="Metrics to monitor")
#     frequency: str = Field(min_length=3, description="Monitoring frequency")
#     owner: str = Field(min_length=2, description="Person responsible")

# class Escalation(BaseModel):
#     trigger: str = Field(min_length=10, description="What triggers this escalation")
#     responsible: str = Field(min_length=2, description="Who handles escalation")
#     timeline: str = Field(min_length=3, description="How quickly to escalate")

# class ChurnStrategy(BaseModel):
#     risk_assessment: RiskAssessment
#     actions: List[Action] = Field(min_items=1, max_items=8)
#     monitoring: List[Monitoring] = Field(min_items=1, max_items=3)
#     escalation_plan: List[Escalation] = Field(min_items=1, max_items=3)

# # ==========================
# # 📌 Strategy Agent
# # ==========================

# class StrategyAgent:
#     """AI-powered churn mitigation strategy generator using LangChain + Groq"""
    
#     def __init__(self, model_name: str = "llama-3.3-70b-versatile", temperature: float = 0.2):
#         """Initialize the strategy agent with Groq"""
        
#         self.model_name = model_name
#         self.temperature = temperature
        
#         # Initialize Groq LLM
#         groq_api_key = os.getenv("GROQ_API_KEY")
#         if not groq_api_key:
#             raise ValueError("GROQ_API_KEY environment variable is required!")
        
#         self.llm = ChatGroq(
#             groq_api_key=groq_api_key,
#             model=model_name,
#             temperature=temperature,
#             max_tokens=1500
#         )
        
#         # Create prompt template
#         self._create_strategy_prompt()
        
#         # Cache for strategies
#         self.strategy_cache = {}
    
#     def _create_strategy_prompt(self):
#         """Create LangChain prompt template for strategy generation"""
        
#         self.strategy_prompt = PromptTemplate(
#             input_variables=["customer_context", "prediction_data", "insights_data", "risk_focus"],
#             template="""You are an expert SaaS customer retention strategist. Create a comprehensive, actionable churn mitigation strategy.

# CUSTOMER CONTEXT:
# {customer_context}

# PREDICTION ANALYSIS:
# {prediction_data}

# BUSINESS INSIGHTS:
# {insights_data}

# STRATEGY FOCUS: {risk_focus}

# Create a JSON strategy response with this EXACT structure (respond with ONLY valid JSON, no markdown or explanations):

# {{
#   "risk_assessment": {{
#     "probability": 0.85,
#     "level": "High",
#     "urgency": "High"
#   }},
#   "actions": [
#     {{
#       "action": "Schedule immediate customer success call to understand concerns",
#       "timeline": "Within 24 hours",
#       "team": "Customer Success",
#       "impact": "Direct engagement to address concerns and demonstrate value",
#       "priority": "Critical"
#     }},
#     {{
#       "action": "Analyze usage patterns and identify underutilized features",
#       "timeline": "Within 48 hours", 
#       "team": "Product Analytics",
#       "impact": "Identify opportunities to increase platform value",
#       "priority": "High"
#     }},
#     {{
#       "action": "Prepare retention offer with service credit or discount",
#       "timeline": "Within 3 days",
#       "team": "Account Management", 
#       "impact": "Provide immediate value and buy time for relationship building",
#       "priority": "Medium"
#     }}
#   ],
#   "monitoring": [
#     {{
#       "metrics": ["login_frequency", "feature_usage", "support_interactions"],
#       "frequency": "Daily",
#       "owner": "CS Manager"
#     }}
#   ],
#   "escalation_plan": [
#     {{
#       "trigger": "No response to outreach within 48 hours",
#       "responsible": "Senior CS Director", 
#       "timeline": "Immediate"
#     }}
#   ]
# }}

# Ensure all actions are specific, measurable, and appropriate for the risk level."""
#         )
    
#     def create_comprehensive_strategy(self, prediction_agent, insights_agent, customer_id: str, customer_data) -> Optional[ChurnStrategy]:
#         """Create strategy using both prediction and insights agents"""
        
#         try:
#             # Get prediction analysis
#             prediction_explanation = prediction_agent.explain_prediction(customer_data, customer_id)
            
#             # Format customer data for insights
#             customer_summary = self._format_customer_for_insights(customer_data, prediction_explanation)
            
#             # Get business insights
#             insights = insights_agent.generate_insight(customer_summary)
            
#             # Generate comprehensive strategy
#             return self.generate_strategy_from_agents(
#                 customer_id=customer_id,
#                 prediction_data=prediction_explanation,
#                 insights_data=insights,
#                 customer_context=self._build_customer_context(customer_data, prediction_explanation)
#             )
            
#         except Exception as e:
#             logger.error(f"Failed to create comprehensive strategy for {customer_id}: {e}")
#             return None
    
#     def create_prediction_strategy(self, prediction_agent, customer_id: str, customer_data) -> Optional[ChurnStrategy]:
#         """Create strategy using only prediction agent (fallback if insights agent not available)"""
        
#         try:
#             # Get prediction analysis
#             prediction_explanation = prediction_agent.explain_prediction(customer_data, customer_id)
            
#             # Generate strategy with prediction data only
#             return self.generate_strategy_from_agents(
#                 customer_id=customer_id,
#                 prediction_data=prediction_explanation,
#                 insights_data=None,
#                 customer_context=self._build_customer_context(customer_data, prediction_explanation)
#             )
            
#         except Exception as e:
#             logger.error(f"Failed to create prediction strategy for {customer_id}: {e}")
#             return None
    
#     def generate_strategy_from_agents(self, customer_id: str, prediction_data: Dict, 
#                                     insights_data: Optional[Dict], customer_context: Dict) -> Optional[ChurnStrategy]:
#         """Generate strategy using LangChain prompt with agent data"""
        
#         # Build context strings for prompt
#         customer_context_str = self._format_customer_context(customer_context)
#         prediction_str = self._format_prediction_data(prediction_data)
#         insights_str = self._format_insights_data(insights_data) if insights_data else "No additional business insights available."
#         risk_focus = self._determine_risk_focus(prediction_data.get('risk_level', 'Medium'))
        
#         # Check cache
#         cache_key = hash(f"{customer_id}_{prediction_str}_{insights_str}")
#         if cache_key in self.strategy_cache:
#             logger.info("Returning cached strategy")
#             return self.strategy_cache[cache_key]
        
#         try:
#             # Generate strategy using LangChain prompt
#             formatted_prompt = self.strategy_prompt.format(
#                 customer_context=customer_context_str,
#                 prediction_data=prediction_str,
#                 insights_data=insights_str,
#                 risk_focus=risk_focus
#             )
            
#             # Get LLM response
#             response = self.llm.invoke(formatted_prompt)
#             raw_text = response.content if hasattr(response, "content") else str(response)
            
#             logger.info(f"Generated strategy for {customer_id}")
            
#             # Parse and validate response
#             strategy_json = self._extract_json_from_response(raw_text)
#             strategy = ChurnStrategy(**strategy_json)
            
#             # Cache result
#             self.strategy_cache[cache_key] = strategy
            
#             return strategy
            
#         except (json.JSONDecodeError, ValidationError) as e:
#             logger.error(f"Failed to parse strategy response: {e}")
#             logger.error(f"Raw response: {raw_text[:300]}...")
#             return None
#         except Exception as e:
#             logger.error(f"Unexpected error generating strategy: {e}")
#             return None
    
#     def _format_customer_for_insights(self, customer_data, prediction_explanation: Dict) -> str:
#         """Format customer data for insights agent analysis"""
        
#         # Extract key customer attributes
#         summary_parts = []
        
#         # Add prediction results
#         summary_parts.append(f"Customer has {prediction_explanation['churn_probability']:.1%} churn probability ({prediction_explanation['risk_level']} risk)")
        
#         # Add business interpretation
#         if prediction_explanation.get('business_interpretation'):
#             summary_parts.append(prediction_explanation['business_interpretation'])
        
#         # Add top risk factors
#         if prediction_explanation.get('top_risk_factors'):
#             factors = prediction_explanation['top_risk_factors'][:3]
#             factor_list = [f"{f['feature']} ({f['direction']})" for f in factors]
#             summary_parts.append(f"Key risk factors: {', '.join(factor_list)}")
        
#         return ". ".join(summary_parts)
    
#     def _build_customer_context(self, customer_data, prediction_explanation: Dict) -> Dict:
#         """Build customer context dictionary"""
        
#         return {
#             'customer_id': prediction_explanation.get('customer_id', 'Unknown'),
#             'churn_probability': prediction_explanation.get('churn_probability', 0),
#             'risk_level': prediction_explanation.get('risk_level', 'Unknown'),
#             'model_used': prediction_explanation.get('model_used', 'Unknown')
#         }
    
#     def _format_customer_context(self, context: Dict) -> str:
#         """Format customer context for prompt"""
        
#         return f"""Customer ID: {context.get('customer_id', 'Unknown')}
# Churn Probability: {context.get('churn_probability', 0):.1%}
# Risk Level: {context.get('risk_level', 'Unknown')}
# Model Used: {context.get('model_used', 'Unknown')}"""
    
#     def _format_prediction_data(self, prediction_data: Dict) -> str:
#         """Format prediction data for prompt"""
        
#         formatted = f"""Churn Probability: {prediction_data.get('churn_probability', 0):.1%}
# Risk Level: {prediction_data.get('risk_level', 'Unknown')}
# Business Interpretation: {prediction_data.get('business_interpretation', 'No interpretation available')}

# Top Risk Factors:"""
        
#         if prediction_data.get('top_risk_factors'):
#             for i, factor in enumerate(prediction_data['top_risk_factors'], 1):
#                 direction = "increases" if factor['direction'] == 'increases_churn' else "decreases"
#                 formatted += f"\n{i}. {factor['feature']} ({direction} churn risk): {factor['contribution']:.3f}"
        
#         return formatted
    
#     def _format_insights_data(self, insights_data: Dict) -> str:
#         """Format insights data for prompt"""
        
#         if not insights_data:
#             return "No business insights available"
        
#         formatted_parts = []
        
#         if insights_data.get('overview'):
#             formatted_parts.append(f"Overview: {insights_data['overview']}")
        
#         if insights_data.get('insights'):
#             formatted_parts.append(f"Key Insights: {insights_data['insights']}")
        
#         if insights_data.get('patterns'):
#             formatted_parts.append(f"Patterns: {insights_data['patterns']}")
        
#         if insights_data.get('recommendations'):
#             formatted_parts.append(f"Recommendations: {insights_data['recommendations']}")
        
#         return "\n\n".join(formatted_parts) if formatted_parts else "No structured insights available"
    
#     def _determine_risk_focus(self, risk_level: str) -> str:
#         """Determine strategy focus based on risk level"""
        
#         focus_map = {
#             'High': 'URGENT RETENTION - Immediate intervention required with executive engagement and retention offers',
#             'Medium': 'PROACTIVE RETENTION - Preventive measures with regular touchpoints and value demonstration', 
#             'Low': 'RELATIONSHIP BUILDING - Value reinforcement, loyalty programs, and engagement improvement'
#         }
        
#         return focus_map.get(risk_level, focus_map['Medium'])
    
#     def _extract_json_from_response(self, raw_text: str) -> dict:
#         """Extract and clean JSON from LLM response"""
        
#         # Remove markdown formatting
#         if "```json" in raw_text:
#             start = raw_text.find("```json") + 7
#             end = raw_text.find("```", start)
#             raw_text = raw_text[start:end].strip()
#         elif "```" in raw_text:
#             start = raw_text.find("```") + 3
#             end = raw_text.find("```", start)
#             raw_text = raw_text[start:end].strip()
        
#         # Find JSON boundaries
#         start = raw_text.find('{')
#         end = raw_text.rfind('}') + 1
        
#         if start != -1 and end != 0:
#             json_str = raw_text[start:end]
            
#             # Clean up common JSON issues
#             json_str = re.sub(r',\s*}', '}', json_str)  # Remove trailing commas in objects
#             json_str = re.sub(r',\s*]', ']', json_str)  # Remove trailing commas in arrays
            
#             return json.loads(json_str)
        
#         raise json.JSONDecodeError("No valid JSON found in response", raw_text, 0)
    
#     def validate_strategy_quality(self, strategy: ChurnStrategy) -> Dict[str, Any]:
#         """Validate and score strategy quality"""
        
#         score = 0
#         feedback = []
        
#         # Action quality (40 points)
#         if len(strategy.actions) >= 3:
#             score += 20
#         else:
#             feedback.append("Should include at least 3 actions")
        
#         # Check for immediate actions
#         immediate_actions = sum(1 for action in strategy.actions 
#                               if any(word in action.timeline.lower() 
#                                    for word in ['immediate', '24', 'hours', 'asap']))
#         if immediate_actions >= 1:
#             score += 20
#         else:
#             feedback.append("Should include immediate actions for urgent situations")
        
#         # Team diversity (30 points)
#         teams = set(action.team for action in strategy.actions)
#         if len(teams) >= 2:
#             score += 20
#         if len(teams) >= 3:
#             score += 10
#         else:
#             feedback.append("Should involve multiple teams")
        
#         # Monitoring completeness (20 points)
#         if strategy.monitoring:
#             total_metrics = sum(len(m.metrics) for m in strategy.monitoring)
#             if total_metrics >= 3:
#                 score += 20
#             else:
#                 feedback.append("Should monitor at least 3 metrics")
        
#         # Escalation plan (10 points)
#         if len(strategy.escalation_plan) >= 1:
#             score += 10
#         else:
#             feedback.append("Should include escalation plan")
        
#         quality = 'Excellent' if score >= 85 else 'Good' if score >= 70 else 'Needs Improvement'
        
#         return {
#             'score': score,
#             'max_score': 100,
#             'quality': quality,
#             'feedback': feedback
#         }
    
#     def export_strategy(self, strategy: ChurnStrategy, format_type: str = 'json') -> str:
#         """Export strategy in different formats"""
        
#         if format_type.lower() == 'json':
#             return strategy.model_dump_json(indent=2)
#         elif format_type.lower() == 'markdown':
#             return self._to_markdown(strategy)
#         else:
#             raise ValueError("Supported formats: 'json', 'markdown'")
    
#     def _to_markdown(self, strategy: ChurnStrategy) -> str:
#         """Convert strategy to markdown"""
        
#         md = f"""# Churn Mitigation Strategy

# ## Risk Assessment
# - **Probability**: {strategy.risk_assessment.probability:.1%}
# - **Level**: {strategy.risk_assessment.level}
# - **Urgency**: {strategy.risk_assessment.urgency}

# ## Recommended Actions
# """
        
#         for i, action in enumerate(strategy.actions, 1):
#             md += f"""
# ### {i}. {action.action}
# - **Timeline**: {action.timeline}
# - **Team**: {action.team}
# - **Priority**: {action.priority or 'Medium'}
# - **Impact**: {action.impact}
# """
        
#         md += "\n## Monitoring Plan\n"
#         for monitoring in strategy.monitoring:
#             md += f"""
# **{monitoring.owner}** - {monitoring.frequency}
# - Metrics: {', '.join(monitoring.metrics)}
# """
        
#         md += "\n## Escalation Plan\n"
#         for escalation in strategy.escalation_plan:
#             md += f"- **{escalation.trigger}** → {escalation.responsible} ({escalation.timeline})\n"
        
#         return md

# # ==========================
# # 📌 Testing
# # ==========================

# def test_strategy_agent():
#     """Test the strategy agent"""
    
#     print("🚀 Testing Strategy Agent with LangChain + Groq\n")
    
#     try:
#         agent = StrategyAgent()
        
#         # Mock prediction data (simulating your prediction agent output)
#         mock_prediction = {
#             'customer_id': 'TEST_12345',
#             'churn_probability': 0.78,
#             'risk_level': 'High',
#             'model_used': 'random_forest',
#             'top_risk_factors': [
#                 {'feature': 'monthly_subscription_fee', 'contribution': 0.156, 'direction': 'increases_churn'},
#                 {'feature': 'engagement_score', 'contribution': -0.087, 'direction': 'decreases_churn'},
#                 {'feature': 'customer_lifetime_months', 'contribution': -0.065, 'direction': 'decreases_churn'}
#             ],
#             'business_interpretation': 'Customer has HIGH churn risk (78% probability). Key factors: Low engagement with platform features; Month-to-month contract (higher churn risk).'
#         }
        
#         # Mock insights data (simulating your insights agent output)
#         mock_insights = {
#             'overview': 'High-risk customer showing declining engagement patterns',
#             'insights': 'Customer usage has dropped 40% in last 30 days with multiple support tickets',
#             'patterns': 'Similar customers often churn within 2-3 weeks of showing these patterns',
#             'recommendations': 'Immediate intervention required with executive engagement'
#         }
        
#         # Generate strategy
#         print("🧠 Generating strategy using LangChain + Groq...")
#         strategy = agent.generate_strategy_from_agents(
#             customer_id='TEST_12345',
#             prediction_data=mock_prediction,
#             insights_data=mock_insights,
#             customer_context={'customer_id': 'TEST_12345', 'churn_probability': 0.78, 'risk_level': 'High', 'model_used': 'random_forest'}
#         )
        
#         if strategy:
#             print("✅ Strategy Generated Successfully!\n")
            
#             print("📊 Strategy Overview:")
#             print(f"Risk: {strategy.risk_assessment.level} ({strategy.risk_assessment.probability:.1%})")
#             print(f"Actions: {len(strategy.actions)}")
#             print(f"Monitoring Plans: {len(strategy.monitoring)}")
#             print(f"Escalation Triggers: {len(strategy.escalation_plan)}")
            
#             # Quality check
#             quality = agent.validate_strategy_quality(strategy)
#             print(f"\n📈 Quality Score: {quality['score']}/{quality['max_score']} ({quality['quality']})")
            
#             # Show first few actions
#             print(f"\n🎯 Sample Actions:")
#             for i, action in enumerate(strategy.actions[:3], 1):
#                 print(f"{i}. {action.action}")
#                 print(f"   Timeline: {action.timeline} | Team: {action.team}")
            
#             print(f"\n💾 Export: agent.export_strategy(strategy, 'json') or 'markdown'")
            
#         else:
#             print("❌ Failed to generate strategy")
            
#     except Exception as e:
#         print(f"❌ Test failed: {e}")

# if __name__ == "__main__":
#     test_strategy_agent()


import os
import json
import logging
import re
from typing import List, Optional, Dict, Any
from datetime import datetime
from pydantic import BaseModel, ValidationError, Field
from langchain_groq import ChatGroq
from langchain.prompts import PromptTemplate

# Setup logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# ==========================
# 📌 Pydantic Schemas
# ==========================

class RiskAssessment(BaseModel):
    probability: float = Field(ge=0.0, le=1.0, description="Churn probability between 0 and 1")
    level: str = Field(pattern="^(Low|Medium|High)$", description="Risk level")
    urgency: str = Field(pattern="^(Low|Medium|High)$", description="Urgency level")

class Action(BaseModel):
    action: str = Field(min_length=10, description="Specific action to take")
    timeline: str = Field(min_length=3, description="When to execute this action")
    team: str = Field(min_length=2, description="Responsible team")
    impact: str = Field(min_length=10, description="Expected impact")
    priority: Optional[str] = Field(pattern="^(Low|Medium|High|Critical)$", description="Action priority")

class Monitoring(BaseModel):
    metrics: List[str] = Field(min_items=1, description="Metrics to monitor")
    frequency: str = Field(min_length=3, description="Monitoring frequency")
    owner: str = Field(min_length=2, description="Person responsible")

class Escalation(BaseModel):
    trigger: str = Field(min_length=10, description="What triggers this escalation")
    responsible: str = Field(min_length=2, description="Who handles escalation")
    timeline: str = Field(min_length=3, description="How quickly to escalate")

class ChurnStrategy(BaseModel):
    risk_assessment: RiskAssessment
    actions: List[Action] = Field(min_items=1, max_items=8)
    monitoring: List[Monitoring] = Field(min_items=1, max_items=3)
    escalation_plan: List[Escalation] = Field(min_items=1, max_items=3)

# ==========================
# 📌 Strategy Agent
# ==========================

class StrategyAgent:
    """AI-powered churn mitigation strategy generator using LangChain + Groq"""
    
    def __init__(self, model_name: str = "llama-3.3-70b-versatile", temperature: float = 0.2):
        """Initialize the strategy agent with Groq"""
        
        self.model_name = model_name
        self.temperature = temperature
        
        # Initialize Groq LLM
        groq_api_key = os.getenv("GROQ_API_KEY")
        if not groq_api_key:
            raise ValueError("GROQ_API_KEY environment variable is required!")
        
        self.llm = ChatGroq(
            groq_api_key=groq_api_key,
            model=model_name,
            temperature=temperature,
            max_tokens=1500
        )
        
        # Create prompt template
        self._create_strategy_prompt()
        
        # Cache for strategies
        self.strategy_cache = {}
    
    def _create_strategy_prompt(self):
        """Create LangChain prompt template for strategy generation"""
        
        self.strategy_prompt = PromptTemplate(
            input_variables=["customer_context", "prediction_data", "insights_data", "risk_focus"],
            template="""You are an expert SaaS customer retention strategist. Create a comprehensive, actionable churn mitigation strategy.

CUSTOMER CONTEXT:
{customer_context}

PREDICTION ANALYSIS:
{prediction_data}

BUSINESS INSIGHTS:
{insights_data}

STRATEGY FOCUS: {risk_focus}

Create a JSON strategy response with this EXACT structure (respond with ONLY valid JSON, no markdown or explanations):

{{
  "risk_assessment": {{
    "probability": 0.85,
    "level": "High",
    "urgency": "High"
  }},
  "actions": [
    {{
      "action": "Schedule immediate customer success call to understand concerns",
      "timeline": "Within 24 hours",
      "team": "Customer Success",
      "impact": "Direct engagement to address concerns and demonstrate value",
      "priority": "Critical"
    }},
    {{
      "action": "Analyze usage patterns and identify underutilized features",
      "timeline": "Within 48 hours", 
      "team": "Product Analytics",
      "impact": "Identify opportunities to increase platform value",
      "priority": "High"
    }},
    {{
      "action": "Prepare retention offer with service credit or discount",
      "timeline": "Within 3 days",
      "team": "Account Management", 
      "impact": "Provide immediate value and buy time for relationship building",
      "priority": "Medium"
    }}
  ],
  "monitoring": [
    {{
      "metrics": ["login_frequency", "feature_usage", "support_interactions"],
      "frequency": "Daily",
      "owner": "CS Manager"
    }}
  ],
  "escalation_plan": [
    {{
      "trigger": "No response to outreach within 48 hours",
      "responsible": "Senior CS Director", 
      "timeline": "Immediate"
    }}
  ]
}}

Ensure all actions are specific, measurable, and appropriate for the risk level."""
        )
    
    def create_comprehensive_strategy(self, prediction_agent, insights_agent, customer_id: str, customer_data) -> Optional[ChurnStrategy]:
        """Create strategy using both prediction and insights agents"""
        
        try:
            # Get prediction analysis
            prediction_explanation = prediction_agent.explain_prediction(customer_data, customer_id)
            
            # Format customer data for insights
            customer_summary = self._format_customer_for_insights(customer_data, prediction_explanation)
            
            # Get business insights
            insights = insights_agent.generate_insight(customer_summary)
            
            # Generate comprehensive strategy
            return self.generate_strategy_from_agents(
                customer_id=customer_id,
                prediction_data=prediction_explanation,
                insights_data=insights,
                customer_context=self._build_customer_context(customer_data, prediction_explanation)
            )
            
        except Exception as e:
            logger.error(f"Failed to create comprehensive strategy for {customer_id}: {e}")
            return None
    
    def create_prediction_strategy(self, prediction_agent, customer_id: str, customer_data) -> Optional[ChurnStrategy]:
        """Create strategy using only prediction agent (fallback if insights agent not available)"""
        
        try:
            # Get prediction analysis
            prediction_explanation = prediction_agent.explain_prediction(customer_data, customer_id)
            
            # Generate strategy with prediction data only
            return self.generate_strategy_from_agents(
                customer_id=customer_id,
                prediction_data=prediction_explanation,
                insights_data=None,
                customer_context=self._build_customer_context(customer_data, prediction_explanation)
            )
            
        except Exception as e:
            logger.error(f"Failed to create prediction strategy for {customer_id}: {e}")
            return None
    
    def generate_strategy_from_agents(self, customer_id: str, prediction_data: Dict, 
                                    insights_data: Optional[Dict], customer_context: Dict) -> Optional[ChurnStrategy]:
        """Generate strategy using LangChain prompt with agent data"""
        
        # Build context strings for prompt
        customer_context_str = self._format_customer_context(customer_context)
        prediction_str = self._format_prediction_data(prediction_data)
        insights_str = self._format_insights_data(insights_data) if insights_data else "No additional business insights available."
        risk_focus = self._determine_risk_focus(prediction_data.get('risk_level', 'Medium'))
        
        # Check cache
        cache_key = hash(f"{customer_id}_{prediction_str}_{insights_str}")
        if cache_key in self.strategy_cache:
            logger.info("Returning cached strategy")
            return self.strategy_cache[cache_key]
        
        try:
            # Generate strategy using LangChain prompt
            formatted_prompt = self.strategy_prompt.format(
                customer_context=customer_context_str,
                prediction_data=prediction_str,
                insights_data=insights_str,
                risk_focus=risk_focus
            )
            
            # Get LLM response
            response = self.llm.invoke(formatted_prompt)
            raw_text = response.content if hasattr(response, "content") else str(response)
            
            logger.info(f"Generated strategy for {customer_id}")
            
            # Parse and validate response
            strategy_json = self._extract_json_from_response(raw_text)
            strategy = ChurnStrategy(**strategy_json)
            
            # Cache result
            self.strategy_cache[cache_key] = strategy
            
            return strategy
            
        except (json.JSONDecodeError, ValidationError) as e:
            logger.error(f"Failed to parse strategy response: {e}")
            logger.error(f"Raw response: {raw_text[:300]}...")
            return None
        except Exception as e:
            logger.error(f"Unexpected error generating strategy: {e}")
            return None
    
    def _format_customer_for_insights(self, customer_data, prediction_explanation: Dict) -> str:
        """Format customer data for insights agent analysis"""
        
        # Extract key customer attributes
        summary_parts = []
        
        # Add prediction results
        summary_parts.append(f"Customer has {prediction_explanation['churn_probability']:.1%} churn probability ({prediction_explanation['risk_level']} risk)")
        
        # Add business interpretation
        if prediction_explanation.get('business_interpretation'):
            summary_parts.append(prediction_explanation['business_interpretation'])
        
        # Add top risk factors
        if prediction_explanation.get('top_risk_factors'):
            factors = prediction_explanation['top_risk_factors'][:3]
            factor_list = [f"{f['feature']} ({f['direction']})" for f in factors]
            summary_parts.append(f"Key risk factors: {', '.join(factor_list)}")
        
        return ". ".join(summary_parts)
    
    def _build_customer_context(self, customer_data, prediction_explanation: Dict) -> Dict:
        """Build customer context dictionary"""
        
        return {
            'customer_id': prediction_explanation.get('customer_id', 'Unknown'),
            'churn_probability': prediction_explanation.get('churn_probability', 0),
            'risk_level': prediction_explanation.get('risk_level', 'Unknown'),
            'model_used': prediction_explanation.get('model_used', 'Unknown')
        }
    
    def _format_customer_context(self, context: Dict) -> str:
        """Format customer context for prompt"""
        
        return f"""Customer ID: {context.get('customer_id', 'Unknown')}
Churn Probability: {context.get('churn_probability', 0):.1%}
Risk Level: {context.get('risk_level', 'Unknown')}
Model Used: {context.get('model_used', 'Unknown')}"""
    
    def _format_prediction_data(self, prediction_data: Dict) -> str:
        """Format prediction data for prompt"""
        
        formatted = f"""Churn Probability: {prediction_data.get('churn_probability', 0):.1%}
Risk Level: {prediction_data.get('risk_level', 'Unknown')}
Business Interpretation: {prediction_data.get('business_interpretation', 'No interpretation available')}

Top Risk Factors:"""
        
        if prediction_data.get('top_risk_factors'):
            for i, factor in enumerate(prediction_data['top_risk_factors'], 1):
                direction = "increases" if factor['direction'] == 'increases_churn' else "decreases"
                formatted += f"\n{i}. {factor['feature']} ({direction} churn risk): {factor['contribution']:.3f}"
        
        return formatted
    
    def _format_insights_data(self, insights_data: Dict) -> str:
        """Format insights data for prompt"""
        
        if not insights_data:
            return "No business insights available"
        
        formatted_parts = []
        
        if insights_data.get('overview'):
            formatted_parts.append(f"Overview: {insights_data['overview']}")
        
        if insights_data.get('insights'):
            formatted_parts.append(f"Key Insights: {insights_data['insights']}")
        
        if insights_data.get('patterns'):
            formatted_parts.append(f"Patterns: {insights_data['patterns']}")
        
        if insights_data.get('recommendations'):
            formatted_parts.append(f"Recommendations: {insights_data['recommendations']}")
        
        return "\n\n".join(formatted_parts) if formatted_parts else "No structured insights available"
    
    def _determine_risk_focus(self, risk_level: str) -> str:
        """Determine strategy focus based on risk level"""
        
        focus_map = {
            'High': 'URGENT RETENTION - Immediate intervention required with executive engagement and retention offers',
            'Medium': 'PROACTIVE RETENTION - Preventive measures with regular touchpoints and value demonstration', 
            'Low': 'RELATIONSHIP BUILDING - Value reinforcement, loyalty programs, and engagement improvement'
        }
        
        return focus_map.get(risk_level, focus_map['Medium'])
    
    def _extract_json_from_response(self, raw_text: str) -> dict:
        """Extract and clean JSON from LLM response"""
        
        # Remove markdown formatting
        if "```json" in raw_text:
            start = raw_text.find("```json") + 7
            end = raw_text.find("```", start)
            raw_text = raw_text[start:end].strip()
        elif "```" in raw_text:
            start = raw_text.find("```") + 3
            end = raw_text.find("```", start)
            raw_text = raw_text[start:end].strip()
        
        # Find JSON boundaries
        start = raw_text.find('{')
        end = raw_text.rfind('}') + 1
        
        if start != -1 and end != 0:
            json_str = raw_text[start:end]
            
            # Clean up common JSON issues
            json_str = re.sub(r',\s*}', '}', json_str)  # Remove trailing commas in objects
            json_str = re.sub(r',\s*]', ']', json_str)  # Remove trailing commas in arrays
            
            return json.loads(json_str)
        
        raise json.JSONDecodeError("No valid JSON found in response", raw_text, 0)
    
    def validate_strategy_quality(self, strategy: ChurnStrategy) -> Dict[str, Any]:
        """Validate and score strategy quality with realistic criteria"""
        
        score = 0
        feedback = []
        max_score = 100
        
        # Action Quality Assessment (35 points)
        action_score = 0
        if len(strategy.actions) >= 3:
            action_score += 10
        elif len(strategy.actions) >= 2:
            action_score += 5
        else:
            feedback.append("Strategy needs at least 2-3 substantial actions")
        
        # Check action specificity and realism
        realistic_actions = 0
        for action in strategy.actions:
            if len(action.action) > 50:  # Detailed actions
                action_score += 3
            
            # Penalize unrealistic timelines
            timeline_lower = action.timeline.lower()
            if 'immediate' in timeline_lower or ('24' in timeline_lower and 'hour' in timeline_lower):
                if 'executive' in action.action.lower() or 'c-level' in action.action.lower():
                    feedback.append("Executive engagement within 24 hours may be unrealistic")
                    action_score -= 2
                else:
                    realistic_actions += 1
            elif any(word in timeline_lower for word in ['week', 'days', '48 hours']):
                realistic_actions += 1
        
        if realistic_actions >= 2:
            action_score += 10
        
        score += min(action_score, 35)
        
        # Timeline Distribution (15 points)
        timeline_score = 0
        timelines = [action.timeline.lower() for action in strategy.actions]
        
        # Check for balanced timeline distribution
        short_term = sum(1 for t in timelines if any(word in t for word in ['24', '48', 'hours', 'immediate']))
        medium_term = sum(1 for t in timelines if any(word in t for word in ['days', 'week']))
        long_term = sum(1 for t in timelines if any(word in t for word in ['month', 'quarter']))
        
        if short_term >= 1 and medium_term >= 1:
            timeline_score += 15
        elif short_term >= 1 or medium_term >= 1:
            timeline_score += 8
        else:
            feedback.append("Strategy should include both immediate and medium-term actions")
        
        score += timeline_score
        
        # Team Diversity and Feasibility (20 points)
        team_score = 0
        teams = set(action.team for action in strategy.actions)
        
        if len(teams) >= 3:
            team_score += 12
        elif len(teams) >= 2:
            team_score += 8
        else:
            feedback.append("Strategy should involve multiple teams for comprehensive approach")
        
        # Check for realistic team assignments
        realistic_teams = {'Customer Success', 'Account Management', 'Product', 'Support', 'Marketing', 'Sales'}
        unrealistic_teams = {'Executive Team', 'C-Level', 'CEO', 'VP'}
        
        for action in strategy.actions:
            if any(ut in action.team for ut in unrealistic_teams):
                feedback.append(f"'{action.team}' involvement may be unrealistic for routine churn prevention")
                team_score -= 3
            elif any(rt in action.team for rt in realistic_teams):
                team_score += 2
        
        score += min(team_score, 20)
        
        # Monitoring Comprehensiveness (15 points)
        monitoring_score = 0
        if strategy.monitoring:
            total_metrics = sum(len(m.metrics) for m in strategy.monitoring)
            if total_metrics >= 4:
                monitoring_score += 10
            elif total_metrics >= 2:
                monitoring_score += 6
            else:
                feedback.append("Should monitor more comprehensive set of metrics")
            
            # Check monitoring frequency realism
            for m in strategy.monitoring:
                if 'daily' in m.frequency.lower():
                    monitoring_score += 3  # Daily monitoring is good
                elif 'weekly' in m.frequency.lower():
                    monitoring_score += 2
        else:
            feedback.append("Strategy must include monitoring plan")
        
        score += min(monitoring_score, 15)
        
        # Escalation Plan Realism (10 points)
        escalation_score = 0
        if len(strategy.escalation_plan) >= 1:
            escalation_score += 5
            
            for escalation in strategy.escalation_plan:
                # Check for realistic escalation triggers
                if any(word in escalation.trigger.lower() for word in ['no response', 'decline', 'increase', 'threshold']):
                    escalation_score += 3
                
                # Penalize unrealistic escalation timelines
                if 'immediate' in escalation.timeline.lower() and 'executive' in escalation.responsible.lower():
                    feedback.append("Immediate executive escalation may be operationally challenging")
                    escalation_score -= 1
        else:
            feedback.append("Strategy should include escalation triggers")
        
        score += min(escalation_score, 10)
        
        # Strategy Coherence (5 points)
        coherence_score = 0
        risk_level = strategy.risk_assessment.level.lower()
        
        # Check if strategy intensity matches risk level
        if risk_level == 'high':
            if len(strategy.actions) >= 3 and any('immediate' in a.timeline.lower() or '24' in a.timeline.lower() for a in strategy.actions):
                coherence_score += 5
        elif risk_level == 'medium':
            if len(strategy.actions) >= 2:
                coherence_score += 5
        else:  # Low risk
            if len(strategy.actions) >= 1:
                coherence_score += 5
        
        score += coherence_score
        
        # Determine quality rating with more stringent thresholds
        if score >= 90:
            quality = 'Excellent'
        elif score >= 75:
            quality = 'Good'
        elif score >= 60:
            quality = 'Satisfactory'
        elif score >= 45:
            quality = 'Needs Improvement'
        else:
            quality = 'Poor'
        
        return {
            'score': score,
            'max_score': max_score,
            'quality': quality,
            'feedback': feedback,
            'breakdown': {
                'actions': min(action_score, 35),
                'timelines': timeline_score,
                'teams': min(team_score, 20),
                'monitoring': min(monitoring_score, 15),
                'escalation': min(escalation_score, 10),
                'coherence': coherence_score
            }
        }
    
    def export_strategy(self, strategy: ChurnStrategy, format_type: str = 'json') -> str:
        """Export strategy in different formats"""
        
        if format_type.lower() == 'json':
            return strategy.model_dump_json(indent=2)
        elif format_type.lower() == 'markdown':
            return self._to_markdown(strategy)
        else:
            raise ValueError("Supported formats: 'json', 'markdown'")
    
    def _to_markdown(self, strategy: ChurnStrategy) -> str:
        """Convert strategy to markdown"""
        
        md = f"""# Churn Mitigation Strategy

## Risk Assessment
- **Probability**: {strategy.risk_assessment.probability:.1%}
- **Level**: {strategy.risk_assessment.level}
- **Urgency**: {strategy.risk_assessment.urgency}

## Recommended Actions
"""
        
        for i, action in enumerate(strategy.actions, 1):
            md += f"""
### {i}. {action.action}
- **Timeline**: {action.timeline}
- **Team**: {action.team}
- **Priority**: {action.priority or 'Medium'}
- **Impact**: {action.impact}
"""
        
        md += "\n## Monitoring Plan\n"
        for monitoring in strategy.monitoring:
            md += f"""
**{monitoring.owner}** - {monitoring.frequency}
- Metrics: {', '.join(monitoring.metrics)}
"""
        
        md += "\n## Escalation Plan\n"
        for escalation in strategy.escalation_plan:
            md += f"- **{escalation.trigger}** → {escalation.responsible} ({escalation.timeline})\n"
        
        return md

# ==========================
# 📌 Testing
# ==========================

def test_strategy_agent():
    """Test the strategy agent"""
    
    print("🚀 Testing Strategy Agent with LangChain + Groq\n")
    
    try:
        agent = StrategyAgent()
        
        # Mock prediction data (simulating your prediction agent output)
        mock_prediction = {
            'customer_id': 'TEST_12345',
            'churn_probability': 0.78,
            'risk_level': 'High',
            'model_used': 'random_forest',
            'top_risk_factors': [
                {'feature': 'monthly_subscription_fee', 'contribution': 0.156, 'direction': 'increases_churn'},
                {'feature': 'engagement_score', 'contribution': -0.087, 'direction': 'decreases_churn'},
                {'feature': 'customer_lifetime_months', 'contribution': -0.065, 'direction': 'decreases_churn'}
            ],
            'business_interpretation': 'Customer has HIGH churn risk (78% probability). Key factors: Low engagement with platform features; Month-to-month contract (higher churn risk).'
        }
        
        # Mock insights data (simulating your insights agent output)
        mock_insights = {
            'overview': 'High-risk customer showing declining engagement patterns',
            'insights': 'Customer usage has dropped 40% in last 30 days with multiple support tickets',
            'patterns': 'Similar customers often churn within 2-3 weeks of showing these patterns',
            'recommendations': 'Immediate intervention required with executive engagement'
        }
        
        # Generate strategy
        print("🧠 Generating strategy using LangChain + Groq...")
        strategy = agent.generate_strategy_from_agents(
            customer_id='TEST_12345',
            prediction_data=mock_prediction,
            insights_data=mock_insights,
            customer_context={'customer_id': 'TEST_12345', 'churn_probability': 0.78, 'risk_level': 'High', 'model_used': 'random_forest'}
        )
        
        if strategy:
            print("✅ Strategy Generated Successfully!\n")
            
            print("📊 Strategy Overview:")
            print(f"Risk: {strategy.risk_assessment.level} ({strategy.risk_assessment.probability:.1%})")
            print(f"Actions: {len(strategy.actions)}")
            print(f"Monitoring Plans: {len(strategy.monitoring)}")
            print(f"Escalation Triggers: {len(strategy.escalation_plan)}")
            
            # Quality check
            quality = agent.validate_strategy_quality(strategy)
            print(f"\n📈 Quality Score: {quality['score']}/{quality['max_score']} ({quality['quality']})")
            
            # Show first few actions
            print(f"\n🎯 Sample Actions:")
            for i, action in enumerate(strategy.actions[:3], 1):
                print(f"{i}. {action.action}")
                print(f"   Timeline: {action.timeline} | Team: {action.team}")
            
            print(f"\n💾 Export: agent.export_strategy(strategy, 'json') or 'markdown'")
            
        else:
            print("❌ Failed to generate strategy")
            
    except Exception as e:
        print(f"❌ Test failed: {e}")

if __name__ == "__main__":
    test_strategy_agent()