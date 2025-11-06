"""
Customer Success API Endpoints
RESTful API endpoints for customer success operations
"""

from fastapi import FastAPI, HTTPException, Depends, Query, BackgroundTasks
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field
from typing import Dict, List, Optional, Any
import asyncio
import logging
from datetime import datetime

from .retention_engine import (
    CustomerSuccessOrchestrator, CustomerProfile, ChurnPrediction,
    OnboardingTask, CustomerSegment, ChurnRisk, LifecycleStage
)
from .success_dashboard import (
    CustomerSuccessDashboard, SuccessAnalyticsEngine,
    MetricType, Timeframe, SuccessMetric
)

logger = logging.getLogger(__name__)

# Pydantic Models for API
class CustomerCreateRequest(BaseModel):
    email: str = Field(..., description="Customer email address")
    company: str = Field(..., description="Company name")
    industry: str = Field(..., description="Industry sector")
    segment: CustomerSegment
    plan: str = Field(..., description="Subscription plan")
    team_size: int = Field(default=1, description="Team size")

class ChurnPredictionResponse(BaseModel):
    customer_id: str
    churn_probability: float
    risk_level: ChurnRisk
    key_factors: List[str]
    recommended_actions: List[str]
    intervention_priority: str
    predicted_churn_date: Optional[str]
    confidence_score: float

class SuccessMetricResponse(BaseModel):
    metric_id: str
    name: str
    current_value: float
    target_value: float
    trend_direction: str
    change_percentage: float
    status: str
    benchmark_value: Optional[float]

class DashboardResponse(BaseModel):
    executive_overview: Dict[str, Any]
    key_metrics: Dict[str, SuccessMetricResponse]
    alerts: List[Dict[str, Any]]
    customer_health_distribution: Dict[str, Any]
    recent_activities: List[Dict[str, Any]]
    actionable_insights: Dict[str, Any]

class OnboardingPlanResponse(BaseModel):
    customer_id: str
    onboarding_plan: List[Dict[str, Any]]
    progress: Dict[str, Any]
    next_actions: List[str]
    success_tips: List[str]

class RetentionStrategyResponse(BaseModel):
    customer_id: str
    current_status: Dict[str, Any]
    retention_tactics: List[Dict[str, Any]]
    engagement_plan: Dict[str, Any]
    success_milestones: List[Dict[str, Any]]
    timeline: Dict[str, Any]

class CustomerHealthResponse(BaseModel):
    total_customers: int
    health_distribution: Dict[str, int]
    churn_predictions: List[Dict[str, Any]]
    segment_analysis: Dict[str, Any]
    actionable_recommendations: List[Dict[str, Any]]

# Initialize FastAPI app
app = FastAPI(
    title="GLOOZ Customer Success API",
    description="Enterprise-grade Customer Success & Retention Platform",
    version="2.0.0"
)

# Global orchestrator instance
orchestrator: Optional[CustomerSuccessOrchestrator] = None
dashboard: Optional[CustomerSuccessDashboard] = None

@app.on_event("startup")
async def startup_event():
    """Initialize customer success orchestrator on startup"""
    global orchestrator, dashboard
    orchestrator = CustomerSuccessOrchestrator()
    dashboard = CustomerSuccessDashboard()
    dashboard.initialize_with_orchestrator(orchestrator)
    logger.info("Customer Success Platform initialized successfully")

# Health Check
@app.get("/api/v1/health")
async def health_check():
    """Health check endpoint for customer success platform"""
    return {
        "status": "healthy",
        "service": "customer_success",
        "version": "2.0.0",
        "timestamp": datetime.utcnow().isoformat(),
        "features": {
            "churn_prediction": True,
            "onboarding_engine": True,
            "success_dashboard": True,
            "analytics_engine": True
        }
    }

