"""
Advanced Analytics & AI Integration Engine
Machine Learning Pipeline and Predictive Analytics Platform
"""

import asyncio
import json
import logging
import numpy as np
import pandas as pd
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Any, Tuple, Union
from dataclasses import dataclass, asdict
from enum import Enum
from sklearn.ensemble import RandomForestRegressor, RandomForestClassifier
from sklearn.linear_model import LinearRegression, LogisticRegression
from sklearn.cluster import KMeans
from sklearn.preprocessing import StandardScaler, LabelEncoder
from sklearn.model_selection import train_test_split, cross_val_score
from sklearn.metrics import mean_absolute_error, accuracy_score, classification_report
import joblib
import uuid

from ..customer_success.retention_engine import CustomerProfile, ChurnRisk

logger = logging.getLogger(__name__)

class ModelType(Enum):
    """Types of ML models"""
    REGRESSION = "regression"
    CLASSIFICATION = "classification"
    CLUSTERING = "clustering"
    FORECASTING = "forecasting"
    ANOMALY_DETECTION = "anomaly_detection"

class ModelStatus(Enum):
    """Model status states"""
    TRAINING = "training"
    VALIDATING = "validating"
    DEPLOYED = "deployed"
    DEPRECATED = "deprecated"
    FAILED = "failed"

class PredictionType(Enum):
    """Types of predictions"""
    CUSTOMER_CHURN = "customer_churn"
    REVENUE_FORECAST = "revenue_forecast"
    CAMPAIGN_PERFORMANCE = "campaign_performance"
    MARKETING_OPTIMIZATION = "marketing_optimization"
    CUSTOMER_LIFETIME_VALUE = "customer_lifetime_value"
    SEGMENTATION = "customer_segmentation"
    ANOMALY_DETECTION = "anomaly_detection"

@dataclass
class MLModel:
    """Machine Learning Model configuration"""
    model_id: str
    model_type: ModelType
    prediction_type: PredictionType
    name: str
    description: str
    status: ModelStatus
    created_at: datetime
    last_trained: Optional[datetime]
    performance_metrics: Dict[str, float]
    hyper_parameters: Dict[str, Any]
    feature_importance: Dict[str, float]
    model_file_path: Optional[str]
    accuracy_score: Optional[float]
    precision_score: Optional[float]
    recall_score: Optional[float]
    f1_score: Optional[float]
    target_variable: str

@dataclass
class PredictionResult:
    """Prediction result structure"""
    prediction_id: str
    model_id: str
    prediction_type: PredictionType
    input_data: Dict[str, Any]
    prediction: Any
    confidence_score: float
    prediction_timestamp: datetime
    feature_importance: Dict[str, float]
    explanation: Optional[str]

@dataclass
class FeatureSet:
    """Feature set for model training"""
    feature_set_id: str
    name: str
    description: str
    features: List[str]
    feature_types: Dict[str, str]  # feature -> type
    source_data: str
    created_at: datetime
    last_updated: datetime
    sample_size: int
    data_quality_score: float

