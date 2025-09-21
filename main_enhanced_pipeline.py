"""
Main Enhanced Pipeline for SaaS Churn Prediction
Combines all components: data processing, feature engineering, model training, and comparison
"""

import os
import sys
import pandas as pd
import numpy as np
from sklearn.model_selection import train_test_split
from sklearn.preprocessing import StandardScaler
import warnings
warnings.filterwarnings('ignore')

# Add project root to path
project_root = os.path.dirname(os.path.abspath(__file__))
sys.path.append(project_root)

# Import our modules
try:
    from utils.data_processor import DataProcessor
    from agents.prediction_agent import ChurnPredictionAgent
    from enhanced.advanced_feature_engineering import AdvancedFeatureEngineering
    from enhanced.model_comparison import ModelComparison
except ImportError as e:
    print(f"❌ Import error: {e}")
    print("Make sure all required files exist and dependencies are installed.")
    sys.exit(1)

class EnhancedChurnPipeline:
    """Main pipeline orchestrating the entire churn prediction workflow"""
    
    def __init__(self, data_path="data/WA_Fn-UseC_-Telco-Customer-Churn.csv"):
        self.data_path = data_path
        self.raw_data = None
        self.processed_data = None
        self.X_train = None
        self.X_test = None
        self.y_train = None
        self.y_test = None
        
        # Initialize components
        self.data_processor = DataProcessor()
        self.feature_engineer = AdvancedFeatureEngineering()
        self.prediction_agent = ChurnPredictionAgent()
        self.model_comparator = ModelComparison()
        
        print("🚀 Enhanced Churn Prediction Pipeline Initialized")
    
    def load_and_process_data(self):
        """Load and process the raw data"""
        
        print("\n📥 Loading and processing data...")
        
        # Load raw data
        if not os.path.exists(self.data_path):
            print(f"❌ Data file not found: {self.data_path}")
            return False
        
        self.raw_data = pd.read_csv(self.data_path)
        print(f"✅ Loaded {len(self.raw_data)} records from {self.data_path}")
        
        # Process data (Telco → SaaS transformation)
        self.processed_data = self.data_processor.process_telco_to_saas(self.raw_data)
        print(f"✅ Processed data: {self.processed_data.shape}")
        
        # Save processed data
        processed_path = "data/saas_customer_data.csv"
        os.makedirs("data", exist_ok=True)
        self.processed_data.to_csv(processed_path, index=False)
        print(f"💾 Saved processed data to {processed_path}")
        
        return True
    
    def engineer_features(self):
        """Apply advanced feature engineering"""
        
        print("\n🔧 Engineering advanced features...")
        
        if self.processed_data is None:
            print("❌ No processed data available. Run load_and_process_data() first.")
            return False
        
        # Apply feature engineering
        enhanced_data = self.feature_engineer.create_all_features(self.processed_data)
        print(f"✅ Enhanced features: {enhanced_data.shape[1]} total features")
        
        # Split features and target
        if 'churn' in enhanced_data.columns:
            X = enhanced_data.drop('churn', axis=1)
            y = enhanced_data['churn']
        else:
            print("❌ No 'churn' column found in processed data")
            return False
        
        # Train-test split
        self.X_train, self.X_test, self.y_train, self.y_test = train_test_split(
            X, y, test_size=0.2, random_state=42, stratify=y
        )
        
        print(f"✅ Train set: {self.X_train.shape}, Test set: {self.X_test.shape}")
        print(f"✅ Churn rate - Train: {self.y_train.mean():.3f}, Test: {self.y_test.mean():.3f}")
        
        return True
    
    def train_and_compare_models(self):
        """Train multiple models and compare performance"""
        
        print("\n🤖 Training and comparing models...")
        
        if self.X_train is None:
            print("❌ No training data available. Run engineer_features() first.")
            return False
        
        # Train models using the prediction agent
        model_scores = self.prediction_agent.train_and_compare_models(
            self.X_train, self.y_train, cv_folds=5
        )
        
        # Evaluate on test set
        evaluation_results = self.prediction_agent.evaluate_model(self.X_test, self.y_test)
        
        print(f"\n🎯 Best model: {self.prediction_agent.best_model_name}")
        print(f"🎯 Test AUC: {evaluation_results['test_auc']:.4f}")
        
        # Detailed model comparison
        comparison_results = self.model_comparator.compare_models(
            self.prediction_agent.models,
            self.X_train, self.y_train,
            self.X_test, self.y_test
        )
        
        return comparison_results
    
    def generate_visualizations(self):
        """Generate all performance visualizations"""
        
        print("\n📊 Generating visualizations...")
        
        # Create output directory
        os.makedirs("outputs", exist_ok=True)
        
        # Model comparison plots
        self.model_comparator.plot_model_comparison(save_path="outputs/model_comparison.png")
        
        # ROC curves
        self.model_comparator.plot_roc_curves(
            self.X_test, self.y_test, 
            save_path="outputs/roc_curves.png"
        )
        
        # Learning curves
        self.model_comparator.plot_learning_curves(
            self.prediction_agent.models,
            self.X_train, self.y_train,
            save_path="outputs/learning_curves.png"
        )
        
        # Feature importance
        feature_importance = self.prediction_agent.get_feature_importance()
        if not feature_importance.empty:
            plt.figure(figsize=(10, 8))
            top_features = feature_importance.head(15)
            plt.barh(range(len(top_features)), top_features['importance'])
            plt.yticks(range(len(top_features)), top_features['feature'])
            plt.xlabel('Feature Importance')
            plt.title('🎯 Top 15 Most Important Features')
            plt.tight_layout()
            plt.savefig("outputs/feature_importance.png", dpi=300, bbox_inches='tight')
            plt.show()
            print("✅ Feature importance plot saved")
    
    def save_models(self):
        """Save the trained models"""
        
        print("\n💾 Saving models...")
        
        # Create models directory
        os.makedirs("models", exist_ok=True)
        
        # Save best model
        model_path = "models/enhanced_churn_model.pkl"
        self.prediction_agent.save_model(model_path)
        
        # Save comparison results
        results_df = self.model_comparator.export_results_to_csv("outputs/model_comparison_results.csv")
        
        print("✅ Models and results saved successfully")
        
        return model_path
    
    def generate_final_report(self):
        """Generate comprehensive final report"""
        
        print("\n📋 Generating final report...")
        
        # Get model comparison report
        comparison_report = self.model_comparator.generate_comparison_report()
        
        # Get feature importance summary
        feature_importance = self.prediction_agent.get_feature_importance()
        
        # Create comprehensive report
        final_report = [
            "🎯 SAAS CHURN PREDICTION - ENHANCED PIPELINE REPORT",
            "=" * 60,
            "",
            "📊 DATA SUMMARY:",
            f"   Total customers: {len(self.processed_data)}",
            f"   Features after engineering: {self.X_train.shape[1]}",
            f"   Churn rate: {self.y_train.mean():.3f}",
            "",
            comparison_report,
            "",
            "🔥 TOP 10 MOST IMPORTANT FEATURES:",
            "-" * 40
        ]
        
        if not feature_importance.empty:
            for i, (_, row) in enumerate(feature_importance.head(10).iterrows(), 1):
                final_report.append(f"{i:2d}. {row['feature']:<30} ({row['importance']:.4f})")
        
        final_report.extend([
            "",
            "✅ Pipeline completed successfully!",
            "📁 Check 'outputs/' folder for visualizations",
            "📁 Check 'models/' folder for saved models"
        ])
        
        report_text = "\n".join(final_report)
        
        # Save report
        os.makedirs("outputs", exist_ok=True)
        with open("outputs/final_report.txt", "w") as f:
            f.write(report_text)
        
        print(report_text)
        return report_text
    
    def run_complete_pipeline(self):
        """Run the entire enhanced pipeline"""
        
        print("🚀 Starting Enhanced SaaS Churn Prediction Pipeline")
        print("=" * 60)
        
        steps = [
            ("Loading and processing data", self.load_and_process_data),
            ("Engineering features", self.engineer_features),
            ("Training and comparing models", self.train_and_compare_models),
            ("Generating visualizations", self.generate_visualizations),
            ("Saving models", self.save_models),
            ("Generating final report", self.generate_final_report)
        ]
        
        for i, (step_name, step_function) in enumerate(steps, 1):
            print(f"\n🔄 Step {i}/{len(steps)}: {step_name}")
            try:
                result = step_function()
                if result is False:
                    print(f"❌ Step {i} failed. Pipeline stopped.")
                    return False
                print(f"✅ Step {i} completed successfully")
            except Exception as e:
                print(f"❌ Error in step {i}: {e}")
                return False
        
        print("\n🎉 Enhanced pipeline completed successfully!")
        print("📁 Check the 'outputs/' and 'models/' folders for results")
        return True
    
    def quick_prediction_demo(self, customer_index=0):
        """Demo prediction on a sample customer"""
        
        if self.X_test is None:
            print("❌ No test data available. Run the pipeline first.")
            return
        
        print(f"\n🔮 Quick Prediction Demo - Customer {customer_index}")
        print("-" * 50)
        
        # Get sample customer
        sample_customer = self.X_test.iloc[customer_index:customer_index+1]
        actual_churn = self.y_test.iloc[customer_index]
        
        # Setup SHAP explainer
        self.prediction_agent.setup_shap_explainer(self.X_train.sample(100))
        
        # Get explanation
        explanation = self.prediction_agent.explain_prediction(
            sample_customer, 
            customer_id=f"CUST_{customer_index:04d}"
        )
        
        print(f"Customer ID: {explanation['customer_id']}")
        print(f"Churn Probability: {explanation['churn_probability']:.3f}")
        print(f"Risk Level: {explanation['risk_level']}")
        print(f"Actual Churn: {'Yes' if actual_churn else 'No'}")
        print(f"Model Used: {explanation['model_used']}")
        print("\n📈 Business Interpretation:")
        print(f"   {explanation['business_interpretation']}")
        
        if explanation['top_risk_factors']:
            print("\n🔍 Top Risk Factors:")
            for factor in explanation['top_risk_factors'][:3]:
                direction = "⬆️" if factor['direction'] == 'increases_churn' else "⬇️"
                print(f"   {direction} {factor['feature']}: {factor['contribution']:.3f}")
        
        return explanation


