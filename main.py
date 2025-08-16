#!/usr/bin/env python3
"""
PostgreSQL Performance Analysis AI Agent
Main application entry point
"""

import os
import sys
from dotenv import load_dotenv
from ai_agent import DatabasePerformanceAgent
import logging
from decimal import Decimal

# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

def safe_json_dump(obj, file, **kwargs):
    """Safely serialize objects to JSON file with proper error handling"""
    try:
        # Handle Decimal types and other non-serializable objects
        if isinstance(obj, dict):
            # Recursively handle nested dictionaries
            cleaned_obj = {}
            for key, value in obj.items():
                if isinstance(value, Decimal):
                    cleaned_obj[key] = float(value)
                elif isinstance(value, dict):
                    cleaned_obj[key] = safe_json_dump(value, None)
                elif isinstance(value, list):
                    cleaned_obj[key] = [safe_json_dump(item, None) if isinstance(item, (dict, list)) else 
                                      (float(item) if isinstance(item, Decimal) else item) for item in value]
                else:
                    cleaned_obj[key] = value
            json.dump(cleaned_obj, file, **kwargs)
        elif isinstance(obj, list):
            # Handle lists
            cleaned_list = []
            for item in obj:
                if isinstance(item, (dict, list)):
                    cleaned_list.append(safe_json_dump(item, None))
                elif isinstance(item, Decimal):
                    cleaned_list.append(float(item))
                else:
                    cleaned_list.append(item)
            json.dump(cleaned_list, file, **kwargs)
        else:
            json.dump(obj, file, **kwargs)
    except Exception as e:
        logger.warning(f"JSON serialization failed: {e}")
        # Fallback: convert to string representation
        try:
            json.dump(str(obj), file, **kwargs)
        except Exception:
            json.dump("Serialization error", file, **kwargs)

def load_environment():
    """Load environment variables from .env file"""
    load_dotenv()
    
    # Check required environment variables
    required_vars = ['GROQ_API_KEY']
    missing_vars = [var for var in required_vars if not os.getenv(var)]
    
    if missing_vars:
        logger.error(f"Missing required environment variables: {missing_vars}")
        logger.error("Please create a .env file based on env_example.txt")
        return False
    
    return True

def get_database_connection_string():
    """Get database connection string from environment or user input"""
    # Try to get from environment first
    db_host = os.getenv('DB_HOST', 'localhost')
    db_port = os.getenv('DB_PORT', '5432')
    db_name = os.getenv('DB_NAME')
    db_user = os.getenv('DB_USER')
    db_password = os.getenv('DB_PASSWORD')
    
    if all([db_host, db_port, db_name, db_user, db_password]):
        return f"postgresql://{db_user}:{db_password}@{db_host}:{db_port}/{db_name}"
    
    # If not in environment, prompt user
    print("\n=== Database Connection Setup ===")
    db_host = input("Database host [localhost]: ").strip() or 'localhost'
    db_port = input("Database port [5432]: ").strip() or '5432'
    db_name = input("Database name: ").strip()
    db_user = input("Database username: ").strip()
    db_password = input("Database password: ").strip()
    
    if not all([db_name, db_user, db_password]):
        logger.error("Database connection details incomplete")
        return None
    
    return f"postgresql://{db_user}:{db_password}@{db_host}:{db_port}/{db_name}"

def main():
    """Main application function"""
    print("🚀 PostgreSQL Performance Analysis AI Agent")
    print("=" * 50)
    
    # Load environment variables
    if not load_environment():
        sys.exit(1)
    
    # Initialize AI agent
    groq_api_key = os.getenv('GROQ_API_KEY')
    agent = DatabasePerformanceAgent(groq_api_key)
    
    # Get database connection
    connection_string = get_database_connection_string()
    if not connection_string:
        sys.exit(1)
    
    try:
        # Connect to database
        print("\n🔌 Connecting to PostgreSQL database...")
        if not agent.connect_database(connection_string):
            logger.error("Failed to connect to database")
            sys.exit(1)
        
        print("✅ Successfully connected to database")
        
        # Perform performance analysis
        print("\n📊 Analyzing database performance...")
        performance_data = agent.analyze_performance()
        
        if not performance_data:
            logger.error("Failed to generate performance report")
            sys.exit(1)
        
        print(f"✅ Analysis complete! Found:")
        print(f"   - {len(performance_data.get('table_statistics', []))} tables")
        print(f"   - {len(performance_data.get('index_statistics', []))} indexes")
        print(f"   - {len(performance_data.get('slow_queries', []))} slow queries")
        print(f"   - {len(performance_data.get('missing_indexes', []))} potential missing indexes")
        
        # Get AI recommendations
        print("\n🤖 Getting AI-powered recommendations...")
        recommendations = agent.get_ai_recommendations(performance_data)
        
        if recommendations:
            print(f"✅ Generated {len(recommendations)} recommendations")
        else:
            print("⚠️  No specific recommendations generated")
        
        # Generate reports
        print("\n📝 Generating reports...")
        
        # Summary report
        summary = agent.get_summary_report(performance_data, recommendations)
        with open('performance_summary.md', 'w') as f:
            f.write(summary)
        print("✅ Summary report saved to 'performance_summary.md'")
        
        # Optimization script
        if recommendations:
            script = agent.generate_optimization_script(recommendations)
            with open('optimization_script.sql', 'w') as f:
                f.write(script)
            print("✅ Optimization script saved to 'optimization_script.sql'")
        
        # Detailed performance data
        import json
        with open('performance_data.json', 'w') as f:
            safe_json_dump(performance_data, f, indent=2)
        print("✅ Detailed performance data saved to 'performance_data.json'")
        
        # Display summary
        print("\n" + "=" * 50)
        print("📋 ANALYSIS SUMMARY")
        print("=" * 50)
        print(summary)
        
        print("\n🎯 Next Steps:")
        print("1. Review the generated reports")
        print("2. Test optimization scripts in development")
        print("3. Implement changes during maintenance windows")
        print("4. Monitor performance improvements")
        
    except KeyboardInterrupt:
        print("\n\n⚠️  Analysis interrupted by user")
    except Exception as e:
        logger.error(f"Unexpected error: {e}")
        sys.exit(1)
    finally:
        # Clean up
        agent.disconnect_database()
        print("\n🔌 Database connection closed")

if __name__ == "__main__":
    main()

