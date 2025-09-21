import os
import sys
import logging
from typing import Dict, List, Optional, Any
from datetime import datetime, timedelta
from dataclasses import dataclass
from enum import Enum
import requests
import json
from jinja2 import Template

# Auto-load environment variables from .env file
try:
    from dotenv import load_dotenv
    load_dotenv()  # This automatically loads .env from current directory
    print("✅ Environment variables loaded from .env file")
except ImportError:
    print("⚠️ python-dotenv not installed. Install with: pip install python-dotenv")
    print("   Run: pip install python-dotenv")
except Exception as e:
    print(f"⚠️ Could not load .env file: {e}")

# Setup logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# ======================
# Data Models
# ======================

class EmailStatus(Enum):
    PENDING = "pending"
    SENT = "sent"
    FAILED = "failed"

@dataclass
class EmailResult:
    """Result of email sending operation"""
    email_id: str
    status: EmailStatus
    timestamp: datetime
    recipient: str
    subject: str
    message_id: Optional[str] = None
    error_message: Optional[str] = None
    delivery_time: Optional[float] = None

@dataclass
class ChurnEmailTemplate:
    """Template for churn prevention emails"""
    template_name: str
    subject_template: str
    body_template: str
    email_type: str

# ======================
# Email Templates
# ======================

EMAIL_TEMPLATES = {
    'retention_offer': ChurnEmailTemplate(
        template_name='retention_offer',
        subject_template="🎁 Special offer just for you, {{customer_name}}!",
        body_template="""
<html>
<body style="font-family: Arial, sans-serif; line-height: 1.6; color: #333;">
    <div style="max-width: 600px; margin: 0 auto; padding: 20px;">
        <h2 style="color: #2c3e50;">Hi {{customer_name}},</h2>
        
        <p>We've noticed you might be considering other options, and we'd hate to see you go!</p>
        
        <div style="background: #f8f9fa; padding: 20px; border-radius: 8px; margin: 20px 0;">
            <h3 style="color: #e74c3c; margin-top: 0;">{{offer_title}}</h3>
            <p>{{offer_description}}</p>
        </div>
        
        <h4>Your personalized benefits:</h4>
        <ul>
        {% for benefit in benefits %}
            <li>{{benefit}}</li>
        {% endfor %}
        </ul>
        
        <div style="background: #3498db; color: white; padding: 15px; text-align: center; border-radius: 8px; margin: 20px 0;">
            <p style="margin: 0; font-size: 16px;"><strong>This offer expires on {{offer_expiry}}</strong></p>
        </div>
        
        <div style="text-align: center; margin: 30px 0;">
            <a href="{{calendar_link}}" style="background: #27ae60; color: white; padding: 12px 30px; text-decoration: none; border-radius: 6px; font-weight: bold;">Accept This Offer</a>
        </div>
        
        <p>Questions? Reply to this email or <a href="{{calendar_link}}">schedule a quick call</a>.</p>
        
        <div style="margin-top: 30px; padding-top: 20px; border-top: 1px solid #eee; color: #666; font-size: 14px;">
            <p>Best regards,<br>
            {{sender_name}}<br>
            {{company_name}}</p>
            
            <p><em>P.S. Your account insights show {{key_insight}} - let's discuss how we can better support your goals!</em></p>
        </div>
    </div>
</body>
</html>
        """,
        email_type='retention_offer'
    ),
    
    'support_outreach': ChurnEmailTemplate(
        template_name='support_outreach',
        subject_template="Let's solve this together, {{customer_name}}",
        body_template="""
<html>
<body style="font-family: Arial, sans-serif; line-height: 1.6; color: #333;">
    <div style="max-width: 600px; margin: 0 auto; padding: 20px;">
        <h2 style="color: #2c3e50;">Hi {{customer_name}},</h2>
        
        <p>Our system flagged that you might be experiencing some challenges with {{product_name}}.</p>
        
        <div style="background: #fff3cd; border: 1px solid #ffeaa7; padding: 20px; border-radius: 8px; margin: 20px 0;">
            <h4 style="color: #856404; margin-top: 0;">We're here to help:</h4>
            <p>{{support_message}}</p>
        </div>
        
        <h4>Get instant help:</h4>
        <ul>
            <li>📞 <a href="{{calendar_link}}">Schedule a call</a></li>
            <li>💬 <a href="{{support_chat_link}}">Live chat support</a></li>
            <li>📚 <a href="{{help_center_link}}">Browse help center</a></li>
        </ul>
        
        <div style="background: #d1ecf1; border: 1px solid #bee5eb; padding: 15px; border-radius: 6px; margin: 20px 0;">
            <p style="margin: 0;"><strong>Success Story:</strong> Customers with similar usage patterns typically see {{success_metric}}% improvement after our support session.</p>
        </div>
        
        <p>Looking forward to helping you succeed!</p>
        
        <div style="margin-top: 30px; padding-top: 20px; border-top: 1px solid #eee; color: #666; font-size: 14px;">
            <p>Best regards,<br>
            {{sender_name}}<br>
            {{company_name}}</p>
        </div>
    </div>
</body>
</html>
        """,
        email_type='support_outreach'
    )
}

