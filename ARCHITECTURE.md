# Architecture Documentation

## System Overview

The CDC Replicator implements a Change Data Capture pipeline that replicates data changes from MySQL to PostgreSQL in near-real-time.

## Architecture Diagram

```
┌─────────────────────────────────────────────────────────────────────┐
│                         CDC REPLICATOR SYSTEM                        │
└─────────────────────────────────────────────────────────────────────┘

┌──────────────┐         ┌──────────────────────────────────────┐
│              │         │                                      │
│    MySQL     │         │        CDC Replicator App            │
│   (Source)   │         │                                      │
│              │         │  ┌────────────────────────────────┐  │
│  ┌────────┐  │         │  │   Debezium Connector           │  │
│  │ Binlog │  │◄────────┼──│   - Reads MySQL binlog         │  │
│  │ Writer │  │ Binlog  │  │   - Offset management          │  │
│  └────────┘  │ Events  │  │   - Event streaming            │  │
│              │         │  └────────────────┬───────────────┘  │
│              │         │                   │                  │
└──────────────┘         │  ┌────────────────▼───────────────┐  │
                         │  │   CDC Event Processor          │  │
                         │  │   - Batch processing           │  │
                         │  │   - Retry logic                │  │
                         │  │   - Idempotency checks         │  │
                         │  └────────────────┬───────────────┘  │
                         │                   │                  │
                         │  ┌────────────────▼───────────────┐  │
                         │  │   Database Manager             │  │
                         │  │   - Connection pooling         │  │
                         │  │   - Transaction management     │  │
                         │  └────────────────┬───────────────┘  │
                         │                   │                  │
                         └───────────────────┼──────────────────┘
                                             │ SQL
                                             │ Queries
                                             ▼
                         ┌──────────────────────────────────────┐
                         │                                      │
                         │         PostgreSQL (Target)          │
                         │                                      │
                         └──────────────────────────────────────┘

┌────────────────────────────────────────────────────────────────────┐
│                        Persistent Storage                           │
├────────────────────────────────────────────────────────────────────┤
│  ┌──────────────┐                    ┌─────────────────────────┐   │
│  │   Offsets    │                    │   Database History      │   │
│  │   Storage    │                    │   (Schema Changes)      │   │
│  │  (File)      │                    │   (File)                │   │
│  └──────────────┘                    └─────────────────────────┘   │
└────────────────────────────────────────────────────────────────────┘
```

## Component Details

### 1. MySQL Source Database

**Responsibilities:**
- Store source data
- Generate binlog events for all data changes
- Maintain binlog history

**Configuration Requirements:**
- Binlog must be enabled: `log-bin=mysql-bin`
- Binlog format must be ROW: `binlog-format=ROW`
- Full row image: `binlog-row-image=FULL`

### 2. Debezium Connector (`cdc_replicator/debezium.py`)

**Responsibilities:**
- Connect to MySQL and read binlog events
- Parse binlog events into CDC format
- Manage offset positions
- Handle reconnection on failures

**Key Features:**
- Resume from last position using offset storage
- Convert binlog events to Debezium-compatible format
- Support for INSERT, UPDATE, DELETE operations
- Initial snapshot capability

**Event Format:**
```python
{
    'payload': {
        'op': 'c',  # Operation: c=create, u=update, d=delete, r=read
        'before': {...},  # Previous row state (for updates/deletes)
        'after': {...},   # New row state (for inserts/updates)
        'source': {
            'version': '1.0.0',
            'connector': 'mysql',
            'name': 'cdc-server',
            'ts_ms': 1234567890,
            'db': 'source_db',
            'table': 'users'
        }
    }
}
```

### 3. CDC Event Processor (`cdc_replicator/processor.py`)

**Responsibilities:**
- Receive CDC events from Debezium connector
- Buffer events for batch processing
- Apply transformations if needed
- Ensure idempotency
- Implement retry logic

**Processing Pipeline:**
```
Event Received → Buffer → Batch Full? → Transform → Apply to Target → Update Offset
                            ↓ No
                         Continue
```

**Batch Processing:**
- Configurable batch size (default: 100)
- Automatic flush on batch full
- Manual flush on shutdown

**Error Handling:**
- Configurable max retries (default: 3)
- Exponential backoff between retries
- Event dropped after max retries (logged)

### 4. Database Manager (`cdc_replicator/database.py`)

**Responsibilities:**
- Manage MySQL and PostgreSQL connections
- Provide transaction management
- Execute SQL queries with idempotency

**PostgreSQL Connection:**
- Automatic reconnection
- Transaction management
- Context managers for safe operations

**Idempotent Operations:**
- INSERT: `INSERT ... ON CONFLICT DO UPDATE`
- UPDATE: Primary key-based updates
- DELETE: Primary key-based deletes

### 5. PostgreSQL Target Database

**Responsibilities:**
- Store replicated data
- Support idempotent operations
- Provide query interface

**Auto Schema Creation:**
The system automatically creates tables in PostgreSQL based on source schema.

## Data Flow

### Normal Operation Flow

