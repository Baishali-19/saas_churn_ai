# tests/test_complete_email_workflow.py
import sys
import os

# Add parent directory to Python path for imports
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from orchestrator.churn_prevention_hub import ChurnPreventionOrchestrator
from utils.data_processor import SaaSDataProcessor

def test_complete_workflow():
    """Test the complete email workflow from customer analysis to email sending"""
    
    print("🚀 Testing Complete Email Workflow")
    print("=" * 50)
    
    try:
        # Initialize orchestrator with email enabled
        orchestrator = ChurnPreventionOrchestrator(enable_email=True)
        
        # Check system status
        status = orchestrator.get_system_status()
        print(f"System Status: {status['orchestrator_status']}")
        
        # Check if email orchestrator is available
        email_status = status['agents'].get('email_orchestrator', {})
        print(f"Email Integration: {email_status.get('status', 'unknown')}")
        print(f"Email Enabled: {email_status.get('enabled', False)}")
        
        if email_status.get('status') != 'active':
            print("⚠️ Email integration not active - check your .env file")
            print("   Required: RESEND_API_KEY, RESEND_FROM_EMAIL")
            return
        
        print("\n📊 Loading and Processing Data...")
        
        # Load sample data
        processor = SaaSDataProcessor()
        df = processor.load_and_transform_data('data/WA_Fn-UseC_-Telco-Customer-Churn.csv')
        X, y = processor.prepare_features(df)
        X_train, X_test, y_train, y_test = processor.split_data(X, y)
        
        print(f"   Loaded {len(X_test)} test customers")
        
        # Analyze customer
        print(f"\n🔍 Analyzing Customer...")
        customer_data = X_test.iloc[[0]]
        result = orchestrator.analyze_customer("TEST_CUSTOMER_001", customer_data)
        
        # Display results
        print(f"\n📋 Customer Analysis Result:")
        print(f"  Customer ID: {result.customer_id}")
        print(f"  Status: {result.status.value}")
        print(f"  Processing Time: {result.processing_time_seconds:.2f}s")
        
        if result.churn_probability:
            print(f"  Churn Probability: {result.churn_probability:.1%}")
            print(f"  Risk Level: {result.risk_level}")
        
        if result.strategy_quality_score:
            print(f"  Strategy Quality: {result.strategy_quality_score}/100")
        
        if result.errors:
            print(f"  Errors: {result.errors}")
            return
        
        if not result.retention_strategy:
            print("❌ No retention strategy generated - cannot test email")
            return
        
        # Show strategy preview
        strategy = result.retention_strategy
        print(f"\n📝 Generated Strategy:")
        print(f"  Summary: {strategy.get('summary', 'N/A')}")
        print(f"  Actions: {len(strategy.get('actions', []))} action items")
        
        # Test email sending (optional)
        print(f"\n" + "="*50)
        print("📧 Email Testing")
        test_email = input("Enter your email to test retention email (or press Enter to skip): ").strip()
        
        if test_email:
            print(f"📤 Sending retention email to {test_email}...")
            
            email_result = orchestrator.send_retention_email(
                customer_analysis_result=result,
                customer_email=test_email,
                customer_name="Test Customer"
            )
            
            if email_result:
                if email_result.status.value == 'sent':
                    print(f"✅ Email workflow completed successfully!")
                    print(f"   Status: {email_result.status.value}")
                    print(f"   Subject: {email_result.subject}")
                    if email_result.delivery_time is not None:
                        print(f"   Delivery Time: {email_result.delivery_time:.2f}s")
                    if email_result.message_id:
                        print(f"   Email ID: {email_result.message_id}")
                    print(f"\n📬 Check your inbox at {test_email}")
                else:
                    print(f"❌ Email sending failed!")
                    print(f"   Status: {email_result.status.value}")
                    if email_result.error_message:
                        print(f"   Error: {email_result.error_message}")
            else:
                print(f"❌ Email sending failed - no result returned")
                
        else:
            print("⏭️ Skipping email send test")
        
        # Display final statistics
        if hasattr(orchestrator, 'email_orchestrator') and orchestrator.email_orchestrator:
            stats = orchestrator.email_orchestrator.get_stats()
            print(f"\n📈 Email Statistics:")
            print(f"   Total Sent: {stats.get('total_sent', 0)}")
            print(f"   Success Rate: {stats.get('success_rate', 0):.1%}")
        
        print(f"\n✅ Complete workflow test finished!")
        
    except Exception as e:
        print(f"❌ Workflow test failed: {e}")
        import traceback
        traceback.print_exc()

def test_batch_email_workflow():
    """Test batch processing with email integration"""
    
    print("\n🚀 Testing Batch Email Workflow")
    print("=" * 50)
    
    try:
        # Initialize orchestrator
        orchestrator = ChurnPreventionOrchestrator(enable_email=True)
        
        # Load data
        processor = SaaSDataProcessor()
        df = processor.load_and_transform_data('data/WA_Fn-UseC_-Telco-Customer-Churn.csv')
        X, y = processor.prepare_features(df)
        X_train, X_test, y_train, y_test = processor.split_data(X, y)
        
        # Process small batch
        batch_data = X_test.head(3)
        print(f"Processing batch of {len(batch_data)} customers...")
        
        batch_result = orchestrator.analyze_batch(batch_data)
        
        print(f"\n📊 Batch Results:")
        print(f"   Total Customers: {len(batch_result.results)}")
        print(f"   Success Rate: {batch_result.summary['success_rate']:.1%}")
        print(f"   Total Processing Time: {batch_result.total_processing_time:.2f}s")
        print(f"   Average Time per Customer: {batch_result.total_processing_time/len(batch_result.results):.2f}s")
        
        # Show individual results
        for i, result in enumerate(batch_result.results):
            print(f"\n   Customer {i+1}: {result.customer_id}")
            print(f"     Status: {result.status.value}")
            if result.churn_probability:
                print(f"     Risk: {result.risk_level} ({result.churn_probability:.1%})")
            if result.strategy_quality_score:
                print(f"     Strategy Quality: {result.strategy_quality_score}/100")
        
        print(f"\n✅ Batch workflow test completed!")
        
    except Exception as e:
        print(f"❌ Batch test failed: {e}")

if __name__ == "__main__":
    # Run both tests
    test_complete_workflow()
    
    # Ask if user wants to run batch test too
    run_batch = input("\nRun batch processing test? (y/n): ").lower()
    if run_batch in ['y', 'yes']:
        test_batch_email_workflow()
    
    print("\n🎯 All tests completed!")