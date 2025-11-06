"""
Advanced Analytics & AI Integration API Endpoints
RESTful API endpoints for machine learning and predictive analytics
"""

from fastapi import FastAPI, HTTPException, Depends, Query
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field
from typing import Dict, List, Optional, Any, Union
import asyncio
import logging
from datetime import datetime

from .ml_pipeline import (
    PredictiveAnalyticsEngine, DataPipelineManager, MLModelTrainer,
    MLModel, PredictionResult, FeatureSet, ModelType, ModelStatus, PredictionType
)

logger = logging.getLogger(__name__)

# Pydantic Models for API
class PredictionRequest(BaseModel):
    model_id: str = Field(..., description="Model ID to use for prediction")
    input_data: Dict[str, Any] = Field(..., description="Input data for prediction")
    explanation_required: bool = Field(default=True, description="Include explanation")

class BatchPredictionRequest(BaseModel):
    model_id: str = Field(..., description="Model ID to use for batch prediction")
    input_data_list: List[Dict[str, Any]] = Field(..., description="List of input data for batch prediction")

class PredictionResponse(BaseModel):
    prediction_id: str
    model_id: str
    prediction: Any
    confidence_score: float
    explanation: Optional[str]
    feature_importance: Dict[str, float]
    prediction_timestamp: str

class BatchPredictionResponse(BaseModel):
    model_id: str
    total_predictions: int
    successful_predictions: int
    failed_predictions: int
    predictions: List[PredictionResponse]
    processing_time_ms: float

class ModelTrainRequest(BaseModel):
    feature_set_id: str = Field(..., description="Feature set ID to use")
    model_type: ModelType
    prediction_type: PredictionType
    model_name: str = Field(..., description="Name for the new model")
    description: str = Field(..., description="Description of the model")
    hyper_parameters: Dict[str, Any] = Field(default_factory=dict)

class ModelResponse(BaseModel):
    model_id: str
    name: str
    type: str
    prediction_type: str
    status: str
    created_at: str
    last_trained: Optional[str]
    performance_metrics: Dict[str, float]
    feature_importance: Dict[str, float]
    target_variable: str

class FeatureSetResponse(BaseModel):
    feature_set_id: str
    name: str
    description: str
    features: List[str]
    feature_count: int
    sample_size: int
    data_quality_score: float
    created_at: str

class AnalyticsDashboardResponse(BaseModel):
    total_models: int
    deployed_models: int
    training_models: int
    total_predictions: int
    models_by_type: Dict[str, int]
    models_by_status: Dict[str, int]
    top_performing_models: List[ModelResponse]
    recent_predictions: List[PredictionResponse]

# Initialize FastAPI app
app = FastAPI(
    title="GLOOZ Advanced Analytics & AI API",
    description="Enterprise-grade Machine Learning and Predictive Analytics Platform",
    version="2.0.0"
)

# Global instances
analytics_engine: Optional[PredictiveAnalyticsEngine] = None

@app.on_event("startup")
async def startup_event():
    """Initialize analytics engine on startup"""
    global analytics_engine
    
    analytics_engine = PredictiveAnalyticsEngine()
    
    # Initialize pre-trained models
    try:
        model_ids = await analytics_engine.initialize_pretrained_models()
        logger.info(f"Analytics Engine initialized with models: {model_ids}")
    except Exception as e:
        logger.error(f"Failed to initialize analytics engine: {str(e)}")

# Health Check
@app.get("/api/v1/analytics/health")
async def health_check():
    """Health check endpoint for analytics platform"""
    return {
        "status": "healthy",
        "service": "advanced_analytics_ai",
        "version": "2.0.0",
        "timestamp": datetime.utcnow().isoformat(),
        "features": {
            "ml_pipeline": True,
            "predictive_analytics": True,
            "model_training": True,
            "batch_predictions": True,
            "feature_engineering": True,
            "model_evaluation": True
        },
        "capabilities": {
            "model_types": [mt.value for mt in ModelType],
            "prediction_types": [pt.value for pt in PredictionType]
        }
    }