class DataPipelineManager:
    """Manages data pipelines for ML models"""
    
    def __init__(self):
        self.feature_sets: Dict[str, FeatureSet] = {}
        self.data_sources: Dict[str, Dict[str, Any]] = {}
        self.pipeline_configs: Dict[str, Dict[str, Any]] = {}
        
        # Initialize feature sets
        self._initialize_feature_sets()
    
    def _initialize_feature_sets(self):
        """Initialize default feature sets"""
        
        # Customer Churn Prediction Features
        churn_features = FeatureSet(
            feature_set_id="customer_churn_features",
            name="Customer Churn Prediction Features",
            description="Features for predicting customer churn",
            features=[
                "customer_age_days", "last_login_days_ago", "login_frequency_30d",
                "feature_usage_count", "feature_diversity_score", "support_tickets_30d",
                "nps_score", "engagement_score", "team_size", "campaigns_created_30d",
                "integration_count", "mrr", "plan_type", "industry", "region"
            ],
            feature_types={
                "customer_age_days": "numeric",
                "last_login_days_ago": "numeric", 
                "login_frequency_30d": "numeric",
                "feature_usage_count": "numeric",
                "feature_diversity_score": "numeric",
                "support_tickets_30d": "numeric",
                "nps_score": "numeric",
                "engagement_score": "numeric",
                "team_size": "numeric",
                "campaigns_created_30d": "numeric",
                "integration_count": "numeric",
                "mrr": "numeric",
                "plan_type": "categorical",
                "industry": "categorical",
                "region": "categorical"
            },
            source_data="customer_success_engine",
            created_at=datetime.utcnow(),
            last_updated=datetime.utcnow(),
            sample_size=10000,
            data_quality_score=0.95
        )
        
        # Revenue Forecast Features
        revenue_features = FeatureSet(
            feature_set_id="revenue_forecast_features",
            name="Revenue Forecast Features",
            description="Features for revenue forecasting",
            features=[
                "mrr", "customer_count", "avg_customer_value", "churn_rate",
                "expansion_rate", "new_customer_growth", "seasonal_factor",
                "marketing_spend", "market_trends", "economic_indicators"
            ],
            feature_types={
                "mrr": "numeric",
                "customer_count": "numeric",
                "avg_customer_value": "numeric",
                "churn_rate": "numeric",
                "expansion_rate": "numeric",
                "new_customer_growth": "numeric",
                "seasonal_factor": "numeric",
                "marketing_spend": "numeric",
                "market_trends": "numeric",
                "economic_indicators": "numeric"
            },
            source_data="analytics_engine",
            created_at=datetime.utcnow(),
            last_updated=datetime.utcnow(),
            sample_size=5000,
            data_quality_score=0.88
        )
        
        # Campaign Performance Features
        campaign_features = FeatureSet(
            feature_set_id="campaign_performance_features",
            name="Campaign Performance Features",
            description="Features for campaign performance prediction",
            features=[
                "campaign_type", "target_segment", "budget", "duration_days",
                "channels_used", "creative_type", "call_to_action", "target_size",
                "historical_performance", "seasonality", "day_of_week", "time_of_day"
            ],
            feature_types={
                "campaign_type": "categorical",
                "target_segment": "categorical",
                "budget": "numeric",
                "duration_days": "numeric",
                "channels_used": "categorical",
                "creative_type": "categorical",
                "call_to_action": "categorical",
                "target_size": "numeric",
                "historical_performance": "numeric",
                "seasonality": "numeric",
                "day_of_week": "categorical",
                "time_of_day": "categorical"
            },
            source_data="campaign_engine",
            created_at=datetime.utcnow(),
            last_updated=datetime.utcnow(),
            sample_size=8000,
            data_quality_score=0.92
        )
        
        self.feature_sets = {
            churn_features.feature_set_id: churn_features,
            revenue_features.feature_set_id: revenue_features,
            campaign_features.feature_set_id: campaign_features
        }
    
    async def get_feature_set(self, feature_set_id: str) -> Optional[FeatureSet]:
        """Get feature set by ID"""
        return self.feature_sets.get(feature_set_id)
    
    async def create_feature_set(self, feature_set: FeatureSet) -> str:
        """Create new feature set"""
        self.feature_sets[feature_set.feature_set_id] = feature_set
        return feature_set.feature_set_id
    
    async def update_feature_set(self, feature_set_id: str, updates: Dict[str, Any]) -> bool:
        """Update existing feature set"""
        if feature_set_id in self.feature_sets:
            feature_set = self.feature_sets[feature_set_id]
            for key, value in updates.items():
                if hasattr(feature_set, key):
                    setattr(feature_set, key, value)
            return True
        return False
    
    async def generate_training_data(self, feature_set_id: str, sample_size: int = 1000) -> Tuple[pd.DataFrame, pd.Series]:
        """Generate synthetic training data for demonstration"""
        
        feature_set = await self.get_feature_set(feature_set_id)
        if not feature_set:
            raise ValueError(f"Feature set {feature_set_id} not found")
        
        # Generate synthetic data based on feature types
        data = {}
        
        for feature in feature_set.features:
            feature_type = feature_set.feature_types.get(feature, "numeric")
            
            if feature_type == "numeric":
                if "days" in feature or "ago" in feature or "frequency" in feature:
                    # Time-based features
                    data[feature] = np.random.normal(30, 15, sample_size)
                    data[feature] = np.clip(data[feature], 0, 365)
                elif "score" in feature:
                    # Score features (0-100)
                    data[feature] = np.random.normal(75, 20, sample_size)
                    data[feature] = np.clip(data[feature], 0, 100)
                elif "count" in feature or "size" in feature:
                    # Count features
                    data[feature] = np.random.poisson(5, sample_size)
                elif feature == "mrr" or "value" in feature or "budget" in feature:
                    # Monetary features
                    data[feature] = np.random.lognormal(4, 1, sample_size)
                else:
                    # General numeric features
                    data[feature] = np.random.normal(50, 20, sample_size)
            
            elif feature_type == "categorical":
                if feature == "plan_type":
                    categories = ["starter", "professional", "enterprise", "custom"]
                elif feature == "industry":
                    categories = ["technology", "healthcare", "finance", "retail", "education"]
                elif feature == "region":
                    categories = ["north_america", "europe", "asia_pacific", "latin_america"]
                elif feature == "campaign_type":
                    categories = ["email", "social", "display", "video", "search"]
                elif feature == "target_segment":
                    categories = ["enterprise", "smb", "startup", "individual"]
                else:
                    categories = ["category_a", "category_b", "category_c", "category_d"]
                
                data[feature] = np.random.choice(categories, sample_size)
        
        # Create DataFrame
        df = pd.DataFrame(data)
        
        # Generate target variable based on prediction type
        target_variable = self._generate_target_variable(feature_set_id, df)
        
        return df, target_variable
    
    def _generate_target_variable(self, feature_set_id: str, df: pd.DataFrame) -> pd.Series:
        """Generate target variable based on feature set type"""
        
        if feature_set_id == "customer_churn_features":
            # Binary classification (churn: 0 or 1)
            # Higher churn probability for customers with:
            # - High last_login_days_ago
            # - Low engagement_score
            # - High support_tickets_30d
            # - Low nps_score
            
            churn_probability = (
                (df["last_login_days_ago"] > 30) * 0.3 +
                (df["engagement_score"] < 50) * 0.3 +
                (df["support_tickets_30d"] > 2) * 0.2 +
                (df["nps_score"] < 7) * 0.2
            )
            
            return pd.Series(np.random.binomial(1, churn_probability))
        
        elif feature_set_id == "revenue_forecast_features":
            # Regression (continuous revenue values)
            revenue = (
                df["mrr"] * df["customer_count"] +
                np.random.normal(0, df["mrr"].std() * 0.1, len(df))
            )
            return revenue
        
        elif feature_set_id == "campaign_performance_features":
            # Binary classification (success: 0 or 1)
            success_probability = (
                (df["budget"] > df["budget"].median()) * 0.3 +
                (df["historical_performance"] > 0.5) * 0.4 +
                (df["target_size"] > 1000) * 0.2 +
                (df["channels_used"] == "multi") * 0.1
            )
            
            return pd.Series(np.random.binomial(1, success_probability))
        
        else:
            # Default: regression with random noise
            return pd.Series(np.random.normal(0, 1, len(df)))

