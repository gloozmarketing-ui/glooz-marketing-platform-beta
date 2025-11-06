"""
Internationalization API Endpoints
RESTful API endpoints for global internationalization and localization
"""

from fastapi import FastAPI, HTTPException, Depends, Query
from fastapi.responses import JSONResponse
from pydantic import BaseModel, Field
from typing import Dict, List, Optional, Any
import asyncio
import logging
from datetime import datetime

from .global_engine import (
    InternationalizationEngine, RegionalDeploymentManager,
    MarketConfig, LanguageCode, CurrencyCode, RegionType, ComplianceLevel
)
from .cultural_adapter import (
    CulturalAdaptationEngine, CulturalContentManager,
    CulturalContent, CulturalGuideline, ContentType, AdaptationStrategy
)

logger = logging.getLogger(__name__)

# Pydantic Models for API
class MarketConfigResponse(BaseModel):
    country_code: str
    region_type: str
    primary_language: str
    currency: str
    compliance_level: str
    timezone: str
    tax_rate: float
    supported_payment_methods: List[str]
    cultural_preferences: Dict[str, Any]
    market_features: List[str]

class CulturalContentRequest(BaseModel):
    content: str = Field(..., description="Content to adapt")
    content_type: ContentType
    target_market: str = Field(..., description="Target market code (e.g., DE, US, JP)")
    source_market: str = Field(default="US", description="Source market code")

class CulturalContentResponse(BaseModel):
    content_id: str
    original_content: str
    adapted_content: str
    target_market: str
    adaptation_strategy: str
    cultural_context: Dict[str, Any]
    adaptation_notes: List[str]
    confidence_score: float

class CurrencyConversionRequest(BaseModel):
    amount: float = Field(..., description="Amount to convert")
    from_currency: CurrencyCode
    to_currency: CurrencyCode

class CurrencyConversionResponse(BaseModel):
    original_amount: float
    converted_amount: float
    from_currency: str
    to_currency: str
    exchange_rate: float
    formatted_amount: str

class ComplianceCheckRequest(BaseModel):
    market: str = Field(..., description="Market code")
    requirement: str = Field(..., description="Compliance requirement to check")

class ComplianceCheckResponse(BaseModel):
    market: str
    requirement: str
    compliant: bool
    details: Dict[str, Any]

class MarketValidationRequest(BaseModel):
    market: str = Field(..., description="Market code")
    data: Dict[str, Any] = Field(..., description="Data to validate")

class MarketValidationResponse(BaseModel):
    market: str
    valid: bool
    errors: List[str]
    warnings: List[str]
    required_fields: List[str]
    market_restrictions: List[str]

# Initialize FastAPI app
app = FastAPI(
    title="GLOOZ Internationalization API",
    description="Enterprise-grade Global Internationalization & Localization Platform",
    version="2.0.0"
)

# Global instances
intl_engine: Optional[InternationalizationEngine] = None
cultural_engine: Optional[CulturalAdaptationEngine] = None
deployment_manager: Optional[RegionalDeploymentManager] = None
content_manager: Optional[CulturalContentManager] = None

@app.on_event("startup")
async def startup_event():
    """Initialize internationalization engine on startup"""
    global intl_engine, cultural_engine, deployment_manager, content_manager
    
    intl_engine = InternationalizationEngine()
    cultural_engine = CulturalAdaptationEngine(intl_engine)
    deployment_manager = RegionalDeploymentManager()
    content_manager = CulturalContentManager(cultural_engine)
    
    logger.info("Internationalization Platform initialized successfully")

# Health Check
@app.get("/api/v1/internationalization/health")
async def health_check():
    """Health check endpoint for internationalization platform"""
    return {
        "status": "healthy",
        "service": "internationalization",
        "version": "2.0.0",
        "timestamp": datetime.utcnow().isoformat(),
        "supported_markets": len(intl_engine.markets) if intl_engine else 0,
        "supported_languages": len(LanguageCode) if LanguageCode else 0,
        "features": {
            "cultural_adaptation": True,
            "currency_conversion": True,
            "compliance_checking": True,
            "market_validation": True,
            "regional_deployment": True
        }
    }

# Market Management Endpoints
@app.get("/api/v1/markets", response_model=List[Dict[str, Any]])
async def get_supported_markets():
    """Get list of all supported markets"""
    try:
        markets = await intl_engine.get_supported_markets()
        return markets
    except Exception as e:
        logger.error(f"Error getting supported markets: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Failed to get markets: {str(e)}")