# ======================
# Resend Email Service
# ======================

class ResendEmailService:
    """Resend email service for churn prevention"""
    
    def __init__(self):
        """Initialize Resend service with environment variables"""
        self.api_key = os.getenv('RESEND_API_KEY')
        self.from_email = os.getenv('RESEND_FROM_EMAIL', 'noreply@yourcompany.com')
        self.api_url = "https://api.resend.com/emails"
        self.sent_emails: List[EmailResult] = []
        
        # Validate configuration
        if not self.api_key:
            raise ValueError(
                "RESEND_API_KEY not found in environment variables!\n"
                "Please add RESEND_API_KEY=re_your-api-key to your .env file"
            )
        
        logger.info(f"✅ Resend service initialized - From: {self.from_email}")
    
    def send_email(self, to_email: str, subject: str, body: str, **kwargs) -> EmailResult:
        """Send email via Resend API"""
        start_time = datetime.now()
        email_id = f"resend_{int(start_time.timestamp())}"
        
        result = EmailResult(
            email_id=email_id,
            status=EmailStatus.PENDING,
            timestamp=start_time,
            recipient=to_email,
            subject=subject
        )
        
        try:
            headers = {
                'Authorization': f'Bearer {self.api_key}',
                'Content-Type': 'application/json',
            }
            
            payload = {
                'from': self.from_email,
                'to': [to_email],
                'subject': subject,
                'html': body
            }
            
            logger.info(f"📤 Sending email to {to_email}...")
            response = requests.post(self.api_url, headers=headers, json=payload, timeout=30)
            response.raise_for_status()
            
            # Parse response
            response_data = response.json()
            
            # Mark as successful
            end_time = datetime.now()
            result.status = EmailStatus.SENT
            result.delivery_time = (end_time - start_time).total_seconds()
            result.message_id = response_data.get('id')
            
            logger.info(f"✅ Email sent successfully - ID: {result.message_id}")
            
        except requests.exceptions.RequestException as e:
            result.status = EmailStatus.FAILED
            result.error_message = f"Request failed: {str(e)}"
            logger.error(f"❌ Resend API request failed: {e}")
            
        except Exception as e:
            result.status = EmailStatus.FAILED
            result.error_message = str(e)
            logger.error(f"❌ Unexpected error: {e}")
        
        self.sent_emails.append(result)
        return result
    
    def get_delivery_stats(self) -> Dict[str, Any]:
        """Get email delivery statistics"""
        total_sent = len(self.sent_emails)
        if total_sent == 0:
            return {'total_sent': 0, 'success_rate': 0}
        
        successful = sum(1 for email in self.sent_emails if email.status == EmailStatus.SENT)
        
        return {
            'total_sent': total_sent,
            'successful': successful,
            'failed': total_sent - successful,
            'success_rate': successful / total_sent if total_sent > 0 else 0,
            'provider': 'Resend'
        }

