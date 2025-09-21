import numpy as np
import pandas as pd
from sklearn.ensemble import RandomForestClassifier, GradientBoostingClassifier
from sklearn.model_selection import StratifiedKFold
from sklearn.model_selection import cross_val_score, GridSearchCV
from sklearn.metrics import classification_report, confusion_matrix, roc_auc_score, roc_curve
import xgboost as xgb
import lightgbm as lgb
import shap
import matplotlib.pyplot as plt
import seaborn as sns
from typing import Dict, List, Tuple, Any
import logging
import pickle
import joblib
import sys, os
sys.path.append(os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from utils.data_processor import SaaSDataProcessor



logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class ChurnPredictionAgent:
    """
    AI Agent for SaaS Churn Prediction with Multiple Models and Explainability
    """
    
    def __init__(self, threshold=0.5, model_dir="models", model_filename="best_churn_model.pkl"):
        self.models = {}
        self.model_scores = {}
        self.best_model = None
        self.best_model_name = None
        self.best_score = 0
        self.model_dir = model_dir
        self.model_filename = model_filename
        self.model_path = os.path.join(self.model_dir, self.model_filename)
        self.feature_names = []
        self.shap_explainer = None
        self.is_trained = False
        self.threshold = threshold

        # Ensure models directory exists
        os.makedirs(self.model_dir, exist_ok=True)

        # Try loading existing model
        if os.path.exists(self.model_path):
            logging.info(f"Loading saved model from {self.model_path}")
            self.best_model = joblib.load(self.model_path)
            self.best_model_name = "random_forest (loaded)"
        else:
            logging.info("No saved model found. You’ll need to train one.")
        
    def initialize_models(self) -> Dict:
        """Initialize multiple ML models for comparison"""
        
        models = {
            'random_forest': RandomForestClassifier(
                n_estimators=100,
                max_depth=10,
                min_samples_split=5,
                min_samples_leaf=2,
                random_state=42,
                n_jobs=-1
            ),
            'gradient_boosting': GradientBoostingClassifier(
                n_estimators=100,
                learning_rate=0.1,
                max_depth=6,
                random_state=42
            ),
            'xgboost': xgb.XGBClassifier(
                n_estimators=100,
                learning_rate=0.1,
                max_depth=6,
                random_state=42,
                eval_metric='logloss'
            ),
            'lightgbm': lgb.LGBMClassifier(
                n_estimators=100,
                learning_rate=0.1,
                max_depth=6,
                random_state=42,
                verbose=-1
            )
        }
        
        self.models = models
        logger.info(f"Initialized {len(models)} models for comparison")
        return models
    
    def train_and_compare_models(self, X_train, y_train, cv_folds=5, force_retrain=False) -> Dict:
        """Train multiple models and compare performance or load saved one"""

        # Path for saving/loading the best model
        model_path = os.path.join(self.model_dir, "best_churn_model.pkl")

        # If model already saved and not forcing retrain → load it
        if os.path.exists(model_path) and not force_retrain:
            logger.info(f"Loading saved model from {model_path}")
            self.best_model = joblib.load(model_path)
            self.best_model_name = "pretrained_model"
            self.is_trained = True
            self.feature_names = X_train.columns.tolist()

            # Return a dummy score dict so test scripts don’t break
            return {
                self.best_model_name: {
                    'cv_mean': None,
                    'cv_std': None,
                    'cv_scores': []
                }
            }

        # Otherwise → Train fresh
        if not self.models:
            self.initialize_models()
        
        self.feature_names = list(X_train.columns)
        logger.info(f"Training models with {len(self.feature_names)} features")

        # Train and evaluate each model
        for name, model in self.models.items():
            logger.info(f"Training {name}...")

            cv = StratifiedKFold(n_splits=cv_folds, shuffle=True, random_state=42)
            cv_scores = cross_val_score(
                model, X_train, y_train, 
                cv=cv, 
                scoring='roc_auc',
                n_jobs=-1
            )

            # Fit the model
            model.fit(X_train, y_train)

            # Store results
            self.model_scores[name] = {
                'cv_mean': cv_scores.mean(),
                'cv_std': cv_scores.std(),
                'cv_scores': cv_scores
            }

            logger.info(f"{name} - CV AUC: {cv_scores.mean():.4f} (+/- {cv_scores.std() * 2:.4f})")

        # Pick best model
        self.best_model_name = max(self.model_scores.keys(), 
                                key=lambda k: self.model_scores[k]['cv_mean'])
        self.best_model = self.models[self.best_model_name]

        logger.info(f"Best model: {self.best_model_name} "
                    f"(AUC: {self.model_scores[self.best_model_name]['cv_mean']:.4f})")

        # Save best model
        joblib.dump(self.best_model, model_path)
        logger.info(f"Model saved to {model_path}")

        self.is_trained = True
        return self.model_scores

    
    def evaluate_model(self, X_test, y_test) -> Dict:
        """Evaluate the best model on test data"""
        
        if not self.is_trained:
            raise ValueError("Model must be trained first!")
        
        # Predictions
        y_pred = self.best_model.predict(X_test)
        y_pred_proba = self.best_model.predict_proba(X_test)[:, 1]
        
        # Metrics
        test_auc = roc_auc_score(y_test, y_pred_proba)
        
        evaluation_results = {
            'test_auc': test_auc,
            'classification_report': classification_report(y_test, y_pred, output_dict=True),
            'confusion_matrix': confusion_matrix(y_test, y_pred),
            'predictions': y_pred,
            'prediction_probabilities': y_pred_proba
        }
        
        logger.info(f"Test AUC: {test_auc:.4f}")
        
        return evaluation_results
    
    def get_feature_importance(self) -> pd.DataFrame:
        """Get feature importance from the best model"""
        
        if not self.is_trained:
            raise ValueError("Model must be trained first!")
        
        # Debug logging
        print(f"Debug: Model type: {type(self.best_model).__name__}")
        print(f"Debug: Feature names length: {len(self.feature_names) if self.feature_names else 0}")
        
        if hasattr(self.best_model, 'feature_importances_'):
            importances = self.best_model.feature_importances_
            print(f"Debug: Feature importances length: {len(importances)}")
        else:
            importances = np.abs(self.best_model.coef_[0]) if hasattr(self.best_model, 'coef_') else None
            if importances is not None:
                print(f"Debug: Coefficients length: {len(importances)}")

        
        if importances is not None:
            importance_df = pd.DataFrame({
                'feature': self.feature_names,
                'importance': importances
            }).sort_values('importance', ascending=False)
            
            return importance_df
        else:
            return pd.DataFrame()
    
    # def setup_shap_explainer(self, X_train_sample=None, max_samples=500):
    #     """Initialize SHAP explainer for model interpretability"""
        
    #     if not self.is_trained:
    #         raise ValueError("Model must be trained first!")
        
    #     # Use a sample for SHAP if dataset is large
    #     if X_train_sample is not None and len(X_train_sample) > max_samples:
    #         background_data = X_train_sample.sample(n=max_samples, random_state=42)
    #     else:
    #         background_data = X_train_sample
        
    #     try:
    #         if self.best_model_name in ['xgboost', 'lightgbm']:
    #             self.shap_explainer = shap.TreeExplainer(self.best_model)
    #         else:
    #             # For other models, use KernelExplainer with background data
    #             self.shap_explainer = shap.KernelExplainer(
    #                 self.best_model.predict_proba, 
    #                 background_data
    #             )
            
    #         logger.info("SHAP explainer initialized successfully")
            
    #     except Exception as e:
    #         logger.warning(f"Could not initialize SHAP explainer: {e}")
    #         self.shap_explainer = None
    def setup_shap_explainer(self, X_train_sample=None, max_samples=500):
        if not self.is_trained:
            raise ValueError("Model must be trained first!")

        # Sample data if large
        if X_train_sample is not None and len(X_train_sample) > max_samples:
            background_data = X_train_sample.sample(n=max_samples, random_state=42)
        else:
            background_data = X_train_sample

        try:
            if self.best_model_name in ['xgboost', 'lightgbm', 'random_forest', 'gradient_boosting']:
                self.shap_explainer = shap.TreeExplainer(self.best_model)
            else:
                logger.warning("Skipping SHAP for non-tree model to avoid slowdown.")
                self.shap_explainer = None
            logger.info("SHAP explainer initialized successfully")
        except Exception as e:
            logger.warning(f"Could not initialize SHAP explainer: {e}")
            self.shap_explainer = None


    def explain_prediction(self, customer_data, customer_id=None) -> Dict:
        """Explain why a specific customer is likely to churn"""
        
        if not self.is_trained:
            raise ValueError("Model must be trained first!")
        
        # Ensure customer_data is in the right format
        if isinstance(customer_data, pd.Series):
            customer_data = customer_data.to_frame().T
        elif isinstance(customer_data, dict):
            customer_data = pd.DataFrame([customer_data])
        
        # Get prediction
        churn_probability = self.best_model.predict_proba(customer_data)[0, 1]
        prediction = "High Risk" if churn_probability > self.threshold else "Low Risk"
        
        explanation = {
            'customer_id': customer_id,
            'churn_probability': churn_probability,
            'risk_level': prediction,
            'model_used': self.best_model_name,
            'top_risk_factors': [],  # Initialize as empty list
            'business_interpretation': ''  # Initialize as empty string
        }
        
        # Add SHAP explanation if available
        if self.shap_explainer is not None:  # Check if it's not None
            try:
                if self.best_model_name in ['xgboost', 'lightgbm']:
                    shap_values = self.shap_explainer.shap_values(customer_data)
                else:
                    shap_values = self.shap_explainer.shap_values(customer_data)[1]  # For binary classification
                
                # Get top contributing features
                feature_contributions = list(zip(self.feature_names, shap_values[0]))
                feature_contributions.sort(key=lambda x: abs(x[1]), reverse=True)
                
                explanation['top_risk_factors'] = [
                    {'feature': feat, 'contribution': contrib, 'direction': 'increases_churn' if contrib > 0 else 'decreases_churn'}
                    for feat, contrib in feature_contributions[:5]
                ]
                
            except Exception as e:
                logger.warning(f"Could not generate SHAP explanation: {e}")
                explanation['top_risk_factors'] = []
        else:
            # Fallback: use feature importance from the model if SHAP is not available
            if hasattr(self.best_model, 'feature_importances_') and len(self.feature_names) > 0:
                importances = self.best_model.feature_importances_
                feature_contributions = list(zip(self.feature_names, importances))
                feature_contributions.sort(key=lambda x: x[1], reverse=True)
                
                explanation['top_risk_factors'] = [
                    {'feature': feat, 'contribution': contrib, 'direction': 'general_importance'}
                    for feat, contrib in feature_contributions[:5]
                ]
        
        # Add business interpretation
        explanation['business_interpretation'] = self._interpret_prediction(customer_data.iloc[0], churn_probability)
        
        return explanation
    
    def _interpret_prediction(self, customer_data, churn_prob) -> str:
        """Generate human-readable business interpretation"""
        
        interpretations = []
        
        # Engagement analysis
        if 'engagement_score' in customer_data.index:
            engagement = customer_data['engagement_score']
            if engagement < 0.3:
                interpretations.append("Low engagement with platform features")
            elif engagement > 0.7:
                interpretations.append("High engagement with platform")
        
        # Tenure analysis
        if 'customer_lifetime_months' in customer_data.index:
            tenure = customer_data['customer_lifetime_months']
            if tenure < 6:
                interpretations.append("New customer (less than 6 months)")
            elif tenure > 24:
                interpretations.append("Long-term customer (over 2 years)")
        
        # Contract analysis
        if 'month_to_month_contract' in customer_data.index:
            if customer_data['month_to_month_contract'] == 1:
                interpretations.append("Month-to-month contract (higher churn risk)")
        
        # Payment analysis
        if 'high_risk_payment' in customer_data.index:
            if customer_data['high_risk_payment'] == 1:
                interpretations.append("Using high-risk payment method")
        
        risk_level = "HIGH" if churn_prob > 0.7 else "MEDIUM" if churn_prob > 0.3 else "LOW"
        
        base_interpretation = f"Customer has {risk_level} churn risk ({churn_prob:.1%} probability). "
        
        if interpretations:
            return base_interpretation + "Key factors: " + "; ".join(interpretations[:3]) + "."
        else:
            return base_interpretation + "Based on overall behavioral patterns."
    
    def predict_batch(self, customer_data) -> pd.DataFrame:
        """Predict churn for multiple customers"""
        
        if not self.is_trained:
            raise ValueError("Model must be trained first!")
        
        predictions = self.best_model.predict_proba(customer_data)[:, 1]
        
        results_df = customer_data.copy()
        results_df['churn_probability'] = predictions
        results_df['risk_level'] = pd.cut(predictions, 
                                        bins=[0, 0.3, 0.7, 1.0], 
                                        labels=['Low', 'Medium', 'High'])
        
        return results_df.sort_values('churn_probability', ascending=False)
    
    def save_model(self, model_name=None):
        """
        Save the trained model and metadata to models/ directory.
        """
        if not self.is_trained:
            raise ValueError("No trained model to save!")

        filename = model_name or f"{self.best_model_name}_model.pkl"
        filepath = os.path.join("models", filename)

        model_data = {
            'best_model': self.best_model,
            'best_model_name': self.best_model_name,
            'feature_names': self.feature_names,
            'model_scores': self.model_scores
        }

        joblib.dump(model_data, filepath)
        logger.info(f"Model saved to {filepath}")
        return filepath

    
    def load_model(self, filename, X_train_sample=None):
        """
        Load a pre-trained model from models/ directory.
        """
        filepath = os.path.join("models", filename)
        if not os.path.exists(filepath):
            raise FileNotFoundError(f"{filepath} does not exist.")

        model_data = joblib.load(filepath)

        self.best_model = model_data['best_model']
        self.best_model_name = model_data['best_model_name']
        self.feature_names = model_data['feature_names']
        self.model_scores = model_data['model_scores']
        self.is_trained = True

        logger.info(f"Loaded model: {self.best_model_name} from {filepath}")

        # Optional: initialize SHAP explainer
        if X_train_sample is not None:
            self.setup_shap_explainer(X_train_sample)

    
    def get_model_summary(self) -> Dict:
        """Get summary of model performance and configuration"""
        
        if not self.is_trained:
            return {"error": "No trained model available"}
        
        # Handle case where model_scores might not have the current model
        best_score = None
        if hasattr(self, 'model_scores') and self.best_model_name in self.model_scores:
            score_info = self.model_scores[self.best_model_name]
            if isinstance(score_info, dict) and 'cv_mean' in score_info:
                best_score = score_info['cv_mean']
        
        return {
            'models_compared': len(self.model_scores) if hasattr(self, 'model_scores') else 1,
            'best_model': self.best_model_name,
            'best_score': best_score,
            'features_used': len(self.feature_names) if self.feature_names else 0,
            'model_type': type(self.best_model).__name__ if self.best_model else 'Unknown',
            'threshold': getattr(self, 'threshold', 0.5)
        }

if __name__ == "__main__":

    # Step 1: Load and transform dataset
    processor = SaaSDataProcessor()
    df = processor.load_and_transform_data("data/WA_Fn-UseC_-Telco-Customer-Churn.csv")
    X, y = processor.prepare_features(df)
    X_train, X_test, y_train, y_test = processor.split_data(X, y)

    # Step 2: Train prediction agent
    agent = ChurnPredictionAgent()
    agent.initialize_models()
    agent.train_and_compare_models(X_train, y_train)
    results = agent.evaluate_model(X_test, y_test)
    print("Evaluation Results:", results["test_auc"])

    # Step 3: Save best model
    agent.save_model()

    print("✅ Model training and saving complete. Check the 'models/' directory.")
