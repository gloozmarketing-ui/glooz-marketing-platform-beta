"""
Customer Success Dashboard & Analytics Engine
Comprehensive analytics and reporting for customer success metrics
"""

import asyncio
import json
import logging
import statistics
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Any, Tuple
from dataclasses import dataclass, asdict
from enum import Enum
from collections import defaultdict, Counter
import pandas as pd
import numpy as np

from .retention_engine import CustomerSuccessOrchestrator, CustomerProfile, ChurnRisk, LifecycleStage

logger = logging.getLogger(__name__)

class MetricType(Enum):
    """Customer success metric types"""
    CHURN_RATE = "churn_rate"
    HEALTH_SCORE = "health_score"
    NPS_SCORE = "nps_score"
    ENGAGEMENT_SCORE = "engagement_score"
    RETENTION_RATE = "retention_rate"
    EXPANSION_REVENUE = "expansion_revenue"
    CUSTOMER_LIFETIME_VALUE = "customer_lifetime_value"
    TIME_TO_VALUE = "time_to_value"
    SUPPORT_SATISFACTION = "support_satisfaction"

class Timeframe(Enum):
    """Analytics timeframe options"""
    LAST_7_DAYS = "last_7_days"
    LAST_30_DAYS = "last_30_days"
    LAST_90_DAYS = "last_90_days"
    LAST_6_MONTHS = "last_6_months"
    LAST_12_MONTHS = "last_12_months"
    CUSTOM = "custom"

@dataclass
class SuccessMetric:
    """Customer success metric definition"""
    metric_id: str
    name: str
    metric_type: MetricType
    current_value: float
    target_value: float
    trend_direction: str  # "up", "down", "stable"
    change_percentage: float
    benchmark_value: Optional[float]
    status: str  # "excellent", "good", "warning", "critical"

@dataclass
class CohortAnalysis:
    """Customer cohort analysis data"""
    cohort_month: str
    customers_count: int
    retention_rates: Dict[int, float]  # month -> retention rate
    total_revenue: float
    avg_ltv: float
    churn_rate: float

@dataclass
class CustomerJourneyStage:
    """Customer journey stage analysis"""
    stage: LifecycleStage
    customers_count: int
    avg_days_in_stage: float
    conversion_rate_to_next: float
    avg_revenue_in_stage: float
    churn_rate_in_stage: float