# Prediction Endpoints
@app.post("/api/v1/analytics/predict", response_model=PredictionResponse)
async def make_prediction(request: PredictionRequest):
    """Make single prediction using trained model"""
    try:
        if not analytics_engine:
            raise HTTPException(status_code=503, detail="Analytics engine not initialized")
        
        result = await analytics_engine.make_prediction(
            model_id=request.model_id,
            input_data=request.input_data
        )
        
        return PredictionResponse(
            prediction_id=result.prediction_id,
            model_id=result.model_id,
            prediction=result.prediction,
            confidence_score=result.confidence_score,
            explanation=result.explanation if request.explanation_required else None,
            feature_importance=result.feature_importance,
            prediction_timestamp=result.prediction_timestamp.isoformat()
        )
        
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except Exception as e:
        logger.error(f"Error making prediction: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Failed to make prediction: {str(e)}")

@app.post("/api/v1/analytics/predict/batch", response_model=BatchPredictionResponse)
async def make_batch_predictions(request: BatchPredictionRequest):
    """Make batch predictions using trained model"""
    try:
        if not analytics_engine:
            raise HTTPException(status_code=503, detail="Analytics engine not initialized")
        
        start_time = datetime.utcnow()
        
        results = await analytics_engine.batch_predict(
            model_id=request.model_id,
            input_data_list=request.input_data_list
        )
        
        end_time = datetime.utcnow()
        processing_time = (end_time - start_time).total_seconds() * 1000  # ms
        
        # Count successes and failures
        successful = [r for r in results if r.prediction != "ERROR"]
        failed = [r for r in results if r.prediction == "ERROR"]
        
        return BatchPredictionResponse(
            model_id=request.model_id,
            total_predictions=len(results),
            successful_predictions=len(successful),
            failed_predictions=len(failed),
            predictions=[
                PredictionResponse(
                    prediction_id=r.prediction_id,
                    model_id=r.model_id,
                    prediction=r.prediction,
                    confidence_score=r.confidence_score,
                    explanation=r.explanation,
                    feature_importance=r.feature_importance,
                    prediction_timestamp=r.prediction_timestamp.isoformat()
                )
                for r in results
            ],
            processing_time_ms=processing_time
        )
        
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except Exception as e:
        logger.error(f"Error making batch predictions: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Failed to make batch predictions: {str(e)}")