# Customer Management Endpoints
@app.post("/api/v1/customers", response_model=Dict[str, str])
async def create_customer(customer_data: CustomerCreateRequest):
    """Create new customer profile"""
    try:
        # Generate customer ID
        import uuid
        customer_id = f"cust_{uuid.uuid4().hex[:8]}"
        
        # Create customer profile
        customer_profile = CustomerProfile(
            customer_id=customer_id,
            email=customer_data.email,
            company=customer_data.company,
            industry=customer_data.industry,
            segment=customer_data.segment,
            lifecycle_stage=LifecycleStage.PROSPECT,
            account_created=datetime.utcnow(),
            last_activity=datetime.utcnow(),
            current_plan=customer_data.plan,
            mrr=_calculate_plan_price(customer_data.plan),
            total_ltv=0.0,
            churn_risk_score=5.0,  # Default neutral score
            health_score=50.0,  # Default medium health
            nps_score=None,  # Unknown initially
            support_tickets_count=0,
            feature_usage={},
            engagement_score=30.0,  # Low initial engagement
            team_size=customer_data.team_size,
            integration_count=0,
            campaigns_created=0,
            active_since_days=0,
            last_login_days_ago=0
        )
        
        # Add to orchestrator
        orchestrator.customers[customer_id] = customer_profile
        
        logger.info(f"Customer {customer_id} created successfully")
        
        return {
            "customer_id": customer_id,
            "message": "Customer created successfully",
            "status": "active"
        }
        
    except Exception as e:
        logger.error(f"Error creating customer: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Failed to create customer: {str(e)}")

@app.get("/api/v1/customers/{customer_id}", response_model=CustomerProfile)
async def get_customer(customer_id: str):
    """Get customer profile by ID"""
    customer = orchestrator.customers.get(customer_id)
    if not customer:
        raise HTTPException(status_code=404, detail="Customer not found")
    
    return customer

@app.get("/api/v1/customers", response_model=List[CustomerProfile])
async def list_customers(
    segment: Optional[CustomerSegment] = Query(None, description="Filter by customer segment"),
    lifecycle_stage: Optional[LifecycleStage] = Query(None, description="Filter by lifecycle stage"),
    min_health_score: Optional[float] = Query(None, description="Minimum health score filter"),
    limit: int = Query(50, description="Maximum number of customers to return")
):
    """List customers with optional filters"""
    customers = list(orchestrator.customers.values())
    
    # Apply filters
    if segment:
        customers = [c for c in customers if c.segment == segment]
    
    if lifecycle_stage:
        customers = [c for c in customers if c.lifecycle_stage == lifecycle_stage]
    
    if min_health_score is not None:
        customers = [c for c in customers if c.health_score >= min_health_score]
    
    return customers[:limit]

# Churn Prediction Endpoints
@app.get("/api/v1/churn-predictions/{customer_id}", response_model=ChurnPredictionResponse)
async def get_churn_prediction(customer_id: str):
    """Get churn prediction for specific customer"""
    customer = orchestrator.customers.get(customer_id)
    if not customer:
        raise HTTPException(status_code=404, detail="Customer not found")
    
    try:
        prediction = await orchestrator.churn_predictor.predict_churn(customer)
        
        return ChurnPredictionResponse(
            customer_id=prediction.customer_id,
            churn_probability=prediction.churn_probability,
            risk_level=prediction.risk_level,
            key_factors=prediction.key_factors,
            recommended_actions=prediction.recommended_actions,
            intervention_priority=prediction.intervention_priority,
            predicted_churn_date=prediction.predicted_churn_date.isoformat() if prediction.predicted_churn_date else None,
            confidence_score=prediction.confidence_score
        )
        
    except Exception as e:
        logger.error(f"Error generating churn prediction for {customer_id}: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Failed to generate churn prediction: {str(e)}")

@app.get("/api/v1/churn-predictions", response_model=List[ChurnPredictionResponse])
async def list_churn_predictions(
    risk_level: Optional[ChurnRisk] = Query(None, description="Filter by risk level"),
    limit: int = Query(20, description="Maximum predictions to return")
):
    """Get churn predictions for all customers"""
    predictions = []
    
    for customer in list(orchestrator.customers.values())[:limit]:
        try:
            prediction = await orchestrator.churn_predictor.predict_churn(customer)
            
            # Apply risk level filter
            if risk_level and prediction.risk_level != risk_level:
                continue
            
            predictions.append(ChurnPredictionResponse(
                customer_id=prediction.customer_id,
                churn_probability=prediction.churn_probability,
                risk_level=prediction.risk_level,
                key_factors=prediction.key_factors,
                recommended_actions=prediction.recommended_actions,
                intervention_priority=prediction.intervention_priority,
                predicted_churn_date=prediction.predicted_churn_date.isoformat() if prediction.predicted_churn_date else None,
                confidence_score=prediction.confidence_score
            ))
            
        except Exception as e:
            logger.error(f"Error generating prediction for customer {customer.customer_id}: {str(e)}")
            continue
    
    return predictions