class MLModelTrainer:
    """Machine Learning Model Trainer"""
    
    def __init__(self, data_pipeline_manager: DataPipelineManager):
        self.data_pipeline = data_pipeline_manager
        self.models: Dict[str, MLModel] = {}
        self.scalers: Dict[str, StandardScaler] = {}
        self.label_encoders: Dict[str, Dict[str, LabelEncoder]] = {}
        
    async def train_model(
        self, 
        feature_set_id: str, 
        model_type: ModelType, 
        prediction_type: PredictionType,
        model_name: str,
        description: str,
        hyper_parameters: Dict[str, Any] = None
    ) -> str:
        """Train a new ML model"""
        
        # Generate model ID
        model_id = str(uuid.uuid4())
        
        # Initialize model status
        model = MLModel(
            model_id=model_id,
            model_type=model_type,
            prediction_type=prediction_type,
            name=model_name,
            description=description,
            status=ModelStatus.TRAINING,
            created_at=datetime.utcnow(),
            last_trained=None,
            performance_metrics={},
            hyper_parameters=hyper_parameters or {},
            feature_importance={},
            model_file_path=None,
            accuracy_score=None,
            precision_score=None,
            recall_score=None,
            f1_score=None,
            target_variable="target"
        )
        
        try:
            # Generate training data
            X, y = await self.data_pipeline.generate_training_data(feature_set_id, sample_size=5000)
            
            # Preprocess data
            X_processed, y_processed = await self._preprocess_data(X, y, model_id)
            
            # Split data
            X_train, X_test, y_train, y_test = train_test_split(
                X_processed, y_processed, test_size=0.2, random_state=42
            )
            
            # Train model based on type
            if model_type == ModelType.REGRESSION:
                trained_model, metrics = await self._train_regression_model(X_train, X_test, y_train, y_test, hyper_parameters)
            elif model_type == ModelType.CLASSIFICATION:
                trained_model, metrics = await self._train_classification_model(X_train, X_test, y_train, y_test, hyper_parameters)
            elif model_type == ModelType.CLUSTERING:
                trained_model, metrics = await self._train_clustering_model(X_train, hyper_parameters)
            else:
                raise ValueError(f"Unsupported model type: {model_type}")
            
            # Calculate feature importance
            feature_importance = await self._calculate_feature_importance(trained_model, X_train.columns.tolist())
            
            # Update model with results
            model.status = ModelStatus.DEPLOYED
            model.last_trained = datetime.utcnow()
            model.performance_metrics = metrics
            model.feature_importance = feature_importance
            model.model_file_path = f"models/{model_id}.joblib"
            
            # Save model
            await self._save_model(trained_model, model.model_file_path)
            
            # Store model
            self.models[model_id] = model
            
            logger.info(f"Model {model_id} trained successfully with {model_type.value} type")
            
        except Exception as e:
            model.status = ModelStatus.FAILED
            logger.error(f"Failed to train model {model_id}: {str(e)}")
            raise
        
        return model_id
    
    async def _preprocess_data(self, X: pd.DataFrame, y: pd.Series, model_id: str) -> Tuple[pd.DataFrame, pd.Series]:
        """Preprocess training data"""
        
        # Handle categorical variables
        categorical_columns = X.select_dtypes(include=['object']).columns
        
        if model_id not in self.label_encoders:
            self.label_encoders[model_id] = {}
        
        for col in categorical_columns:
            if col not in self.label_encoders[model_id]:
                self.label_encoders[model_id][col] = LabelEncoder()
                X[col] = self.label_encoders[model_id][col].fit_transform(X[col].astype(str))
            else:
                # Handle unseen categories
                X[col] = X[col].astype(str)
                unseen_mask = ~X[col].isin(self.label_encoders[model_id][col].classes_)
                X.loc[unseen_mask, col] = self.label_encoders[model_id][col].classes_[0]  # Replace with most frequent
                X[col] = self.label_encoders[model_id][col].transform(X[col])
        
        # Scale numeric features
        if model_id not in self.scalers:
            self.scalers[model_id] = StandardScaler()
            X_scaled = pd.DataFrame(
                self.scalers[model_id].fit_transform(X),
                columns=X.columns,
                index=X.index
            )
        else:
            X_scaled = pd.DataFrame(
                self.scalers[model_id].transform(X),
                columns=X.columns,
                index=X.index
            )
        
        return X_scaled, y
    
    async def _train_regression_model(self, X_train, X_test, y_train, y_test, hyper_parameters) -> Tuple[Any, Dict[str, float]]:
        """Train regression model"""
        
        model = RandomForestRegressor(
            n_estimators=hyper_parameters.get('n_estimators', 100),
            max_depth=hyper_parameters.get('max_depth', 10),
            random_state=42
        )
        
        model.fit(X_train, y_train)
        
        # Evaluate model
        y_pred = model.predict(X_test)
        mae = mean_absolute_error(y_test, y_pred)
        mse = np.mean((y_test - y_pred) ** 2)
        r2_score = model.score(X_test, y_test)
        
        metrics = {
            "mean_absolute_error": mae,
            "mean_squared_error": mse,
            "r2_score": r2_score,
            "rmse": np.sqrt(mse)
        }
        
        return model, metrics
    
    async def _train_classification_model(self, X_train, X_test, y_train, y_test, hyper_parameters) -> Tuple[Any, Dict[str, float]]:
        """Train classification model"""
        
        model = RandomForestClassifier(
            n_estimators=hyper_parameters.get('n_estimators', 100),
            max_depth=hyper_parameters.get('max_depth', 10),
            random_state=42
        )
        
        model.fit(X_train, y_train)
        
        # Evaluate model
        y_pred = model.predict(X_test)
        accuracy = accuracy_score(y_test, y_pred)
        
        # Calculate precision, recall, f1 for binary classification
        if len(np.unique(y_train)) == 2:
            from sklearn.metrics import precision_score, recall_score, f1_score
            precision = precision_score(y_test, y_pred, average='weighted')
            recall = recall_score(y_test, y_pred, average='weighted')
            f1 = f1_score(y_test, y_pred, average='weighted')
        else:
            precision = recall = f1 = accuracy  # Fallback for multi-class
        
        metrics = {
            "accuracy": accuracy,
            "precision": precision,
            "recall": recall,
            "f1_score": f1
        }
        
        return model, metrics
    
    async def _train_clustering_model(self, X_train, hyper_parameters) -> Tuple[Any, Dict[str, float]]:
        """Train clustering model"""
        
        n_clusters = hyper_parameters.get('n_clusters', 3)
        
        model = KMeans(
            n_clusters=n_clusters,
            random_state=42,
            n_init=10
        )
        
        cluster_labels = model.fit_predict(X_train)
        
        # Clustering metrics
        from sklearn.metrics import silhouette_score
        silhouette = silhouette_score(X_train, cluster_labels)
        inertia = model.inertia_
        
        metrics = {
            "silhouette_score": silhouette,
            "inertia": inertia,
            "n_clusters": n_clusters
        }
        
        return model, metrics
    
    async def _calculate_feature_importance(self, model, feature_names: List[str]) -> Dict[str, float]:
        """Calculate feature importance"""
        
        if hasattr(model, 'feature_importances_'):
            importance_dict = dict(zip(feature_names, model.feature_importances_))
            # Sort by importance
            return dict(sorted(importance_dict.items(), key=lambda x: x[1], reverse=True))
        else:
            return {feature: 1.0 / len(feature_names) for feature in feature_names}  # Equal importance fallback
    
    async def _save_model(self, model, file_path: str):
        """Save trained model to file"""
        import os
        os.makedirs(os.path.dirname(file_path), exist_ok=True)
        joblib.dump(model, file_path)
    
    async def load_model(self, model_id: str) -> Optional[Any]:
        """Load trained model from file"""
        
        model = self.models.get(model_id)
        if model and model.model_file_path:
            try:
                return joblib.load(model.model_file_path)
            except Exception as e:
                logger.error(f"Failed to load model {model_id}: {str(e)}")
                return None
        return None
    
    async def get_model(self, model_id: str) -> Optional[MLModel]:
        """Get model information"""
        return self.models.get(model_id)
    
    async def list_models(self, prediction_type: Optional[PredictionType] = None) -> List[MLModel]:
        """List all models, optionally filtered by prediction type"""
        
        models = list(self.models.values())
        
        if prediction_type:
            models = [m for m in models if m.prediction_type == prediction_type]
        
        return models

