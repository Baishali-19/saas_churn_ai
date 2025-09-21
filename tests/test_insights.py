import sys
import os
sys.path.append(os.path.abspath(os.path.join(os.path.dirname(__file__), "..")))
from utils.data_processor import SaaSDataProcessor
from agents.prediction_agent import ChurnPredictionAgent
from agents.langchain_insight_agent import LangChainInsightAgent
import pandas as pd

def test_insight_agent():
    print("🧠 Testing LangChain Insight Agent\n")
    
    # Load and prepare data
    processor = SaaSDataProcessor()
    df = processor.load_and_transform_data('data/WA_Fn-UseC_-Telco-Customer-Churn.csv')
    X, y = processor.prepare_features(df)
    X_train, X_test, y_train, y_test = processor.split_data(X, y)
    
    # Train prediction agent
    prediction_agent = ChurnPredictionAgent()
    prediction_agent.train_and_compare_models(X_train, y_train)
    
    # Initialize insight agent
    insight_agent = LangChainInsightAgent(provider="groq")  # or provider="huggingface"
    
    print("🎯 Generating Customer-Level Insights\n")
    
    # Pick a few sample customers
    sample_customers = X_test.head(5)
    batch_predictions = prediction_agent.predict_batch(sample_customers)
    
    for idx, customer_row in sample_customers.iterrows():
        customer_id = f"CUST_{idx}"
        prediction_result = batch_predictions.loc[idx]
        customer_data_str = customer_row.to_dict()
        
        # Generate insights
        insight = insight_agent.generate_insight(f"{customer_data_str}\nPrediction: {prediction_result.to_dict()}")
        
        print("="*60)
        print(f"🎯 Customer ID: {customer_id}")
        print(f"Overview: {insight['overview']}\n")
        print(f"Key Insights:\n{insight['insights']}\n")
        print(f"Patterns:\n{insight['patterns']}\n")
        print(f"Recommendations:\n{insight['recommendations']}\n")
    
    print("\n✅ Customer-Level Insight Test Complete!\n")
    
    # Optional: Cohort-level summary
    print("📊 Cohort-Level Insights (Sample)")
    cohort_insight = insight_agent.generate_insight("Summary of churn predictions for the entire test dataset")
    print(cohort_insight)
    
    return insight_agent

if __name__ == "__main__":
    agent = test_insight_agent()
