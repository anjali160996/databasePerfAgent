import os
import psycopg2
import pandas as pd
from typing import Dict, List, Optional, Tuple
from dataclasses import dataclass
from sqlalchemy import create_engine, text
import logging

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

@dataclass
class TableInfo:
    """Information about a database table"""
    table_name: str
    schema_name: str
    row_count: int
    size_bytes: int
    size_mb: float
    index_count: int
    last_vacuum: Optional[str]
    last_analyze: Optional[str]

@dataclass
class QueryStats:
    """Query performance statistics"""
    query: str
    calls: int
    total_time: float
    mean_time: float
    stddev_time: float
    min_time: float
    max_time: float

@dataclass
class IndexInfo:
    """Information about database indexes"""
    table_name: str
    index_name: str
    index_size: int
    index_size_mb: float
    is_unique: bool
    is_primary: bool

class DatabaseAnalyzer:
    """PostgreSQL database analyzer for performance optimization"""
    
    def __init__(self, connection_string: str):
        """Initialize with database connection string"""
        self.connection_string = connection_string
        self.engine = None
        self.connection = None
        
    def connect(self) -> bool:
        """Establish database connection"""
        try:
            self.engine = create_engine(self.connection_string)
            self.connection = self.engine.connect()
            logger.info("Successfully connected to PostgreSQL database")
            return True
        except Exception as e:
            logger.error(f"Failed to connect to database: {e}")
            return False
    
    def disconnect(self):
        """Close database connection"""
        if self.connection:
            self.connection.close()
        if self.engine:
            self.engine.dispose()
        logger.info("Database connection closed")
    
    def get_database_info(self) -> Dict:
        """Get basic database information"""
        try:
            query = """
            SELECT 
                current_database() as database_name,
                version() as version,
                current_setting('max_connections') as max_connections,
                current_setting('shared_buffers') as shared_buffers,
                current_setting('work_mem') as work_mem,
                current_setting('maintenance_work_mem') as maintenance_work_mem
            """
            result = self.connection.execute(text(query))
            row = result.fetchone()
            if row:
                return {
                    'database_name': row[0],
                    'version': row[1],
                    'max_connections': row[2],
                    'shared_buffers': row[3],
                    'work_mem': row[4],
                    'maintenance_work_mem': row[5]
                }
            return {}
        except Exception as e:
            logger.error(f"Error getting database info: {e}")
            # Rollback any failed transaction
            try:
                self.connection.rollback()
            except Exception:
                pass
            return {}
    
    def get_table_statistics(self) -> List[TableInfo]:
        """Get detailed statistics for all tables"""
        try:
            query = """
            SELECT 
                schemaname,
                relname,
                COALESCE(n_tup_ins, 0) + COALESCE(n_tup_upd, 0) + COALESCE(n_tup_del, 0) as total_operations,
                COALESCE(n_live_tup, 0) as row_count,
                COALESCE(pg_total_relation_size(schemaname||'.'||relname), 0) as size_bytes,
                COALESCE(pg_total_relation_size(schemaname||'.'||relname), 0) / 1024.0 / 1024.0 as size_mb,
                (SELECT COUNT(*) FROM pg_indexes WHERE tablename = t.relname AND schemaname = t.schemaname) as index_count,
                last_vacuum,
                last_analyze
            FROM pg_stat_user_tables t
            ORDER BY size_bytes DESC
            """
            result = self.connection.execute(text(query))
            
            tables = []
            for row in result.fetchall():
                try:
                    table = TableInfo(
                        table_name=row.relname,
                        schema_name=row.schemaname,
                        row_count=row.row_count or 0,
                        size_bytes=row.size_bytes or 0,
                        size_mb=row.size_mb or 0.0,
                        index_count=row.index_count or 0,
                        last_vacuum=row.last_vacuum,
                        last_analyze=row.last_analyze
                    )
                    tables.append(table)
                except Exception as row_error:
                    logger.warning(f"Error processing table row {row.relname}: {row_error}")
                    continue
            
            return tables
        except Exception as e:
            logger.error(f"Error getting table statistics: {e}")
            # Rollback any failed transaction
            try:
                self.connection.rollback()
            except Exception:
                pass
            return []
    
    def get_query_statistics(self, limit: int = 100) -> List[QueryStats]:
        """Get query performance statistics from pg_stat_statements"""
        try:
            # Check if pg_stat_statements extension exists
            check_extension = """
            SELECT 1 FROM pg_extension WHERE extname = 'pg_stat_statements'
            """
            try:
                ext_result = self.connection.execute(text(check_extension))
                if not ext_result.fetchone():
                    logger.warning("pg_stat_statements extension not found. Query statistics will be empty.")
                    return []
            except Exception as e:
                logger.warning(f"Could not check pg_stat_statements extension: {e}. Query statistics will be empty.")
                return []
            
            # Try newer PostgreSQL column names first (PostgreSQL 13+)
            query = """
            SELECT 
                query,
                calls,
                total_exec_time as total_time,
                mean_exec_time as mean_time,
                stddev_exec_time as stddev_time,
                min_exec_time as min_time,
                max_exec_time as max_time
            FROM pg_stat_statements
            ORDER BY total_exec_time DESC
            LIMIT :limit
            """
            
            try:
                result = self.connection.execute(text(query), {"limit": limit})
                logger.info("Using PostgreSQL 13+ column names for pg_stat_statements")
            except Exception as e1:
                logger.info(f"New column names failed, trying old ones: {e1}")
                # Fallback to older PostgreSQL column names (PostgreSQL 12 and earlier)
                query = """
                SELECT 
                    query,
                    calls,
                    total_time,
                    mean_time,
                    stddev_time,
                    min_time,
                    max_time
                FROM pg_stat_statements
                ORDER BY total_time DESC
                LIMIT :limit
                """
                try:
                    result = self.connection.execute(text(query), {"limit": limit})
                    logger.info("Using PostgreSQL 12- column names for pg_stat_statements")
                except Exception as e2:
                    logger.error(f"Both column name versions failed: {e1}, {e2}")
                    return []
            
            queries = []
            for row in result.fetchall():
                try:
                    query_stat = QueryStats(
                        query=row.query[:200] + "..." if len(row.query) > 200 else row.query,
                        calls=row.calls,
                        total_time=row.total_time,
                        mean_time=row.mean_time,
                        stddev_time=row.stddev_time,
                        min_time=row.min_time,
                        max_time=row.max_time
                    )
                    queries.append(query_stat)
                except Exception as row_error:
                    logger.warning(f"Error processing query row: {row_error}")
                    continue
            
            return queries
        except Exception as e:
            logger.error(f"Error getting query statistics: {e}")
            # Rollback any failed transaction
            try:
                self.connection.rollback()
            except Exception:
                pass
            return []
    
    def get_index_statistics(self) -> List[IndexInfo]:
        """Get information about database indexes"""
        try:
            # Use the actual system catalogs to get index information
            query = """
            SELECT 
                t.relname,
                i.indexname,
                COALESCE(pg_relation_size(i.indexname::regclass), 0) as index_size,
                COALESCE(pg_relation_size(i.indexname::regclass), 0) / 1024.0 / 1024.0 as index_size_mb,
                CASE WHEN i.indexdef LIKE '%UNIQUE%' THEN true ELSE false END as is_unique,
                CASE WHEN i.indexdef LIKE '%PRIMARY KEY%' THEN true ELSE false END as is_primary
            FROM pg_indexes i
            JOIN pg_stat_user_tables t ON i.tablename = t.relname
            ORDER BY index_size DESC
            """
            
            try:
                result = self.connection.execute(text(query))
                logger.info("Successfully retrieved index statistics with size information")
            except Exception as e1:
                logger.info(f"pg_relation_size failed, trying alternative approach: {e1}")
                # Fallback to a simpler query without size information
                query = """
                SELECT 
                    t.relname,
                    i.indexname,
                    0 as index_size,
                    0.0 as index_size_mb,
                    CASE WHEN i.indexdef LIKE '%UNIQUE%' THEN true ELSE false END as is_unique,
                    CASE WHEN i.indexdef LIKE '%PRIMARY KEY%' THEN true ELSE false END as is_primary
                FROM pg_indexes i
                JOIN pg_stat_user_tables t ON i.tablename = t.relname
                ORDER BY i.indexname
                """
                result = self.connection.execute(text(query))
                logger.info("Using fallback index statistics without size information")
            
            indexes = []
            for row in result.fetchall():
                try:
                    index = IndexInfo(
                        table_name=row.relname,
                        index_name=row.indexname,
                        index_size=row.index_size or 0,
                        index_size_mb=row.index_size_mb or 0.0,
                        is_unique=row.is_unique,
                        is_primary=row.is_primary
                    )
                    indexes.append(index)
                except Exception as row_error:
                    logger.warning(f"Error processing index row {row.indexname}: {row_error}")
                    continue
            
            return indexes
        except Exception as e:
            logger.error(f"Error getting index statistics: {e}")
            # Rollback any failed transaction
            try:
                self.connection.rollback()
            except Exception:
                pass
            return []
    
    def get_slow_queries(self, threshold_ms: float = 1000.0) -> List[QueryStats]:
        """Get queries that exceed a time threshold"""
        try:
            # Check if pg_stat_statements extension exists
            check_extension = """
            SELECT 1 FROM pg_extension WHERE extname = 'pg_stat_statements'
            """
            try:
                ext_result = self.connection.execute(text(check_extension))
                if not ext_result.fetchone():
                    logger.warning("pg_stat_statements extension not found. Slow query analysis will be empty.")
                    return []
            except Exception:
                logger.warning("Could not check pg_stat_statements extension. Slow query analysis will be empty.")
                return []
            
            # Try newer PostgreSQL column names first (PostgreSQL 13+)
            query = """
            SELECT 
                query,
                calls,
                total_exec_time as total_time,
                mean_exec_time as mean_time,
                stddev_exec_time as stddev_time,
                min_exec_time as min_time,
                max_exec_time as max_time
            FROM pg_stat_statements
            WHERE mean_exec_time > :threshold
            ORDER BY mean_exec_time DESC
            """
            
            try:
                result = self.connection.execute(text(query), {"threshold": threshold_ms})
                logger.info("Using PostgreSQL 13+ column names for slow queries")
            except Exception as e1:
                logger.info(f"New column names failed for slow queries, trying old ones: {e1}")
                # Fallback to older PostgreSQL column names (PostgreSQL 12 and earlier)
                query = """
                SELECT 
                    query,
                    calls,
                    total_time,
                    mean_time,
                    stddev_time,
                    min_time,
                    max_time
                FROM pg_stat_statements
                WHERE mean_time > :threshold
                ORDER BY mean_time DESC
                """
                try:
                    result = self.connection.execute(text(query), {"threshold": threshold_ms})
                    logger.info("Using PostgreSQL 12- column names for slow queries")
                except Exception as e2:
                    logger.error(f"Both column name versions failed for slow queries: {e1}, {e2}")
                    return []
            
            slow_queries = []
            for row in result.fetchall():
                query_stat = QueryStats(
                    query=row.query[:200] + "..." if len(row.query) > 200 else row.query,
                    calls=row.calls,
                    total_time=row.total_time,
                    mean_time=row.mean_time,
                    stddev_time=row.stddev_time,
                    min_time=row.min_time,
                    max_time=row.max_time
                )
                slow_queries.append(query_stat)
            
            return slow_queries
        except Exception as e:
            logger.error(f"Error getting slow queries: {e}")
            # Rollback any failed transaction
            try:
                self.connection.rollback()
            except Exception:
                pass
            return []
    
    def get_missing_indexes(self) -> List[Dict]:
        """Identify potential missing indexes based on query patterns"""
        try:
            # First check if we have access to pg_stats
            check_access = """
            SELECT 1 FROM pg_stats LIMIT 1
            """
            try:
                self.connection.execute(text(check_access))
            except Exception as access_error:
                logger.warning(f"No access to pg_stats: {access_error}. Missing index analysis will be empty.")
                return []
            
            query = """
            SELECT 
                schemaname,
                tablename,
                attname,
                COALESCE(n_distinct, 0) as n_distinct,
                COALESCE(correlation, 0) as correlation
            FROM pg_stats
            WHERE COALESCE(n_distinct, 0) > 1000 AND COALESCE(correlation, 0) < 0.1
            ORDER BY n_distinct DESC
            """
            result = self.connection.execute(text(query))
            
            missing_indexes = []
            for row in result.fetchall():
                try:
                    missing_index = {
                        "schema": row.schemaname,
                        "table": row.tablename,
                        "column": row.attname,
                        "distinct_values": row.n_distinct,
                        "correlation": row.correlation,
                        "recommendation": f"Consider adding index on {row.schemaname}.{row.tablename}({row.attname})"
                    }
                    missing_indexes.append(missing_index)
                except Exception as row_error:
                    logger.warning(f"Error processing missing index row: {row_error}")
                    continue
            
            return missing_indexes
        except Exception as e:
            logger.error(f"Error getting missing indexes: {e}")
            # Rollback any failed transaction
            try:
                self.connection.rollback()
            except Exception:
                pass
            return []
    
    def get_table_bloat(self) -> List[Dict]:
        """Identify tables with potential bloat issues"""
        try:
            query = """
            SELECT 
                schemaname,
                relname,
                COALESCE(n_tup_ins, 0) + COALESCE(n_tup_upd, 0) + COALESCE(n_tup_del, 0) as total_operations,
                COALESCE(n_dead_tup, 0) as n_dead_tup,
                last_vacuum,
                last_autovacuum,
                CASE 
                    WHEN COALESCE(n_dead_tup, 0) > (COALESCE(n_tup_ins, 0) + COALESCE(n_tup_upd, 0) + COALESCE(n_tup_del, 0)) * 0.1 
                    THEN 'High bloat detected'
                    ELSE 'Normal'
                END as bloat_status
            FROM pg_stat_user_tables
            WHERE COALESCE(n_dead_tup, 0) > 0
            ORDER BY n_dead_tup DESC
            """
            result = self.connection.execute(text(query))
            
            bloat_info = []
            for row in result.fetchall():
                bloat = {
                    "schema": row.schemaname,
                    "table": row.relname,
                    "total_operations": row.total_operations,
                    "dead_tuples": row.n_dead_tup,
                    "last_vacuum": row.last_vacuum,
                    "last_autovacuum": row.last_autovacuum,
                    "bloat_status": row.bloat_status
                }
                bloat_info.append(bloat)
            
            return bloat_info
        except Exception as e:
            logger.error(f"Error getting table bloat: {e}")
            # Rollback any failed transaction
            try:
                self.connection.rollback()
            except Exception:
                pass
            return []
    
    def generate_performance_report(self) -> Dict:
        """Generate a comprehensive performance report"""
        try:
            report = {
                "database_info": self.get_database_info(),
                "table_statistics": self.get_table_statistics(),
                "query_statistics": self.get_query_statistics(),
                "index_statistics": self.get_index_statistics(),
                "slow_queries": self.get_slow_queries(),
                "missing_indexes": self.get_missing_indexes(),
                "table_bloat": self.get_table_bloat()
            }
            return report
        except Exception as e:
            logger.error(f"Error generating performance report: {e}")
            return {}