1. **Capture Phase:**
   - Application write occurs in MySQL
   - MySQL writes to binlog
   - Debezium connector reads binlog event

2. **Processing Phase:**
   - Event is parsed into CDC format
   - Event is added to processor buffer
   - When buffer is full, batch processing begins

3. **Application Phase:**
   - Events are transformed if needed
   - Target table existence is verified
   - SQL queries are generated
   - Queries are executed with idempotency guarantees

4. **Commit Phase:**
   - PostgreSQL transaction is committed
   - Offset is updated and persisted
   - Statistics are updated

### Failure Recovery Flow

1. **On Startup:**
   - Load last saved offset from file
   - Connect to MySQL binlog at saved position
   - Resume processing from that point

2. **On Transient Error:**
   - Retry with exponential backoff
   - Up to max_retries attempts
   - If successful, continue processing

3. **On Persistent Error:**
   - Log error details
   - Drop batch after max retries
   - Update statistics
   - Continue with next batch

## Idempotency Guarantees

### INSERT Operations
```sql
INSERT INTO table (columns...)
VALUES (values...)
ON CONFLICT (primary_key)
DO UPDATE SET column = EXCLUDED.column;
```

**Guarantee:** Same INSERT can be applied multiple times without errors or duplicate data.

### UPDATE Operations
```sql
UPDATE table
SET column = value
WHERE primary_key = key_value;
```

**Guarantee:** Same UPDATE applied multiple times produces same result.

### DELETE Operations
```sql
DELETE FROM table
WHERE primary_key = key_value;
```

**Guarantee:** DELETE is idempotent (deleting non-existent row is no-op).

## Offset Management

### Offset Storage Format
```json
{
    "log_file": "mysql-bin.000001",
    "log_pos": 12345
}
```

### Offset Update Strategy
- Offsets saved periodically (every 10 seconds)
- Offsets saved on graceful shutdown
- Offsets saved after each successful batch

### Offset Recovery
On startup:
1. Read offset file
2. If exists, resume from that position
3. If not exists, start from beginning (full snapshot)

## Performance Characteristics

### Throughput
- Batch processing for efficiency
- Configurable batch size
- Typical: 1000-10000 events/second

### Latency
- Near real-time replication
- Typical end-to-end latency: 100-1000ms
- Depends on batch size and network

### Resource Usage
- Memory: ~100-500MB (depends on batch size)
- CPU: Low to moderate
- Network: Depends on data volume

## Scalability Considerations

### Vertical Scaling
- Increase batch size for higher throughput
- Increase max retries for reliability
- Add more memory for larger buffers

### Horizontal Scaling
- Multiple replicators can run in parallel
- Partition tables across replicators
- Use different offset files per replicator

### Limitations
- Single-threaded per replicator instance
- Sequential processing within a table
- Network bandwidth constraints

## Monitoring & Observability

### Key Metrics
- Events received
- Events processed
- Events dropped
- Processing errors
- Current lag (position in binlog)

### Logging
- Structured logging with timestamps
- Log levels: DEBUG, INFO, WARNING, ERROR
- Log file rotation recommended

### Health Checks
- Database connectivity
- Binlog availability
- Offset file accessibility

## Security Considerations

### Database Credentials
- Store in environment variables
- Use secrets management in production
- Rotate regularly

### Network Security
- Use SSL/TLS for database connections
- Firewall rules between components
- VPN for remote connections

### Access Control
- Minimal permissions for source database (SELECT + REPLICATION)
- Standard permissions for target database (INSERT, UPDATE, DELETE)
- Separate users for different environments

## Failure Modes & Recovery

### MySQL Unavailable
- Connector retries connection
- Processing pauses
- Resumes when MySQL available

### PostgreSQL Unavailable
- Batch processing fails
- Automatic retry with backoff
- Events buffered in memory

### Binlog Rotated/Purged
- If offset exists, resume from position
- If position unavailable, error logged
- May require manual intervention

### Disk Full (Offset Storage)
- Warning logged
- Processing continues
- On restart, may re-process events

### Application Crash
- Offsets saved periodically
- On restart, resumes from last saved offset
- At-least-once delivery guarantee means some events may be re-processed

## Best Practices

1. **Monitor Binlog Lag:** Keep track of how far behind the replicator is
2. **Regular Backups:** Backup offset files along with databases
3. **Test Failover:** Regularly test failure recovery procedures
4. **Tune Batch Size:** Adjust based on workload characteristics
5. **Use Proper Indexes:** Ensure primary keys exist on all tables
6. **Monitor Resource Usage:** Watch memory, CPU, and network utilization
7. **Implement Alerts:** Set up alerts for errors and lag
8. **Document Schema Changes:** Coordinate schema changes between source and target
9. **Version Control Config:** Keep configuration in version control
10. **Regular Updates:** Keep dependencies up to date for security patches

## Future Enhancements

- Support for schema changes (DDL)
- Support for multiple source databases
- Support for multiple target databases
- Compression for large events
- Encryption at rest for offset storage
- Prometheus metrics export
- Web UI for monitoring
- Support for filtering tables/columns
- Support for data transformations
- Exactly-once semantics
