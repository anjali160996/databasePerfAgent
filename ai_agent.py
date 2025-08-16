import os
import json
from typing import Dict, List, Optional
from langchain_groq import ChatGroq
from langchain.schema import HumanMessage, SystemMessage
from langchain.prompts import PromptTemplate
from langchain.chains import LLMChain
from langchain.output_parsers import PydanticOutputParser
from pydantic import BaseModel, Field
from database_analyzer import DatabaseAnalyzer
import logging
from decimal import Decimal

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

class DecimalEncoder(json.JSONEncoder):
    """Custom JSON encoder to handle Decimal types from PostgreSQL"""
    def default(self, obj):
        if isinstance(obj, Decimal):
            return float(obj)
        elif hasattr(obj, '__dict__'):
            # Handle dataclass objects
            return obj.__dict__
        elif hasattr(obj, 'isoformat'):
            # Handle datetime objects
            return obj.isoformat()
        return super().default(obj)

def safe_json_dumps(obj, **kwargs):
    """Safely serialize objects to JSON with proper error handling"""
    try:
        return json.dumps(obj, cls=DecimalEncoder, **kwargs)
    except Exception as e:
        logger.warning(f"JSON serialization failed for object: {e}")
        # Fallback: convert to string representation
        try:
            return json.dumps(str(obj), **kwargs)
        except Exception:
            return json.dumps("Serialization error", **kwargs)

class PerformanceRecommendation(BaseModel):
    """Structured output for performance recommendations"""
    issue_type: str = Field(description="Type of performance issue identified")
    severity: str = Field(description="Severity level: Critical, High, Medium, Low")
    description: str = Field(description="Detailed description of the issue")
    recommendation: str = Field(description="Specific recommendation to fix the issue")
    sql_command: Optional[str] = Field(default=None, description="SQL command to implement the fix")
    expected_impact: str = Field(description="Expected impact of implementing the recommendation")