class PredictiveAnalyticsEngine:
    """Main Predictive Analytics Engine"""
    
    def __init__(self):
        self.data_pipeline = DataPipelineManager()
        self.model_trainer = MLModelTrainer(self.data_pipeline)
        self.predictions_cache: Dict[str, PredictionResult] = {}
        self.model_performance_history: Dict[str, List[Dict[str, Any]]] = {}
    
    async def initialize_pretrained_models(self):
        """Initialize with pre-trained models for demonstration"""
        
        # Train customer churn prediction model
        churn_model_id = await self.model_trainer.train_model(
            feature_set_id="customer_churn_features",
            model_type=ModelType.CLASSIFICATION,
            prediction_type=PredictionType.CUSTOMER_CHURN,
            model_name="Customer Churn Predictor v1.0",
            description="Predicts customer churn probability based on engagement and usage patterns",
            hyper_parameters={"n_estimators": 150, "max_depth": 12}
        )
        
        # Train revenue forecast model
        revenue_model_id = await self.model_trainer.train_model(
            feature_set_id="revenue_forecast_features",
            model_type=ModelType.REGRESSION,
            prediction_type=PredictionType.REVENUE_FORECAST,
            model_name="Revenue Forecaster v1.0",
            description="Forecasts future revenue based on customer metrics and market trends",
            hyper_parameters={"n_estimators": 100, "max_depth": 8}
        )
        
        # Train campaign performance model
        campaign_model_id = await self.model_trainer.train_model(
            feature_set_id="campaign_performance_features",
            model_type=ModelType.CLASSIFICATION,
            prediction_type=PredictionType.CAMPAIGN_PERFORMANCE,
            model_name="Campaign Success Predictor v1.0",
            description="Predicts campaign success probability based on configuration and historical data",
            hyper_parameters={"n_estimators": 120, "max_depth": 10}
        )
        
        logger.info("Pre-trained models initialized successfully")
        
        return {
            "customer_churn_model": churn_model_id,
            "revenue_forecast_model": revenue_model_id,
            "campaign_performance_model": campaign_model_id
        }
    
    async def make_prediction(
        self, 
        model_id: str, 
        input_data: Dict[str, Any]
    ) -> PredictionResult:
        """Make prediction using trained model"""
        
        # Load model
        trained_model = await self.model_trainer.load_model(model_id)
        if not trained_model:
            raise ValueError(f"Model {model_id} not found or failed to load")
        
        # Get model info
        model_info = await self.model_trainer.get_model(model_id)
        if not model_info:
            raise ValueError(f"Model info for {model_id} not found")
        
        # Convert input data to DataFrame
        input_df = pd.DataFrame([input_data])
        
        # Preprocess input data
        input_processed = await self._preprocess_input(input_df, model_id)
        
        # Make prediction
        if model_info.model_type == ModelType.CLASSIFICATION:
            prediction = trained_model.predict(input_processed)[0]
            # Get probability for confidence score
            if hasattr(trained_model, 'predict_proba'):
                probabilities = trained_model.predict_proba(input_processed)[0]
                confidence_score = max(probabilities)
            else:
                confidence_score = 0.8  # Default confidence
        elif model_info.model_type == ModelType.REGRESSION:
            prediction = float(trained_model.predict(input_processed)[0])
            confidence_score = 0.85  # Default confidence for regression
        else:
            prediction = "cluster_" + str(trained_model.predict(input_processed)[0])
            confidence_score = 0.75  # Default confidence for clustering
        
        # Calculate feature importance for this prediction
        if hasattr(trained_model, 'feature_importances_'):
            feature_importance = dict(zip(input_data.keys(), trained_model.feature_importances_))
        else:
            feature_importance = {key: 1.0 / len(input_data) for key in input_data.keys()}
        
        # Create prediction result
        prediction_result = PredictionResult(
            prediction_id=str(uuid.uuid4()),
            model_id=model_id,
            prediction_type=model_info.prediction_type,
            input_data=input_data,
            prediction=prediction,
            confidence_score=confidence_score,
            prediction_timestamp=datetime.utcnow(),
            feature_importance=feature_importance,
            explanation=await self._generate_explanation(prediction, confidence_score, model_info.prediction_type)
        )
        
        # Cache prediction
        self.predictions_cache[prediction_result.prediction_id] = prediction_result
        
        return prediction_result
    
    async def _preprocess_input(self, input_df: pd.DataFrame, model_id: str) -> pd.DataFrame:
        """Preprocess input data for prediction"""
        
        # Apply label encoding for categorical features
        if model_id in self.model_trainer.label_encoders:
            for col in input_df.select_dtypes(include=['object']).columns:
                if col in self.model_trainer.label_encoders[model_id]:
                    # Handle unseen categories
                    input_df[col] = input_df[col].astype(str)
                    unseen_mask = ~input_df[col].isin(self.model_trainer.label_encoders[model_id][col].classes_)
                    input_df.loc[unseen_mask, col] = self.model_trainer.label_encoders[model_id][col].classes_[0]
                    input_df[col] = self.model_trainer.label_encoders[model_id][col].transform(input_df[col])
        
        # Apply scaling
        if model_id in self.model_trainer.scalers:
            input_scaled = self.model_trainer.scalers[model_id].transform(input_df)
            input_df = pd.DataFrame(input_scaled, columns=input_df.columns, index=input_df.index)
        
        return input_df
    
    async def _generate_explanation(
        self, 
        prediction: Any, 
        confidence_score: float, 
        prediction_type: PredictionType
    ) -> str:
        """Generate human-readable explanation for prediction"""
        
        if prediction_type == PredictionType.CUSTOMER_CHURN:
            if prediction == 1:
                return f"High churn risk predicted (confidence: {confidence_score:.2%}). Customer shows patterns associated with churned customers."
            else:
                return f"Low churn risk predicted (confidence: {confidence_score:.2%}). Customer shows stable engagement patterns."
        
        elif prediction_type == PredictionType.REVENUE_FORECAST:
            return f"Revenue forecast: ${prediction:,.2f} (confidence: {confidence_score:.2%})"
        
        elif prediction_type == PredictionType.CAMPAIGN_PERFORMANCE:
            if prediction == 1:
                return f"High success probability predicted (confidence: {confidence_score:.2%}). Campaign configuration shows strong potential."
            else:
                return f"Moderate success probability predicted (confidence: {confidence_score:.2%}). Consider optimizing campaign parameters."
        
        else:
            return f"Prediction made with {confidence_score:.2%} confidence"
    
    async def batch_predict(
        self, 
        model_id: str, 
        input_data_list: List[Dict[str, Any]]
    ) -> List[PredictionResult]:
        """Make batch predictions"""
        
        results = []
        for input_data in input_data_list:
            try:
                result = await self.make_prediction(model_id, input_data)
                results.append(result)
            except Exception as e:
                logger.error(f"Failed to make prediction for input {input_data}: {str(e)}")
                # Create error result
                error_result = PredictionResult(
                    prediction_id=str(uuid.uuid4()),
                    model_id=model_id,
                    prediction_type=PredictionType.ANOMALY_DETECTION,
                    input_data=input_data,
                    prediction="ERROR",
                    confidence_score=0.0,
                    prediction_timestamp=datetime.utcnow(),
                    feature_importance={},
                    explanation=f"Prediction failed: {str(e)}"
                )
                results.append(error_result)
        
        return results
    
    async def get_model_performance(self, model_id: str) -> Dict[str, Any]:
        """Get model performance metrics"""
        
        model = await self.model_trainer.get_model(model_id)
        if not model:
            return {"error": "Model not found"}
        
        return {
            "model_id": model_id,
            "model_name": model.name,
            "status": model.status.value,
            "created_at": model.created_at.isoformat(),
            "last_trained": model.last_trained.isoformat() if model.last_trained else None,
            "performance_metrics": model.performance_metrics,
            "feature_importance": dict(list(model.feature_importance.items())[:10]),  # Top 10 features
            "hyper_parameters": model.hyper_parameters
        }
    
    async def get_all_models(self) -> List[Dict[str, Any]]:
        """Get information about all models"""
        
        models = await self.model_trainer.list_models()
        
        return [
            {
                "model_id": model.model_id,
                "name": model.name,
                "type": model.model_type.value,
                "prediction_type": model.prediction_type.value,
                "status": model.status.value,
                "created_at": model.created_at.isoformat(),
                "performance_summary": model.performance_metrics
            }
            for model in models
        ]
    
    async def get_feature_sets(self) -> List[Dict[str, Any]]:
        """Get all available feature sets"""
        
        feature_sets = list(self.data_pipeline.feature_sets.values())
        
        return [
            {
                "feature_set_id": fs.feature_set_id,
                "name": fs.name,
                "description": fs.description,
                "features": fs.features,
                "feature_count": len(fs.features),
                "sample_size": fs.sample_size,
                "data_quality_score": fs.data_quality_score,
                "created_at": fs.created_at.isoformat()
            }
            for fs in feature_sets
        ]
    
    async def retrain_model(self, model_id: str) -> str:
        """Retrain an existing model"""
        
        model = await self.model_trainer.get_model(model_id)
        if not model:
            raise ValueError(f"Model {model_id} not found")
        
        # Determine feature set based on prediction type
        feature_set_mapping = {
            PredictionType.CUSTOMER_CHURN: "customer_churn_features",
            PredictionType.REVENUE_FORECAST: "revenue_forecast_features",
            PredictionType.CAMPAIGN_PERFORMANCE: "campaign_performance_features"
        }
        
        feature_set_id = feature_set_mapping.get(model.prediction_type)
        if not feature_set_id:
            raise ValueError(f"No feature set mapped for prediction type: {model.prediction_type}")
        
        # Retrain model
        new_model_id = await self.model_trainer.train_model(
            feature_set_id=feature_set_id,
            model_type=model.model_type,
            prediction_type=model.prediction_type,
            model_name=f"{model.name} (Retrained)",
            description=model.description,
            hyper_parameters=model.hyper_parameters
        )
        
        return new_model_id

# Export main classes
__all__ = [
    'PredictiveAnalyticsEngine',
    'DataPipelineManager',
    'MLModelTrainer',
    'MLModel',
    'PredictionResult',
    'FeatureSet',
    'ModelType',
    'ModelStatus',
    'PredictionType'
]