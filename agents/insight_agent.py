import pandas as pd
import numpy as np
from typing import Dict, List, Any, Optional
import logging
import json
from datetime import datetime, timedelta

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class LLMInsightAgent:
    """
    AI Agent that generates human-readable business insights and explanations
    for churn predictions without requiring external LLM APIs
    """
    
    def __init__(self):
        self.business_rules = self._load_business_rules()
        self.risk_thresholds = {
            'high': 0.7,
            'medium': 0.3,
            'low': 0.0
        }
    
    def _load_business_rules(self) -> Dict:
        """Load business rules for generating insights"""
        return {
            'high_risk_indicators': {
                'short_tenure': 'Customers with less than 6 months tenure have 45% higher churn risk',
                'month_to_month_contract': 'Month-to-month contracts show 2.3x higher churn than annual contracts',
                'low_engagement': 'Engagement scores below 30% indicate 60% higher churn probability',
                'high_risk_payment': 'Electronic check payments correlate with 1.8x higher churn',
                'low_feature_adoption': 'Using fewer than 2 features increases churn risk by 40%',
                'fiber_user': 'Fiber users show higher churn due to premium pricing sensitivity',
                'senior_citizen': 'Senior customers may need additional support to reduce churn'
            },
            'retention_factors': {
                'annual_contract': 'Annual contracts reduce churn by 65% compared to monthly',
                'high_engagement': 'High engagement scores (>70%) correlate with 80% retention',
                'auto_payment': 'Automated payments reduce churn by 25%',
                'feature_adoption': 'Using 4+ features decreases churn probability by 50%',
                'long_tenure': 'Customers over 2 years show 70% lower churn rates',
                'high_revenue': 'High-value customers (>$80/month) have better retention'
            },
            'segment_insights': {
                'new_customers': 'First 6 months critical - 45% of churn happens in this period',
                'power_users': 'High feature adoption users are most loyal segment',
                'price_sensitive': 'Month-to-month customers focus on price optimization',
                'enterprise': 'High-revenue customers value reliability and support'
            }
        }
    
    def generate_customer_insight(self, customer_data: pd.Series, prediction_result: Dict) -> Dict:
        """Generate comprehensive insights for individual customer"""
        
        churn_prob = prediction_result['churn_probability']
        risk_level = self._determine_risk_level(churn_prob)
        
        insight = {
            'customer_id': prediction_result.get('customer_id', 'Unknown'),
            'risk_assessment': self._generate_risk_assessment(customer_data, churn_prob),
            'key_risk_factors': self._identify_risk_factors(customer_data),
            'retention_opportunities': self._identify_retention_opportunities(customer_data),
            'recommended_actions': self._generate_action_recommendations(customer_data, risk_level),
            'business_segment': self._determine_business_segment(customer_data),
            'priority_score': self._calculate_priority_score(customer_data, churn_prob),
            'financial_impact': self._calculate_financial_impact(customer_data, churn_prob)
        }
        
        return insight
    
    def _determine_risk_level(self, churn_prob: float) -> str:
        """Determine risk level from probability"""
        if churn_prob >= self.risk_thresholds['high']:
            return 'HIGH'
        elif churn_prob >= self.risk_thresholds['medium']:
            return 'MEDIUM'
        else:
            return 'LOW'
    
    def _generate_risk_assessment(self, customer_data: pd.Series, churn_prob: float) -> Dict:
        """Generate detailed risk assessment"""
        
        risk_level = self._determine_risk_level(churn_prob)
        
        assessment = {
            'overall_risk': risk_level,
            'probability': f"{churn_prob:.1%}",
            'confidence': 'High' if churn_prob > 0.8 or churn_prob < 0.2 else 'Medium',
            'trend': self._assess_trend(customer_data),
            'urgency': self._calculate_urgency(customer_data, churn_prob)
        }
        
        # Risk explanation
        if risk_level == 'HIGH':
            assessment['explanation'] = "Customer shows multiple high-risk indicators requiring immediate intervention"
        elif risk_level == 'MEDIUM':
            assessment['explanation'] = "Customer shows warning signs that warrant proactive engagement"
        else:
            assessment['explanation'] = "Customer appears stable with low churn risk"
        
        return assessment
    
    def _identify_risk_factors(self, customer_data: pd.Series) -> List[Dict]:
        """Identify specific risk factors for customer"""
        
        risk_factors = []
        
        # Check various risk indicators
        if customer_data.get('customer_lifetime_months', 0) < 6:
            risk_factors.append({
                'factor': 'Short Tenure',
                'severity': 'High',
                'description': 'New customer in high-risk period (first 6 months)',
                'business_rule': self.business_rules['high_risk_indicators']['short_tenure']
            })
        
        if customer_data.get('month_to_month_contract', 0) == 1:
            risk_factors.append({
                'factor': 'Flexible Contract',
                'severity': 'High',
                'description': 'Month-to-month contract increases churn likelihood',
                'business_rule': self.business_rules['high_risk_indicators']['month_to_month_contract']
            })
        
        if customer_data.get('engagement_score', 0) < 0.3:
            risk_factors.append({
                'factor': 'Low Engagement',
                'severity': 'High',
                'description': 'Below-average platform engagement',
                'business_rule': self.business_rules['high_risk_indicators']['low_engagement']
            })
        
        if customer_data.get('high_risk_payment', 0) == 1:
            risk_factors.append({
                'factor': 'Payment Friction',
                'severity': 'Medium',
                'description': 'Using high-friction payment method',
                'business_rule': self.business_rules['high_risk_indicators']['high_risk_payment']
            })
        
        if customer_data.get('features_adopted_count', 0) < 2:
            risk_factors.append({
                'factor': 'Limited Feature Usage',
                'severity': 'Medium',
                'description': 'Low feature adoption indicates limited value realization',
                'business_rule': self.business_rules['high_risk_indicators']['low_feature_adoption']
            })
        
        if customer_data.get('fiber_user', 0) == 1:
            risk_factors.append({
                'factor': 'Premium Service User',
                'severity': 'Medium',
                'description': 'Premium tier users may be price-sensitive',
                'business_rule': self.business_rules['high_risk_indicators']['fiber_user']
            })
        
        return risk_factors
    
    def _identify_retention_opportunities(self, customer_data: pd.Series) -> List[Dict]:
        """Identify opportunities to improve retention"""
        
        opportunities = []
        
        # Contract optimization
        if customer_data.get('month_to_month_contract', 0) == 1:
            opportunities.append({
                'opportunity': 'Contract Upgrade',
                'potential_impact': 'High',
                'description': 'Incentivize annual contract commitment',
                'action': 'Offer 15% discount for annual payment',
                'expected_outcome': '65% churn reduction potential'
            })
        
        # Feature adoption
        if customer_data.get('feature_adoption_rate', 0) < 0.5:
            opportunities.append({
                'opportunity': 'Feature Education',
                'potential_impact': 'High',
                'description': 'Increase feature utilization',
                'action': 'Personalized onboarding and training',
                'expected_outcome': '50% churn reduction with 4+ features'
            })
        
        # Payment optimization
        if customer_data.get('auto_payment', 0) == 0:
            opportunities.append({
                'opportunity': 'Payment Automation',
                'potential_impact': 'Medium',
                'description': 'Reduce payment friction',
                'action': 'Incentivize auto-pay setup',
                'expected_outcome': '25% churn reduction'
            })
        
        # Engagement improvement
        if customer_data.get('engagement_score', 0) < 0.5:
            opportunities.append({
                'opportunity': 'Engagement Boost',
                'potential_impact': 'High',
                'description': 'Increase platform interaction',
                'action': 'Gamification and usage incentives',
                'expected_outcome': '40% improvement in retention'
            })
        
        return opportunities
    
    def _generate_action_recommendations(self, customer_data: pd.Series, risk_level: str) -> List[Dict]:
        """Generate specific action recommendations"""
        
        actions = []
        
        if risk_level == 'HIGH':
            actions.extend([
                {
                    'priority': 1,
                    'action': 'Immediate Outreach',
                    'description': 'Customer Success Manager contact within 24 hours',
                    'timeline': 'Immediate',
                    'owner': 'Customer Success Team'
                },
                {
                    'priority': 2,
                    'action': 'Value Assessment',
                    'description': 'Review customer usage and identify value gaps',
                    'timeline': 'Within 2 days',
                    'owner': 'Account Manager'
                },
                {
                    'priority': 3,
                    'action': 'Retention Offer',
                    'description': 'Prepare personalized retention package',
                    'timeline': 'Within 1 week',
                    'owner': 'Sales Team'
                }
            ])
        
        elif risk_level == 'MEDIUM':
            actions.extend([
                {
                    'priority': 1,
                    'action': 'Proactive Check-in',
                    'description': 'Schedule health check call',
                    'timeline': 'Within 1 week',
                    'owner': 'Customer Success Team'
                },
                {
                    'priority': 2,
                    'action': 'Feature Training',
                    'description': 'Provide additional platform training',
                    'timeline': 'Within 2 weeks',
                    'owner': 'Support Team'
                }
            ])
        
        else:  # LOW risk
            actions.extend([
                {
                    'priority': 1,
                    'action': 'Upsell Exploration',
                    'description': 'Identify expansion opportunities',
                    'timeline': 'Within 1 month',
                    'owner': 'Account Manager'
                },
                {
                    'priority': 2,
                    'action': 'Advocacy Program',
                    'description': 'Invite to customer advocacy program',
                    'timeline': 'Ongoing',
                    'owner': 'Marketing Team'
                }
            ])
        
        return actions
    
    def _determine_business_segment(self, customer_data: pd.Series) -> Dict:
        """Determine customer business segment"""
        
        revenue = customer_data.get('monthly_subscription_fee', 0)
        tenure = customer_data.get('customer_lifetime_months', 0)
        engagement = customer_data.get('engagement_score', 0)
        
        if revenue > 80:
            segment = 'Enterprise'
            description = 'High-value customer requiring premium support'
        elif engagement > 0.7:
            segment = 'Power User'
            description = 'Highly engaged customer with growth potential'
        elif tenure < 6:
            segment = 'New Customer'
            description = 'Recent customer in critical onboarding period'
        elif revenue < 40:
            segment = 'Price Conscious'
            description = 'Cost-sensitive customer requiring value demonstration'
        else:
            segment = 'Standard'
            description = 'Typical customer with standard needs'
        
        return {
            'segment': segment,
            'description': description,
            'strategy_focus': self._get_segment_strategy(segment)
        }
    
    def _get_segment_strategy(self, segment: str) -> str:
        """Get strategy focus for segment"""
        strategies = {
            'Enterprise': 'White-glove support and custom solutions',
            'Power User': 'Advanced features and expansion opportunities',
            'New Customer': 'Onboarding excellence and early value demonstration',
            'Price Conscious': 'Value-based messaging and cost optimization',
            'Standard': 'Consistent experience and gradual upselling'
        }
        return strategies.get(segment, 'Standard customer success practices')
    
    def _calculate_priority_score(self, customer_data: pd.Series, churn_prob: float) -> int:
        """Calculate intervention priority score (1-10)"""
        
        # Base priority from churn probability
        base_priority = churn_prob * 10
        
        # Adjust for customer value
        revenue = customer_data.get('monthly_subscription_fee', 0)
        if revenue > 80:
            base_priority += 2
        elif revenue < 30:
            base_priority -= 1
        
        # Adjust for tenure (newer customers higher priority)
        tenure = customer_data.get('customer_lifetime_months', 0)
        if tenure < 3:
            base_priority += 1
        elif tenure > 24:
            base_priority -= 0.5
        
        return min(10, max(1, int(base_priority)))
    
    def _calculate_financial_impact(self, customer_data: pd.Series, churn_prob: float) -> Dict:
        """Calculate financial impact of potential churn"""
        
        monthly_revenue = customer_data.get('monthly_subscription_fee', 0)
        lifetime_months = customer_data.get('customer_lifetime_months', 0)
        
        # Estimate remaining lifetime value
        expected_remaining_months = max(12, 24 - lifetime_months) if lifetime_months < 24 else 12
        potential_loss = monthly_revenue * expected_remaining_months * churn_prob
        
        return {
            'monthly_revenue': f"${monthly_revenue:.2f}",
            'estimated_remaining_lifetime': f"{expected_remaining_months} months",
            'potential_loss': f"${potential_loss:.2f}",
            'intervention_value': f"${potential_loss * 0.3:.2f}"  # Assume 30% intervention success
        }
    
    def _assess_trend(self, customer_data: pd.Series) -> str:
        """Assess customer trend direction"""
        # Simplified trend assessment based on available data
        engagement = customer_data.get('engagement_score', 0.5)
        tenure = customer_data.get('customer_lifetime_months', 0)
        
        if engagement > 0.7:
            return 'Improving'
        elif engagement < 0.3:
            return 'Declining'
        elif tenure < 6:
            return 'Uncertain'
        else:
            return 'Stable'
    
    def _calculate_urgency(self, customer_data: pd.Series, churn_prob: float) -> str:
        """Calculate intervention urgency"""
        if churn_prob > 0.8:
            return 'Critical'
        elif churn_prob > 0.6:
            return 'High'
        elif churn_prob > 0.4:
            return 'Medium'
        else:
            return 'Low'
    
    def generate_cohort_insights(self, customer_df: pd.DataFrame, predictions: pd.DataFrame) -> Dict:
        """Generate insights for customer cohorts"""
        
        cohort_analysis = {
            'overall_metrics': self._calculate_cohort_metrics(customer_df, predictions),
            'segment_breakdown': self._analyze_segments(customer_df, predictions),
            'risk_distribution': self._analyze_risk_distribution(predictions),
            'key_insights': self._generate_cohort_key_insights(customer_df, predictions),
            'recommendations': self._generate_cohort_recommendations(customer_df, predictions)
        }
        
        return cohort_analysis
    
    def _calculate_cohort_metrics(self, customer_df: pd.DataFrame, predictions: pd.DataFrame) -> Dict:
        """Calculate overall cohort metrics"""
        
        high_risk_count = len(predictions[predictions['churn_probability'] > 0.7])
        medium_risk_count = len(predictions[(predictions['churn_probability'] > 0.3) & 
                                          (predictions['churn_probability'] <= 0.7)])
        
        total_potential_loss = (predictions['churn_probability'] * 
                              customer_df['monthly_subscription_fee'] * 12).sum()
        
        return {
            'total_customers': len(customer_df),
            'high_risk_customers': high_risk_count,
            'medium_risk_customers': medium_risk_count,
            'average_churn_probability': predictions['churn_probability'].mean(),
            'total_potential_annual_loss': f"${total_potential_loss:.2f}",
            'customers_needing_intervention': high_risk_count + medium_risk_count
        }
    
    def _analyze_segments(self, customer_df: pd.DataFrame, predictions: pd.DataFrame) -> Dict:
        """Analyze different customer segments"""
        
        # Combine customer data with predictions
        analysis_df = customer_df.copy()
        analysis_df['churn_probability'] = predictions['churn_probability']
        
        segments = {
            'new_customers': analysis_df[analysis_df['customer_lifetime_months'] < 6],
            'mature_customers': analysis_df[analysis_df['customer_lifetime_months'] >= 24],
            'high_value': analysis_df[analysis_df['monthly_subscription_fee'] > 80],
            'low_engagement': analysis_df[analysis_df['engagement_score'] < 0.3]
        }
        
        segment_insights = {}
        for segment_name, segment_data in segments.items():
            if len(segment_data) > 0:
                segment_insights[segment_name] = {
                    'count': len(segment_data),
                    'average_churn_risk': segment_data['churn_probability'].mean(),
                    'high_risk_count': len(segment_data[segment_data['churn_probability'] > 0.7]),
                    'percentage_high_risk': len(segment_data[segment_data['churn_probability'] > 0.7]) / len(segment_data) * 100
                }
        
        return segment_insights
    
    def _analyze_risk_distribution(self, predictions: pd.DataFrame) -> Dict:
        """Analyze risk distribution across customer base"""
        
        risk_buckets = pd.cut(predictions['churn_probability'], 
                             bins=[0, 0.3, 0.7, 1.0], 
                             labels=['Low', 'Medium', 'High'])
        
        distribution = risk_buckets.value_counts()
        
        return {
            'low_risk': int(distribution.get('Low', 0)),
            'medium_risk': int(distribution.get('Medium', 0)),
            'high_risk': int(distribution.get('High', 0)),
            'risk_percentages': {
                'low': distribution.get('Low', 0) / len(predictions) * 100,
                'medium': distribution.get('Medium', 0) / len(predictions) * 100,
                'high': distribution.get('High', 0) / len(predictions) * 100
            }
        }
    
    def _generate_cohort_key_insights(self, customer_df: pd.DataFrame, predictions: pd.DataFrame) -> List[str]:
        """Generate key insights for the cohort"""
        
        insights = []
        
        # Risk concentration
        high_risk_pct = (predictions['churn_probability'] > 0.7).mean() * 100
        insights.append(f"{high_risk_pct:.1f}% of customers are in high-risk category requiring immediate attention")
        
        # New customer risk
        new_customer_data = customer_df[customer_df['customer_lifetime_months'] < 6]
        if len(new_customer_data) > 0:
            new_cust_indices = new_customer_data.index
            new_cust_risk = predictions.loc[new_cust_indices, 'churn_probability'].mean()
            insights.append(f"New customers show {new_cust_risk:.1%} average churn risk - focus on onboarding")
        
        # Contract insights
        monthly_contract_data = customer_df[customer_df['month_to_month_contract'] == 1]
        if len(monthly_contract_data) > 0:
            monthly_indices = monthly_contract_data.index
            monthly_risk = predictions.loc[monthly_indices, 'churn_probability'].mean()
            insights.append(f"Month-to-month customers have {monthly_risk:.1%} churn risk vs annual contracts")
        
        return insights
    
    def _generate_cohort_recommendations(self, customer_df: pd.DataFrame, predictions: pd.DataFrame) -> List[Dict]:
        """Generate recommendations for the entire cohort"""
        
        recommendations = [
            {
                'priority': 'High',
                'action': 'Immediate High-Risk Intervention',
                'description': 'Deploy retention specialists to customers with >70% churn probability',
                'impact': 'Prevent immediate revenue loss'
            },
            {
                'priority': 'High',
                'action': 'New Customer Success Program',
                'description': 'Enhanced onboarding for customers in first 6 months',
                'impact': 'Reduce early-stage churn by 40%'
            },
            {
                'priority': 'Medium',
                'action': 'Contract Migration Campaign',
                'description': 'Incentivize month-to-month customers to upgrade to annual',
                'impact': 'Reduce churn risk by 65%'
            },
            {
                'priority': 'Medium',
                'action': 'Feature Adoption Drive',
                'description': 'Targeted campaigns to increase feature utilization',
                'impact': 'Improve retention through value realization'
            }
        ]
        
        return recommendations
    