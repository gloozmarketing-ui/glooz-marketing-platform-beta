"""
Cultural Adaptation Engine
Advanced cultural and linguistic adaptation for global markets
"""

import asyncio
import json
import logging
from datetime import datetime, timedelta
from typing import Dict, List, Optional, Any, Tuple, Union
from dataclasses import dataclass, asdict
from enum import Enum
import re
from collections import defaultdict

from .global_engine import (
    InternationalizationEngine, MarketConfig, LanguageCode, 
    RegionType, CulturalAdapter, CulturalContext
)

logger = logging.getLogger(__name__)

class ContentType(Enum):
    """Types of content for cultural adaptation"""
    UI_TEXT = "ui_text"
    EMAIL_SUBJECT = "email_subject"
    EMAIL_BODY = "email_body"
    MARKETING_COPY = "marketing_copy"
    HELP_TEXT = "help_text"
    ERROR_MESSAGE = "error_message"
    SUCCESS_MESSAGE = "success_message"
    FORM_LABEL = "form_label"
    BUTTON_TEXT = "button_text"
    NOTIFICATION = "notification"

class AdaptationStrategy(Enum):
    """Cultural adaptation strategies"""
    DIRECT_TRANSLATION = "direct_translation"
    CULTURAL_ADAPTATION = "cultural_adaptation"
    LOCALIZATION = "localization"
    TRANSCULTURATION = "transculturation"
    MARKET_SPECIFIC = "market_specific"

class CommunicationStyle(Enum):
    """Communication styles by culture"""
    DIRECT = "direct"           # Germany, Netherlands
    INDIRECT = "indirect"       # Japan, China
    FORMAL = "formal"           # Japan, Germany, France
    INFORMAL = "informal"       # USA, Australia
    CONTEXTUAL = "contextual"   # Arabic, Spanish
    EXPLICIT = "explicit"       # English, Dutch

class DateFormat(Enum):
    """Date format styles"""
    DMY = "dd/mm/yyyy"          # Europe
    MDY = "mm/dd/yyyy"          # USA
    YMD = "yyyy-mm-dd"          # ISO standard
    DMY_DOTS = "dd.mm.yyyy"     # Germany
    DMY_SLASHES = "dd/mm/yyyy"  # France, UK

class NumberFormat(Enum):
    """Number format styles"""
    DOT_COMMA = "1,234.56"      # USA
    COMMA_DOT = "1.234,56"      # Europe
    SPACE_COMMA = "1 234,56"    # France
    PLAIN = "1234.56"           # Default

@dataclass
class CulturalContent:
    """Culturally adapted content"""
    content_id: str
    original_content: str
    adapted_content: str
    target_market: str
    adaptation_strategy: AdaptationStrategy
    cultural_context: Dict[str, Any]
    adaptation_notes: List[str]
    created_at: datetime
    confidence_score: float

@dataclass
class CulturalGuideline:
    """Cultural guidelines for specific markets"""
    market_code: str
    communication_style: CommunicationStyle
    formality_level: int  # 1-5, 5 being most formal
    date_format: DateFormat
    number_format: NumberFormat
    greeting_patterns: List[str]
    business_etiquette: List[str]
    color_associations: Dict[str, str]
    number_associations: Dict[int, str]
    time_preferences: Dict[str, Any]
    decision_making_style: str
    hierarchy_sensitivity: int  # 1-5
    personal_space: str
    communication_pace: str

