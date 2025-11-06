"""
GLOOZ Marketing Platform - Mock Data Functions
Kritische API-Mock-Daten-Funktionen für Backend-Start
"""

import time
import random
from datetime import datetime, timedelta
from typing import List, Dict, Any
from dataclasses import dataclass

# Mock campaign data
MOCK_CAMPAIGNS = [
    {
        "id": 1,
        "title": "Q4 Product Launch Campaign",
        "description": "Comprehensive marketing campaign for new product line launch",
        "status": "active",
        "owner": {
            "id": 1,
            "name": "Max Mustermann",
            "email": "max@glooz.com"
        },
        "budget": 50000,
        "spent": 12500,
        "impressions": 125000,
        "clicks": 3500,
        "conversions": 245,
        "ctr": 2.8,
        "conversion_rate": 7.0,
        "created_at": "2024-10-01T00:00:00Z",
        "updated_at": "2024-11-02T17:26:35Z"
    },
    {
        "id": 2,
        "title": "Holiday Season Campaign",
        "description": "Seasonal marketing campaign for holiday promotions",
        "status": "draft",
        "owner": {
            "id": 2,
            "name": "Anna Schmidt",
            "email": "anna@glooz.com"
        },
        "budget": 75000,
        "spent": 0,
        "impressions": 0,
        "clicks": 0,
        "conversions": 0,
        "ctr": 0,
        "conversion_rate": 0,
        "created_at": "2024-11-01T00:00:00Z",
        "updated_at": "2024-11-02T17:26:35Z"
    },
    {
        "id": 3,
        "title": "Brand Awareness Campaign",
        "description": "Long-term brand awareness and engagement campaign",
        "status": "completed",
        "owner": {
            "id": 1,
            "name": "Max Mustermann",
            "email": "max@glooz.com"
        },
        "budget": 100000,
        "spent": 98500,
        "impressions": 850000,
        "clicks": 24000,
        "conversions": 1200,
        "ctr": 2.82,
        "conversion_rate": 5.0,
        "created_at": "2024-08-01T00:00:00Z",
        "updated_at": "2024-10-31T23:59:59Z"
    }
]

# Mock AI assets data
MOCK_AI_ASSETS = [
    {
        "id": 1,
        "title": "Product Hero Image",
        "type": "image",
        "status": "completed",
        "campaign_id": 1,
        "file_size": 2457600,
        "dimensions": "1920x1080",
        "format": "png",
        "generated_by": "AI Creator v2.1",
        "created_at": "2024-11-02T10:30:00Z",
        "url": "https://cdn.glooz.com/assets/hero-image-1.png"
    },
    {
        "id": 2,
        "title": "Promotional Video",
        "type": "video",
        "status": "processing",
        "campaign_id": 1,
        "file_size": 51200000,
        "duration": "00:00:30",
        "format": "mp4",
        "generated_by": "AI Creator v2.1",
        "created_at": "2024-11-02T12:15:00Z",
        "estimated_completion": "2024-11-02T13:15:00Z"
    },
    {
        "id": 3,
        "title": "Social Media Post",
        "type": "image",
        "status": "completed",
        "campaign_id": 2,
        "file_size": 890000,
        "dimensions": "1080x1080",
        "format": "jpg",
        "generated_by": "AI Creator v2.0",
        "created_at": "2024-11-01T14:20:00Z",
        "url": "https://cdn.glooz.com/assets/social-post-3.jpg"
    }
]

# Mock analytics data
MOCK_ANALYTICS = {
    "overview": {
        "total_campaigns": 3,
        "active_campaigns": 1,
        "total_budget": 225000,
        "total_spent": 111000,
        "total_impressions": 975000,
        "total_clicks": 27500,
        "total_conversions": 1445,
        "avg_ctr": 2.8,
        "avg_conversion_rate": 5.3
    },
    "performance": {
        "campaigns": [
            {
                "campaign_id": 1,
                "name": "Q4 Product Launch Campaign",
                "impressions": 125000,
                "clicks": 3500,
                "conversions": 245,
                "ctr": 2.8,
                "conversion_rate": 7.0,
                "cost": 12500,
                "cpa": 51.02,
                "roas": 4.2
            },
            {
                "campaign_id": 3,
                "name": "Brand Awareness Campaign",
                "impressions": 850000,
                "clicks": 24000,
                "conversions": 1200,
                "ctr": 2.82,
                "conversion_rate": 5.0,
                "cost": 98500,
                "cpa": 82.08,
                "roas": 3.1
            }
        ]
    },
    "charts": {
        "daily_performance": [
            {"date": "2024-10-26", "impressions": 8500, "clicks": 238, "conversions": 17},
            {"date": "2024-10-27", "impressions": 9200, "clicks": 258, "conversions": 18},
            {"date": "2024-10-28", "impressions": 7800, "clicks": 218, "conversions": 15},
            {"date": "2024-10-29", "impressions": 10500, "clicks": 294, "conversions": 21},
            {"date": "2024-10-30", "impressions": 11200, "clicks": 314, "conversions": 22},
            {"date": "2024-10-31", "impressions": 9800, "clicks": 274, "conversions": 19},
            {"date": "2024-11-01", "impressions": 8600, "clicks": 241, "conversions": 17},
            {"date": "2024-11-02", "impressions": 5200, "clicks": 146, "conversions": 10}
        ]
    },
    "top_converting_campaigns": [
        {"campaign": "Q4 Product Launch", "conversions": 245, "rate": 7.0},
        {"campaign": "Brand Awareness", "conversions": 1200, "rate": 5.0}
    ],
    "recent_activity": [
        {"timestamp": "2024-11-02T17:20:00Z", "action": "Campaign Created", "details": "Q4 Product Launch Campaign"},
        {"timestamp": "2024-11-02T17:15:00Z", "action": "Asset Generated", "details": "Product Hero Image"},
        {"timestamp": "2024-11-02T17:10:00Z", "action": "Campaign Published", "details": "Q4 Product Launch Campaign"}
    ]
}

def get_campaigns_data() -> List[Dict[str, Any]]:
    """
    Mock function to return campaign data
    Simulates database query with realistic delay
    """
    import time
    import random
    
    # Simulate database query time
    time.sleep(random.uniform(0.01, 0.05))
    
    return MOCK_CAMPAIGNS.copy()

def get_analytics_data() -> Dict[str, Any]:
    """
    Mock function to return analytics data
    Simulates complex analytics processing
    """
    import time
    import random
    
    # Simulate analytics processing time
    time.sleep(random.uniform(0.02, 0.08))
    
    return MOCK_ANALYTICS.copy()

def get_ai_assets_data() -> List[Dict[str, Any]]:
    """
    Mock function to return AI assets data
    Simulates file system/database query
    """
    import time
    import random
    
    # Simulate file query time
    time.sleep(random.uniform(0.01, 0.03))
    
    return MOCK_AI_ASSETS.copy()

def health_check() -> Dict[str, Any]:
    """
    Mock health check function
    Checks system components and returns status
    """
    import psutil
    import random
    
    # Simulate health check
    time.sleep(0.01)
    
    return {
        "database": "connected",
        "redis": "connected",
        "ai_service": "available",
        "storage": "available",
        "cpu_usage": round(psutil.cpu_percent(), 1),
        "memory_usage": round(psutil.virtual_memory().percent, 1),
        "disk_usage": round(psutil.disk_usage('/').percent, 1),
        "active_connections": random.randint(5, 25)
    }

# Export functions for easy importing
__all__ = [
    'get_campaigns_data',
    'get_analytics_data', 
    'get_ai_assets_data',
    'health_check'
]