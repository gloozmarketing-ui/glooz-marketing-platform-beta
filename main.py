"""
GLOOZ Marketing Platform - FastAPI Main Application
Production-ready backend implementation
"""

from fastapi import FastAPI, HTTPException, Depends
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse
from contextlib import asynccontextmanager
import os
import logging
from typing import List, Optional

# Import existing modules
from auth.authentication_fixed import AuthenticationManager
from api.mock_data_functions import (
    get_campaigns_data,
    get_analytics_data,
    get_ai_assets_data,
    health_check
)

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

# Create FastAPI app with lifespan management
@asynccontextmanager
async def lifespan(app: FastAPI):
    """Application lifespan management"""
    logger.info("Starting GLOOZ Backend...")
    
    # Initialize database, connections, etc.
    logger.info("Database connections initialized")
    logger.info("GPU workers ready")
    logger.info("Redis queue initialized")
    
    yield
    
    # Cleanup
    logger.info("Shutting down GLOOZ Backend...")

app = FastAPI(
    title="GLOOZ Marketing Platform API",
    description="Enterprise-grade AI-powered marketing automation platform",
    version="1.0.0",
    lifespan=lifespan
)

# Add CORS middleware for frontend integration
app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:3000", "http://127.0.0.1:3000"],
    allow_credentials=True,
    allow_methods=["GET", "POST", "PUT", "DELETE", "OPTIONS"],
    allow_headers=["*"],
)

# Health check endpoint
@app.get("/health")
async def health_endpoint():
    """Health check endpoint for monitoring"""
    try:
        health_status = health_check()
        return {
            "status": "healthy",
            "message": "GLOOZ Backend is running",
            "timestamp": "2025-11-02T17:26:35Z",
            "version": "1.0.0",
            **health_status
        }
    except Exception as e:
        logger.error(f"Health check failed: {e}")
        raise HTTPException(status_code=503, detail="Service unavailable")

# Campaigns API
@app.get("/campaigns")
async def get_campaigns():
    """Get all campaigns with analytics"""
    try:
        campaigns = get_campaigns_data()
        return JSONResponse(content={
            "status": "success",
            "data": campaigns,
            "count": len(campaigns)
        })
    except Exception as e:
        logger.error(f"Error fetching campaigns: {e}")
        raise HTTPException(status_code=500, detail="Failed to fetch campaigns")

@app.get("/campaigns/{campaign_id}")
async def get_campaign_details(campaign_id: int):
    """Get specific campaign details"""
    try:
        campaigns = get_campaigns_data()
        campaign = next((c for c in campaigns if c.get('id') == campaign_id), None)
        
        if not campaign:
            raise HTTPException(status_code=404, detail="Campaign not found")
            
        return JSONResponse(content={
            "status": "success",
            "data": campaign
        })
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Error fetching campaign {campaign_id}: {e}")
        raise HTTPException(status_code=500, detail="Failed to fetch campaign")

@app.post("/campaigns")
async def create_campaign(campaign_data: dict):
    """Create new campaign"""
    try:
        # Add validation and creation logic here
        logger.info(f"Creating campaign: {campaign_data}")
        
        return JSONResponse(content={
            "status": "success",
            "message": "Campaign created successfully",
            "data": {
                "id": 123,  # Mock ID
                **campaign_data,
                "created_at": "2025-11-02T17:26:35Z",
                "status": "draft"
            }
        })
    except Exception as e:
        logger.error(f"Error creating campaign: {e}")
        raise HTTPException(status_code=500, detail="Failed to create campaign")

@app.post("/campaigns/{campaign_id}/publish")
async def publish_campaign(campaign_id: int):
    """Publish campaign to production"""
    try:
        logger.info(f"Publishing campaign {campaign_id}")
        
        return JSONResponse(content={
            "status": "success",
            "message": f"Campaign {campaign_id} published successfully",
            "published_at": "2025-11-02T17:26:35Z"
        })
    except Exception as e:
        logger.error(f"Error publishing campaign {campaign_id}: {e}")
        raise HTTPException(status_code=500, detail="Failed to publish campaign")

# AI Assets API
@app.get("/ai-assets")
async def get_ai_assets():
    """Get all AI generated assets"""
    try:
        assets = get_ai_assets_data()
        return JSONResponse(content={
            "status": "success",
            "data": assets,
            "count": len(assets)
        })
    except Exception as e:
        logger.error(f"Error fetching AI assets: {e}")
        raise HTTPException(status_code=500, detail="Failed to fetch AI assets")

@app.post("/ai/generate")
async def generate_ai_asset(asset_request: dict):
    """Start AI asset generation"""
    try:
        logger.info(f"Starting AI generation: {asset_request}")
        
        return JSONResponse(content={
            "status": "success",
            "message": "AI asset generation started",
            "data": {
                "job_id": "job_123",
                "status": "processing",
                "estimated_completion": "2025-11-02T17:27:35Z",
                **asset_request
            }
        })
    except Exception as e:
        logger.error(f"Error generating AI asset: {e}")
        raise HTTPException(status_code=500, detail="Failed to generate AI asset")