@app.get("/api/v1/analytics/predictions/{prediction_id}")
async def get_prediction(prediction_id: str):
    """Get specific prediction result"""
    try:
        if not analytics_engine:
            raise HTTPException(status_code=503, detail="Analytics engine not initialized")
        
        prediction = analytics_engine.predictions_cache.get(prediction_id)
        if not prediction:
            raise HTTPException(status_code=404, detail="Prediction not found")
        
        return PredictionResponse(
            prediction_id=prediction.prediction_id,
            model_id=prediction.model_id,
            prediction=prediction.prediction,
            confidence_score=prediction.confidence_score,
            explanation=prediction.explanation,
            feature_importance=prediction.feature_importance,
            prediction_timestamp=prediction.prediction_timestamp.isoformat()
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error getting prediction: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Failed to get prediction: {str(e)}")

# Model Management Endpoints
@app.post("/api/v1/analytics/models/train", response_model=Dict[str, str])
async def train_new_model(request: ModelTrainRequest):
    """Train new ML model"""
    try:
        if not analytics_engine:
            raise HTTPException(status_code=503, detail="Analytics engine not initialized")
        
        model_id = await analytics_engine.model_trainer.train_model(
            feature_set_id=request.feature_set_id,
            model_type=request.model_type,
            prediction_type=request.prediction_type,
            model_name=request.model_name,
            description=request.description,
            hyper_parameters=request.hyper_parameters
        )
        
        return {
            "model_id": model_id,
            "message": "Model training initiated successfully",
            "status": "training"
        }
        
    except ValueError as e:
        raise HTTPException(status_code=400, detail=str(e))
    except Exception as e:
        logger.error(f"Error training model: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Failed to train model: {str(e)}")

@app.get("/api/v1/analytics/models", response_model=List[ModelResponse])
async def list_models(prediction_type: Optional[PredictionType] = Query(None)):
    """List all trained models"""
    try:
        if not analytics_engine:
            raise HTTPException(status_code=503, detail="Analytics engine not initialized")
        
        models = await analytics_engine.model_trainer.list_models(prediction_type)
        
        return [
            ModelResponse(
                model_id=model.model_id,
                name=model.name,
                type=model.model_type.value,
                prediction_type=model.prediction_type.value,
                status=model.status.value,
                created_at=model.created_at.isoformat(),
                last_trained=model.last_trained.isoformat() if model.last_trained else None,
                performance_metrics=model.performance_metrics,
                feature_importance=dict(list(model.feature_importance.items())[:10]),  # Top 10
                target_variable=model.target_variable
            )
            for model in models
        ]
        
    except Exception as e:
        logger.error(f"Error listing models: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Failed to list models: {str(e)}")

@app.get("/api/v1/analytics/models/{model_id}", response_model=ModelResponse)
async def get_model(model_id: str):
    """Get specific model information"""
    try:
        if not analytics_engine:
            raise HTTPException(status_code=503, detail="Analytics engine not initialized")
        
        model = await analytics_engine.model_trainer.get_model(model_id)
        if not model:
            raise HTTPException(status_code=404, detail="Model not found")
        
        return ModelResponse(
            model_id=model.model_id,
            name=model.name,
            type=model.model_type.value,
            prediction_type=model.prediction_type.value,
            status=model.status.value,
            created_at=model.created_at.isoformat(),
            last_trained=model.last_trained.isoformat() if model.last_trained else None,
            performance_metrics=model.performance_metrics,
            feature_importance=model.feature_importance,
            target_variable=model.target_variable
        )
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error getting model: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Failed to get model: {str(e)}")

@app.get("/api/v1/analytics/models/{model_id}/performance")
async def get_model_performance(model_id: str):
    """Get detailed model performance metrics"""
    try:
        if not analytics_engine:
            raise HTTPException(status_code=503, detail="Analytics engine not initialized")
        
        performance = await analytics_engine.get_model_performance(model_id)
        if "error" in performance:
            raise HTTPException(status_code=404, detail=performance["error"])
        
        return performance
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error getting model performance: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Failed to get model performance: {str(e)}")

@app.post("/api/v1/analytics/models/{model_id}/retrain")
async def retrain_model(model_id: str):
    """Retrain existing model"""
    try:
        if not analytics_engine:
            raise HTTPException(status_code=503, detail="Analytics engine not initialized")
        
        new_model_id = await analytics_engine.retrain_model(model_id)
        
        return {
            "original_model_id": model_id,
            "new_model_id": new_model_id,
            "message": "Model retrained successfully",
            "status": "retrained"
        }
        
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except Exception as e:
        logger.error(f"Error retraining model: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Failed to retrain model: {str(e)}")

@app.delete("/api/v1/analytics/models/{model_id}")
async def delete_model(model_id: str):
    """Delete trained model"""
    try:
        if not analytics_engine:
            raise HTTPException(status_code=503, detail="Analytics engine not initialized")
        
        model = await analytics_engine.model_trainer.get_model(model_id)
        if not model:
            raise HTTPException(status_code=404, detail="Model not found")
        
        # Remove from trainer's models dict
        if model_id in analytics_engine.model_trainer.models:
            del analytics_engine.model_trainer.models[model_id]
        
        return {
            "model_id": model_id,
            "message": "Model deleted successfully",
            "status": "deleted"
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error deleting model: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Failed to delete model: {str(e)}")

# Feature Set Management Endpoints
@app.get("/api/v1/analytics/featuresets", response_model=List[FeatureSetResponse])
async def list_feature_sets():
    """List all available feature sets"""
    try:
        if not analytics_engine:
            raise HTTPException(status_code=503, detail="Analytics engine not initialized")
        
        feature_sets = await analytics_engine.get_feature_sets()
        
        return [
            FeatureSetResponse(
                feature_set_id=fs["feature_set_id"],
                name=fs["name"],
                description=fs["description"],
                features=fs["features"],
                feature_count=fs["feature_count"],
                sample_size=fs["sample_size"],
                data_quality_score=fs["data_quality_score"],
                created_at=fs["created_at"]
            )
            for fs in feature_sets
        ]
        
    except Exception as e:
        logger.error(f"Error listing feature sets: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Failed to list feature sets: {str(e)}")

@app.get("/api/v1/analytics/featuresets/{feature_set_id}")
async def get_feature_set(feature_set_id: str):
    """Get specific feature set information"""
    try:
        if not analytics_engine:
            raise HTTPException(status_code=503, detail="Analytics engine not initialized")
        
        feature_set = await analytics_engine.data_pipeline.get_feature_set(feature_set_id)
        if not feature_set:
            raise HTTPException(status_code=404, detail="Feature set not found")
        
        return {
            "feature_set_id": feature_set.feature_set_id,
            "name": feature_set.name,
            "description": feature_set.description,
            "features": feature_set.features,
            "feature_types": feature_set.feature_types,
            "source_data": feature_set.source_data,
            "sample_size": feature_set.sample_size,
            "data_quality_score": feature_set.data_quality_score,
            "created_at": feature_set.created_at.isoformat(),
            "last_updated": feature_set.last_updated.isoformat()
        }
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error getting feature set: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Failed to get feature set: {str(e)}")

# Analytics Dashboard Endpoints
@app.get("/api/v1/analytics/dashboard", response_model=AnalyticsDashboardResponse)
async def get_analytics_dashboard():
    """Get comprehensive analytics dashboard data"""
    try:
        if not analytics_engine:
            raise HTTPException(status_code=503, detail="Analytics engine not initialized")
        
        # Get all models
        all_models = await analytics_engine.model_trainer.list_models()
        
        # Count models by type and status
        models_by_type = {}
        models_by_status = {}
        
        for model in all_models:
            # Count by type
            model_type = model.model_type.value
            models_by_type[model_type] = models_by_type.get(model_type, 0) + 1
            
            # Count by status
            status = model.status.value
            models_by_status[status] = models_by_status.get(status, 0) + 1
        
        # Get top performing models (by accuracy or F1 score)
        top_models = sorted(
            all_models,
            key=lambda m: m.accuracy_score or m.f1_score or 0,
            reverse=True
        )[:5]
        
        # Get recent predictions
        recent_predictions = list(analytics_engine.predictions_cache.values())[-10:]
        recent_predictions = sorted(
            recent_predictions,
            key=lambda p: p.prediction_timestamp,
            reverse=True
        )[:5]
        
        return AnalyticsDashboardResponse(
            total_models=len(all_models),
            deployed_models=len([m for m in all_models if m.status == ModelStatus.DEPLOYED]),
            training_models=len([m for m in all_models if m.status == ModelStatus.TRAINING]),
            total_predictions=len(analytics_engine.predictions_cache),
            models_by_type=models_by_type,
            models_by_status=models_by_status,
            top_performing_models=[
                ModelResponse(
                    model_id=model.model_id,
                    name=model.name,
                    type=model.model_type.value,
                    prediction_type=model.prediction_type.value,
                    status=model.status.value,
                    created_at=model.created_at.isoformat(),
                    last_trained=model.last_trained.isoformat() if model.last_trained else None,
                    performance_metrics=model.performance_metrics,
                    feature_importance=dict(list(model.feature_importance.items())[:5]),  # Top 5
                    target_variable=model.target_variable
                )
                for model in top_models
            ],
            recent_predictions=[
                PredictionResponse(
                    prediction_id=p.prediction_id,
                    model_id=p.model_id,
                    prediction=p.prediction,
                    confidence_score=p.confidence_score,
                    explanation=p.explanation,
                    feature_importance=dict(list(p.feature_importance.items())[:5]),  # Top 5
                    prediction_timestamp=p.prediction_timestamp.isoformat()
                )
                for p in recent_predictions
            ]
        )
        
    except Exception as e:
        logger.error(f"Error getting analytics dashboard: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Failed to get dashboard: {str(e)}")

# Business Intelligence Endpoints
@app.get("/api/v1/analytics/business-intelligence/churn-prediction")
async def get_churn_predictions(
    limit: int = Query(20, description="Number of predictions to return"),
    min_confidence: float = Query(0.5, description="Minimum confidence score")
):
    """Get customer churn predictions"""
    try:
        if not analytics_engine:
            raise HTTPException(status_code=503, detail="Analytics engine not initialized")
        
        # Get churn prediction models
        churn_models = await analytics_engine.model_trainer.list_models(PredictionType.CUSTOMER_CHURN)
        
        if not churn_models:
            return {"message": "No churn prediction models available"}
        
        # Get recent churn predictions
        churn_predictions = [
            p for p in analytics_engine.predictions_cache.values()
            if p.prediction_type == PredictionType.CUSTOMER_CHURN
            and p.confidence_score >= min_confidence
        ]
        
        # Sort by confidence and take top results
        top_predictions = sorted(
            churn_predictions,
            key=lambda p: p.confidence_score,
            reverse=True
        )[:limit]
        
        return {
            "total_predictions": len(churn_predictions),
            "high_risk_customers": len([p for p in top_predictions if p.prediction == 1]),
            "predictions": [
                {
                    "prediction_id": p.prediction_id,
                    "customer_input": p.input_data.get("customer_id", "unknown"),
                    "churn_probability": p.prediction,
                    "confidence_score": p.confidence_score,
                    "prediction_timestamp": p.prediction_timestamp.isoformat(),
                    "key_factors": dict(list(p.feature_importance.items())[:3])  # Top 3 factors
                }
                for p in top_predictions
            ]
        }
        
    except Exception as e:
        logger.error(f"Error getting churn predictions: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Failed to get churn predictions: {str(e)}")

@app.get("/api/v1/analytics/business-intelligence/revenue-forecast")
async def get_revenue_forecast(
    periods: int = Query(12, description="Number of periods to forecast"),
    model_id: Optional[str] = Query(None, description="Specific model to use")
):
    """Get revenue forecasts"""
    try:
        if not analytics_engine:
            raise HTTPException(status_code=503, detail="Analytics engine not initialized")
        
        # Get revenue forecast models
        revenue_models = await analytics_engine.model_trainer.list_models(PredictionType.REVENUE_FORECAST)
        
        if not revenue_models:
            return {"message": "No revenue forecast models available"}
        
        # Use specified model or first available
        selected_model = model_id or revenue_models[0].model_id
        
        # Generate forecast data (simplified)
        current_revenue = 100000  # Example base revenue
        forecast_data = []
        
        for period in range(periods):
            # Generate forecast input
            forecast_input = {
                "mrr": current_revenue,
                "customer_count": 1000 + (period * 50),
                "avg_customer_value": current_revenue / (1000 + (period * 50)),
                "churn_rate": 0.05,
                "expansion_rate": 0.15,
                "new_customer_growth": 0.10,
                "seasonal_factor": 1.0 + (0.1 * np.sin(period * np.pi / 6)),
                "marketing_spend": 10000,
                "market_trends": 1.05,
                "economic_indicators": 1.02
            }
            
            try:
                prediction = await analytics_engine.make_prediction(selected_model, forecast_input)
                forecast_data.append({
                    "period": period + 1,
                    "forecasted_revenue": prediction.prediction,
                    "confidence_score": prediction.confidence_score,
                    "input_data": forecast_input
                })
            except Exception as e:
                logger.warning(f"Failed to generate forecast for period {period}: {str(e)}")
                continue
        
        return {
            "model_id": selected_model,
            "forecast_periods": len(forecast_data),
            "current_revenue": current_revenue,
            "forecast_data": forecast_data,
            "summary": {
                "total_forecasted_revenue": sum(f["forecasted_revenue"] for f in forecast_data),
                "average_confidence": np.mean([f["confidence_score"] for f in forecast_data]),
                "growth_trend": "increasing" if forecast_data[-1]["forecasted_revenue"] > forecast_data[0]["forecasted_revenue"] else "stable"
            }
        }
        
    except Exception as e:
        logger.error(f"Error generating revenue forecast: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Failed to generate forecast: {str(e)}")

# Model Comparison Endpoint
@app.get("/api/v1/analytics/models/compare")
async def compare_models(
    model_ids: str = Query(..., description="Comma-separated model IDs to compare")
):
    """Compare multiple models performance"""
    try:
        if not analytics_engine:
            raise HTTPException(status_code=503, detail="Analytics engine not initialized")
        
        model_id_list = [mid.strip() for mid in model_ids.split(",")]
        comparison_results = []
        
        for model_id in model_id_list:
            try:
                performance = await analytics_engine.get_model_performance(model_id)
                if "error" not in performance:
                    comparison_results.append(performance)
            except Exception as e:
                logger.warning(f"Failed to get performance for model {model_id}: {str(e)}")
                continue
        
        return {
            "compared_models": len(comparison_results),
            "models": comparison_results,
            "comparison_summary": {
                "best_accuracy": max([m["performance_metrics"].get("accuracy", 0) for m in comparison_results], default=0),
                "best_f1_score": max([m["performance_metrics"].get("f1_score", 0) for m in comparison_results], default=0),
                "total_training_samples": sum([m.get("sample_size", 0) for m in comparison_results])
            }
        }
        
    except Exception as e:
        logger.error(f"Error comparing models: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Failed to compare models: {str(e)}")

# Export main components
__all__ = [
    'app',
    'PredictiveAnalyticsEngine',
    'ModelTrainRequest',
    'PredictionRequest',
    'ModelResponse',
    'PredictionResponse'
]