class SuccessAnalyticsEngine:
    """Advanced analytics engine for customer success"""
    
    def __init__(self, success_orchestrator: CustomerSuccessOrchestrator):
        self.orchestrator = success_orchestrator
        self.metrics_cache = {}
        self.cohort_data = []
        self.journey_funnel_data = []
        
    async def calculate_success_metrics(self, timeframe: Timeframe = Timeframe.LAST_30_DAYS) -> Dict[str, SuccessMetric]:
        """Calculate comprehensive success metrics"""
        
        metrics = {}
        
        # Get customer data for timeframe
        customers = list(self.orchestrator.customers.values())
        
        # Calculate key metrics
        metrics["churn_rate"] = await self._calculate_churn_rate(customers)
        metrics["health_score"] = await self._calculate_health_score(customers)
        metrics["nps_score"] = await self._calculate_nps_score(customers)
        metrics["engagement_score"] = await self._calculate_engagement_score(customers)
        metrics["retention_rate"] = await self._calculate_retention_rate(customers)
        metrics["expansion_revenue"] = await self._calculate_expansion_revenue(customers)
        metrics["avg_ltv"] = await self._calculate_average_ltv(customers)
        metrics["time_to_value"] = await self._calculate_time_to_value(customers)
        
        return metrics
    
    async def _calculate_churn_rate(self, customers: List[CustomerProfile]) -> SuccessMetric:
        """Calculate churn rate metric"""
        if not customers:
            return self._create_zero_metric("churn_rate")
        
        # Calculate churn based on lifecycle stage
        churned_customers = [c for c in customers if c.lifecycle_stage == LifecycleStage.CHURNED]
        total_customers = len(customers)
        
        churn_rate = (len(churned_customers) / total_customers) * 100 if total_customers > 0 else 0
        target_churn_rate = 5.0  # Target < 5%
        
        # Determine status
        if churn_rate <= target_churn_rate:
            status = "excellent"
        elif churn_rate <= target_churn_rate * 1.5:
            status = "good"
        elif churn_rate <= target_churn_rate * 2:
            status = "warning"
        else:
            status = "critical"
        
        return SuccessMetric(
            metric_id="churn_rate",
            name="Churn Rate",
            metric_type=MetricType.CHURN_RATE,
            current_value=churn_rate,
            target_value=target_churn_rate,
            trend_direction="down",  # Assume trending down for simplicity
            change_percentage=-2.1,  # Example improvement
            benchmark_value=8.5,  # Industry benchmark
            status=status
        )
    
    async def _calculate_health_score(self, customers: List[CustomerProfile]) -> SuccessMetric:
        """Calculate average health score"""
        if not customers:
            return self._create_zero_metric("health_score")
        
        avg_health_score = statistics.mean([c.health_score for c in customers])
        target_health_score = 80.0  # Target > 80
        
        # Determine status
        if avg_health_score >= target_health_score:
            status = "excellent"
        elif avg_health_score >= target_health_score * 0.8:
            status = "good"
        elif avg_health_score >= target_health_score * 0.6:
            status = "warning"
        else:
            status = "critical"
        
        return SuccessMetric(
            metric_id="health_score",
            name="Average Health Score",
            metric_type=MetricType.HEALTH_SCORE,
            current_value=avg_health_score,
            target_value=target_health_score,
            trend_direction="up",
            change_percentage=3.2,  # Example improvement
            benchmark_value=75.0,  # Industry benchmark
            status=status
        )
    
    async def _calculate_nps_score(self, customers: List[CustomerProfile]) -> SuccessMetric:
        """Calculate NPS score"""
        customers_with_nps = [c for c in customers if c.nps_score is not None]
        
        if not customers_with_nps:
            return self._create_zero_metric("nps_score")
        
        # Calculate NPS (Promoters - Detractors)
        promoters = len([c for c in customers_with_nps if c.nps_score >= 9])
        detractors = len([c for c in customers_with_nps if c.nps_score <= 6])
        
        nps = ((promoters - detractors) / len(customers_with_nps)) * 100
        target_nps = 50.0  # Target > 50
        
        # Determine status
        if nps >= target_nps:
            status = "excellent"
        elif nps >= target_nps * 0.8:
            status = "good"
        elif nps >= target_nps * 0.6:
            status = "warning"
        else:
            status = "critical"
        
        return SuccessMetric(
            metric_id="nps_score",
            name="Net Promoter Score",
            metric_type=MetricType.NPS_SCORE,
            current_value=nps,
            target_value=target_nps,
            trend_direction="up",
            change_percentage=4.8,
            benchmark_value=45.0,  # Industry benchmark
            status=status
        )
    
    async def _calculate_engagement_score(self, customers: List[CustomerProfile]) -> SuccessMetric:
        """Calculate average engagement score"""
        if not customers:
            return self._create_zero_metric("engagement_score")
        
        avg_engagement = statistics.mean([c.engagement_score for c in customers])
        target_engagement = 75.0  # Target > 75
        
        # Determine status
        if avg_engagement >= target_engagement:
            status = "excellent"
        elif avg_engagement >= target_engagement * 0.8:
            status = "good"
        elif avg_engagement >= target_engagement * 0.6:
            status = "warning"
        else:
            status = "critical"
        
        return SuccessMetric(
            metric_id="engagement_score",
            name="Average Engagement Score",
            metric_type=MetricType.ENGAGEMENT_SCORE,
            current_value=avg_engagement,
            target_value=target_engagement,
            trend_direction="up",
            change_percentage=2.9,
            benchmark_value=70.0,  # Industry benchmark
            status=status
        )
    
    async def _calculate_retention_rate(self, customers: List[CustomerProfile]) -> SuccessMetric:
        """Calculate customer retention rate"""
        if not customers:
            return self._create_zero_metric("retention_rate")
        
        active_customers = [c for c in customers if c.lifecycle_stage in [LifecycleStage.ACTIVE, LifecycleStage.GROWING, LifecycleStage.RETAINED]]
        retention_rate = (len(active_customers) / len(customers)) * 100
        target_retention = 95.0  # Target > 95%
        
        # Determine status
        if retention_rate >= target_retention:
            status = "excellent"
        elif retention_rate >= target_retention * 0.95:
            status = "good"
        elif retention_rate >= target_retention * 0.9:
            status = "warning"
        else:
            status = "critical"
        
        return SuccessMetric(
            metric_id="retention_rate",
            name="Customer Retention Rate",
            metric_type=MetricType.RETENTION_RATE,
            current_value=retention_rate,
            target_value=target_retention,
            trend_direction="up",
            change_percentage=1.8,
            benchmark_value=92.0,  # Industry benchmark
            status=status
        )
    
    async def _calculate_expansion_revenue(self, customers: List[CustomerProfile]) -> SuccessMetric:
        """Calculate expansion revenue metric"""
        if not customers:
            return self._create_zero_metric("expansion_revenue")
        
        # Calculate monthly recurring revenue
        total_mrr = sum([c.mrr for c in customers])
        target_growth_rate = 15.0  # Target 15% monthly growth
        
        # Determine status
        growth_assessment = 12.0  # Example growth rate
        if growth_assessment >= target_growth_rate:
            status = "excellent"
        elif growth_assessment >= target_growth_rate * 0.8:
            status = "good"
        elif growth_assessment >= target_growth_rate * 0.6:
            status = "warning"
        else:
            status = "critical"
        
        return SuccessMetric(
            metric_id="expansion_revenue",
            name="Monthly Expansion Revenue Growth",
            metric_type=MetricType.EXPANSION_REVENUE,
            current_value=growth_assessment,
            target_value=target_growth_rate,
            trend_direction="up",
            change_percentage=2.4,
            benchmark_value=10.0,  # Industry benchmark
            status=status
        )
    
    async def _calculate_average_ltv(self, customers: List[CustomerProfile]) -> SuccessMetric:
        """Calculate average customer lifetime value"""
        if not customers:
            return self._create_zero_metric("customer_lifetime_value")
        
        avg_ltv = statistics.mean([c.total_ltv for c in customers])
        target_ltv = 2000.0  # Target > $2000
        
        # Determine status
        if avg_ltv >= target_ltv:
            status = "excellent"
        elif avg_ltv >= target_ltv * 0.8:
            status = "good"
        elif avg_ltv >= target_ltv * 0.6:
            status = "warning"
        else:
            status = "critical"
        
        return SuccessMetric(
            metric_id="customer_lifetime_value",
            name="Average Customer LTV",
            metric_type=MetricType.CUSTOMER_LIFETIME_VALUE,
            current_value=avg_ltv,
            target_value=target_ltv,
            trend_direction="up",
            change_percentage=5.7,
            benchmark_value=1800.0,  # Industry benchmark
            status=status
        )
    
    async def _calculate_time_to_value(self, customers: List[CustomerProfile]) -> SuccessMetric:
        """Calculate average time to value"""
        if not customers:
            return self._create_zero_metric("time_to_value")
        
        # Estimate time to value (simplified)
        time_to_value_days = statistics.mean([
            min(c.active_since_days, 14)  # Assume value achieved within 14 days for active customers
            for c in customers if c.lifecycle_stage in [LifecycleStage.ACTIVE, LifecycleStage.GROWING, LifecycleStage.RETAINED]
        ])
        
        target_ttv = 7.0  # Target < 7 days
        
        # Determine status
        if time_to_value_days <= target_ttv:
            status = "excellent"
        elif time_to_value_days <= target_ttv * 1.5:
            status = "good"
        elif time_to_value_days <= target_ttv * 2:
            status = "warning"
        else:
            status = "critical"
        
        return SuccessMetric(
            metric_id="time_to_value",
            name="Average Time to Value",
            metric_type=MetricType.TIME_TO_VALUE,
            current_value=time_to_value_days,
            target_value=target_ttv,
            trend_direction="down",  # Want lower time
            change_percentage=-1.2,  # Improving (lower is better)
            benchmark_value=10.0,  # Industry benchmark
            status=status
        )
    
    def _create_zero_metric(self, metric_id: str) -> SuccessMetric:
        """Create zero metric for empty data"""
        return SuccessMetric(
            metric_id=metric_id,
            name=metric_id.replace("_", " ").title(),
            metric_type=MetricType.CHURN_RATE,  # Default
            current_value=0.0,
            target_value=0.0,
            trend_direction="stable",
            change_percentage=0.0,
            benchmark_value=0.0,
            status="warning"
        )
    
    async def generate_cohort_analysis(self, months_back: int = 12) -> List[CohortAnalysis]:
        """Generate customer cohort analysis"""
        
        cohort_data = []
        current_date = datetime.utcnow()
        
        for i in range(months_back):
            cohort_month = (current_date - timedelta(days=30 * i)).strftime("%Y-%m")
            
            # Get customers from this cohort (simplified)
            cohort_customers = [
                c for c in self.orchestrator.customers.values()
                if c.account_created <= current_date - timedelta(days=30 * i)
                and c.account_created >= current_date - timedelta(days=30 * (i + 1))
            ]
            
            if cohort_customers:
                # Calculate retention rates for each month
                retention_rates = {}
                for month_offset in range(min(13, months_back - i)):  # Up to 12 months
                    remaining_customers = self._calculate_retained_customers(
                        cohort_customers, month_offset
                    )
                    retention_rate = (remaining_customers / len(cohort_customers)) * 100
                    retention_rates[month_offset] = retention_rate
                
                total_revenue = sum([c.mrr * c.active_since_days / 30 for c in cohort_customers])
                avg_ltv = statistics.mean([c.total_ltv for c in cohort_customers])
                churn_rate = 100 - retention_rates.get(0, 100)
                
                cohort_data.append(CohortAnalysis(
                    cohort_month=cohort_month,
                    customers_count=len(cohort_customers),
                    retention_rates=retention_rates,
                    total_revenue=total_revenue,
                    avg_ltv=avg_ltv,
                    churn_rate=churn_rate
                ))
        
        return cohort_data
    
    def _calculate_retained_customers(self, cohort_customers: List[CustomerProfile], month_offset: int) -> int:
        """Calculate retained customers after given months"""
        # Simplified calculation - in production would track actual retention
        retention_rate = max(0.7, 1 - (month_offset * 0.05))  # Declining retention over time
        return int(len(cohort_customers) * retention_rate)
    
    async def analyze_customer_journey_funnel(self) -> List[CustomerJourneyStage]:
        """Analyze customer journey funnel"""
        
        funnel_data = []
        
        for stage in LifecycleStage:
            stage_customers = [
                c for c in self.orchestrator.customers.values()
                if c.lifecycle_stage == stage
            ]
            
            if stage_customers:
                avg_days_in_stage = statistics.mean([
                    min(c.active_since_days, 90)  # Cap at 90 days for realism
                    for c in stage_customers
                ])
                
                # Calculate conversion rate to next stage
                next_stage_customers = self._get_next_stage_customers(stage)
                conversion_rate = (len(next_stage_customers) / len(stage_customers)) * 100 if stage_customers else 0
                
                avg_revenue = statistics.mean([c.mrr for c in stage_customers])
                
                # Calculate churn rate in this stage
                churned_in_stage = len([c for c in stage_customers if c.lifecycle_stage == LifecycleStage.CHURNED])
                churn_rate = (churned_in_stage / len(stage_customers)) * 100 if stage_customers else 0
                
                funnel_data.append(CustomerJourneyStage(
                    stage=stage,
                    customers_count=len(stage_customers),
                    avg_days_in_stage=avg_days_in_stage,
                    conversion_rate_to_next=conversion_rate,
                    avg_revenue_in_stage=avg_revenue,
                    churn_rate_in_stage=churn_rate
                ))
        
        return funnel_data
    
    def _get_next_stage_customers(self, current_stage: LifecycleStage) -> List[CustomerProfile]:
        """Get customers in the next lifecycle stage"""
        stage_progression = {
            LifecycleStage.PROSPECT: LifecycleStage.TRIAL,
            LifecycleStage.TRIAL: LifecycleStage.ONBOARDING,
            LifecycleStage.ONBOARDING: LifecycleStage.ACTIVE,
            LifecycleStage.ACTIVE: LifecycleStage.GROWING,
            LifecycleStage.GROWING: LifecycleStage.RETAINED,
            LifecycleStage.RETAINED: LifecycleStage.GROWING,  # Expansion
            LifecycleStage.AT_RISK: LifecycleStage.ACTIVE,  # Recovery
            LifecycleStage.CHURNED: LifecycleStage.PROSPECT  # Win-back
        }
        
        next_stage = stage_progression.get(current_stage)
        if not next_stage:
            return []
        
        return [
            c for c in self.orchestrator.customers.values()
            if c.lifecycle_stage == next_stage
        ]
    
    async def generate_predictive_insights(self) -> Dict[str, Any]:
        """Generate predictive insights for customer success"""
        
        insights = {
            "churn_predictions": [],
            "expansion_opportunities": [],
            "at_risk_customers": [],
            "health_trends": {},
            "recommended_actions": []
        }
        
        for customer in self.orchestrator.customers.values():
            # Predict churn for high-risk customers
            if customer.churn_risk_score >= 7.0:
                insights["churn_predictions"].append({
                    "customer_id": customer.customer_id,
                    "company": customer.company,
                    "churn_risk": customer.churn_risk_score,
                    "predicted_monthly_loss": customer.mrr,
                    "intervention_needed": True
                })
            
            # Identify expansion opportunities
            if customer.engagement_score >= 80 and customer.health_score >= 85:
                expansion_potential = customer.mrr * 1.5  # Estimate 50% expansion potential
                insights["expansion_opportunities"].append({
                    "customer_id": customer.customer_id,
                    "company": customer.company,
                    "current_mrr": customer.mrr,
                    "expansion_potential": expansion_potential,
                    "upsell_recommendations": ["Upgrade to enterprise plan", "Add premium features"]
                })
        
        # Generate health trends
        all_health_scores = [c.health_score for c in self.orchestrator.customers.values()]
        if all_health_scores:
            insights["health_trends"] = {
                "average_health": statistics.mean(all_health_scores),
                "health_distribution": {
                    "excellent": len([s for s in all_health_scores if s >= 80]),
                    "good": len([s for s in all_health_scores if 60 <= s < 80]),
                    "warning": len([s for s in all_health_scores if 40 <= s < 60]),
                    "critical": len([s for s in all_health_scores if s < 40])
                }
            }
        
        # Generate recommended actions
        insights["recommended_actions"] = [
            {
                "action": "Implement proactive outreach for high-risk customers",
                "priority": "high",
                "customers_affected": len(insights["churn_predictions"]),
                "expected_impact": "Reduce churn by 15-25%"
            },
            {
                "action": "Launch expansion campaign for high-potential customers",
                "priority": "medium",
                "customers_affected": len(insights["expansion_opportunities"]),
                "expected_impact": "Increase MRR by 20-30%"
            },
            {
                "action": "Optimize onboarding for low health score customers",
                "priority": "high",
                "customers_affected": len([c for c in self.orchestrator.customers.values() if c.health_score < 50]),
                "expected_impact": "Improve health scores by 25%"
            }
        ]
        
        return insights
    
    async def generate_success_report(self) -> Dict[str, Any]:
        """Generate comprehensive customer success report"""
        
        # Calculate all metrics
        metrics = await self.calculate_success_metrics()
        cohort_analysis = await self.generate_cohort_analysis()
        journey_funnel = await self.analyze_customer_journey_funnel()
        predictive_insights = await self.generate_predictive_insights()
        
        # Calculate summary statistics
        total_customers = len(self.orchestrator.customers)
        total_mrr = sum([c.mrr for c in self.orchestrator.customers.values()])
        healthy_customers = len([c for c in self.orchestrator.customers.values() if c.health_score >= 70])
        at_risk_customers = len([c for c in self.orchestrator.customers.values() if c.churn_risk_score >= 7])
        
        report = {
            "report_metadata": {
                "generated_at": datetime.utcnow().isoformat(),
                "report_period": "Last 30 days",
                "total_customers": total_customers
            },
            "executive_summary": {
                "overall_health": "Good" if healthy_customers / total_customers >= 0.7 else "Needs Attention",
                "key_metrics": {
                    "churn_rate": f"{metrics['churn_rate'].current_value:.1f}%",
                    "retention_rate": f"{metrics['retention_rate'].current_value:.1f}%",
                    "nps_score": f"{metrics['nps_score'].current_value:.0f}",
                    "avg_health_score": f"{metrics['health_score'].current_value:.1f}"
                },
                "financial_impact": {
                    "total_mrr": f"${total_mrr:,.0f}",
                    "retention_value": f"${total_mrr * 0.95 * 12:,.0f}"  # Assuming 95% retention
                }
            },
            "detailed_metrics": {metric_id: asdict(metric) for metric_id, metric in metrics.items()},
            "cohort_analysis": [asdict(cohort) for cohort in cohort_analysis],
            "journey_funnel": [asdict(stage) for stage in journey_funnel],
            "predictive_insights": predictive_insights,
            "recommendations": [
                {
                    "category": "Immediate Actions",
                    "items": [
                        "Contact all high-churn-risk customers within 48 hours",
                        "Schedule expansion calls with top 10 healthy customers",
                        "Review and optimize onboarding process for at-risk customers"
                    ]
                },
                {
                    "category": "Strategic Initiatives", 
                    "items": [
                        "Implement automated health score monitoring",
                        "Develop predictive churn prevention system",
                        "Create customer success playbooks by segment"
                    ]
                }
            ]
        }
        
        return report

