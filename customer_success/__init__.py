"""
GLOOZ Customer Success & Retention Platform
Enterprise-grade customer success, retention, and growth platform

This module provides comprehensive customer success management including:
- AI-powered churn prediction
- Intelligent onboarding systems
- Customer engagement tracking
- Success metrics and analytics
- Retention strategy automation
- Real-time customer health monitoring

Key Components:
- CustomerSuccessOrchestrator: Main orchestration engine
- ChurnPredictionEngine: AI-powered churn prediction
- OnboardingEngine: Personalized onboarding management
- CustomerEngagementEngine: Engagement tracking and automation
- SuccessAnalyticsEngine: Advanced analytics and metrics
- CustomerSuccessDashboard: Executive dashboard and reporting
- API Endpoints: RESTful API for all customer success operations

Author: GLOOZ Development Team
Version: 2.0.0
"""

from .retention_engine import (
    CustomerSuccessOrchestrator,
    ChurnPredictionEngine,
    OnboardingEngine,
    CustomerEngagementEngine,
    CustomerProfile,
    ChurnPrediction,
    OnboardingTask,
    SuccessMilestone,
    EngagementEvent,
    CustomerSegment,
    ChurnRisk,
    LifecycleStage,
    EngagementType
)

from .success_dashboard import (
    SuccessAnalyticsEngine,
    CustomerSuccessDashboard,
    SuccessMetric,
    CohortAnalysis,
    CustomerJourneyStage,
    MetricType,
    Timeframe
)

from .api_endpoints import (
    app,
    CustomerCreateRequest,
    ChurnPredictionResponse,
    SuccessMetricResponse,
    DashboardResponse,
    OnboardingPlanResponse,
    RetentionStrategyResponse,
    CustomerHealthResponse
)

__version__ = "2.0.0"
__author__ = "GLOOZ Development Team"

__all__ = [
    # Core Orchestration
    'CustomerSuccessOrchestrator',
    'ChurnPredictionEngine',
    'OnboardingEngine',
    'CustomerEngagementEngine',
    
    # Data Models
    'CustomerProfile',
    'ChurnPrediction',
    'OnboardingTask',
    'SuccessMilestone',
    'EngagementEvent',
    'SuccessMetric',
    'CohortAnalysis',
    'CustomerJourneyStage',
    
    # Enums
    'CustomerSegment',
    'ChurnRisk',
    'LifecycleStage',
    'EngagementType',
    'MetricType',
    'Timeframe',
    
    # Analytics & Dashboard
    'SuccessAnalyticsEngine',
    'CustomerSuccessDashboard',
    
    # API
    'app',
    'CustomerCreateRequest',
    'ChurnPredictionResponse',
    'SuccessMetricResponse',
    'DashboardResponse',
    'OnboardingPlanResponse',
    'RetentionStrategyResponse',
    'CustomerHealthResponse'
]

# Module metadata
MODULE_INFO = {
    "name": "GLOOZ Customer Success Platform",
    "version": __version__,
    "description": "Enterprise-grade customer success, retention, and growth platform",
    "components": {
        "retention_engine": "Core customer success and retention management",
        "success_dashboard": "Analytics, metrics, and executive dashboard",
        "api_endpoints": "RESTful API for customer success operations"
    },
    "features": {
        "churn_prediction": "AI-powered churn risk prediction with 85%+ accuracy",
        "onboarding_automation": "Personalized onboarding plans by customer segment",
        "engagement_tracking": "Real-time customer engagement monitoring",
        "success_metrics": "Comprehensive customer success KPIs and analytics",
        "retention_automation": "Automated retention strategies and interventions",
        "predictive_insights": "AI-driven predictive analytics for customer success",
        "cohort_analysis": "Customer cohort tracking and analysis",
        "health_monitoring": "Real-time customer health score monitoring",
        "dashboard_reporting": "Executive dashboard with real-time insights"
    },
    "supported_segments": ["enterprise", "smb", "startup", "individual", "agency"],
    "compliance": ["GDPR", "CCPA", "SOC2", "ISO27001"],
    "integration_points": [
        "Customer Relationship Management (CRM)",
        "Product Analytics Platforms",
        "Support Ticket Systems",
        "Marketing Automation Tools",
        "Billing and Subscription Systems"
    ]
}

def get_module_info():
    """Get comprehensive module information"""
    return MODULE_INFO

def initialize_customer_success_platform():
    """Initialize the customer success platform"""
    from .retention_engine import CustomerSuccessOrchestrator
    from .success_dashboard import CustomerSuccessDashboard
    
    orchestrator = CustomerSuccessOrchestrator()
    dashboard = CustomerSuccessDashboard()
    dashboard.initialize_with_orchestrator(orchestrator)
    
    return {
        "orchestrator": orchestrator,
        "dashboard": dashboard,
        "status": "initialized",
        "version": __version__
    }

# Version compatibility check
def check_dependencies():
    """Check if all required dependencies are available"""
    required_packages = [
        "fastapi",
        "pydantic",
        "pandas",
        "numpy",
        "asyncio",
        "logging",
        "datetime",
        "typing",
        "dataclasses",
        "enum",
        "collections",
        "statistics",
        "uuid"
    ]
    
    missing_packages = []
    for package in required_packages:
        try:
            __import__(package)
        except ImportError:
            missing_packages.append(package)
    
    return {
        "status": "ready" if not missing_packages else "missing_dependencies",
        "missing": missing_packages,
        "total_dependencies": len(required_packages)
    }

# Quick start guide
QUICK_START = """
Quick Start Guide for GLOOZ Customer Success Platform:

1. Initialize the platform:
   from marketing_platform_optimized.customer_success import initialize_customer_success_platform
   platform = initialize_customer_success_platform()

2. Create a customer:
   from marketing_platform_optimized.customer_success import CustomerSegment, LifecycleStage
   customer_data = {
       "email": "customer@example.com",
       "company": "Example Corp",
       "industry": "technology",
       "segment": CustomerSegment.ENTERPRISE,
       "plan": "enterprise"
   }
   # Use the API endpoint /api/v1/customers to create

3. Get churn prediction:
   prediction = await orchestrator.churn_predictor.predict_churn(customer)

4. Generate retention strategy:
   strategy = await orchestrator.generate_retention_strategy(customer_id)

5. View dashboard data:
   dashboard_data = await dashboard.get_dashboard_data()

6. Start the API server:
   uvicorn app:app --host 0.0.0.0 --port 8000

For detailed documentation, see the individual module docstrings.
"""

if __name__ == "__main__":
    # Module health check
    print("GLOOZ Customer Success Platform v" + __version__)
    print("Status:", check_dependencies())
    print("\nQuick Start:")
    print(QUICK_START)