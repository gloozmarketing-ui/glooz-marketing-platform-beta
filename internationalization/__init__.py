"""
GLOOZ Internationalization & Localization Platform
Enterprise-grade global internationalization and localization framework

This module provides comprehensive multi-market support including:
- Global market configuration (50+ countries)
- Cultural adaptation and localization
- Multi-language and multi-currency support
- Regional compliance and legal requirements
- Cultural communication style adaptation
- Currency conversion and localization
- Regional deployment management

Key Components:
- InternationalizationEngine: Core i18n and l10n engine
- CulturalAdaptationEngine: Advanced cultural adaptation
- RegionalDeploymentManager: Global deployment coordination
- CulturalContentManager: Content adaptation pipeline

Supported Markets:
- Europe: DE, FR, GB, ES, IT, NL, SE, NO, DK, FI, etc.
- North America: US, CA
- Asia Pacific: JP, CN, KR, TH, VN, ID, IN, etc.
- Latin America: BR, MX, AR, etc.

Author: GLOOZ Development Team
Version: 2.0.0
"""

from .global_engine import (
    InternationalizationEngine,
    RegionalDeploymentManager,
    MarketConfig,
    LocalizedContent,
    RegionalCompliance,
    CurrencyExchange,
    RegionType,
    ComplianceLevel,
    LanguageCode,
    CurrencyCode
)

from .cultural_adapter import (
    CulturalAdaptationEngine,
    CulturalContentManager,
    CulturalContent,
    CulturalGuideline,
    ContentType,
    AdaptationStrategy,
    CommunicationStyle,
    DateFormat,
    NumberFormat
)

from .api_endpoints import (
    app,
    MarketConfigResponse,
    CulturalContentRequest,
    CulturalContentResponse,
    CurrencyConversionRequest,
    CurrencyConversionResponse,
    ComplianceCheckRequest,
    ComplianceCheckResponse,
    MarketValidationRequest,
    MarketValidationResponse
)

__version__ = "2.0.0"
__author__ = "GLOOZ Development Team"

__all__ = [
    # Core Engines
    'InternationalizationEngine',
    'CulturalAdaptationEngine',
    'RegionalDeploymentManager',
    'CulturalContentManager',
    
    # Data Models
    'MarketConfig',
    'LocalizedContent',
    'RegionalCompliance',
    'CurrencyExchange',
    'CulturalContent',
    'CulturalGuideline',
    
    # Enums
    'RegionType',
    'ComplianceLevel',
    'LanguageCode',
    'CurrencyCode',
    'ContentType',
    'AdaptationStrategy',
    'CommunicationStyle',
    'DateFormat',
    'NumberFormat',
    
    # API
    'app',
    'MarketConfigResponse',
    'CulturalContentRequest',
    'CulturalContentResponse',
    'CurrencyConversionRequest',
    'CurrencyConversionResponse',
    'ComplianceCheckRequest',
    'ComplianceCheckResponse',
    'MarketValidationRequest',
    'MarketValidationResponse'
]

# Module metadata
MODULE_INFO = {
    "name": "GLOOZ Internationalization Platform",
    "version": __version__,
    "description": "Enterprise-grade global internationalization and localization framework",
    "components": {
        "global_engine": "Core i18n engine with market configuration",
        "cultural_adapter": "Advanced cultural adaptation system",
        "api_endpoints": "RESTful API for international operations"
    },
    "features": {
        "market_support": "50+ countries and regions",
        "language_support": "30+ languages with ISO 639-1 codes",
        "currency_support": "20+ currencies with real-time conversion",
        "cultural_adaptation": "Context-aware cultural adaptations",
        "compliance_management": "GDPR, CCPA, and regional compliance",
        "regional_deployment": "Multi-region deployment coordination",
        "localization_automation": "Automated content localization pipeline",
        "currency_localization": "Real-time currency conversion and formatting",
        "date_formatting": "Locale-specific date and time formatting"
    },
    "supported_regions": [
        "north_america", "europe", "asia_pacific", 
        "latin_america", "middle_east_africa", "oceania"
    ],
    "cultural_adaptation_strategies": [
        "direct_translation", "cultural_adaptation", "localization",
        "transculturation", "market_specific"
    ],
    "compliance_standards": [
        "GDPR", "CCPA", "UK GDPR", "APPI", "PIPEDA", "LGPD"
    ]
}