# Success Metrics Endpoints
@app.get("/api/v1/metrics/success", response_model=Dict[str, SuccessMetricResponse])
async def get_success_metrics(timeframe: Timeframe = Query(Timeframe.LAST_30_DAYS)):
    """Get customer success metrics"""
    try:
        metrics = await dashboard.analytics_engine.calculate_success_metrics(timeframe)
        
        return {
            metric_id: SuccessMetricResponse(
                metric_id=metric.metric_id,
                name=metric.name,
                current_value=metric.current_value,
                target_value=metric.target_value,
                trend_direction=metric.trend_direction,
                change_percentage=metric.change_percentage,
                status=metric.status,
                benchmark_value=metric.benchmark_value
            )
            for metric_id, metric in metrics.items()
        }
        
    except Exception as e:
        logger.error(f"Error calculating success metrics: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Failed to calculate metrics: {str(e)}")

@app.get("/api/v1/metrics/dashboard", response_model=DashboardResponse)
async def get_dashboard_data():
    """Get comprehensive dashboard data"""
    try:
        dashboard_data = await dashboard.get_dashboard_data()
        
        return DashboardResponse(
            executive_overview=dashboard_data["executive_overview"],
            key_metrics=dashboard_data["key_metrics"],
            alerts=dashboard_data["alerts"],
            customer_health_distribution=dashboard_data["customer_health_distribution"],
            recent_activities=dashboard_data["recent_activities"],
            actionable_insights=dashboard_data["actionable_insights"]
        )
        
    except Exception as e:
        logger.error(f"Error getting dashboard data: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Failed to get dashboard data: {str(e)}")

# Onboarding Endpoints
@app.get("/api/v1/onboarding/{customer_id}/plan", response_model=OnboardingPlanResponse)
async def get_onboarding_plan(customer_id: str):
    """Get personalized onboarding plan for customer"""
    try:
        plan = await orchestrator.get_onboarding_recommendations(customer_id)
        
        return OnboardingPlanResponse(
            customer_id=plan["customer_id"],
            onboarding_plan=plan["onboarding_plan"],
            progress=plan["progress"],
            next_actions=plan["next_actions"],
            success_tips=plan["success_tips"]
        )
        
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except Exception as e:
        logger.error(f"Error getting onboarding plan for {customer_id}: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Failed to get onboarding plan: {str(e)}")

@app.post("/api/v1/onboarding/{customer_id}/complete-task/{task_id}")
async def complete_onboarding_task(
    customer_id: str,
    task_id: str,
    background_tasks: BackgroundTasks
):
    """Mark onboarding task as completed"""
    try:
        customer = orchestrator.customers.get(customer_id)
        if not customer:
            raise HTTPException(status_code=404, detail="Customer not found")
        
        # In production, this would update the task completion status
        # For now, we'll just log the completion
        
        background_tasks.add_task(_update_onboarding_progress, customer_id, task_id)
        
        return {
            "message": "Task marked as completed",
            "customer_id": customer_id,
            "task_id": task_id
        }
        
    except Exception as e:
        logger.error(f"Error completing onboarding task: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Failed to complete task: {str(e)}")

# Retention Strategy Endpoints
@app.get("/api/v1/retention-strategy/{customer_id}", response_model=RetentionStrategyResponse)
async def get_retention_strategy(customer_id: str):
    """Get personalized retention strategy for customer"""
    try:
        strategy = await orchestrator.generate_retention_strategy(customer_id)
        
        return RetentionStrategyResponse(
            customer_id=strategy["customer_id"],
            current_status=strategy["current_status"],
            retention_tactics=strategy["retention_tactics"],
            engagement_plan=strategy["engagement_plan"],
            success_milestones=strategy["success_milestones"],
            timeline=strategy["timeline"]
        )
        
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except Exception as e:
        logger.error(f"Error generating retention strategy for {customer_id}: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Failed to generate retention strategy: {str(e)}")

