"""
Analytics Module - Campaign Analytics Engine
Enterprise-grade analytics system for campaign performance tracking and optimization
"""

from .models import (
    Campaign,
    CampaignMetric, 
    KPI,
    AnalyticsReport,
    PerformanceMetrics,
    CohortAnalysis,
    AttributionData,
    TimeSeries
)

from .campaign_engine import (
    CampaignAnalyticsEngine,
    AnalyticsProcessor,
    ReportGenerator,
    KPICalculator,
    PerformanceTracker,
    CampaignAnalyzer,
    CohortAnalyzer,
    AttributionModeler,
    AnalyticsError,
    InsufficientDataError,
    KPIError
)

__all__ = [
    # Models
    'Campaign',
    'CampaignMetric',
    'KPI', 
    'AnalyticsReport',
    'PerformanceMetrics',
    'CohortAnalysis',
    'AttributionData',
    'TimeSeries',
    
    # Engine
    'CampaignAnalyticsEngine',
    'AnalyticsProcessor',
    'ReportGenerator',
    'KPICalculator',
    'PerformanceTracker',
    'CampaignAnalyzer',
    'CohortAnalyzer',
    'AttributionModeler',
    
    # Exceptions
    'AnalyticsError',
    'InsufficientDataError', 
    'KPIError'
]