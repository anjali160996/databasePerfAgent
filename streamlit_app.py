import streamlit as st
import os
import json
from dotenv import load_dotenv
from ai_agent import DatabasePerformanceAgent
import pandas as pd
from typing import Dict, List
import plotly.express as px
import plotly.graph_objects as go
from decimal import Decimal

# Load environment variables
load_dotenv()

def safe_json_dumps(obj, **kwargs):
    """Safely serialize objects to JSON with proper error handling"""
    try:
        # Handle Decimal types and other non-serializable objects
        if isinstance(obj, dict):
            # Recursively handle nested dictionaries
            cleaned_obj = {}
            for key, value in obj.items():
                if isinstance(value, Decimal):
                    cleaned_obj[key] = float(value)
                elif isinstance(value, dict):
                    cleaned_obj[key] = safe_json_dumps(value)
                elif isinstance(value, list):
                    cleaned_obj[key] = [safe_json_dumps(item) if isinstance(item, (dict, list)) else 
                                      (float(item) if isinstance(item, Decimal) else item) for item in value]
                else:
                    cleaned_obj[key] = value
            return json.dumps(cleaned_obj, **kwargs)
        elif isinstance(obj, list):
            # Handle lists
            cleaned_list = []
            for item in obj:
                if isinstance(item, (dict, list)):
                    cleaned_list.append(safe_json_dumps(item))
                elif isinstance(item, Decimal):
                    cleaned_list.append(float(item))
                else:
                    cleaned_list.append(item)
            return json.dumps(cleaned_list, **kwargs)
        else:
            return json.dumps(obj, **kwargs)
    except Exception as e:
        st.warning(f"JSON serialization failed: {e}")
        # Fallback: convert to string representation
        try:
            return json.dumps(str(obj), **kwargs)
        except Exception:
            return json.dumps("Serialization error", **kwargs)

# Page configuration
st.set_page_config(
    page_title="PostgreSQL Performance AI Agent",
    page_icon="🚀",
    layout="wide",
    initial_sidebar_state="expanded"
)

# Custom CSS
st.markdown("""
<style>
    .main-header {
        font-size: 2.5rem;
        font-weight: bold;
        color: #1f77b4;
        text-align: center;
        margin-bottom: 2rem;
    }
    .metric-card {
        background-color: #f0f2f6;
        padding: 1rem;
        border-radius: 0.5rem;
        border-left: 4px solid #1f77b4;
    }
    .recommendation-card {
        background-color: #fff;
        padding: 1rem;
        border-radius: 0.5rem;
        border: 1px solid #e0e0e0;
        margin-bottom: 1rem;
    }
    .critical { border-left: 4px solid #d62728; }
    .high { border-left: 4px solid #ff7f0e; }
    .medium { border-left: 4px solid #ffbb78; }
    .low { border-left: 4px solid #2ca02c; }
</style>
""", unsafe_allow_html=True)

