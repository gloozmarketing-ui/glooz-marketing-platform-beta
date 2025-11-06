"""
Analytics Models - Campaign Analytics Data Models
Enterprise-grade data models for campaign analytics system
"""

import asyncio
import uuid
from typing import Dict, List, Any, Optional, Union
from datetime import datetime, timedelta
from dataclasses import dataclass, field, asdict
from enum import Enum
import logging

# Logging Configuration
logger = logging.getLogger(__name__)

class CampaignStatus(Enum):
    """Campaign status enumeration"""
    DRAFT = "draft"
    ACTIVE = "active"
    PAUSED = "paused"
    COMPLETED = "completed"
    CANCELLED = "cancelled"

class CampaignChannel(Enum):
    """Marketing channel enumeration"""
    GOOGLE_ADS = "google_ads"
    FACEBOOK_ADS = "facebook_ads"
    LINKEDIN_ADS = "linkedin_ads"
    TWITTER_ADS = "twitter_ads"
    EMAIL = "email"
    SEO = "seo"
    CONTENT = "content"
    INFLUENCER = "influencer"

class KPIType(Enum):
    """KPI type enumeration"""
    REVENUE = "revenue"
    COST = "cost"
    ROI = "roi"
    CTR = "ctr"
    CONVERSION_RATE = "conversion_rate"
    CPA = "cpa"
    CPC = "cpc"
    ROAS = "roas"
    LTV = "ltv"
    CAC = "cac"

@dataclass
class Campaign:
    """Campaign data model"""
    id: str
    name: str
    description: Optional[str] = None
    industry: str = "general"
    goal: str = "awareness"
    budget: float = 0.0
    spent: float = 0.0
    start_date: datetime = field(default_factory=datetime.utcnow)
    end_date: Optional[datetime] = None
    status: CampaignStatus = CampaignStatus.DRAFT
    channels: List[CampaignChannel] = field(default_factory=list)
    target_audience: Dict[str, Any] = field(default_factory=dict)
    created_at: datetime = field(default_factory=datetime.utcnow)
    updated_at: datetime = field(default_factory=datetime.utcnow)
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary"""
        return asdict(self)
    
    @classmethod
    def from_dict(cls, data: Dict[str, Any]) -> 'Campaign':
        """Create from dictionary"""
        return cls(**data)

@dataclass
class CampaignMetric:
    """Campaign performance metric"""
    id: str
    campaign_id: str
    timestamp: datetime
    impressions: int = 0
    clicks: int = 0
    conversions: int = 0
    cost: float = 0.0
    revenue: float = 0.0
    device: str = "desktop"
    location: str = "unknown"
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary"""
        return asdict(self)

@dataclass
class KPI:
    """Key Performance Indicator"""
    id: str
    name: str
    type: KPIType
    value: float
    target: Optional[float] = None
    unit: str = ""
    calculated_at: datetime = field(default_factory=datetime.utcnow)
    campaign_id: Optional[str] = None
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary"""
        return asdict(self)

@dataclass
class PerformanceMetrics:
    """Campaign performance metrics"""
    campaign_id: str
    impressions: int = 0
    clicks: int = 0
    conversions: int = 0
    cost: float = 0.0
    revenue: float = 0.0
    ctr: float = 0.0
    conversion_rate: float = 0.0
    cpa: float = 0.0
    roi: float = 0.0
    roas: float = 0.0
    calculated_at: datetime = field(default_factory=datetime.utcnow)
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary"""
        return asdict(self)

@dataclass
class CohortAnalysis:
    """Cohort analysis data"""
    cohort_id: str
    cohort_date: datetime
    user_ids: List[str] = field(default_factory=list)
    retention_rates: Dict[int, float] = field(default_factory=dict)
    revenue_per_user: Dict[int, float] = field(default_factory=dict)
    lifetime_value: float = 0.0
    churn_rate: float = 0.0
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary"""
        return asdict(self)

@dataclass
class AttributionData:
    """Attribution modeling data"""
    conversion_id: str
    touchpoints: List[Dict[str, Any]] = field(default_factory=list)
    conversion_value: float = 0.0
    attribution_model: str = "last_click"
    attributed_revenue: float = 0.0
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary"""
        return asdict(self)

@dataclass
class TimeSeries:
    """Time series data point"""
    timestamp: datetime
    value: float
    metric_type: str
    campaign_id: Optional[str] = None
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary"""
        return asdict(self)

@dataclass
class AnalyticsReport:
    """Analytics report"""
    id: str
    name: str
    campaign_id: str
    report_type: str
    start_date: datetime
    end_date: datetime
    data: Dict[str, Any] = field(default_factory=dict)
    kpis: List[KPI] = field(default_factory=list)
    performance_metrics: Optional[PerformanceMetrics] = None
    cohort_analysis: Optional[CohortAnalysis] = None
    created_at: datetime = field(default_factory=datetime.utcnow)
    
    def to_dict(self) -> Dict[str, Any]:
        """Convert to dictionary"""
        return asdict(self)

# Exception classes
class AnalyticsError(Exception):
    """Base analytics exception"""
    pass

class InsufficientDataError(AnalyticsError):
    """Raised when there's insufficient data for analysis"""
    pass

class KPIError(AnalyticsError):
    """Raised when KPI calculation fails"""
    pass