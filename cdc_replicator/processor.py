"""
CDC Event Processor - Applies changes to PostgreSQL with idempotency
"""
import logging
from typing import Dict, Any, List
from collections import defaultdict
import time


logger = logging.getLogger(__name__)


class CDCEventProcessor:
    """
    Processes CDC events and applies them to PostgreSQL database
    Ensures idempotency and at-least-once delivery semantics
    """
    
    def __init__(self, postgres_conn, config: Dict[str, Any]):
        """
        Initialize CDC event processor
        
        Args:
            postgres_conn: PostgreSQL connection manager
            config: Application configuration
        """
        self.postgres = postgres_conn
        self.config = config
        self.batch_size = config.get('batch_size', 100)
        self.max_retries = config.get('max_retries', 3)
        self.retry_delay = config.get('retry_delay', 5)
        self.event_buffer: List[Dict[str, Any]] = []
        self.stats = defaultdict(int)
    
    def process_event(self, event: Dict[str, Any]):
        """
        Process a single CDC event
        
        Args:
            event: CDC event in Debezium format
        """
        payload = event.get('payload', {})
        operation = payload.get('op')
        source = payload.get('source', {})
        
        table = source.get('table')
        database = source.get('db')
        
        if not table:
            logger.warning("Event missing table information, skipping")
            return
        
        logger.debug(f"Processing {operation} event for {database}.{table}")
        
        # Add to buffer
        self.event_buffer.append(event)
        self.stats['events_received'] += 1
        
        # Process batch if buffer is full
        if len(self.event_buffer) >= self.batch_size:
            self.flush_buffer()
    
    def flush_buffer(self):
        """Flush event buffer and apply changes to PostgreSQL"""
        if not self.event_buffer:
            return
        
        logger.info(f"Flushing buffer with {len(self.event_buffer)} events")
        
        try:
            with self.postgres.cursor() as cursor:
                for event in self.event_buffer:
                    self._apply_event(cursor, event)
            
            self.stats['events_processed'] += len(self.event_buffer)
            logger.info(f"Successfully processed {len(self.event_buffer)} events")
            self.event_buffer.clear()
            
        except Exception as e:
            logger.error(f"Error processing batch: {e}")
            self.stats['errors'] += 1
            
            # Retry logic
            retry_count = 0
            while retry_count < self.max_retries:
                retry_count += 1
                logger.info(f"Retrying batch (attempt {retry_count}/{self.max_retries})")
                time.sleep(self.retry_delay)
                
                try:
                    with self.postgres.cursor() as cursor:
                        for event in self.event_buffer:
                            self._apply_event(cursor, event)
                    
                    self.stats['events_processed'] += len(self.event_buffer)
                    logger.info(f"Successfully processed batch on retry {retry_count}")
                    self.event_buffer.clear()
                    break
                    
                except Exception as retry_error:
                    logger.error(f"Retry {retry_count} failed: {retry_error}")
                    if retry_count >= self.max_retries:
                        logger.error("Max retries reached, dropping batch")
                        self.stats['events_dropped'] += len(self.event_buffer)
                        self.event_buffer.clear()
                        raise
    
    def _apply_event(self, cursor, event: Dict[str, Any]):
        """
        Apply a single CDC event to PostgreSQL
        
        Args:
            cursor: PostgreSQL cursor
            event: CDC event
        """
        payload = event.get('payload', {})
        operation = payload.get('op')
        source = payload.get('source', {})
        
        table = source.get('table')
        before = payload.get('before')
        after = payload.get('after')
        
        # Ensure table exists
        self._ensure_table_exists(cursor, table, after or before)
        
        # Apply operation based on type
        if operation == 'c' or operation == 'r':  # Create or Read (snapshot)
            self._apply_insert(cursor, table, after)
        elif operation == 'u':  # Update
            self._apply_update(cursor, table, before, after)
        elif operation == 'd':  # Delete
            self._apply_delete(cursor, table, before)
        else:
            logger.warning(f"Unknown operation type: {operation}")
    
    def _ensure_table_exists(self, cursor, table: str, sample_data: Dict[str, Any]):
        """
        Ensure target table exists in PostgreSQL, create if not
        
        Args:
            cursor: PostgreSQL cursor
            table: Table name
            sample_data: Sample row data to infer schema
        """
        if not sample_data:
            return
        
        # Check if table exists
        cursor.execute("""
            SELECT EXISTS (
                SELECT FROM information_schema.tables 
                WHERE table_name = %s
            )
        """, (table,))
        
        exists = cursor.fetchone()[0]
        
        if not exists:
            logger.info(f"Creating table {table}")
            
            # Infer schema from sample data
            columns = []
            for col_name, col_value in sample_data.items():
                col_type = self._infer_column_type(col_value)
                columns.append(f"{col_name} {col_type}")
            
            # Assume first column is primary key (simplified)
            # In production, you would parse this from schema
            first_col = list(sample_data.keys())[0]
            
            create_sql = f"""
                CREATE TABLE IF NOT EXISTS {table} (
                    {', '.join(columns)},
                    PRIMARY KEY ({first_col})
                )
            """
            
            cursor.execute(create_sql)
            logger.info(f"Table {table} created successfully")
    
    def _infer_column_type(self, value: Any) -> str:
        """
        Infer PostgreSQL column type from Python value
        
        Args:
            value: Python value
            
        Returns:
            PostgreSQL column type
        """
        if value is None:
            return "TEXT"
        elif isinstance(value, bool):
            return "BOOLEAN"
        elif isinstance(value, int):
            return "BIGINT"
        elif isinstance(value, float):
            return "DOUBLE PRECISION"
        elif isinstance(value, str):
            return "TEXT"
        else:
            return "TEXT"
    
    def _apply_insert(self, cursor, table: str, data: Dict[str, Any]):
        """
        Apply INSERT operation with idempotency (UPSERT)
        
        Args:
            cursor: PostgreSQL cursor
            table: Table name
            data: Row data
        """
        if not data:
            return
        
        columns = list(data.keys())
        values = [data[col] for col in columns]
        placeholders = ', '.join(['%s'] * len(columns))
        
        # Get primary key (assume first column)
        pk_col = columns[0]
        
        # Use INSERT ... ON CONFLICT for idempotency
        update_cols = [col for col in columns if col != pk_col]
        update_clause = ', '.join([f"{col} = EXCLUDED.{col}" for col in update_cols])
        
        if update_clause:
            query = f"""
                INSERT INTO {table} ({', '.join(columns)})
                VALUES ({placeholders})
                ON CONFLICT ({pk_col}) 
                DO UPDATE SET {update_clause}
            """
        else:
            query = f"""
                INSERT INTO {table} ({', '.join(columns)})
                VALUES ({placeholders})
                ON CONFLICT ({pk_col}) 
                DO NOTHING
            """
        
        cursor.execute(query, values)
        logger.debug(f"Inserted/Updated row in {table}")
    
    def _apply_update(self, cursor, table: str, before: Dict[str, Any], 
                     after: Dict[str, Any]):
        """
        Apply UPDATE operation
        
        Args:
            cursor: PostgreSQL cursor
            table: Table name
            before: Previous row data
            after: New row data
        """
        if not after:
            return
        
        # Get primary key from before data
        pk_col = list(before.keys())[0] if before else list(after.keys())[0]
        pk_value = before[pk_col] if before else after[pk_col]
        
        # Build UPDATE query
        columns = [col for col in after.keys() if col != pk_col]
        set_clause = ', '.join([f"{col} = %s" for col in columns])
        values = [after[col] for col in columns]
        values.append(pk_value)
        
        query = f"UPDATE {table} SET {set_clause} WHERE {pk_col} = %s"
        cursor.execute(query, values)
        logger.debug(f"Updated row in {table}")
    
    def _apply_delete(self, cursor, table: str, data: Dict[str, Any]):
        """
        Apply DELETE operation
        
        Args:
            cursor: PostgreSQL cursor
            table: Table name
            data: Row data to delete
        """
        if not data:
            return
        
        # Get primary key
        pk_col = list(data.keys())[0]
        pk_value = data[pk_col]
        
        query = f"DELETE FROM {table} WHERE {pk_col} = %s"
        cursor.execute(query, [pk_value])
        logger.debug(f"Deleted row from {table}")
    
    def get_stats(self) -> Dict[str, int]:
        """Get processing statistics"""
        return dict(self.stats)