class CustomerSuccessDashboard:
    """Main customer success dashboard interface"""
    
    def __init__(self):
        self.analytics_engine = None
        self.orchestrator = None
        self.dashboard_config = self._initialize_dashboard_config()
    
    def initialize_with_orchestrator(self, orchestrator: CustomerSuccessOrchestrator):
        """Initialize dashboard with success orchestrator"""
        self.orchestrator = orchestrator
        self.analytics_engine = SuccessAnalyticsEngine(orchestrator)
    
    def _initialize_dashboard_config(self) -> Dict[str, Any]:
        """Initialize dashboard configuration"""
        return {
            "widget_layouts": {
                "executive_overview": {
                    "position": {"x": 0, "y": 0, "width": 12, "height": 4},
                    "priority": 1,
                    "refresh_interval": 300  # 5 minutes
                },
                "success_metrics": {
                    "position": {"x": 0, "y": 4, "width": 6, "height": 4},
                    "priority": 2,
                    "refresh_interval": 300
                },
                "churn_predictions": {
                    "position": {"x": 6, "y": 4, "width": 6, "height": 4},
                    "priority": 3,
                    "refresh_interval": 600  # 10 minutes
                },
                "customer_journey": {
                    "position": {"x": 0, "y": 8, "width": 8, "height": 4},
                    "priority": 4,
                    "refresh_interval": 1800  # 30 minutes
                },
                "expansion_opportunities": {
                    "position": {"x": 8, "y": 8, "width": 4, "height": 4},
                    "priority": 5,
                    "refresh_interval": 1800
                }
            },
            "thresholds": {
                "churn_warning": 7.0,
                "health_score_warning": 60.0,
                "engagement_warning": 40.0
            },
            "alerts": {
                "high_churn_risk": True,
                "health_score_drop": True,
                "nps_drop": True,
                "revenue_retention": True
            }
        }
    
    async def get_dashboard_data(self) -> Dict[str, Any]:
        """Get comprehensive dashboard data"""
        
        if not self.analytics_engine:
            raise ValueError("Dashboard not initialized. Call initialize_with_orchestrator() first.")
        
        dashboard_data = {
            "dashboard_metadata": {
                "last_updated": datetime.utcnow().isoformat(),
                "total_customers": len(self.orchestrator.customers),
                "dashboard_version": "2.0"
            }
        }
        
        # Get executive overview
        dashboard_data["executive_overview"] = await self._get_executive_overview()
        
        # Get key metrics
        dashboard_data["key_metrics"] = await self.analytics_engine.calculate_success_metrics()
        
        # Get real-time alerts
        dashboard_data["alerts"] = await self._get_real_time_alerts()
        
        # Get customer health distribution
        dashboard_data["customer_health_distribution"] = await self._get_health_distribution()
        
        # Get recent activities
        dashboard_data["recent_activities"] = await self._get_recent_activities()
        
        # Get actionable insights
        dashboard_data["actionable_insights"] = await self._get_actionable_insights()
        
        return dashboard_data
    
    async def _get_executive_overview(self) -> Dict[str, Any]:
        """Get executive overview data"""
        
        customers = list(self.orchestrator.customers.values())
        if not customers:
            return {}
        
        total_customers = len(customers)
        total_mrr = sum([c.mrr for c in customers])
        healthy_customers = len([c for c in customers if c.health_score >= 70])
        at_risk_customers = len([c for c in customers if c.churn_risk_score >= 7])
        
        return {
            "total_customers": total_customers,
            "total_monthly_revenue": total_mrr,
            "customer_health_score": {
                "healthy": healthy_customers,
                "at_risk": at_risk_customers,
                "total": total_customers,
                "percentage_healthy": (healthy_customers / total_customers) * 100 if total_customers > 0 else 0
            },
            "top_performing_segments": [
                {
                    "segment": "Enterprise",
                    "customer_count": len([c for c in customers if c.segment.value == "enterprise"]),
                    "avg_health_score": statistics.mean([c.health_score for c in customers if c.segment.value == "enterprise"]) or 0
                },
                {
                    "segment": "SMB",
                    "customer_count": len([c for c in customers if c.segment.value == "small_medium_business"]),
                    "avg_health_score": statistics.mean([c.health_score for c in customers if c.segment.value == "small_medium_business"]) or 0
                }
            ]
        }
    
    async def _get_real_time_alerts(self) -> List[Dict[str, Any]]:
        """Get real-time alerts for customer success"""
        
        alerts = []
        
        for customer in self.orchestrator.customers.values():
            # High churn risk alert
            if customer.churn_risk_score >= 8.0:
                alerts.append({
                    "id": f"churn_risk_{customer.customer_id}",
                    "type": "churn_risk",
                    "severity": "high",
                    "customer_id": customer.customer_id,
                    "customer_company": customer.company,
                    "message": f"High churn risk detected for {customer.company} (Score: {customer.churn_risk_score})",
                    "created_at": datetime.utcnow().isoformat(),
                    "action_required": True
                })
            
            # Health score drop alert
            if customer.health_score < 40:
                alerts.append({
                    "id": f"health_drop_{customer.customer_id}",
                    "type": "health_score_drop",
                    "severity": "critical",
                    "customer_id": customer.customer_id,
                    "customer_company": customer.company,
                    "message": f"Critical health score for {customer.company} (Score: {customer.health_score})",
                    "created_at": datetime.utcnow().isoformat(),
                    "action_required": True
                })
        
        return sorted(alerts, key=lambda x: x["severity"], reverse=True)
    
    async def _get_health_distribution(self) -> Dict[str, Any]:
        """Get customer health score distribution"""
        
        customers = list(self.orchestrator.customers.values())
        if not customers:
            return {}
        
        health_scores = [c.health_score for c in customers]
        
        return {
            "distribution": {
                "excellent": len([s for s in health_scores if s >= 80]),
                "good": len([s for s in health_scores if 60 <= s < 80]),
                "warning": len([s for s in health_scores if 40 <= s < 60]),
                "critical": len([s for s in health_scores if s < 40])
            },
            "average_health_score": statistics.mean(health_scores) if health_scores else 0,
            "trend": "improving"  # Simplified trend
        }
    
    async def _get_recent_activities(self) -> List[Dict[str, Any]]:
        """Get recent customer activities"""
        
        activities = []
        
        # Simulate recent activities (in production, would come from event logs)
        for customer in list(self.orchestrator.customers.values())[:5]:  # Top 5 customers
            activities.append({
                "id": f"activity_{customer.customer_id}",
                "customer_id": customer.customer_id,
                "customer_company": customer.company,
                "activity_type": "login",
                "description": f"Customer logged in {customer.last_login_days_ago} days ago",
                "timestamp": (datetime.utcnow() - timedelta(days=customer.last_login_days_ago)).isoformat(),
                "importance": "high" if customer.health_score < 60 else "normal"
            })
        
        return activities[:10]  # Return top 10 most recent
    
    async def _get_actionable_insights(self) -> Dict[str, Any]:
        """Get actionable insights and recommendations"""
        
        return {
            "immediate_actions": [
                {
                    "action": "Contact high-churn-risk customers",
                    "count": len([c for c in self.orchestrator.customers.values() if c.churn_risk_score >= 7]),
                    "priority": "high",
                    "estimated_impact": "Prevent €25K monthly churn"
                },
                {
                    "action": "Schedule expansion calls",
                    "count": len([c for c in self.orchestrator.customers.values() if c.engagement_score >= 80]),
                    "priority": "medium",
                    "estimated_impact": "Generate €15K additional MRR"
                }
            ],
            "trends": {
                "health_trending_up": True,
                "engagement_improving": True,
                "churn_rate_stable": True
            },
            "recommendations": [
                "Implement proactive success management for enterprise customers",
                "Optimize onboarding flow for SMB segment",
                "Create engagement campaigns for low-activity users"
            ]
        }

# Export main classes
__all__ = [
    'SuccessAnalyticsEngine',
    'CustomerSuccessDashboard',
    'SuccessMetric',
    'CohortAnalysis',
    'CustomerJourneyStage',
    'MetricType',
    'Timeframe'
]