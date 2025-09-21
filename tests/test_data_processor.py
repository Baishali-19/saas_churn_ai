from utils.data_processor import SaaSDataProcessor
import pandas as pd

# Test the data processor
def test_data_processing():
    processor = SaaSDataProcessor()
    
    # Load and transform data
    df = processor.load_and_transform_data('data/WA_Fn-UseC_-Telco-Customer-Churn.csv')
    
    if df is not None:
        print("✅ Data loaded successfully!")
        print(f"Dataset shape: {df.shape}")
        print(f"Churn rate: {df['churned'].mean():.2%}")
        
        # Check some SaaS features we created
        print("\n📊 SaaS Features Created:")
        saas_features = ['customer_lifetime_months', 'monthly_subscription_fee', 
                        'feature_adoption_rate', 'engagement_score']
        
        for feature in saas_features:
            if feature in df.columns:
                print(f"  {feature}: mean = {df[feature].mean():.2f}")
        
        # Prepare features
        X, y = processor.prepare_features(df)
        print(f"\n🔧 Features prepared: {X.shape[1]} features, {len(y)} samples")
        
        # Show feature names
        print("\n📋 Feature Names:")
        for i, name in enumerate(processor.get_feature_importance_names()):
            print(f"  {i+1}. {name}")
            
        return processor, df, X, y
    else:
        print("❌ Failed to load data")
        return None

if __name__ == "__main__":
   from utils.data_processor import SaaSDataProcessor
import pandas as pd

# Test the data processor
def test_data_processing():
    processor = SaaSDataProcessor()
    
    # Load and transform data
    df = processor.load_and_transform_data('data/WA_Fn-UseC_-Telco-Customer-Churn.csv')
    
    if df is not None:
        print("✅ Data loaded successfully!")
        print(f"Dataset shape: {df.shape}")
        print(f"Churn rate: {df['churned'].mean():.2%}")
        
        # Check some SaaS features we created
        print("\n📊 SaaS Features Created:")
        saas_features = ['customer_lifetime_months', 'monthly_subscription_fee', 
                        'feature_adoption_rate', 'engagement_score']
        
        for feature in saas_features:
            if feature in df.columns:
                print(f"  {feature}: mean = {df[feature].mean():.2f}")
        
        # Prepare features
        X, y = processor.prepare_features(df)
        print(f"\n🔧 Features prepared: {X.shape[1]} features, {len(y)} samples")
        
        # Show feature names
        print("\n📋 Feature Names:")
        for i, name in enumerate(processor.get_feature_importance_names()):
            print(f"  {i+1}. {name}")
            
        return processor, df, X, y
    else:
        print("❌ Failed to load data")
        return None

if __name__ == "__main__":
    result = test_data_processing()