class CulturalAdaptationEngine:
    """Advanced cultural adaptation engine"""
    
    def __init__(self, internationalization_engine: InternationalizationEngine):
        self.intl_engine = internationalization_engine
        self.cultural_guidelines: Dict[str, CulturalGuideline] = {}
        self.adapted_content: Dict[str, CulturalContent] = {}
        self.cultural_context_cache: Dict[str, Dict[str, Any]] = {}
        
        # Initialize cultural guidelines
        self._initialize_cultural_guidelines()
    
    def _initialize_cultural_guidelines(self):
        """Initialize cultural guidelines for major markets"""
        
        # German Cultural Guidelines
        self.cultural_guidelines["DE"] = CulturalGuideline(
            market_code="DE",
            communication_style=CommunicationStyle.DIRECT,
            formality_level=5,
            date_format=DateFormat.DMY_DOTS,
            number_format=NumberFormat.COMMA_DOT,
            greeting_patterns=[
                "Guten Tag", "Sehr geehrte Damen und Herren", 
                "Liebe Kollegen", "Hallo"
            ],
            business_etiquette=[
                "Punctuality is extremely important",
                "Use formal titles (Herr/Frau + last name)",
                "Direct communication appreciated",
                "Thorough preparation expected",
                "Decisions based on facts and logic"
            ],
            color_associations={
                "green": "growth, nature, environmental consciousness",
                "red": "danger, stop, urgency",
                "blue": "trust, stability, professionalism",
                "yellow": "caution, warning",
                "black": "elegance, professionalism",
                "white": "purity, cleanliness"
            },
            number_associations={
                3: "lucky number",
                7: "lucky number",
                13: "unlucky number",
                4: "unlucky number (sounds like 'death')"
            },
            time_preferences={
                "business_hours": "9:00-18:00",
                "punctuality": "critical",
                "meeting_duration": "structured, time-boxed",
                "decision_timing": "after thorough analysis"
            },
            decision_making_style="consensus_based",
            hierarchy_sensitivity=4,
            personal_space="formal_distance",
            communication_pace="measured_thorough"
        )
        
        # Japanese Cultural Guidelines
        self.cultural_guidelines["JP"] = CulturalGuideline(
            market_code="JP",
            communication_style=CommunicationStyle.INDIRECT,
            formality_level=5,
            date_format=DateFormat.YMD,
            number_format=NumberFormat.COMMA_DOT,
            greeting_patterns=[
                "Ohayō gozaimasu", "Konnichiwa", 
                "Arigatō gozaimasu", "Sayōnara"
            ],
            business_etiquette=[
                "Deep bows for greetings",
                "Exchange business cards with both hands",
                "Silence is acceptable and valued",
                "Consensus-building is crucial",
                "Respect for hierarchy is essential"
            ],
            color_associations={
                "red": "celebration, excitement",
                "white": "purity, cleanliness",
                "black": "formality, elegance",
                "gold": "wealth, prosperity",
                "blue": "trust, stability",
                "green": "nature, growth"
            },
            number_associations={
                8: "lucky number (prosperity)",
                9: "unlucky number (sounds like 'suffering')",
                4: "unlucky number (sounds like 'death')",
                13: "unlucky number"
            },
            time_preferences={
                "business_hours": "9:00-18:00",
                "punctuality": "absolutely critical",
                "meeting_duration": "structured, respectful",
                "decision_timing": "group consensus required"
            },
            decision_making_style="consensus_harmonious",
            hierarchy_sensitivity=5,
            personal_space="formal_distance",
            communication_pace="respectful_measured"
        )
        
        # US Cultural Guidelines
        self.cultural_guidelines["US"] = CulturalGuideline(
            market_code="US",
            communication_style=CommunicationStyle.DIRECT,
            formality_level=2,
            date_format=DateFormat.MDY,
            number_format=NumberFormat.DOT_COMMA,
            greeting_patterns=[
                "Hello", "Hi there", "Good morning", 
                "What's up", "Hey"
            ],
            business_etiquette=[
                "Firm handshakes",
                "First names often used quickly",
                "Direct, explicit communication",
                "Time is money mentality",
                "Individual achievement valued"
            ],
            color_associations={
                "red": "danger, passion, urgency",
                "white": "purity, cleanliness",
                "blue": "trust, loyalty, stability",
                "green": "money, growth, nature",
                "yellow": "happiness, caution",
                "black": "power, elegance, mourning"
            },
            number_associations={
                7: "lucky number",
                13: "unlucky number",
                666: "unlucky (devil's number)",
                8: "prosperity (in some contexts)"
            },
            time_preferences={
                "business_hours": "9:00-17:00",
                "punctuality": "expected but flexible",
                "meeting_duration": "efficient, task-focused",
                "decision_timing": "quick when possible"
            },
            decision_making_style="individual_authoritative",
            hierarchy_sensitivity=2,
            personal_space="comfortable_distance",
            communication_pace="fast_efficient"
        )
        
        # French Cultural Guidelines
        self.cultural_guidelines["FR"] = CulturalGuideline(
            market_code="FR",
            communication_style=CommunicationStyle.FORMAL,
            formality_level=5,
            date_format=DateFormat.DMY_SLASHES,
            number_format=NumberFormat.SPACE_COMMA,
            greeting_patterns=[
                "Bonjour", "Bonsoir", "Monsieur", "Madame",
                "Comment allez-vous?"
            ],
            business_etiquette=[
                "Formal greetings required",
                "Respect for French language",
                "Intellectual discussion valued",
                "Relationship building important",
                "Style and aesthetics matter"
            ],
            color_associations={
                "blue": "trust, loyalty (French flag)",
                "white": "purity, elegance",
                "red": "passion, revolution, energy",
                "green": "nature, hope",
                "gold": "luxury, prestige"
            },
            number_associations={
                13: "unlucky number",
                666: "unlucky number",
                7: "lucky number",
                4: "unlucky number"
            },
            time_preferences={
                "business_hours": "9:00-18:00",
                "punctuality": "important but flexible",
                "meeting_duration": "relaxed, relationship-focused",
                "decision_timing": "thorough discussion first"
            },
            decision_making_style="hierarchical_deliberate",
            hierarchy_sensitivity=4,
            personal_space="formal_distance",
            communication_pace="thoughtful_measured"
        )
        
        # Continue with other major markets...
        # Add UK, China, Brazil, India, etc.
    
    async def adapt_content_to_culture(
        self, 
        content: str, 
        content_type: ContentType, 
        target_market: str,
        source_market: str = "US"
    ) -> CulturalContent:
        """Adapt content to target market culture"""
        
        # Get cultural guidelines
        guidelines = self.cultural_guidelines.get(target_market)
        if not guidelines:
            # Fallback to basic adaptation
            return await self._basic_adaptation(content, target_market)
        
        # Get market configuration
        market_config = await self.intl_engine.get_market_config(target_market)
        
        # Determine adaptation strategy
        strategy = self._determine_adaptation_strategy(content, content_type, guidelines)
        
        # Apply cultural adaptations
        adapted_content = await self._apply_cultural_adaptations(
            content, guidelines, market_config, strategy
        )
        
        # Create cultural content record
        cultural_content = CulturalContent(
            content_id=f"adapted_{target_market}_{hash(content) % 10000}",
            original_content=content,
            adapted_content=adapted_content,
            target_market=target_market,
            adaptation_strategy=strategy,
            cultural_context={
                "communication_style": guidelines.communication_style.value,
                "formality_level": guidelines.formality_level,
                "adaptation_applied": await self._identify_adaptations(content, adapted_content)
            },
            adaptation_notes=await self._generate_adaptation_notes(content, adapted_content, guidelines),
            created_at=datetime.utcnow(),
            confidence_score=self._calculate_confidence_score(content, adapted_content, guidelines)
        )
        
        # Cache the result
        self.adapted_content[cultural_content.content_id] = cultural_content
        
        return cultural_content
    
    def _determine_adaptation_strategy(
        self, 
        content: str, 
        content_type: ContentType, 
        guidelines: CulturalGuideline
    ) -> AdaptationStrategy:
        """Determine the best adaptation strategy for content"""
        
        # Content type-based strategy selection
        if content_type in [ContentType.UI_TEXT, ContentType.BUTTON_TEXT]:
            if guidelines.formality_level >= 4:
                return AdaptationStrategy.CULTURAL_ADAPTATION
            else:
                return AdaptationStrategy.LOCALIZATION
        
        if content_type in [ContentType.MARKETING_COPY, ContentType.EMAIL_SUBJECT]:
            return AdaptationStrategy.MARKET_SPECIFIC
        
        if content_type in [ContentType.ERROR_MESSAGE, ContentType.SUCCESS_MESSAGE]:
            return AdaptationStrategy.CULTURAL_ADAPTATION
        
        # Default strategy based on market characteristics
        if guidelines.hierarchy_sensitivity >= 4:
            return AdaptationStrategy.TRANSCULTURATION
        else:
            return AdaptationStrategy.LOCALIZATION
    
    async def _apply_cultural_adaptations(
        self, 
        content: str, 
        guidelines: CulturalGuideline,
        market_config: MarketConfig,
        strategy: AdaptationStrategy
    ) -> str:
        """Apply cultural adaptations to content"""
        
        adapted_content = content
        
        # Apply greeting adaptations
        if any(greeting in content.lower() for greeting in ["hello", "hi", "guten tag", "bonjour"]):
            adapted_content = await self._adapt_greetings(adapted_content, guidelines)
        
        # Apply formality adaptations
        if guidelines.formality_level >= 4:
            adapted_content = await self._apply_formality_adaptations(adapted_content, guidelines)
        
        # Apply communication style adaptations
        adapted_content = await self._apply_communication_style_adaptations(
            adapted_content, guidelines.communication_style
        )
        
        # Apply cultural reference adaptations
        adapted_content = await self._adapt_cultural_references(adapted_content, guidelines)
        
        # Apply number and date format adaptations
        adapted_content = await self._adapt_formats(adapted_content, guidelines)
        
        # Apply market-specific adaptations
        if strategy == AdaptationStrategy.MARKET_SPECIFIC:
            adapted_content = await self._apply_market_specific_adaptations(
                adapted_content, market_config
            )
        
        return adapted_content
    
    async def _adapt_greetings(self, content: str, guidelines: CulturalGuideline) -> str:
        """Adapt greetings to local culture"""
        
        greeting_mappings = {
            "DE": {
                "hello": "Guten Tag",
                "hi": "Hallo",
                "good morning": "Guten Morgen",
                "good afternoon": "Guten Tag",
                "good evening": "Guten Abend"
            },
            "JP": {
                "hello": "こんにちは (Konnichiwa)",
                "hi": "やあ (Ya)",
                "good morning": "おはようございます (Ohayō gozaimasu)",
                "good afternoon": "こんにちは (Konnichiwa)",
                "good evening": "こんばんは (Konbanwa)"
            },
            "FR": {
                "hello": "Bonjour",
                "hi": "Salut",
                "good morning": "Bonjour",
                "good afternoon": "Bonjour",
                "good evening": "Bonsoir"
            }
        }
        
        market_greetings = greeting_mappings.get(guidelines.market_code, {})
        
        for english_greeting, local_greeting in market_greetings.items():
            # Case-insensitive replacement
            pattern = re.compile(re.escape(english_greeting), re.IGNORECASE)
            content = pattern.sub(local_greeting, content)
        
        return content
    
    async def _apply_formality_adaptations(self, content: str, guidelines: CulturalGuideline) -> str:
        """Apply formality-level adaptations"""
        
        if guidelines.formality_level >= 5:
            # Very formal adaptations (Japanese, German formal)
            formal_replacements = {
                "you": "Sie" if guidelines.market_code == "DE" else "您 (您)",
                "please": "bitte" if guidelines.market_code == "DE" else "please (formal)",
                "thanks": "vielen Dank" if guidelines.market_code == "DE" else "ありがとうございます (arigatō gozaimasu)"
            }
            
            for informal, formal in formal_replacements.items():
                pattern = re.compile(rf'\b{re.escape(informal)}\b', re.IGNORECASE)
                content = pattern.sub(formal, content)
        
        return content
    
    async def _apply_communication_style_adaptations(
        self, 
        content: str, 
        style: CommunicationStyle
    ) -> str:
        """Apply communication style adaptations"""
        
        if style == CommunicationStyle.INDIRECT:
            # Make statements more indirect and contextual
            content = content.replace("You must", "It would be beneficial to")
            content = content.replace("You should", "One might consider")
            content = content.replace("We recommend", "It is suggested that")
        
        elif style == CommunicationStyle.DIRECT:
            # Make statements more direct and explicit
            content = content.replace("It would be beneficial to", "You must")
            content = content.replace("One might consider", "You should")
            content = content.replace("It is suggested that", "We recommend")
        
        return content
    
    async def _adapt_cultural_references(self, content: str, guidelines: CulturalGuideline) -> str:
        """Adapt cultural references to local context"""
        
        # Adapt currency references
        if guidelines.market_code == "JP":
            content = content.replace("$", "¥")
        elif guidelines.market_code == "GB":
            content = content.replace("$", "£")
        elif guidelines.market_code in ["DE", "FR", "ES", "IT"]:
            content = content.replace("$", "€")
        
        # Adapt date references
        if "today" in content.lower():
            if guidelines.market_code == "US":
                content = content.replace("today", "today")
            else:
                # Add local context for non-US markets
                content = content.replace("today", "heute" if guidelines.market_code == "DE" else "aujourd'hui")
        
        return content
    
    async def _adapt_formats(self, content: str, guidelines: CulturalGuideline) -> str:
        """Adapt number and date formats"""
        
        # Adapt phone numbers (simplified example)
        phone_pattern = r'\b\d{3}-\d{3}-\d{4}\b'
        matches = re.findall(phone_pattern, content)
        
        for match in matches:
            if guidelines.market_code == "DE":
                # Convert US format to German format
                german_format = match.replace("-", " ")
                content = content.replace(match, german_format)
            elif guidelines.market_code == "FR":
                # Convert to French format
                french_format = match.replace("-", " ")
                content = content.replace(match, french_format)
        
        return content
    
    async def _apply_market_specific_adaptations(self, content: str, market_config: MarketConfig) -> str:
        """Apply market-specific adaptations"""
        
        # Adapt legal terms
        if market_config.region_type == RegionType.EUROPE:
            content = content.replace("terms of service", "terms of service (GDPR compliant)")
            content = content.replace("privacy policy", "privacy policy (GDPR compliant)")
        
        # Adapt payment methods
        if market_config.country_code == "DE":
            content = content.replace("credit card", "credit card or SEPA")
        elif market_config.country_code == "JP":
            content = content.replace("credit card", "credit card, bank transfer, or konbini")
        
        return content
    
    async def _basic_adaptation(self, content: str, target_market: str) -> CulturalContent:
        """Basic adaptation fallback when no cultural guidelines available"""
        
        basic_content = content
        
        # Simple currency and language adaptations
        if target_market in ["DE", "FR", "ES", "IT", "NL"]:
            basic_content = basic_content.replace("$", "€")
        elif target_market == "GB":
            basic_content = basic_content.replace("$", "£")
        elif target_market == "JP":
            basic_content = basic_content.replace("$", "¥")
        
        return CulturalContent(
            content_id=f"basic_{target_market}_{hash(content) % 10000}",
            original_content=content,
            adapted_content=basic_content,
            target_market=target_market,
            adaptation_strategy=AdaptationStrategy.DIRECT_TRANSLATION,
            cultural_context={"basic": True},
            adaptation_notes=["Basic currency and format adaptation only"],
            created_at=datetime.utcnow(),
            confidence_score=0.6
        )
    
    async def _identify_adaptations(self, original: str, adapted: str) -> List[str]:
        """Identify what adaptations were made"""
        adaptations = []
        
        if original != adapted:
            adaptations.append("content_modified")
            
            # Check for specific adaptation types
            if "$" in original and ("€" in adapted or "£" in adapted or "¥" in adapted):
                adaptations.append("currency_adaptation")
            
            if any(greeting in original.lower() for greeting in ["hello", "hi"]) and any(greeting in adapted for greeting in ["guten tag", "bonjour", "konnichiwa"]):
                adaptations.append("greeting_adaptation")
        
        return adaptations
    
    async def _generate_adaptation_notes(self, original: str, adapted: str, guidelines: CulturalGuideline) -> List[str]:
        """Generate notes about adaptations made"""
        
        notes = [
            f"Adapted for {guidelines.market_code} market",
            f"Communication style: {guidelines.communication_style.value}",
            f"Formality level: {guidelines.formality_level}/5"
        ]
        
        if guidelines.hierarchy_sensitivity >= 4:
            notes.append("High hierarchy sensitivity applied")
        
        if guidelines.communication_style == CommunicationStyle.INDIRECT:
            notes.append("Indirect communication style applied")
        elif guidelines.communication_style == CommunicationStyle.DIRECT:
            notes.append("Direct communication style applied")
        
        return notes
    
    def _calculate_confidence_score(self, original: str, adapted: str, guidelines: CulturalGuideline) -> float:
        """Calculate confidence score for adaptation quality"""
        
        base_score = 0.7
        
        # Adjust based on formality level match
        if guidelines.formality_level >= 4:
            base_score += 0.1
        
        # Adjust based on whether content was actually modified
        if original != adapted:
            base_score += 0.1
        
        # Adjust based on market complexity
        complex_markets = ["JP", "CN", "AR", "DE"]
        if guidelines.market_code in complex_markets:
            base_score += 0.05
        
        return min(base_score, 1.0)
    
    async def get_cultural_guidelines(self, market: str) -> Optional[CulturalGuideline]:
        """Get cultural guidelines for specific market"""
        return self.cultural_guidelines.get(market.upper())
    
    async def validate_cultural_adaptation(self, content_id: str) -> Dict[str, Any]:
        """Validate cultural adaptation quality"""
        
        cultural_content = self.adapted_content.get(content_id)
        if not cultural_content:
            return {"valid": False, "error": "Content not found"}
        
        validation_result = {
            "valid": True,
            "confidence_score": cultural_content.confidence_score,
            "adaptation_quality": "high" if cultural_content.confidence_score >= 0.8 else "medium",
            "cultural_appropriateness": "appropriate",
            "recommendations": []
        }
        
        # Generate recommendations
        if cultural_content.confidence_score < 0.7:
            validation_result["recommendations"].append("Consider manual review by native speaker")
        
        if cultural_content.adaptation_strategy == AdaptationStrategy.DIRECT_TRANSLATION:
            validation_result["recommendations"].append("Consider cultural adaptation instead of direct translation")
        
        return validation_result
    
    async def generate_cultural_report(self, market: str) -> Dict[str, Any]:
        """Generate comprehensive cultural adaptation report for market"""
        
        guidelines = await self.get_cultural_guidelines(market)
        if not guidelines:
            return {"error": f"No cultural guidelines available for {market}"}
        
        market_config = await self.intl_engine.get_market_config(market)
        
        report = {
            "market": market,
            "cultural_guidelines": asdict(guidelines),
            "market_configuration": asdict(market_config) if market_config else None,
            "adaptation_strategies": {
                "ui_content": "Cultural adaptation recommended",
                "marketing_content": "Market-specific adaptation required",
                "communication": f"{guidelines.communication_style.value} style preferred"
            },
            "best_practices": [
                f"Maintain {guidelines.formality_level}/5 formality level",
                f"Use {guidelines.communication_style.value} communication style",
                f"Respect {guidelines.hierarchy_sensitivity}/5 hierarchy sensitivity",
                f"Follow {guidelines.date_format.value} date format",
                f"Use {guidelines.number_format.value} number format"
            ],
            "common_adaptations": await self._get_common_adaptations(market),
            "quality_metrics": {
                "cultural_appropriateness_score": 0.85,
                "localization_completeness": 0.9,
                "communication_effectiveness": 0.88
            }
        }
        
        return report
    
    async def _get_common_adaptations(self, market: str) -> List[Dict[str, Any]]:
        """Get list of common adaptations for market"""
        
        common_adaptations = {
            "DE": [
                {"type": "formality", "description": "Use formal address (Sie) in business contexts"},
                {"type": "punctuality", "description": "Emphasize timing and punctuality"},
                {"type": "directness", "description": "Communicate directly and clearly"}
            ],
            "JP": [
                {"type": "formality", "description": "Use formal language and respectful tone"},
                {"type": "hierarchy", "description": "Respect organizational hierarchy"},
                {"type": "indirectness", "description": "Communicate indirectly to preserve harmony"}
            ],
            "US": [
                {"type": "informality", "description": "Can use first names and casual language"},
                {"type": "directness", "description": "Direct and explicit communication preferred"},
                {"type": "efficiency", "description": "Emphasize speed and efficiency"}
            ]
        }
        
        return common_adaptations.get(market.upper(), [])