# ======================
# Email Orchestrator
# ======================

class ChurnEmailOrchestrator:
    """Orchestrates email communications for churn prevention"""
    
    def __init__(self):
        """Initialize with Resend service and environment settings"""
        
        # Load configuration from environment
        self.company_name = os.getenv('COMPANY_NAME', 'Your SaaS Company')
        self.sender_name = os.getenv('SENDER_NAME', 'Customer Success Team')
        self.calendar_link = os.getenv('CALENDAR_LINK', 'https://calendly.com/your-team')
        self.support_chat_link = os.getenv('SUPPORT_CHAT_LINK', 'https://yourcompany.com/chat')
        self.help_center_link = os.getenv('HELP_CENTER_LINK', 'https://yourcompany.com/help')
        
        # Initialize email service
        self.email_service = ResendEmailService()
        self.templates = EMAIL_TEMPLATES.copy()
        
        logger.info(f"📧 Email orchestrator ready - Company: {self.company_name}")
    
    def generate_email_from_strategy(self, 
                                   customer_analysis_result,
                                   customer_email: str,
                                   customer_name: str = "Valued Customer") -> Optional[EmailResult]:
        """Generate and send email based on churn prevention strategy"""
        
        if not customer_analysis_result.retention_strategy:
            logger.warning("No retention strategy available")
            return None
        
        strategy = customer_analysis_result.retention_strategy
        
        # Determine email type based on strategy
        email_type = self._determine_email_type(strategy)
        if not email_type:
            logger.info("Strategy doesn't include email communication")
            return None
        
        # Get template
        template = self.templates.get(email_type)
        if not template:
            logger.error(f"Template not found: {email_type}")
            return None
        
        # Prepare variables
        template_vars = self._prepare_template_variables(
            customer_analysis_result, 
            customer_name,
            strategy
        )
        
        # Render email
        try:
            subject = self._render_template(template.subject_template, template_vars)
            body = self._render_template(template.body_template, template_vars)
            
            # Send email
            return self.email_service.send_email(
                to_email=customer_email,
                subject=subject,
                body=body
            )
            
        except Exception as e:
            logger.error(f"Email generation failed: {e}")
            return None
    
    def _determine_email_type(self, strategy: Dict) -> Optional[str]:
        """Determine email type based on strategy content"""
        actions = strategy.get('actions', [])
        action_text = ' '.join([action.get('action', '').lower() for action in actions])
        
        # Check for support-related actions
        if any(keyword in action_text for keyword in ['support', 'help', 'training', 'onboard', 'assist']):
            return 'support_outreach'
        
        # Default to retention offer
        return 'retention_offer' if actions else None
    
    def _prepare_template_variables(self, customer_analysis_result, customer_name: str, strategy: Dict) -> Dict[str, Any]:
        """Prepare variables for email template rendering"""
        
        # Base variables from environment
        template_vars = {
            'customer_name': customer_name,
            'sender_name': self.sender_name,
            'company_name': self.company_name,
            'product_name': self.company_name,
            'calendar_link': self.calendar_link,
            'support_chat_link': self.support_chat_link,
            'help_center_link': self.help_center_link,
            'current_date': datetime.now().strftime('%Y-%m-%d')
        }
        
        # Strategy-specific variables
        actions = strategy.get('actions', [])
        template_vars.update({
            'offer_title': strategy.get('summary', 'Special Retention Offer'),
            'offer_description': strategy.get('rationale', 'We want to keep you as a valued customer'),
            'benefits': [action.get('action', '') for action in actions[:3]],
            'offer_expiry': (datetime.now() + timedelta(days=14)).strftime('%B %d, %Y'),
            'success_metric': '25'
        })
        
        # Prediction insights
        if customer_analysis_result.prediction_explanation:
            template_vars.update({
                'churn_probability': f"{customer_analysis_result.churn_probability:.0%}",
                'risk_level': customer_analysis_result.risk_level,
                'key_insight': 'great potential for continued growth',
                'usage_insight': f"you're in our {customer_analysis_result.risk_level} priority category"
            })
        
        return template_vars
    
    def _render_template(self, template_string: str, variables: Dict[str, Any]) -> str:
        """Render Jinja2 template with variables"""
        try:
            template = Template(template_string)
            return template.render(**variables)
        except Exception as e:
            logger.error(f"Template rendering failed: {e}")
            return template_string
    
    def get_stats(self) -> Dict[str, Any]:
        """Get email sending statistics"""
        return self.email_service.get_delivery_stats()