def main():
    st.markdown('<h1 class="main-header">🚀 PostgreSQL Performance AI Agent</h1>', unsafe_allow_html=True)
    
    # Sidebar configuration
    st.sidebar.header("Configuration")
    
    # Groq API Key
    groq_api_key = st.sidebar.text_input(
        "Groq API Key",
        value=os.getenv('GROQ_API_KEY', ''),
        type="password",
        help="Enter your Groq API key"
    )
    
    # Database connection
    st.sidebar.subheader("Database Connection")
    
    db_host = st.sidebar.text_input("Host", value=os.getenv('DB_HOST', 'localhost'))
    db_port = st.sidebar.text_input("Port", value=os.getenv('DB_PORT', '5432'))
    db_name = st.sidebar.text_input("Database", value=os.getenv('DB_NAME', ''))
    db_user = st.sidebar.text_input("Username", value=os.getenv('DB_USER', ''))
    db_password = st.sidebar.text_input("Password", value=os.getenv('DB_PASSWORD', ''), type="password")
    
    # Connection string
    if all([db_host, db_port, db_name, db_user, db_password]):
        connection_string = f"postgresql://{db_user}:{db_password}@{db_host}:{db_port}/{db_name}"
    else:
        connection_string = None
    
    # Main content
    if not groq_api_key:
        st.error("⚠️ Please enter your Groq API key in the sidebar")
        st.info("You can get a free API key from [Groq](https://console.groq.com/)")
        return
    
    if not connection_string:
        st.error("⚠️ Please complete the database connection details in the sidebar")
        return
    
    # Initialize agent
    if 'agent' not in st.session_state:
        st.session_state.agent = None
        st.session_state.performance_data = None
        st.session_state.recommendations = None
    
    # Connect button
    if st.sidebar.button("🔌 Connect to Database", type="primary"):
        with st.spinner("Connecting to database..."):
            try:
                agent = DatabasePerformanceAgent(groq_api_key)
                if agent.connect_database(connection_string):
                    st.session_state.agent = agent
                    st.success("✅ Successfully connected to database!")
                else:
                    st.error("❌ Failed to connect to database")
            except Exception as e:
                st.error(f"❌ Connection error: {str(e)}")
    
    # Disconnect button
    if st.session_state.agent and st.sidebar.button("🔌 Disconnect"):
        st.session_state.agent.disconnect_database()
        st.session_state.agent = None
        st.session_state.performance_data = None
        st.session_state.recommendations = None
        st.success("✅ Disconnected from database")
        st.rerun()
    
    # Main analysis section
    if st.session_state.agent:
        st.header("📊 Performance Analysis")
        
        col1, col2 = st.columns([1, 1])
        
        with col1:
            if st.button("🔍 Run Performance Analysis", type="primary"):
                with st.spinner("Analyzing database performance..."):
                    try:
                        performance_data = st.session_state.agent.analyze_performance()
                        st.session_state.performance_data = performance_data
                        st.success("✅ Analysis complete!")
                    except Exception as e:
                        st.error(f"❌ Analysis failed: {str(e)}")
        
        with col2:
            if st.button("🤖 Get AI Recommendations", type="primary", disabled=not st.session_state.performance_data):
                with st.spinner("Getting AI recommendations..."):
                    try:
                        recommendations = st.session_state.agent.get_ai_recommendations(
                            st.session_state.performance_data
                        )
                        st.session_state.recommendations = recommendations
                        st.success(f"✅ Generated {len(recommendations)} recommendations!")
                    except Exception as e:
                        st.error(f"❌ Failed to get recommendations: {str(e)}")
        
        # Display results
        if st.session_state.performance_data:
            display_performance_data(st.session_state.performance_data)
        
        if st.session_state.recommendations:
            display_recommendations(st.session_state.recommendations)
            
            # Generate and download reports
            col1, col2, col3 = st.columns(3)
            
            with col1:
                if st.button("📄 Download Summary Report"):
                    summary = st.session_state.agent.get_summary_report(
                        st.session_state.performance_data,
                        st.session_state.recommendations
                    )
                    st.download_button(
                        label="📄 Download Summary Report",
                        data=summary,
                        file_name="performance_summary.md",
                        mime="text/markdown"
                    )
            
            with col2:
                if st.button("⚡ Download Optimization Script"):
                    script = st.session_state.agent.generate_optimization_script(
                        st.session_state.recommendations
                    )
                    st.download_button(
                        label="⚡ Download Optimization Script",
                        data=script,
                        file_name="optimization_script.sql",
                        mime="text/plain"
                    )
            
            with col3:
                if st.button("📊 Download Performance Data"):
                    json_data = safe_json_dumps(st.session_state.performance_data, indent=2)
                    st.download_button(
                        label="📊 Download Performance Data",
                        data=json_data,
                        file_name="performance_data.json",
                        mime="application/json"
                    )
    else:
        st.info("👈 Use the sidebar to configure your database connection and Groq API key")

