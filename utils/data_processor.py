import pandas as pd
import numpy as np
from sklearn.preprocessing import LabelEncoder, StandardScaler
from sklearn.model_selection import train_test_split
import logging

logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class SaaSDataProcessor:
    """
    Transforms Telco dataset into SaaS-like features for churn prediction
    """

    def __init__(self):
        self.label_encoders = {}
        self.scaler = StandardScaler()
        self.feature_names = []
    
    def load_and_transform_data(self, file_path):
        """Load Telco data and transform it to SaaS context"""
        try:
            df = pd.read_csv(file_path)
            logger.info(f"Loaded {len(df)} customer records")
        
            # Transform to SaaS context
            df = self._transform_to_saas_features(df)
        
            return df
        except Exception as e:
            logger.error(f"Error loading data: {e}")
            return None

    def _transform_to_saas_features(self, df):
        """Transform Telco features to SaaS business context"""
    
        # Create SaaS-friendly column mapping
        saas_df = df.copy()
    
        # Convert TotalCharges to numeric (handle empty strings)
        saas_df['TotalCharges'] = pd.to_numeric(saas_df['TotalCharges'], errors='coerce')
        saas_df['TotalCharges'] = saas_df['TotalCharges'].fillna(0)
    
        # SaaS Feature Engineering
        saas_df['customer_lifetime_months'] = saas_df['tenure']
        saas_df['monthly_subscription_fee'] = saas_df['MonthlyCharges']
        saas_df['total_revenue'] = saas_df['TotalCharges']
    
        # Usage & Engagement Features
        saas_df['has_phone_service'] = (saas_df['PhoneService'] == 'Yes').astype(int)
        saas_df['has_internet_service'] = (saas_df['InternetService'] != 'No').astype(int)
        saas_df['fiber_user'] = (saas_df['InternetService'] == 'Fiber optic').astype(int)
    
        # Feature Adoption Score (based on add-on services)
        feature_columns = ['OnlineSecurity', 'OnlineBackup', 'DeviceProtection', 
                        'TechSupport', 'StreamingTV', 'StreamingMovies']
    
        for col in feature_columns:
            saas_df[f'{col}_adopted'] = (saas_df[col] == 'Yes').astype(int)
    
        saas_df['features_adopted_count'] = saas_df[[f'{col}_adopted' for col in feature_columns]].sum(axis=1)
        saas_df['feature_adoption_rate'] = saas_df['features_adopted_count'] / len(feature_columns)
    
        # Customer Segment Features
        saas_df['is_senior'] = (saas_df['SeniorCitizen'] == 1).astype(int)
        saas_df['has_partner'] = (saas_df['Partner'] == 'Yes').astype(int)
        saas_df['has_dependents'] = (saas_df['Dependents'] == 'Yes').astype(int)
    
        # Contract & Payment Features (Risk Indicators)
        saas_df['month_to_month_contract'] = (saas_df['Contract'] == 'Month-to-month').astype(int)
        saas_df['annual_contract'] = (saas_df['Contract'].isin(['One year', 'Two year'])).astype(int)
        saas_df['electronic_payment'] = (saas_df['PaymentMethod'] == 'Electronic check').astype(int)
        saas_df['auto_payment'] = (saas_df['PaymentMethod'].isin(['Bank transfer (automatic)', 'Credit card (automatic)'])).astype(int)
    
        # Engagement Score Calculation
        saas_df['engagement_score'] = (
            saas_df['feature_adoption_rate'] * 0.4 +
            (saas_df['customer_lifetime_months'] / saas_df['customer_lifetime_months'].max()) * 0.3 +
            saas_df['has_internet_service'] * 0.2 +
            saas_df['auto_payment'] * 0.1
        )
    
        # Risk Indicators
        saas_df['high_risk_payment'] = saas_df['electronic_payment']
        saas_df['short_tenure'] = (saas_df['customer_lifetime_months'] <= 6).astype(int)
        saas_df['low_engagement'] = (saas_df['engagement_score'] <= 0.3).astype(int)
    
        # Revenue per month
        saas_df['revenue_per_month'] = np.where(
            saas_df['customer_lifetime_months'] > 0,
            saas_df['total_revenue'] / saas_df['customer_lifetime_months'],
            saas_df['monthly_subscription_fee']
        )
    
        # Target variable
        saas_df['churned'] = (saas_df['Churn'] == 'Yes').astype(int)
    
        logger.info("Successfully transformed Telco data to SaaS features")
        return saas_df

    def prepare_features(self, df, target_column='churned'):
        """Prepare features for ML models"""
    
        # Select relevant features for modeling
        feature_columns = [
            'customer_lifetime_months', 'monthly_subscription_fee', 'total_revenue',
            'features_adopted_count', 'feature_adoption_rate', 'engagement_score',
            'is_senior', 'has_partner', 'has_dependents',
            'month_to_month_contract', 'annual_contract', 
            'electronic_payment', 'auto_payment',
            'has_phone_service', 'has_internet_service', 'fiber_user',
            'high_risk_payment', 'short_tenure', 'low_engagement',
            'revenue_per_month'
        ]
    
        # Add individual feature adoption columns
        feature_adoption_cols = ['OnlineSecurity_adopted', 'OnlineBackup_adopted', 
                            'DeviceProtection_adopted', 'TechSupport_adopted',
                            'StreamingTV_adopted', 'StreamingMovies_adopted']
    
        feature_columns.extend(feature_adoption_cols)
    
        # Ensure all columns exist
        existing_columns = [col for col in feature_columns if col in df.columns]
    
        X = df[existing_columns].copy()
        y = df[target_column].copy() if target_column in df.columns else None
    
        self.feature_names = existing_columns
    
        # Handle any missing values
        X = X.fillna(0)
    
        logger.info(f"Prepared {len(existing_columns)} features for modeling")
    
        return X, y

    def split_data(self, X, y, test_size=0.2, random_state=42):
        """Split data into train and test sets"""
        return train_test_split(X, y, test_size=test_size, random_state=random_state, stratify=y)

    def get_feature_importance_names(self):
        """Return feature names for importance analysis"""
        return self.feature_names