@app.get("/api/v1/markets/{market_code}", response_model=MarketConfigResponse)
async def get_market_config(market_code: str):
    """Get configuration for specific market"""
    try:
        market_config = await intl_engine.get_market_config(market_code)
        if not market_config:
            raise HTTPException(status_code=404, detail=f"Market {market_code} not supported")
        
        return MarketConfigResponse(
            country_code=market_config.country_code,
            region_type=market_config.region_type.value,
            primary_language=market_config.primary_language.value,
            currency=market_config.currency.value,
            compliance_level=market_config.compliance_level.name,
            timezone=market_config.timezone,
            tax_rate=market_config.tax_rate,
            supported_payment_methods=market_config.supported_payment_methods,
            cultural_preferences=market_config.cultural_preferences,
            market_features=market_config.market_features
        )
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error getting market config for {market_code}: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Failed to get market config: {str(e)}")

# Cultural Adaptation Endpoints
@app.post("/api/v1/cultural/adapt", response_model=CulturalContentResponse)
async def adapt_content_culturally(request: CulturalContentRequest):
    """Adapt content to target market culture"""
    try:
        adapted_content = await cultural_engine.adapt_content_to_culture(
            content=request.content,
            content_type=request.content_type,
            target_market=request.target_market,
            source_market=request.source_market
        )
        
        return CulturalContentResponse(
            content_id=adapted_content.content_id,
            original_content=adapted_content.original_content,
            adapted_content=adapted_content.adapted_content,
            target_market=adapted_content.target_market,
            adaptation_strategy=adapted_content.adaptation_strategy.value,
            cultural_context=adapted_content.cultural_context,
            adaptation_notes=adapted_content.adaptation_notes,
            confidence_score=adapted_content.confidence_score
        )
        
    except Exception as e:
        logger.error(f"Error adapting content: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Failed to adapt content: {str(e)}")

@app.post("/api/v1/cultural/queue")
async def queue_content_adaptation(
    content: str = Query(..., description="Content to adapt"),
    content_type: ContentType = Query(..., description="Type of content"),
    target_markets: str = Query(..., description="Comma-separated target market codes"),
    source_market: str = Query("US", description="Source market code")
):
    """Queue content for cultural adaptation across multiple markets"""
    try:
        markets_list = [market.strip().upper() for market in target_markets.split(",")]
        
        queue_id = await content_manager.queue_content_adaptation(
            content=content,
            content_type=content_type,
            target_markets=markets_list,
            source_market=source_market
        )
        
        return {
            "queue_id": queue_id,
            "message": "Content queued for adaptation",
            "target_markets": markets_list,
            "status": "queued"
        }
        
    except Exception as e:
        logger.error(f"Error queuing content adaptation: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Failed to queue content: {str(e)}")

@app.get("/api/v1/cultural/queue/{queue_id}/status")
async def get_adaptation_status(queue_id: str):
    """Get status of queued content adaptation"""
    status = content_manager.processing_status.get(queue_id, "not_found")
    
    return {
        "queue_id": queue_id,
        "status": status,
        "message": f"Adaptation is {status}" if status != "not_found" else "Queue ID not found"
    }

@app.post("/api/v1/cultural/process-queue")
async def process_adaptation_queue():
    """Process all queued content adaptations"""
    try:
        results = await content_manager.process_adaptation_queue()
        return results
    except Exception as e:
        logger.error(f"Error processing adaptation queue: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Failed to process queue: {str(e)}")

@app.get("/api/v1/cultural/guidelines/{market}", response_model=Dict[str, Any])
async def get_cultural_guidelines(market: str):
    """Get cultural guidelines for specific market"""
    try:
        guidelines = await cultural_engine.get_cultural_guidelines(market)
        if not guidelines:
            raise HTTPException(status_code=404, detail=f"No guidelines available for market {market}")
        
        # Convert enum values to strings for JSON serialization
        guidelines_dict = {
            "market_code": guidelines.market_code,
            "communication_style": guidelines.communication_style.value,
            "formality_level": guidelines.formality_level,
            "date_format": guidelines.date_format.value,
            "number_format": guidelines.number_format.value,
            "greeting_patterns": guidelines.greeting_patterns,
            "business_etiquette": guidelines.business_etiquette,
            "color_associations": guidelines.color_associations,
            "number_associations": guidelines.number_associations,
            "time_preferences": guidelines.time_preferences,
            "decision_making_style": guidelines.decision_making_style,
            "hierarchy_sensitivity": guidelines.hierarchy_sensitivity,
            "personal_space": guidelines.personal_space,
            "communication_pace": guidelines.communication_pace
        }
        
        return guidelines_dict
        
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error getting cultural guidelines for {market}: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Failed to get guidelines: {str(e)}")

@app.get("/api/v1/cultural/report/{market}")
async def generate_cultural_report(market: str):
    """Generate comprehensive cultural adaptation report for market"""
    try:
        report = await cultural_engine.generate_cultural_report(market)
        return report
    except Exception as e:
        logger.error(f"Error generating cultural report for {market}: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Failed to generate report: {str(e)}")