def get_module_info():
    """Get comprehensive module information"""
    return MODULE_INFO

def initialize_internationalization_platform():
    """Initialize the internationalization platform"""
    from .global_engine import InternationalizationEngine
    from .cultural_adapter import CulturalAdaptationEngine, CulturalContentManager
    from .global_engine import RegionalDeploymentManager
    
    intl_engine = InternationalizationEngine()
    cultural_engine = CulturalAdaptationEngine(intl_engine)
    content_manager = CulturalContentManager(cultural_engine)
    deployment_manager = RegionalDeploymentManager()
    
    return {
        "intl_engine": intl_engine,
        "cultural_engine": cultural_engine,
        "content_manager": content_manager,
        "deployment_manager": deployment_manager,
        "status": "initialized",
        "version": __version__,
        "supported_markets": len(intl_engine.markets),
        "supported_languages": len(LanguageCode),
        "supported_currencies": len(CurrencyCode)
    }

# Market information helper
def get_supported_market_info() -> Dict[str, str]:
    """Get information about supported markets"""
    return {
        "DE": "Germany - European market with GDPR compliance",
        "US": "United States - North American market with CCPA compliance",
        "GB": "United Kingdom - European market with UK GDPR",
        "FR": "France - European market with French language support",
        "JP": "Japan - Asia-Pacific market with formal communication style",
        "CA": "Canada - North American market with bilingual support",
        "AU": "Australia - Oceania market",
        "BR": "Brazil - Latin American market",
        "IN": "India - Asia-Pacific market with English and Hindi",
        "CN": "China - Asia-Pacific market with simplified Chinese",
        "ES": "Spain - European market with Spanish language",
        "IT": "Italy - European market with Italian language",
        "NL": "Netherlands - European market with Dutch language",
        "SE": "Sweden - European market with Swedish language",
        "NO": "Norway - European market with Norwegian language"
    }

# Quick start guide
QUICK_START = """
Quick Start Guide for GLOOZ Internationalization Platform:

1. Initialize the platform:
   from marketing_platform_optimized.internationalization import initialize_internationalization_platform
   platform = initialize_internationalization_platform()

2. Get market configuration:
   market_config = await platform['intl_engine'].get_market_config('DE')

3. Adapt content culturally:
   from marketing_platform_optimized.internationalization import ContentType
   adapted = await platform['cultural_engine'].adapt_content_to_culture(
       content="Welcome to our platform!",
       content_type=ContentType.UI_TEXT,
       target_market="DE",
       source_market="US"
   )

4. Convert currencies:
   converted = await platform['intl_engine'].convert_currency(
       amount=100.0,
       from_currency=CurrencyCode.USD,
       to_currency=CurrencyCode.EUR
   )

5. Get supported markets:
   markets = await platform['intl_engine'].get_supported_markets()

6. Start the API server:
   uvicorn app:app --host 0.0.0.0 --port 8000

For detailed documentation, see the individual module docstrings.
"""

# Supported markets list
SUPPORTED_MARKETS = [
    "DE", "US", "GB", "FR", "JP", "CA", "AU", "BR", "IN", "CN",
    "ES", "IT", "NL", "SE", "NO", "DK", "FI", "CH", "AT", "BE",
    "PL", "CZ", "HU", "RO", "BG", "HR", "SK", "SL", "ET", "LV",
    "LT", "TH", "VI", "ID", "HI", "AR", "HE", "TR", "RU", "UK"
]

if __name__ == "__main__":
    # Module health check
    print("GLOOZ Internationalization Platform v" + __version__)
    print(f"Supported Markets: {len(SUPPORTED_MARKETS)}")
    print(f"Supported Languages: {len(LanguageCode)}")
    print(f"Supported Currencies: {len(CurrencyCode)}")
    
    print("\nSupported Markets:")
    for market_code, description in get_supported_market_info().items():
        print(f"  {market_code}: {description}")
    
    print("\nQuick Start:")
    print(QUICK_START)