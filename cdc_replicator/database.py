"""
Database connection managers for MySQL and PostgreSQL
"""
import logging
from typing import Optional, Dict, Any
from contextlib import contextmanager
import pymysql
import psycopg2
from psycopg2.extras import RealDictCursor


logger = logging.getLogger(__name__)


class MySQLConnection:
    """MySQL database connection manager"""
    
    def __init__(self, config: Dict[str, Any]):
        """
        Initialize MySQL connection manager
        
        Args:
            config: MySQL configuration dictionary
        """
        self.config = config
        self.connection: Optional[pymysql.Connection] = None
    
    def connect(self) -> pymysql.Connection:
        """
        Establish connection to MySQL database
        
        Returns:
            MySQL connection object
        """
        if self.connection is None or not self._is_connected():
            logger.info(f"Connecting to MySQL at {self.config['host']}:{self.config['port']}")
            self.connection = pymysql.connect(
                host=self.config['host'],
                port=int(self.config['port']),
                user=self.config['user'],
                password=self.config['password'],
                database=self.config['database'],
                cursorclass=pymysql.cursors.DictCursor,
                autocommit=False
            )
            logger.info("Connected to MySQL successfully")
        
        return self.connection
    
    def _is_connected(self) -> bool:
        """Check if connection is still alive"""
        try:
            self.connection.ping(reconnect=False)
            return True
        except Exception:
            return False
    
    def close(self):
        """Close MySQL connection"""
        if self.connection:
            self.connection.close()
            self.connection = None
            logger.info("MySQL connection closed")
    
    @contextmanager
    def cursor(self):
        """
        Context manager for MySQL cursor
        
        Yields:
            MySQL cursor
        """
        conn = self.connect()
        cursor = conn.cursor()
        try:
            yield cursor
            conn.commit()
        except Exception as e:
            conn.rollback()
            logger.error(f"MySQL transaction error: {e}")
            raise
        finally:
            cursor.close()


class PostgreSQLConnection:
    """PostgreSQL database connection manager"""
    
    def __init__(self, config: Dict[str, Any]):
        """
        Initialize PostgreSQL connection manager
        
        Args:
            config: PostgreSQL configuration dictionary
        """
        self.config = config
        self.connection: Optional[psycopg2.extensions.connection] = None
    
    def connect(self) -> psycopg2.extensions.connection:
        """
        Establish connection to PostgreSQL database
        
        Returns:
            PostgreSQL connection object
        """
        if self.connection is None or self.connection.closed:
            logger.info(f"Connecting to PostgreSQL at {self.config['host']}:{self.config['port']}")
            self.connection = psycopg2.connect(
                host=self.config['host'],
                port=int(self.config['port']),
                user=self.config['user'],
                password=self.config['password'],
                database=self.config['database'],
                cursor_factory=RealDictCursor
            )
            self.connection.autocommit = False
            logger.info("Connected to PostgreSQL successfully")
        
        return self.connection
    
    def close(self):
        """Close PostgreSQL connection"""
        if self.connection and not self.connection.closed:
            self.connection.close()
            self.connection = None
            logger.info("PostgreSQL connection closed")
    
    @contextmanager
    def cursor(self):
        """
        Context manager for PostgreSQL cursor
        
        Yields:
            PostgreSQL cursor
        """
        conn = self.connect()
        cursor = conn.cursor()
        try:
            yield cursor
            conn.commit()
        except Exception as e:
            conn.rollback()
            logger.error(f"PostgreSQL transaction error: {e}")
            raise
        finally:
            cursor.close()
    
    def execute_idempotent(self, cursor, operation: str, table: str, 
                          key_columns: Dict[str, Any], data: Dict[str, Any]):
        """
        Execute an idempotent database operation
        
        Args:
            cursor: Database cursor
            operation: Operation type ('insert', 'update', 'delete')
            table: Table name
            key_columns: Primary key columns and values
            data: Data to insert/update
        """
        if operation == 'insert':
            # Use INSERT ... ON CONFLICT for idempotency
            columns = list(data.keys())
            values = [data[col] for col in columns]
            placeholders = ', '.join(['%s'] * len(columns))
            
            query = f"""
                INSERT INTO {table} ({', '.join(columns)})
                VALUES ({placeholders})
                ON CONFLICT ({', '.join(key_columns.keys())}) 
                DO UPDATE SET {', '.join([f"{col} = EXCLUDED.{col}" for col in columns if col not in key_columns])}
            """
            cursor.execute(query, values)
            
        elif operation == 'update':
            # Update with WHERE clause on primary key
            set_clause = ', '.join([f"{col} = %s" for col in data.keys() if col not in key_columns])
            where_clause = ' AND '.join([f"{col} = %s" for col in key_columns.keys()])
            
            values = [data[col] for col in data.keys() if col not in key_columns]
            values.extend([key_columns[col] for col in key_columns.keys()])
            
            query = f"UPDATE {table} SET {set_clause} WHERE {where_clause}"
            cursor.execute(query, values)
            
        elif operation == 'delete':
            # Delete with WHERE clause on primary key
            where_clause = ' AND '.join([f"{col} = %s" for col in key_columns.keys()])
            values = [key_columns[col] for col in key_columns.keys()]
            
            query = f"DELETE FROM {table} WHERE {where_clause}"
            cursor.execute(query, values)
