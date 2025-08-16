# 🚀 PostgreSQL Performance AI Agent

A LangChain-based AI agent that integrates with Groq to analyze PostgreSQL databases for performance issues and suggest optimization improvements.

## ✨ Features

- **🔍 Comprehensive Database Analysis**: Analyzes table statistics, query performance, indexes, and identifies potential bottlenecks
- **🤖 AI-Powered Recommendations**: Uses Groq's LLM to provide intelligent, actionable optimization suggestions
- **📊 Performance Metrics**: Collects detailed performance data from PostgreSQL system catalogs
- **⚡ Query Analysis**: Identifies slow queries and suggests optimizations
- **🔍 Index Optimization**: Recommends missing indexes and identifies unused ones
- **📈 Visual Reports**: Generates comprehensive reports with charts and visualizations
- **💻 Multiple Interfaces**: Command-line tool and Streamlit web application
- **📝 SQL Scripts**: Automatically generates optimization SQL scripts

## 🏗️ Architecture

The application consists of three main components:

1. **`database_analyzer.py`** - Core PostgreSQL analysis engine
2. **`ai_agent.py`** - LangChain-based AI agent using Groq
3. **`streamlit_app.py`** - Web-based user interface
4. **`main.py`** - Command-line interface

## 🚀 Quick Start

### Prerequisites

- **Python**: 3.8+ (3.8-3.11 use `requirements.txt`, 3.12+ use `requirements-py312.txt`)
- PostgreSQL database with access to system catalogs
- Groq API key (free at [console.groq.com](https://console.groq.com/))

### Installation

1. **Clone the repository**
   ```bash
   git clone <repository-url>
   cd DatabaseAgent
   ```

2. **Install dependencies**
   
   **For Python 3.8-3.11:**
   ```bash
   pip install -r requirements.txt
   ```
   
   **For Python 3.12+:**
   ```bash
   pip install -r requirements-py312.txt
   ```

3. **Set up environment variables**
   ```bash
   # Copy the example file
   cp env_example.txt .env
   
   # Edit .env with your credentials
   GROQ_API_KEY=your_groq_api_key_here
   DB_HOST=localhost
   DB_PORT=5432
   DB_NAME=your_database_name
   DB_USER=your_username
   DB_PASSWORD=your_password
   ```

### Usage

#### Command Line Interface

```bash
python main.py
```

The CLI will prompt you for database connection details if not provided in the `.env` file.

#### Web Interface

```bash
streamlit run streamlit_app.py
```

Open your browser to `http://localhost:8501` to access the web interface.

## 🔧 Configuration

### Environment Variables

| Variable | Description | Default |
|----------|-------------|---------|
| `GROQ_API_KEY` | Your Groq API key | Required |
| `DB_HOST` | PostgreSQL host | localhost |
| `DB_PORT` | PostgreSQL port | 5432 |
| `DB_NAME` | Database name | Required |
| `DB_USER` | Database username | Required |
| `DB_PASSWORD` | Database password | Required |

### Database Requirements

The agent requires access to PostgreSQL system catalogs and extensions:

```sql
-- Enable pg_stat_statements extension (if not already enabled)
CREATE EXTENSION IF NOT EXISTS pg_stat_statements;

-- Ensure the user has access to system catalogs
GRANT SELECT ON ALL TABLES IN SCHEMA pg_stat TO your_user;
GRANT SELECT ON ALL TABLES IN SCHEMA pg_stats TO your_user;
```

## 📊 Analysis Capabilities

### Table Analysis
- Table sizes and row counts
- Index usage statistics
- Last vacuum and analyze timestamps
- Operation counts (inserts, updates, deletes)

### Query Performance
- Query execution statistics from `pg_stat_statements`
- Slow query identification
- Query frequency analysis
- Performance trend analysis

### Index Analysis
- Index sizes and usage patterns
- Missing index recommendations
- Unused index identification
- Index efficiency metrics

### System Health
- Database configuration parameters
- Connection statistics
- Memory usage patterns
- Maintenance schedule analysis

## 🤖 AI Recommendations

The AI agent analyzes performance data and provides:

- **Critical Issues**: Immediate attention required
- **High Priority**: Significant performance impact
- **Medium Priority**: Moderate improvements
- **Low Priority**: Minor optimizations

Each recommendation includes:
- Detailed description of the issue
- Specific action to take
- Expected performance impact
- SQL commands to implement (when applicable)

## 📁 Output Files

The application generates several output files:

- **`performance_summary.md`** - Human-readable summary report
- **`optimization_script.sql`** - SQL script with all recommendations
- **`performance_data.json`** - Raw performance data in JSON format

## 🔍 Example Analysis

Here's what a typical analysis might reveal:

```
🚀 PostgreSQL Performance Analysis AI Agent
==================================================

🔌 Connecting to PostgreSQL database...
✅ Successfully connected to database

📊 Analyzing database performance...
✅ Analysis complete! Found:
   - 25 tables
   - 18 indexes
   - 3 slow queries
   - 5 potential missing indexes

🤖 Getting AI-powered recommendations...
✅ Generated 8 recommendations

📝 Generating reports...
✅ Summary report saved to 'performance_summary.md'
✅ Optimization script saved to 'optimization_script.sql'
✅ Detailed performance data saved to 'performance_data.json'
```

## 🛠️ Troubleshooting

**⚠️ Python 3.12+ Users:** If you encounter `pkgutil.ImpImporter` errors, use `requirements-py312.txt` instead of `requirements.txt`.

For detailed troubleshooting, see [TROUBLESHOOTING.md](TROUBLESHOOTING.md).

### Common Issues

1. **Connection Errors**
   - Verify database credentials
   - Check network connectivity
   - Ensure PostgreSQL is running

2. **Permission Errors**
   - Grant necessary permissions to database user
   - Enable required extensions

3. **Groq API Errors**
   - Verify API key is correct
   - Check API quota and limits

4. **Missing Extensions**
   - Install required Python packages
   - Check Python version compatibility

### Debug Mode

Enable detailed logging by modifying the logging level in the code:

```python
logging.basicConfig(level=logging.DEBUG)
```

## 🔒 Security Considerations

- Store sensitive credentials in environment variables
- Use SSL connections for production databases
- Limit database user permissions to read-only access
- Regularly rotate API keys

## 📈 Performance Impact

The analysis queries are designed to be lightweight and non-intrusive:
- Uses system catalogs and statistics views
- Avoids expensive operations on large tables
- Minimal impact on production workloads
- Can be run during low-traffic periods

## 🤝 Contributing

Contributions are welcome! Please feel free to submit pull requests or open issues for:

- Bug reports
- Feature requests
- Performance improvements
- Documentation updates

## 📄 License

This project is licensed under the MIT License - see the LICENSE file for details.

## 🙏 Acknowledgments

- [LangChain](https://langchain.com/) for the AI framework
- [Groq](https://groq.com/) for the LLM API
- [PostgreSQL](https://www.postgresql.org/) community for the excellent database
- [Streamlit](https://streamlit.io/) for the web interface framework

## 📞 Support

For support and questions:
- Open an issue on GitHub
- Check the troubleshooting section
- Review the code comments for implementation details

---

**Happy optimizing! 🚀**