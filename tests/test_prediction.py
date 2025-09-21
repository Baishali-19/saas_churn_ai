import sys, os
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))

from utils.data_processor import SaaSDataProcessor
from agents.prediction_agent import ChurnPredictionAgent
import pandas as pd

def test_prediction_agent():
    print("🚀 Testing SaaS Churn Prediction Agent\n")
    
    # Load and prepare data
    processor = SaaSDataProcessor()
    df = processor.load_and_transform_data('data/WA_Fn-UseC_-Telco-Customer-Churn.csv')
    X, y = processor.prepare_features(df)
    X_train, X_test, y_train, y_test = processor.split_data(X, y)
    
    print(f"📊 Training data: {X_train.shape[0]} customers")
    print(f"📊 Test data: {X_test.shape[0]} customers\n")
    
    # Initialize and train prediction agent
    agent = ChurnPredictionAgent()
    
    print("🤖 Training multiple ML models...")
    model_scores = agent.train_and_compare_models(X_train, y_train)
    
    print("\n📈 Model Comparison Results:")
    for model_name, scores in model_scores.items():
        cv_mean = scores['cv_mean']
        cv_std = scores['cv_std']
        if cv_mean is not None and cv_std is not None:
            print(f"  {model_name:15} - AUC: {cv_mean:.4f} (+/- {cv_std*2:.4f})")
        else:
            print(f"  {model_name:15} - Loaded pretrained model (no CV scores)")
    print(f"\n🏆 Best Model: {agent.best_model_name}")
    
    # Evaluate on test data
    print("\n🧪 Testing on unseen data...")
    eval_results = agent.evaluate_model(X_test, y_test)
    print(f"📊 Test AUC Score: {eval_results['test_auc']:.4f}")
    
    # Feature importance
    print("\n🔍 Top 10 Most Important Features:")
    importance_df = agent.get_feature_importance()
    for i, row in importance_df.head(10).iterrows():
        print(f"  {i+1:2d}. {row['feature']:25} - {row['importance']:.4f}")
    
    # Setup SHAP explainer
    print("\n🔬 Setting up explainability...")
    agent.setup_shap_explainer(X_train)
    
    # Test individual prediction
    print("\n🎯 Individual Customer Prediction Example:")
    sample_customer = X_test.iloc[[0]]  # Take first test customer
    actual_churn = y_test.iloc[0]
    
    explanation = agent.explain_prediction(sample_customer, customer_id="TEST_001")
    
    print(f"Customer ID: {explanation['customer_id']}")
    print(f"Actual Outcome: {'Churned' if actual_churn == 1 else 'Retained'}")
    print(f"Predicted Risk: {explanation['risk_level']}")
    print(f"Churn Probability: {explanation['churn_probability']:.1%}")
    print(f"Model Used: {explanation['model_used']}")
    
    if explanation['top_risk_factors']:
        print("\n📋 Top Risk Factors:")
        for i, factor in enumerate(explanation['top_risk_factors'], 1):
            direction = "📈" if factor['direction'] == 'increases_churn' else "📉"
            print(f"  {i}. {direction} {factor['feature']}: {factor['contribution']:.3f}")
    
    print(f"\n💡 Business Interpretation:")
    print(f"   {explanation['business_interpretation']}")
    
    # Batch prediction
    print(f"\n📊 Top 5 Highest Risk Customers:")
    batch_predictions = agent.predict_batch(X_test.head(20))
    top_risk = batch_predictions.head(5)
    
    for i, (idx, customer) in enumerate(top_risk.iterrows(), 1):
        print(f"  {i}. Customer {idx} - Risk: {customer['churn_probability']:.1%} ({customer['risk_level']} Risk)")
    
    # Model summary
    print(f"\n📋 Model Summary:")
    summary = agent.get_model_summary()
    print(f"   Models Compared: {summary['models_compared']}")
    print(f"   Best Model: {summary['best_model']}")
    
    best_score = summary['best_score']
    if best_score is not None:
        best_score_str = f"{best_score:.4f}"
    else:
        best_score_str = "N/A (pretrained model)"

    print(f"   Best CV Score: {best_score_str}")

    print(f"   Features Used: {summary['features_used']}")
    
    print("\n✅ Prediction Agent Test Complete!")
    return agent, eval_results

if __name__ == "__main__":
    agent, results = test_prediction_agent()