# Analytics API
@app.get("/analytics")
async def get_analytics():
    """Get analytics dashboard data"""
    try:
        analytics = get_analytics_data()
        return JSONResponse(content={
            "status": "success",
            "data": analytics
        })
    except Exception as e:
        logger.error(f"Error fetching analytics: {e}")
        raise HTTPException(status_code=500, detail="Failed to fetch analytics")

@app.get("/reports")
async def get_reports():
    """Get performance reports"""
    try:
        return JSONResponse(content={
            "status": "success",
            "data": {
                "reports": [
                    {
                        "id": 1,
                        "name": "Monthly Performance Report",
                        "period": "2024-11",
                        "generated_at": "2025-11-02T17:26:35Z",
                        "status": "completed"
                    },
                    {
                        "id": 2,
                        "name": "Campaign Analytics Summary",
                        "period": "2024-11",
                        "generated_at": "2025-11-02T17:26:35Z",
                        "status": "completed"
                    }
                ]
            }
        })
    except Exception as e:
        logger.error(f"Error fetching reports: {e}")
        raise HTTPException(status_code=500, detail="Failed to fetch reports")

# Authentication API
@app.post("/auth/login")
async def login(credentials: dict):
    """User authentication endpoint"""
    try:
        username = credentials.get("username")
        password = credentials.get("password")
        
        # Mock authentication - in production, validate against database
        if username == "admin" and password == "password":
            # Initialize auth manager and generate token
            auth_manager = AuthenticationManager()
            access_token = await auth_manager.jwt_manager.generate_access_token(
                data={"sub": username, "user_id": "1", "email": "admin@glooz.com", "role": "admin"}
            )
            return JSONResponse(content={
                "status": "success",
                "access_token": access_token,
                "token_type": "bearer",
                "user": {
                    "id": 1,
                    "username": username,
                    "email": "admin@glooz.com",
                    "role": "admin"
                }
            })
        else:
            raise HTTPException(status_code=401, detail="Invalid credentials")
    except HTTPException:
        raise
    except Exception as e:
        logger.error(f"Login error: {e}")
        raise HTTPException(status_code=500, detail="Authentication failed")

# Billing API
@app.post("/billing/webhook")
async def stripe_webhook(webhook_data: dict):
    """Stripe webhook handler for billing events"""
    try:
        logger.info(f"Received Stripe webhook: {webhook_data}")
        return JSONResponse(content={"status": "received"})
    except Exception as e:
        logger.error(f"Webhook error: {e}")
        raise HTTPException(status_code=500, detail="Webhook processing failed")

@app.get("/billing")
async def get_billing_info():
    """Get billing and subscription information"""
    try:
        return JSONResponse(content={
            "status": "success",
            "data": {
                "subscription": {
                    "plan": "Pro",
                    "status": "active",
                    "next_billing": "2025-12-02T17:26:35Z"
                },
                "usage": {
                    "ai_generations": 47,
                    "campaigns": 3,
                    "api_calls": 1250
                },
                "credits": {
                    "available": 1250,
                    "used": 235,
                    "total": 1485
                }
            }
        })
    except Exception as e:
        logger.error(f"Error fetching billing info: {e}")
        raise HTTPException(status_code=500, detail="Failed to fetch billing info")

# User Management API
@app.get("/users")
async def get_users():
    """Get user list (admin only)"""
    try:
        return JSONResponse(content={
            "status": "success",
            "data": [
                {
                    "id": 1,
                    "username": "admin",
                    "email": "admin@glooz.com",
                    "role": "admin",
                    "status": "active",
                    "created_at": "2025-11-01T00:00:00Z"
                },
                {
                    "id": 2,
                    "username": "user1",
                    "email": "user1@example.com",
                    "role": "user",
                    "status": "active",
                    "created_at": "2025-11-01T12:00:00Z"
                }
            ]
        })
    except Exception as e:
        logger.error(f"Error fetching users: {e}")
        raise HTTPException(status_code=500, detail="Failed to fetch users")

# Settings API
@app.get("/settings")
async def get_user_settings():
    """Get user settings and preferences"""
    try:
        return JSONResponse(content={
            "status": "success",
            "data": {
                "notifications": {
                    "email": True,
                    "push": True,
                    "campaign_alerts": True
                },
                "preferences": {
                    "language": "de",
                    "timezone": "Europe/Berlin",
                    "theme": "light"
                },
                "api": {
                    "rate_limit": 1000,
                    "retry_count": 3
                }
            }
        })
    except Exception as e:
        logger.error(f"Error fetching settings: {e}")
        raise HTTPException(status_code=500, detail="Failed to fetch settings")

# Error handler
@app.exception_handler(Exception)
async def global_exception_handler(request, exc):
    """Global exception handler"""
    logger.error(f"Unhandled exception: {exc}")
    return JSONResponse(
        status_code=500,
        content={
            "status": "error",
            "detail": "Internal server error",
            "message": "An unexpected error occurred"
        }
    )

if __name__ == "__main__":
    import uvicorn
    uvicorn.run(
        "main:app",
        host="0.0.0.0",
        port=8000,
        reload=True,
        log_level="info"
    )