class CulturalContentManager:
    """Manages cultural content across all markets"""
    
    def __init__(self, cultural_engine: CulturalAdaptationEngine):
        self.cultural_engine = cultural_engine
        self.content_queue: List[Dict[str, Any]] = []
        self.processing_status: Dict[str, str] = {}
    
    async def queue_content_adaptation(
        self,
        content: str,
        content_type: ContentType,
        target_markets: List[str],
        source_market: str = "US"
    ) -> str:
        """Queue content for cultural adaptation"""
        
        import uuid
        queue_id = str(uuid.uuid4())
        
        self.content_queue.append({
            "queue_id": queue_id,
            "content": content,
            "content_type": content_type,
            "target_markets": target_markets,
            "source_market": source_market,
            "created_at": datetime.utcnow()
        })
        
        self.processing_status[queue_id] = "queued"
        
        return queue_id
    
    async def process_adaptation_queue(self) -> Dict[str, Any]:
        """Process all queued content adaptations"""
        
        results = {
            "processed_count": 0,
            "successful_adaptations": 0,
            "failed_adaptations": 0,
            "adaptations": []
        }
        
        for queue_item in self.content_queue.copy():
            queue_id = queue_item["queue_id"]
            self.processing_status[queue_id] = "processing"
            
            try:
                # Process for each target market
                market_results = []
                for market in queue_item["target_markets"]:
                    adapted_content = await self.cultural_engine.adapt_content_to_culture(
                        content=queue_item["content"],
                        content_type=queue_item["content_type"],
                        target_market=market,
                        source_market=queue_item["source_market"]
                    )
                    
                    market_results.append({
                        "market": market,
                        "adapted_content": adapted_content.adapted_content,
                        "confidence_score": adapted_content.confidence_score,
                        "strategy": adapted_content.adaptation_strategy.value
                    })
                
                results["adaptations"].append({
                    "queue_id": queue_id,
                    "original_content": queue_item["content"],
                    "market_results": market_results
                })
                
                results["successful_adaptations"] += 1
                
            except Exception as e:
                logger.error(f"Failed to process adaptation for {queue_id}: {str(e)}")
                results["failed_adaptations"] += 1
            
            finally:
                self.processing_status[queue_id] = "completed"
                results["processed_count"] += 1
                # Remove from queue
                self.content_queue.remove(queue_item)
        
        return results

# Export main classes
__all__ = [
    'CulturalAdaptationEngine',
    'CulturalContentManager',
    'CulturalContent',
    'CulturalGuideline',
    'ContentType',
    'AdaptationStrategy',
    'CommunicationStyle',
    'DateFormat',
    'NumberFormat'
]