# Analytics Endpoints
@app.get("/api/v1/analytics/health-dashboard", response_model=CustomerHealthResponse)
async def get_customer_health_dashboard():
    """Get customer health dashboard data"""
    try:
        health_data = await orchestrator.get_customer_health_dashboard()
        
        return CustomerHealthResponse(
            total_customers=health_data["total_customers"],
            health_distribution=health_data["health_distribution"],
            churn_predictions=health_data["churn_predictions"],
            segment_analysis=health_data["segment_analysis"],
            actionable_recommendations=health_data["actionable_recommendations"]
        )
        
    except Exception as e:
        logger.error(f"Error getting customer health dashboard: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Failed to get health dashboard: {str(e)}")

@app.get("/api/v1/analytics/cohort-analysis")
async def get_cohort_analysis(months_back: int = Query(12, description="Number of months to analyze")):
    """Get customer cohort analysis"""
    try:
        cohort_data = await dashboard.analytics_engine.generate_cohort_analysis(months_back)
        
        return {
            "cohort_analysis": [cohort.__dict__ for cohort in cohort_data],
            "analysis_period": f"Last {months_back} months"
        }
        
    except Exception as e:
        logger.error(f"Error generating cohort analysis: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Failed to generate cohort analysis: {str(e)}")

@app.get("/api/v1/analytics/predictive-insights")
async def get_predictive_insights():
    """Get predictive insights for customer success"""
    try:
        insights = await dashboard.analytics_engine.generate_predictive_insights()
        
        return insights
        
    except Exception as e:
        logger.error(f"Error generating predictive insights: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Failed to generate predictive insights: {str(e)}")

# Engagement Tracking Endpoints
@app.post("/api/v1/engagement/track")
async def track_engagement_event(
    customer_id: str,
    event_type: str,
    metadata: Dict[str, Any] = None,
    duration: Optional[float] = None,
    value: Optional[float] = None
):
    """Track customer engagement event"""
    try:
        from .retention_engine import EngagementType
        
        # Convert string to enum
        try:
            engagement_type = EngagementType(event_type)
        except ValueError:
            raise HTTPException(status_code=400, detail=f"Invalid engagement type: {event_type}")
        
        event = await orchestrator.engagement_engine.track_engagement_event(
            customer_id=customer_id,
            event_type=engagement_type,
            metadata=metadata or {},
            duration=duration,
            value=value
        )
        
        return {
            "event_id": event.id,
            "customer_id": event.customer_id,
            "event_type": event.event_type.value,
            "timestamp": event.timestamp.isoformat(),
            "message": "Engagement event tracked successfully"
        }
        
    except ValueError as e:
        raise HTTPException(status_code=404, detail=str(e))
    except Exception as e:
        logger.error(f"Error tracking engagement event: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Failed to track engagement event: {str(e)}")

# Helper Functions
def _calculate_plan_price(plan: str) -> float:
    """Calculate MRR based on subscription plan"""
    plan_prices = {
        "starter": 29.0,
        "professional": 99.0,
        "enterprise": 499.0,
        "custom": 999.0
    }
    return plan_prices.get(plan.lower(), 29.0)

async def _update_onboarding_progress(customer_id: str, task_id: str):
    """Background task to update onboarding progress"""
    try:
        # In production, this would update the database
        logger.info(f"Updating onboarding progress for customer {customer_id}, task {task_id}")
        
        # Update customer engagement score
        customer = orchestrator.customers.get(customer_id)
        if customer:
            customer.engagement_score = min(100, customer.engagement_score + 5)
            
    except Exception as e:
        logger.error(f"Error updating onboarding progress: {str(e)}")

# Export main components
__all__ = [
    'app',
    'CustomerSuccessOrchestrator',
    'CustomerSuccessDashboard',
    'CustomerCreateRequest',
    'ChurnPredictionResponse',
    'SuccessMetricResponse',
    'DashboardResponse',
    'OnboardingPlanResponse',
    'RetentionStrategyResponse'
]