# ======================
# Testing Functions
# ======================

def check_environment():
    """Check if environment is properly configured"""
    
    print("🔍 Checking Environment Configuration")
    print("=" * 45)
    
    required_vars = ['RESEND_API_KEY', 'GROQ_API_KEY']
    optional_vars = ['RESEND_FROM_EMAIL', 'COMPANY_NAME', 'SENDER_NAME']
    
    all_good = True
    
    # Check required
    for var in required_vars:
        if os.getenv(var):
            print(f"✅ {var}: {'*' * 8}{os.getenv(var)[-4:]}")
        else:
            print(f"❌ {var}: Missing")
            all_good = False
    
    # Check optional
    for var in optional_vars:
        value = os.getenv(var)
        if value:
            print(f"📝 {var}: {value}")
        else:
            print(f"⚠️ {var}: Using default")
    
    if not all_good:
        print(f"\n❌ Missing required environment variables!")
        print("📝 Please add them to your .env file")
    else:
        print(f"\n✅ Environment configuration looks good!")
    
    return all_good

def test_email_integration():
    """Test the email integration"""
    
    if not check_environment():
        return None
    
    try:
        print(f"\n📧 Testing Email Integration...")
        
        # Initialize orchestrator
        orchestrator = ChurnEmailOrchestrator()
        
        print(f"✅ Email orchestrator initialized successfully!")
        print(f"   Company: {orchestrator.company_name}")
        print(f"   Sender: {orchestrator.sender_name}")
        print(f"   Templates: {len(orchestrator.templates)}")
        
        # Optional: Test sending actual email
        print(f"\n" + "="*50)
        test_email = input("Enter test email address (or press Enter to skip): ").strip()
        
        if test_email:
            print(f"📤 Sending test email to {test_email}...")
            
            # Create mock customer analysis result for testing
            from datetime import datetime
            
            # Mock data structure (simplified for testing)
            class MockResult:
                def __init__(self):
                    self.customer_id = "TEST_001"
                    self.churn_probability = 0.75
                    self.risk_level = "High"
                    self.prediction_explanation = {
                        'business_interpretation': 'Customer shows signs of decreased engagement'
                    }
                    self.retention_strategy = {
                        'summary': 'Premium Support + Training Package',
                        'rationale': 'Customer needs hands-on assistance to maximize platform value',
                        'actions': [
                            {'action': 'Provide dedicated customer success manager'},
                            {'action': 'Schedule personalized product training session'},
                            {'action': 'Offer premium support for 3 months at no additional cost'}
                        ]
                    }
                    self.strategy_quality_score = 87
            
            mock_result = MockResult()
            
            # Send test email
            email_result = orchestrator.generate_email_from_strategy(
                customer_analysis_result=mock_result,
                customer_email=test_email,
                customer_name="Test Customer"
            )
            
            if email_result and email_result.status.value == 'sent':
                print(f"✅ Test email sent successfully!")
                print(f"   Email ID: {email_result.message_id}")
                print(f"   Subject: {email_result.subject}")
                print(f"   Delivery time: {email_result.delivery_time:.2f}s")
                print(f"   Check your inbox at {test_email}")
            else:
                print(f"❌ Test email failed")
                if email_result and email_result.error_message:
                    print(f"   Error: {email_result.error_message}")
        else:
            print("⏭️ Skipping test email send")
        
        return orchestrator
        
    except Exception as e:
        print(f"❌ Email integration test failed: {e}")
        return None

if __name__ == "__main__":
    test_email_integration()