# Currency and Localization Endpoints
@app.post("/api/v1/currency/convert", response_model=CurrencyConversionResponse)
async def convert_currency(request: CurrencyConversionRequest):
    """Convert amount between currencies"""
    try:
        converted_amount = await intl_engine.convert_currency(
            amount=request.amount,
            from_currency=request.from_currency,
            to_currency=request.to_currency
        )
        
        formatted_amount = await intl_engine.format_currency(
            amount=converted_amount,
            currency=request.to_currency,
            language=LanguageCode.EN  # Default to English formatting
        )
        
        # Get exchange rate
        exchange_key = f"{request.from_currency.value}_{request.to_currency.value}"
        exchange_rate = 1.0
        if exchange_key in intl_engine.exchange_rates:
            exchange_rate = float(intl_engine.exchange_rates[exchange_key].exchange_rate)
        
        return CurrencyConversionResponse(
            original_amount=request.amount,
            converted_amount=converted_amount,
            from_currency=request.from_currency.value,
            to_currency=request.to_currency.value,
            exchange_rate=exchange_rate,
            formatted_amount=formatted_amount
        )
        
    except Exception as e:
        logger.error(f"Error converting currency: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Failed to convert currency: {str(e)}")

@app.get("/api/v1/localization/content/{key}")
async def get_localized_content(
    key: str,
    language: LanguageCode = Query(..., description="Target language"),
    market: str = Query(..., description="Target market")
):
    """Get localized content for specific key, language, and market"""
    try:
        content = await intl_engine.get_localized_content(
            content_key=key,
            language=language,
            market=market
        )
        
        return {
            "key": key,
            "content": content,
            "language": language.value,
            "market": market
        }
        
    except Exception as e:
        logger.error(f"Error getting localized content: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Failed to get content: {str(e)}")

@app.get("/api/v1/localization/datetime/{market}")
async def get_localized_datetime(
    market: str,
    datetime_str: Optional[str] = Query(None, description="ISO datetime string, defaults to now")
):
    """Get localized datetime information for market"""
    try:
        if datetime_str:
            dt = datetime.fromisoformat(datetime_str.replace('Z', '+00:00'))
        else:
            dt = datetime.utcnow()
        
        localized_info = await intl_engine.get_localized_datetime(dt, market)
        return localized_info
        
    except Exception as e:
        logger.error(f"Error getting localized datetime: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Failed to get datetime: {str(e)}")

# Compliance and Validation Endpoints
@app.post("/api/v1/compliance/check", response_model=ComplianceCheckResponse)
async def check_compliance_requirement(request: ComplianceCheckRequest):
    """Check if market meets specific compliance requirement"""
    try:
        compliant = await intl_engine.check_compliance_requirement(
            market=request.market,
            requirement=request.requirement
        )
        
        compliance_details = await intl_engine.get_regional_compliance(request.market)
        
        return ComplianceCheckResponse(
            market=request.market,
            requirement=request.requirement,
            compliant=compliant,
            details={
                "compliance_level": compliance_details.data_protection_law if compliance_details else None,
                "required_consents": compliance_details.required_consent_types if compliance_details else [],
                "user_rights": compliance_details.user_rights if compliance_details else []
            }
        )
        
    except Exception as e:
        logger.error(f"Error checking compliance: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Failed to check compliance: {str(e)}")

@app.post("/api/v1/validation/market", response_model=MarketValidationResponse)
async def validate_market_entry(request: MarketValidationRequest):
    """Validate data against market-specific requirements"""
    try:
        validation_result = await intl_engine.validate_market_entry(
            market=request.market,
            data=request.data
        )
        
        return MarketValidationResponse(
            market=request.market,
            valid=validation_result["valid"],
            errors=validation_result["errors"],
            warnings=validation_result["warnings"],
            required_fields=validation_result["required_fields"],
            market_restrictions=validation_result["market_restrictions"]
        )
        
    except Exception as e:
        logger.error(f"Error validating market entry: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Failed to validate: {str(e)}")

# Regional Deployment Endpoints
@app.get("/api/v1/deployment/endpoint/{market}/{service_type}")
async def get_regional_endpoint(market: str, service_type: str):
    """Get regional endpoint for specific service"""
    try:
        endpoint = await deployment_manager.get_regional_endpoint(market, service_type)
        return {
            "market": market,
            "service_type": service_type,
            "endpoint": endpoint,
            "region": "regional" if market in ["DE", "FR", "JP"] else "global"
        }
    except Exception as e:
        logger.error(f"Error getting regional endpoint: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Failed to get endpoint: {str(e)}")

@app.get("/api/v1/deployment/performance/{market}")
async def get_regional_performance(market: str):
    """Get performance metrics for specific region"""
    try:
        metrics = await deployment_manager.get_regional_performance_metrics(market)
        return metrics
    except Exception as e:
        logger.error(f"Error getting regional performance: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Failed to get metrics: {str(e)}")

