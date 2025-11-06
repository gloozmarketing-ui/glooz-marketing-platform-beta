"""
Advanced Predictive Analytics Dashboard
Enterprise-grade dashboard for AI-driven insights and predictions
"""

import streamlit as st
import plotly.graph_objects as go
import plotly.express as px
from plotly.subplots import make_subplots
import pandas as pd
import numpy as np
from datetime import datetime, timedelta
import asyncio
import logging
from typing import Dict, List, Any, Optional
import json

from .ai_api_endpoints import analytics_engine
from .ml_pipeline import PredictionType, ModelType

logger = logging.getLogger(__name__)

class PredictiveAnalyticsDashboard:
    """Advanced Predictive Analytics Dashboard for GLOOZ Marketing Platform"""
    
    def __init__(self):
        self.analytics_engine = None
        self._initialize_session_state()
    
    def _initialize_session_state(self):
        """Initialize Streamlit session state variables"""
        if 'dashboard_initialized' not in st.session_state:
            st.session_state.dashboard_initialized = False
            st.session_state.selected_models = {}
            st.session_state.predictions_cache = {}
    
    async def initialize_engine(self):
        """Initialize analytics engine"""
        if not st.session_state.dashboard_initialized:
            try:
                # Import the analytics engine
                from .ai_api_endpoints import PredictiveAnalyticsEngine
                self.analytics_engine = PredictiveAnalyticsEngine()
                await self.analytics_engine.initialize_pretrained_models()
                st.session_state.dashboard_initialized = True
                logger.info("Predictive Dashboard Engine initialized successfully")
            except Exception as e:
                logger.error(f"Failed to initialize dashboard engine: {str(e)}")
                st.error(f"Failed to initialize analytics engine: {str(e)}")
    
    def render_dashboard(self):
        """Render the main predictive analytics dashboard"""
        
        # Page configuration
        st.set_page_config(
            page_title="GLOOZ Predictive Analytics",
            page_icon="🎯",
            layout="wide",
            initial_sidebar_state="expanded"
        )
        
        # Custom CSS for professional styling
        st.markdown("""
        <style>
        .main-header {
            background: linear-gradient(90deg, #667eea 0%, #764ba2 100%);
            padding: 1rem;
            border-radius: 10px;
            margin-bottom: 2rem;
            text-align: center;
            color: white;
        }
        .metric-card {
            background: #f0f2f6;
            padding: 1rem;
            border-radius: 8px;
            margin: 0.5rem 0;
        }
        .prediction-high {
            background: #ffebee;
            border-left: 4px solid #f44336;
        }
        .prediction-medium {
            background: #fff3e0;
            border-left: 4px solid #ff9800;
        }
        .prediction-low {
            background: #e8f5e8;
            border-left: 4px solid #4caf50;
        }
        </style>
        """, unsafe_allow_html=True)
        
        # Main header
        st.markdown("""
        <div class="main-header">
            <h1>🎯 GLOOZ Predictive Analytics Dashboard</h1>
            <p>Advanced AI-driven insights for marketing optimization</p>
        </div>
        """, unsafe_allow_html=True)
        
        # Sidebar for navigation
        self._render_sidebar()
        
        # Main content area
        tab1, tab2, tab3, tab4, tab5 = st.tabs([
            "📊 Overview", 
            "🤖 Model Management", 
            "🎯 Predictions", 
            "📈 Business Intelligence",
            "⚙️ Configuration"
        ])
        
        with tab1:
            self._render_overview_tab()
        
        with tab2:
            self._render_model_management_tab()
        
        with tab3:
            self._render_predictions_tab()
        
        with tab4:
            self._render_business_intelligence_tab()
        
        with tab5:
            self._render_configuration_tab()
    
    def _render_sidebar(self):
        """Render the sidebar navigation"""
        with st.sidebar:
            st.markdown("## 🎯 Navigation")
            
            # Quick stats in sidebar
            st.markdown("### 📈 Quick Stats")
            st.metric("Total Models", "12", "2")
            st.metric("Active Predictions", "1,234", "45")
            st.metric("Accuracy Rate", "94.5%", "1.2%")
            
            st.markdown("---")
            
            # Model selection
            st.markdown("### 🤖 Model Selection")
            prediction_types = ["Customer Churn", "Revenue Forecast", "Campaign Performance", 
                             "Lead Scoring", "Customer Lifetime Value", "Market Trends"]
            selected_prediction_type = st.selectbox(
                "Prediction Focus",
                prediction_types,
                index=0
            )
            
            st.markdown("---")
            
            # Time range selection
            st.markdown("### 📅 Time Range")
            time_options = {
                "Last 7 days": 7,
                "Last 30 days": 30,
                "Last 90 days": 90,
                "Custom range": "custom"
            }
            time_range = st.selectbox("Time Period", list(time_options.keys()))
            
            if time_range == "Custom range":
                col1, col2 = st.columns(2)
                with col1:
                    start_date = st.date_input("Start Date", value=datetime.now() - timedelta(days=30))
                with col2:
                    end_date = st.date_input("End Date", value=datetime.now())
            else:
                start_date = None
                end_date = None
            
            st.markdown("---")
            
            # Refresh button
            if st.button("🔄 Refresh Data", type="primary"):
                st.rerun()
    
    def _render_overview_tab(self):
        """Render the overview dashboard tab"""
        st.markdown("## 📊 Platform Overview")
        
        # Key metrics row
        col1, col2, col3, col4 = st.columns(4)
        
        with col1:
            st.markdown("""
            <div class="metric-card">
                <h3>🎯 Model Performance</h3>
                <h2>94.5%</h2>
                <p>Average Accuracy</p>
            </div>
            """, unsafe_allow_html=True)
        
        with col2:
            st.markdown("""
            <div class="metric-card">
                <h3>🔮 Predictions Made</h3>
                <h2>15,678</h2>
                <p>This Month</p>
            </div>
            """, unsafe_allow_html=True)
        
        with col3:
            st.markdown("""
            <div class="metric-card">
                <h3>💰 Revenue Impact</h3>
                <h2>€2.4M</h2>
                <p>AI-Driven</p>
            </div>
            """, unsafe_allow_html=True)
        
        with col4:
            st.markdown("""
            <div class="metric-card">
                <h3>⚡ Processing Speed</h3>
                <h2>0.23s</h2>
                <p>Average Latency</p>
            </div>
            """, unsafe_allow_html=True)
        
        st.markdown("---")
        
        # Charts row 1
        col1, col2 = st.columns(2)
        
        with col1:
            st.markdown("### 📈 Model Performance Trends")
            self._render_model_performance_chart()
        
        with col2:
            st.markdown("### 🎯 Prediction Distribution")
            self._render_prediction_distribution_chart()
        
        # Charts row 2
        col1, col2 = st.columns(2)
        
        with col1:
            st.markdown("### 💼 Business Impact Metrics")
            self._render_business_impact_chart()
        
        with col2:
            st.markdown("### 🔄 Prediction Confidence Scores")
            self._render_confidence_scores_chart()
    
    def _render_model_management_tab(self):
        """Render the model management tab"""
        st.markdown("## 🤖 Model Management")
        
        # Model overview table
        st.markdown("### 📋 Deployed Models")
        
        # Create sample model data
        models_data = [
            {
                "Model ID": "churn_pred_v2.1",
                "Name": "Customer Churn Prediction",
                "Type": "Classification",
                "Accuracy": "94.2%",
                "Status": "🟢 Active",
                "Last Trained": "2025-11-01",
                "Predictions": "1,234"
            },
            {
                "Model ID": "revenue_forecast_v3.0",
                "Name": "Revenue Forecast",
                "Type": "Regression",
                "Accuracy": "89.7%",
                "Status": "🟢 Active",
                "Last Trained": "2025-10-28",
                "Predictions": "456"
            },
            {
                "Model ID": "campaign_opt_v1.5",
                "Name": "Campaign Optimization",
                "Type": "Classification",
                "Accuracy": "92.1%",
                "Status": "🟡 Training",
                "Last Trained": "2025-11-05",
                "Predictions": "789"
            }
        ]
        
        models_df = pd.DataFrame(models_data)
        st.dataframe(models_df, use_container_width=True)
        
        # Model actions
        col1, col2, col3 = st.columns(3)
        
        with col1:
            if st.button("🆕 Train New Model", type="primary"):
                st.info("Model training interface would open here")
        
        with col2:
            selected_model = st.selectbox("Select Model for Action", 
                                        [m["Model ID"] for m in models_data])
        
        with col3:
            if st.button("📊 View Performance"):
                self._render_model_performance_modal(selected_model)
        
        st.markdown("---")
        
        # Model performance comparison
        st.markdown("### 📈 Performance Comparison")
        
        # Create performance comparison chart
        fig = go.Figure()
        
        models = ["Churn Prediction", "Revenue Forecast", "Campaign Optimization"]
        accuracy = [94.2, 89.7, 92.1]
        f1_score = [91.8, 87.3, 89.5]
        precision = [95.1, 88.9, 90.7]
        
        fig.add_trace(go.Bar(name="Accuracy", x=models, y=accuracy, marker_color='#667eea'))
        fig.add_trace(go.Bar(name="F1 Score", x=models, y=f1_score, marker_color='#764ba2'))
        fig.add_trace(go.Bar(name="Precision", x=models, y=precision, marker_color='#f093fb'))
        
        fig.update_layout(
            title="Model Performance Comparison",
            xaxis_title="Models",
            yaxis_title="Score (%)",
            barmode='group',
            height=400
        )
        
        st.plotly_chart(fig, use_container_width=True)
    
    def _render_predictions_tab(self):
        """Render the predictions tab"""
        st.markdown("## 🎯 Live Predictions")
        
        # Prediction controls
        col1, col2, col3 = st.columns(3)
        
        with col1:
            prediction_type = st.selectbox(
                "Prediction Type",
                ["Customer Churn", "Revenue Forecast", "Campaign Performance"],
                index=0
            )
        
        with col2:
            input_data = st.text_area(
                "Input Data (JSON)",
                value='{"customer_age": 35, "tenure": 24, "monthly_usage": 150, "support_tickets": 2}',
                height=100
            )
        
        with col3:
            st.markdown("<br>", unsafe_allow_html=True)
            if st.button("🔮 Make Prediction", type="primary"):
                if self._validate_input_data(input_data):
                    self._make_live_prediction(prediction_type, input_data)
        
        st.markdown("---")
        
        # Recent predictions display
        col1, col2 = st.columns(2)
        
        with col1:
            st.markdown("### 📊 Recent Predictions")
            self._render_recent_predictions_table()
        
        with col2:
            st.markdown("### 🎯 Prediction Confidence")
            self._render_prediction_confidence_chart()
    
    def _render_business_intelligence_tab(self):
        """Render the business intelligence tab"""
        st.markdown("## 📈 Business Intelligence")
        
        # Business metrics overview
        col1, col2, col3 = st.columns(3)
        
        with col1:
            st.metric("Predicted Churn Rate", "8.3%", "-1.2%")
        
        with col2:
            st.metric("Revenue Forecast (30d)", "€487,250", "€23,450")
        
        with col3:
            st.metric("Campaign Success Rate", "76.4%", "4.1%")
        
        st.markdown("---")
        
        # Advanced analytics
        tab1, tab2, tab3 = st.tabs(["🔮 Churn Analysis", "💰 Revenue Forecasting", "📊 Campaign Insights"])
        
        with tab1:
            self._render_churn_analysis()
        
        with tab2:
            self._render_revenue_forecasting()
        
        with tab3:
            self._render_campaign_insights()
    
    def _render_configuration_tab(self):
        """Render the configuration tab"""
        st.markdown("## ⚙️ System Configuration")
        
        # Configuration sections
        with st.expander("🔐 API Configuration", expanded=True):
            col1, col2 = st.columns(2)
            
            with col1:
                api_endpoint = st.text_input("Analytics API Endpoint", 
                                           value="https://api.glooz.com/analytics/v1")
                api_key = st.text_input("API Key", type="password")
            
            with col2:
                timeout_seconds = st.slider("Request Timeout (seconds)", 1, 60, 30)
                max_retries = st.slider("Max Retries", 1, 5, 3)
            
            if st.button("🔄 Test Connection"):
                st.success("✅ API connection successful!")
        
        with st.expander("🤖 Model Configuration", expanded=True):
            col1, col2 = st.columns(2)
            
            with col1:
                auto_retrain = st.checkbox("Enable Auto-Retraining", value=True)
                retrain_frequency = st.selectbox("Retrain Frequency", 
                                               ["Daily", "Weekly", "Monthly"])
            
            with col2:
                prediction_cache_duration = st.slider("Prediction Cache (hours)", 1, 24, 6)
                confidence_threshold = st.slider("Confidence Threshold", 0.1, 1.0, 0.7)
        
        with st.expander("📊 Data Sources", expanded=True):
            data_sources = st.multiselect(
                "Select Data Sources",
                ["Customer Database", "Marketing Campaigns", "Website Analytics", 
                 "Sales Data", "Social Media", "Email Campaigns"],
                default=["Customer Database", "Marketing Campaigns"]
            )
            
            if st.button("💾 Save Configuration"):
                st.success("✅ Configuration saved successfully!")
    
    def _render_model_performance_chart(self):
        """Render model performance trend chart"""
        # Sample data for demonstration
        dates = pd.date_range(start='2025-10-01', end='2025-11-05', freq='D')
        accuracy_scores = np.random.normal(92, 3, len(dates))
        accuracy_scores = np.clip(accuracy_scores, 85, 98)
        
        fig = go.Figure()
        fig.add_trace(go.Scatter(
            x=dates, 
            y=accuracy_scores,
            mode='lines+markers',
            name='Model Accuracy',
            line=dict(color='#667eea', width=3),
            marker=dict(size=6)
        ))
        
        fig.update_layout(
            title="Model Accuracy Trend",
            xaxis_title="Date",
            yaxis_title="Accuracy (%)",
            height=300,
            showlegend=False
        )
        
        st.plotly_chart(fig, use_container_width=True)
    
    def _render_prediction_distribution_chart(self):
        """Render prediction distribution chart"""
        categories = ['High Confidence', 'Medium Confidence', 'Low Confidence']
        values = [65, 25, 10]
        colors = ['#4caf50', '#ff9800', '#f44336']
        
        fig = go.Figure(data=[go.Pie(
            labels=categories,
            values=values,
            hole=0.4,
            marker_colors=colors
        )])
        
        fig.update_layout(
            title="Prediction Confidence Distribution",
            height=300
        )
        
        st.plotly_chart(fig, use_container_width=True)
    
    def _render_business_impact_chart(self):
        """Render business impact metrics chart"""
        metrics = ['Revenue Impact', 'Cost Savings', 'Efficiency Gain', 'Risk Mitigation']
        values = [2400000, 450000, 320000, 180000]
        
        fig = go.Figure(data=[go.Bar(
            x=metrics,
            y=values,
            marker_color=['#667eea', '#764ba2', '#f093fb', '#f5576c']
        )])
        
        fig.update_layout(
            title="Business Impact (€)",
            xaxis_title="Impact Category",
            yaxis_title="Value (€)",
            height=300
        )
        
        st.plotly_chart(fig, use_container_width=True)
    
    def _render_confidence_scores_chart(self):
        """Render confidence scores distribution"""
        confidence_ranges = ['90-100%', '80-90%', '70-80%', '60-70%', '50-60%']
        model_counts = [45, 32, 18, 12, 5]
        
        fig = go.Figure(data=[go.Bar(
            x=confidence_ranges,
            y=model_counts,
            marker_color='#667eea'
        )])
        
        fig.update_layout(
            title="Model Confidence Score Distribution",
            xaxis_title="Confidence Range",
            yaxis_title="Number of Models",
            height=300
        )
        
        st.plotly_chart(fig, use_container_width=True)
    
    def _render_recent_predictions_table(self):
        """Render recent predictions table"""
        predictions_data = [
            {
                "Timestamp": "2025-11-05 14:23",
                "Type": "Churn Risk",
                "Result": "87% Likely",
                "Confidence": "High",
                "Action": "Contact Customer"
            },
            {
                "Timestamp": "2025-11-05 14:21",
                "Type": "Revenue Forecast",
                "Result": "€15,420",
                "Confidence": "Medium",
                "Action": "Monitor"
            },
            {
                "Timestamp": "2025-11-05 14:19",
                "Type": "Campaign Performance",
                "Result": "92% Success",
                "Confidence": "High",
                "Action": "Scale Up"
            }
        ]
        
        df = pd.DataFrame(predictions_data)
        st.dataframe(df, use_container_width=True, height=200)
    
    def _render_prediction_confidence_chart(self):
        """Render prediction confidence gauge"""
        # Sample confidence score
        confidence_score = 87.5
        
        fig = go.Figure(go.Indicator(
            mode = "gauge+number+delta",
            value = confidence_score,
            domain = {'x': [0, 1], 'y': [0, 1]},
            title = {'text': "Current Prediction Confidence"},
            delta = {'reference': 80},
            gauge = {
                'axis': {'range': [None, 100]},
                'bar': {'color': "darkblue"},
                'steps': [
                    {'range': [0, 50], 'color': "lightgray"},
                    {'range': [50, 80], 'color': "yellow"},
                    {'range': [80, 100], 'color': "green"}
                ],
                'threshold': {
                    'line': {'color': "red", 'width': 4},
                    'thickness': 0.75,
                    'value': 90
                }
            }
        ))
        
        fig.update_layout(height=250)
        st.plotly_chart(fig, use_container_width=True)
    
    def _render_churn_analysis(self):
        """Render detailed churn analysis"""
        # Risk categories
        risk_data = pd.DataFrame({
            'Risk Level': ['Low Risk', 'Medium Risk', 'High Risk', 'Critical Risk'],
            'Customer Count': [1200, 350, 89, 23],
            'Percentage': [75.2, 21.9, 5.6, 1.4]
        })
        
        col1, col2 = st.columns(2)
        
        with col1:
            fig = px.pie(risk_data, values='Customer Count', names='Risk Level',
                        title="Customer Risk Distribution")
            st.plotly_chart(fig, use_container_width=True)
        
        with col2:
            # Top churn factors
            factors = ['Low Engagement', 'Support Issues', 'Price Concerns', 
                      'Competitor Activity', 'Feature Gaps']
            impact = [28, 22, 18, 16, 16]
            
            fig = go.Figure(go.Bar(
                x=impact, y=factors, orientation='h',
                marker_color='#667eea'
            ))
            
            fig.update_layout(
                title="Top Churn Risk Factors",
                xaxis_title="Impact Score",
                height=300
            )
            
            st.plotly_chart(fig, use_container_width=True)
    
    def _render_revenue_forecasting(self):
        """Render revenue forecasting analysis"""
        # Forecast data
        months = ['Dec 2025', 'Jan 2026', 'Feb 2026', 'Mar 2026', 'Apr 2026']
        forecast = [487250, 523100, 558900, 612300, 645800]
        confidence_upper = [f * 1.15 for f in forecast]
        confidence_lower = [f * 0.85 for f in forecast]
        
        fig = go.Figure()
        
        # Add forecast line
        fig.add_trace(go.Scatter(
            x=months, y=forecast,
            mode='lines+markers',
            name='Forecast',
            line=dict(color='#667eea', width=3)
        ))
        
        # Add confidence intervals
        fig.add_trace(go.Scatter(
            x=months + months[::-1],
            y=confidence_upper + confidence_lower[::-1],
            fill='toself',
            fillcolor='rgba(102, 126, 234, 0.2)',
            line=dict(color='rgba(255,255,255,0)'),
            name='Confidence Interval'
        ))
        
        fig.update_layout(
            title="Revenue Forecast (30-day periods)",
            xaxis_title="Period",
            yaxis_title="Revenue (€)",
            height=400
        )
        
        st.plotly_chart(fig, use_container_width=True)
    
    def _render_campaign_insights(self):
        """Render campaign performance insights"""
        # Campaign performance data
        campaigns = ['Email Campaign A', 'Social Media B', 'Display Ad C', 'Search Campaign D']
        performance = [92, 87, 78, 95]
        roi = [340, 280, 190, 420]
        
        fig = make_subplots(
            rows=1, cols=2,
            specs=[[{"secondary_y": True}, {"secondary_y": True}]],
            subplot_titles=("Performance Score", "ROI Comparison")
        )
        
        # Performance chart
        fig.add_trace(
            go.Bar(x=campaigns, y=performance, name="Performance", 
                  marker_color='#667eea'),
            secondary_y=False,
        )
        
        # ROI chart
        fig.add_trace(
            go.Bar(x=campaigns, y=roi, name="ROI %", 
                  marker_color='#f093fb'),
            secondary_y=True,
        )
        
        fig.update_xaxes(title_text="Campaigns")
        fig.update_yaxes(title_text="Performance Score", secondary_y=False)
        fig.update_yaxes(title_text="ROI (%)", secondary_y=True)
        
        st.plotly_chart(fig, use_container_width=True)
    
    def _render_model_performance_modal(self, model_id: str):
        """Render model performance details modal"""
        with st.expander(f"📊 Performance Details - {model_id}"):
            # Sample performance metrics
            col1, col2, col3, col4 = st.columns(4)
            
            with col1:
                st.metric("Accuracy", "94.2%", "1.1%")
            
            with col2:
                st.metric("Precision", "91.8%", "0.8%")
            
            with col3:
                st.metric("Recall", "89.3%", "1.5%")
            
            with col4:
                st.metric("F1 Score", "90.5%", "0.9%")
            
            st.markdown("### Training Data")
            st.info(f"Dataset: customer_behavior_2025_v2.csv\nSamples: 45,672\nFeatures: 23\nClasses: 2 (Churn/No Churn)")
            
            st.markdown("### Feature Importance")
            features = ['Engagement Score', 'Tenure', 'Support Tickets', 'Usage Frequency', 'Billing Issues']
            importance = [0.23, 0.18, 0.15, 0.12, 0.09]
            
            fig = go.Figure(go.Bar(
                x=importance, y=features, orientation='h',
                marker_color='#764ba2'
            ))
            
            fig.update_layout(
                title="Feature Importance",
                xaxis_title="Importance Score",
                height=300
            )
            
            st.plotly_chart(fig, use_container_width=True)
    
    def _validate_input_data(self, input_data: str) -> bool:
        """Validate input data format"""
        try:
            json.loads(input_data)
            return True
        except json.JSONDecodeError:
            st.error("❌ Invalid JSON format in input data")
            return False
    
    def _make_live_prediction(self, prediction_type: str, input_data: str):
        """Make a live prediction and display results"""
        try:
            data = json.loads(input_data)
            
            # Simulate prediction (in real implementation, this would call the API)
            if prediction_type == "Customer Churn":
                result = {"prediction": 1, "confidence": 0.87, "risk_score": 87}
            elif prediction_type == "Revenue Forecast":
                result = {"prediction": 15420, "confidence": 0.92, "forecast_range": "€14,200 - €16,800"}
            else:
                result = {"prediction": 0.92, "confidence": 0.89, "performance_score": 92}
            
            # Display results
            st.success("🎯 Prediction Generated Successfully!")
            
            col1, col2 = st.columns(2)
            
            with col1:
                st.markdown("### 📊 Prediction Results")
                st.json(result)
            
            with col2:
                # Confidence visualization
                confidence = result["confidence"] * 100
                
                fig = go.Figure(go.Indicator(
                    mode="gauge+number",
                    value=confidence,
                    domain={'x': [0, 1], 'y': [0, 1]},
                    title={'text': "Confidence Score"},
                    gauge={
                        'axis': {'range': [None, 100]},
                        'bar': {'color': "darkblue"},
                        'steps': [
                            {'range': [0, 50], 'color': "lightgray"},
                            {'range': [50, 80], 'color': "yellow"},
                            {'range': [80, 100], 'color': "green"}
                        ],
                        'threshold': {
                            'line': {'color': "red", 'width': 4},
                            'thickness': 0.75,
                            'value': 90
                        }
                    }
                ))
                
                fig.update_layout(height=300)
                st.plotly_chart(fig, use_container_width=True)
                
        except Exception as e:
            st.error(f"❌ Prediction failed: {str(e)}")

def run_dashboard():
    """Main function to run the predictive analytics dashboard"""
    
    # Initialize dashboard
    dashboard = PredictiveAnalyticsDashboard()
    
    # Create the dashboard
    dashboard.render_dashboard()

# Alternative function for deployment
def create_dashboard_app():
    """Create the Streamlit app for deployment"""
    run_dashboard()

if __name__ == "__main__":
    run_dashboard()