class DatabasePerformanceAgent:
    """AI agent for PostgreSQL performance analysis and optimization"""
    
    def __init__(self, groq_api_key: str):
        """Initialize the AI agent with Groq API key"""
        self.llm = ChatGroq(
            groq_api_key=groq_api_key,
            model_name="llama3-70b-8192"  # Using Llama 3 70B model for best performance
        )
        self.analyzer = None
        
    def connect_database(self, connection_string: str) -> bool:
        """Connect to the target PostgreSQL database"""
        try:
            self.analyzer = DatabaseAnalyzer(connection_string)
            return self.analyzer.connect()
        except Exception as e:
            logger.error(f"Failed to connect to database: {e}")
            return False
    
    def disconnect_database(self):
        """Disconnect from the database"""
        if self.analyzer:
            self.analyzer.disconnect()
    
    def analyze_performance(self) -> Dict:
        """Analyze database performance and return comprehensive report"""
        if not self.analyzer:
            raise ValueError("Database not connected. Call connect_database() first.")
        
        logger.info("Starting comprehensive database performance analysis...")
        return self.analyzer.generate_performance_report()
    
    def get_ai_recommendations(self, performance_data: Dict) -> List[PerformanceRecommendation]:
        """Get AI-powered recommendations based on performance analysis"""
        
        # Create a comprehensive prompt for the AI
        system_prompt = """You are a PostgreSQL performance optimization expert. Analyze the provided database performance data and provide specific, actionable recommendations.

Your analysis should focus on:
1. Identifying performance bottlenecks
2. Suggesting appropriate indexes
3. Recommending query optimizations
4. Suggesting configuration improvements
5. Identifying maintenance needs

IMPORTANT: Structure your response with clear sections for each recommendation. For each recommendation, include:
- Issue Type: Brief description of the problem
- Severity: Critical, High, Medium, or Low
- Description: Detailed explanation of the issue
- Recommendation: Specific action to take
- SQL Command: SQL statement to implement the fix (if applicable, otherwise leave blank)
- Expected Impact: What improvement to expect

Provide recommendations in order of priority (Critical first, then High, Medium, Low) and include specific SQL commands where applicable."""

        # Format the performance data for the AI
        analysis_prompt = f"""
Please analyze the following PostgreSQL database performance data and provide optimization recommendations:

DATABASE INFO:
{safe_json_dumps(performance_data.get('database_info', {}), indent=2)}

TABLE STATISTICS:
{safe_json_dumps([vars(t) for t in performance_data.get('table_statistics', [])], indent=2)}

QUERY STATISTICS (Top 10):
{safe_json_dumps([vars(q) for q in performance_data.get('query_statistics', [])[:10]], indent=2)}

INDEX STATISTICS:
{safe_json_dumps([vars(i) for i in performance_data.get('index_statistics', [])], indent=2)}

SLOW QUERIES:
{safe_json_dumps([vars(q) for q in performance_data.get('slow_queries', [])], indent=2)}

MISSING INDEXES:
{safe_json_dumps(performance_data.get('missing_indexes', []), indent=2)}

TABLE BLOAT:
{safe_json_dumps(performance_data.get('table_bloat', []), indent=2)}

Based on this data, provide specific, actionable recommendations for improving database performance. Focus on the most impactful changes first."""

        try:
            # Create messages for the LLM
            messages = [
                SystemMessage(content=system_prompt),
                HumanMessage(content=analysis_prompt)
            ]
            
            # Get response from Groq
            response = self.llm.invoke(messages)
            
            # Parse the response and extract recommendations
            recommendations = self._parse_ai_response(response.content)
            
            logger.info(f"Generated {len(recommendations)} AI recommendations")
            return recommendations
            
        except Exception as e:
            logger.error(f"Error getting AI recommendations: {e}")
            return []
    
    def _parse_ai_response(self, response: str) -> List[PerformanceRecommendation]:
        """Parse the AI response and extract structured recommendations"""
        try:
            # Try to extract JSON-like recommendations from the response
            recommendations = []
            
            # Split response into sections and look for recommendation patterns
            lines = response.split('\n')
            current_rec = {}
            
            for line in lines:
                line = line.strip()
                if line.startswith('**') and line.endswith('**'):
                    # New recommendation section
                    if current_rec and len(current_rec) >= 4:  # Need at least 4 fields
                        try:
                            # Ensure all required fields are present
                            if 'issue_type' not in current_rec:
                                current_rec['issue_type'] = "Performance Issue"
                            if 'severity' not in current_rec:
                                current_rec['severity'] = "Medium"
                            if 'description' not in current_rec:
                                current_rec['description'] = "Performance optimization needed"
                            if 'recommendation' not in current_rec:
                                current_rec['recommendation'] = "Review and optimize"
                            if 'expected_impact' not in current_rec:
                                current_rec['expected_impact'] = "Moderate improvement"
                            if 'sql_command' not in current_rec:
                                current_rec['sql_command'] = None
                            
                            rec = PerformanceRecommendation(**current_rec)
                            recommendations.append(rec)
                        except Exception as parse_error:
                            logger.warning(f"Failed to parse recommendation: {parse_error}")
                            pass
                    current_rec = {}
                    current_rec['issue_type'] = line.strip('*')
                elif ':' in line and not line.startswith('#'):
                    parts = line.split(':', 1)
                    if len(parts) == 2:
                        key = parts[0].strip().lower().replace(' ', '_')
                        value = parts[1].strip()
                        if key in ['severity', 'description', 'recommendation', 'sql_command', 'expected_impact']:
                            current_rec[key] = value
            
            # Add the last recommendation if it exists
            if current_rec and len(current_rec) >= 4:
                try:
                    # Ensure all required fields are present
                    if 'issue_type' not in current_rec:
                        current_rec['issue_type'] = "Performance Issue"
                    if 'severity' not in current_rec:
                        current_rec['severity'] = "Medium"
                    if 'description' not in current_rec:
                        current_rec['description'] = "Performance optimization needed"
                    if 'recommendation' not in current_rec:
                        current_rec['recommendation'] = "Review and optimize"
                    if 'expected_impact' not in current_rec:
                        current_rec['expected_impact'] = "Moderate improvement"
                    if 'sql_command' not in current_rec:
                        current_rec['sql_command'] = None
                    
                    rec = PerformanceRecommendation(**current_rec)
                    recommendations.append(rec)
                except Exception as parse_error:
                    logger.warning(f"Failed to parse last recommendation: {parse_error}")
                    pass
            
            # If parsing failed, create a general recommendation
            if not recommendations:
                general_rec = PerformanceRecommendation(
                    issue_type="General Performance Analysis",
                    severity="Medium",
                    description="AI analysis completed. Review the detailed performance data for specific optimization opportunities.",
                    recommendation="Consider implementing the identified missing indexes and addressing table bloat issues.",
                    sql_command=None,
                    expected_impact="Moderate performance improvement across multiple queries."
                )
                recommendations.append(general_rec)
            
            return recommendations
            
        except Exception as e:
            logger.error(f"Error parsing AI response: {e}")
            # Return a fallback recommendation
            fallback = PerformanceRecommendation(
                issue_type="Analysis Error",
                severity="Low",
                description="Unable to parse AI recommendations due to formatting issues.",
                recommendation="Review the raw performance data manually for optimization opportunities.",
                expected_impact="Manual analysis required."
            )
            return [fallback]
    
    def generate_optimization_script(self, recommendations: List[PerformanceRecommendation]) -> str:
        """Generate SQL script for implementing recommendations"""
        script_lines = [
            "-- PostgreSQL Performance Optimization Script",
            "-- Generated by AI Agent based on performance analysis",
            "-- Execute with caution and test in development first",
            "",
            "BEGIN;",
            ""
        ]
        
        for i, rec in enumerate(recommendations, 1):
            if rec.sql_command:
                script_lines.extend([
                    f"-- Recommendation {i}: {rec.issue_type}",
                    f"-- Severity: {rec.severity}",
                    f"-- {rec.description}",
                    f"-- Expected Impact: {rec.expected_impact}",
                    rec.sql_command,
                    ""
                ])
        
        script_lines.extend([
            "-- Review the changes and commit if satisfied",
            "COMMIT;",
            "",
            "-- If issues arise, rollback with:",
            "-- ROLLBACK;"
        ])
        
        return "\n".join(script_lines)
    
    def get_summary_report(self, performance_data: Dict, recommendations: List[PerformanceRecommendation]) -> str:
        """Generate a human-readable summary report"""
        
        summary = f"""
# PostgreSQL Performance Analysis Report

## Database Overview
- **Database**: {performance_data.get('database_info', {}).get('database_name', 'Unknown')}
- **Version**: {performance_data.get('database_info', {}).get('version', 'Unknown')}
- **Tables Analyzed**: {len(performance_data.get('table_statistics', []))}
- **Total Indexes**: {len(performance_data.get('index_statistics', []))}

## Performance Issues Identified
- **Slow Queries**: {len(performance_data.get('slow_queries', []))}
- **Missing Indexes**: {len(performance_data.get('missing_indexes', []))}
- **Tables with Bloat**: {len(performance_data.get('table_bloat', []))}

## AI Recommendations
"""
        
        # Group recommendations by severity
        by_severity = {}
        for rec in recommendations:
            if rec.severity not in by_severity:
                by_severity[rec.severity] = []
            by_severity[rec.severity].append(rec)
        
        for severity in ['Critical', 'High', 'Medium', 'Low']:
            if severity in by_severity:
                summary += f"\n### {severity} Priority Issues\n"
                for rec in by_severity[severity]:
                    summary += f"- **{rec.issue_type}**: {rec.description}\n"
                    summary += f"  - Recommendation: {rec.recommendation}\n"
                    summary += f"  - Expected Impact: {rec.expected_impact}\n\n"
        
        summary += "\n## Next Steps\n"
        summary += "1. Review all recommendations carefully\n"
        summary += "2. Test changes in development environment first\n"
        summary += "3. Implement changes during maintenance windows\n"
        summary += "4. Monitor performance improvements\n"
        
        return summary