# Feature Availability Endpoints
@app.get("/api/v1/features/{market}")
async def get_market_features(market: str):
    """Get features available in specific market"""
    try:
        features = await intl_engine.get_market_specific_features(market)
        return {
            "market": market,
            "available_features": features,
            "feature_count": len(features)
        }
    except Exception as e:
        logger.error(f"Error getting market features: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Failed to get features: {str(e)}")

# Analytics and Reporting Endpoints
@app.get("/api/v1/analytics/market-penetration")
async def get_market_penetration_analytics():
    """Get global market penetration analytics"""
    try:
        # Simulated analytics data
        analytics = {
            "total_supported_markets": len(intl_engine.markets),
            "regional_distribution": {
                "europe": len([m for m in intl_engine.markets.values() if m.region_type == RegionType.EUROPE]),
                "north_america": len([m for m in intl_engine.markets.values() if m.region_type == RegionType.NORTH_AMERICA]),
                "asia_pacific": len([m for m in intl_engine.markets.values() if m.region_type == RegionType.ASIA_PACIFIC])
            },
            "language_coverage": {
                "total_languages": len(set(m.primary_language for m in intl_engine.markets.values())),
                "primary_languages": list(set(m.primary_language.value for m in intl_engine.markets.values()))
            },
            "compliance_coverage": {
                "gdpr_compliant": len([m for m in intl_engine.markets.values() if m.compliance_level in [ComplianceLevel.ADVANCED, ComplianceLevel.STANDARD]]),
                "ccpa_compliant": len([m for m in intl_engine.markets.values() if "CCPA" in str(m.legal_requirements)]),
                "total_advanced_markets": len([m for m in intl_engine.markets.values() if m.compliance_level == ComplianceLevel.ADVANCED])
            },
            "currency_coverage": {
                "total_currencies": len(set(m.currency for m in intl_engine.markets.values())),
                "supported_currencies": list(set(m.currency.value for m in intl_engine.markets.values()))
            }
        }
        
        return analytics
    except Exception as e:
        logger.error(f"Error getting market penetration analytics: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Failed to get analytics: {str(e)}")

@app.get("/api/v1/analytics/cultural-adaptation")
async def get_cultural_adaptation_analytics():
    """Get cultural adaptation analytics"""
    try:
        analytics = {
            "total_adaptations": len(cultural_engine.adapted_content),
            "adaptation_strategies": {
                strategy.value: len([c for c in cultural_engine.adapted_content.values() if c.adaptation_strategy == strategy])
                for strategy in AdaptationStrategy
            },
            "confidence_distribution": {
                "high_confidence": len([c for c in cultural_engine.adapted_content.values() if c.confidence_score >= 0.8]),
                "medium_confidence": len([c for c in cultural_engine.adapted_content.values() if 0.6 <= c.confidence_score < 0.8]),
                "low_confidence": len([c for c in cultural_engine.adapted_content.values() if c.confidence_score < 0.6])
            },
            "market_coverage": {
                market: len([c for c in cultural_engine.adapted_content.values() if c.target_market == market])
                for market in cultural_engine.cultural_guidelines.keys()
            }
        }
        
        return analytics
    except Exception as e:
        logger.error(f"Error getting cultural adaptation analytics: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Failed to get analytics: {str(e)}")

# Bulk Operations Endpoints
@app.post("/api/v1/bulk/validate-markets")
async def bulk_validate_markets(markets: List[str]):
    """Validate multiple markets at once"""
    try:
        validation_results = []
        
        for market in markets:
            try:
                market_config = await intl_engine.get_market_config(market)
                if market_config:
                    validation_results.append({
                        "market": market,
                        "valid": True,
                        "primary_language": market_config.primary_language.value,
                        "currency": market_config.currency.value,
                        "compliance_level": market_config.compliance_level.name
                    })
                else:
                    validation_results.append({
                        "market": market,
                        "valid": False,
                        "error": "Market not supported"
                    })
            except Exception as e:
                validation_results.append({
                    "market": market,
                    "valid": False,
                    "error": str(e)
                })
        
        return {
            "total_markets": len(markets),
            "valid_markets": len([r for r in validation_results if r["valid"]]),
            "invalid_markets": len([r for r in validation_results if not r["valid"]]),
            "results": validation_results
        }
        
    except Exception as e:
        logger.error(f"Error in bulk market validation: {str(e)}")
        raise HTTPException(status_code=500, detail=f"Failed to validate markets: {str(e)}")

# Export main components
__all__ = [
    'app',
    'InternationalizationEngine',
    'CulturalAdaptationEngine',
    'RegionalDeploymentManager',
    'CulturalContentManager'
]