def display_performance_data(data: Dict):
    """Display performance data in a user-friendly format"""
    st.header("📈 Performance Metrics")
    
    # Database overview
    if data.get('database_info'):
        db_info = data['database_info']
        col1, col2, col3, col4 = st.columns(4)
        
        with col1:
            st.metric("Database", db_info.get('database_name', 'Unknown'))
        with col2:
            st.metric("Max Connections", db_info.get('max_connections', 'Unknown'))
        with col3:
            st.metric("Shared Buffers", db_info.get('shared_buffers', 'Unknown'))
        with col4:
            st.metric("Work Memory", db_info.get('work_mem', 'Unknown'))
    
    # Table statistics
    if data.get('table_statistics'):
        st.subheader("📋 Table Statistics")
        
        # Convert to DataFrame for better display
        tables_df = pd.DataFrame([vars(t) for t in data['table_statistics']])
        
        # Size distribution chart
        if not tables_df.empty:
            fig = px.bar(
                tables_df.head(10),
                x='table_name',
                y='size_mb',
                title="Table Sizes (Top 10)",
                labels={'size_mb': 'Size (MB)', 'table_name': 'Table Name'}
            )
            st.plotly_chart(fig, use_container_width=True)
            
            # Table details
            st.dataframe(
                tables_df[['table_name', 'row_count', 'size_mb', 'index_count']].head(20),
                use_container_width=True
            )
    
    # Query statistics
    if data.get('query_statistics'):
        st.subheader("⚡ Query Performance")
        
        queries_df = pd.DataFrame([vars(q) for q in data['query_statistics'][:20]])
        
        if not queries_df.empty:
            # Query time distribution
            fig = px.scatter(
                queries_df.head(20),
                x='calls',
                y='mean_time',
                size='total_time',
                hover_data=['query'],
                title="Query Performance: Calls vs Mean Time",
                labels={'calls': 'Number of Calls', 'mean_time': 'Mean Time (ms)'}
            )
            st.plotly_chart(fig, use_container_width=True)
            
            # Slow queries table
            st.dataframe(
                queries_df[['query', 'calls', 'mean_time', 'total_time']].head(10),
                use_container_width=True
            )
    
    # Index statistics
    if data.get('index_statistics'):
        st.subheader("🔍 Index Analysis")
        
        indexes_df = pd.DataFrame([vars(i) for i in data['index_statistics']])
        
        if not indexes_df.empty:
            # Index size distribution
            fig = px.pie(
                indexes_df.head(10),
                values='index_size_mb',
                names='index_name',
                title="Index Size Distribution (Top 10)"
            )
            st.plotly_chart(fig, use_container_width=True)
            
            # Index details
            st.dataframe(
                indexes_df[['table_name', 'index_name', 'index_size_mb', 'is_unique', 'is_primary']].head(20),
                use_container_width=True
            )

def display_recommendations(recommendations: List):
    """Display AI recommendations in a user-friendly format"""
    st.header("🤖 AI Recommendations")
    
    # Group by severity
    severity_colors = {
        'Critical': 'critical',
        'High': 'high',
        'Medium': 'medium',
        'Low': 'low'
    }
    
    for severity in ['Critical', 'High', 'Medium', 'Low']:
        severity_recs = [r for r in recommendations if r.severity == severity]
        
        if severity_recs:
            st.subheader(f"🔴 {severity} Priority Issues")
            
            for rec in severity_recs:
                css_class = severity_colors.get(rec.severity, 'medium')
                
                st.markdown(f"""
                <div class="recommendation-card {css_class}">
                    <h4>{rec.issue_type}</h4>
                    <p><strong>Description:</strong> {rec.description}</p>
                    <p><strong>Recommendation:</strong> {rec.recommendation}</p>
                    <p><strong>Expected Impact:</strong> {rec.expected_impact}</p>
                    {f'<p><strong>SQL Command:</strong> <code>{rec.sql_command}</code></p>' if rec.sql_command else ''}
                </div>
                """, unsafe_allow_html=True)

if __name__ == "__main__":
    main()