def main():
    """Main execution function"""
    
    print("🎯 SaaS Churn Prediction - Enhanced Pipeline")
    print("=" * 50)
    
    # Initialize pipeline
    pipeline = EnhancedChurnPipeline()
    
    # Check if data file exists
    if not os.path.exists(pipeline.data_path):
        print(f"❌ Data file not found: {pipeline.data_path}")
        print("Please ensure the Telco Customer Churn dataset is in the data/ folder")
        return
    
    # Run complete pipeline
    success = pipeline.run_complete_pipeline()
    
    if success:
        print("\n🎉 Pipeline completed successfully!")
        
        # Run a quick demo prediction
        print("\n" + "="*60)
        pipeline.quick_prediction_demo(customer_index=0)
        pipeline.quick_prediction_demo(customer_index=1)
        
        # Print final summary
        summary = pipeline.model_comparator.get_performance_summary()
        print(f"\n📊 FINAL SUMMARY:")
        print(f"   Best Model: {summary['best_model']}")
        print(f"   Best AUC: {summary['best_auc']:.4f}")
        print(f"   Performance: {summary['performance_tier']}")
        print(f"   Models Compared: {summary['models_compared']}")
        
    else:
        print("❌ Pipeline failed. Check error messages above.")


if __name__ == "__main__":
    main()