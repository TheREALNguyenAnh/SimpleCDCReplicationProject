# SimpleCDCReplicationProject

A Python-based Change Data Capture (CDC) pipeline that replicates changes from MySQL to PostgreSQL in near-real-time using Debezium-like binlog reading.

## 📋 Overview

This project implements a CDC replication pipeline that:
- Reads MySQL binary logs (binlog) directly using Python
- Processes CDC events with idempotency guarantees
- Applies changes to PostgreSQL database
- Ensures at-least-once delivery semantics
- Supports snapshot and continuous replication

**Tech Stack:** MySQL → Binlog Reader → Python App → PostgreSQL

## 🚀 Features

- **Real-time Replication**: Near-real-time data synchronization between MySQL and PostgreSQL
- **Idempotent Operations**: Ensures safe re-processing of events
- **At-Least-Once Delivery**: Guarantees no data loss with offset management
- **Automatic Schema Creation**: Automatically creates target tables based on source schema
- **Batch Processing**: Configurable batch size for efficient processing
- **Retry Logic**: Automatic retry with exponential backoff for failed operations
- **Graceful Shutdown**: Proper cleanup and offset persistence on shutdown
- **Docker Support**: Complete Docker Compose setup for easy deployment

## 📦 Installation

### Prerequisites

- Python 3.8+
- MySQL 8.0+ (with binlog enabled)
- PostgreSQL 12+
- Docker and Docker Compose (for containerized deployment)

### Local Installation

1. Clone the repository:
```bash
git clone https://github.com/TheREALNguyenAnh/SimpleCDCReplicationProject.git
cd SimpleCDCReplicationProject
```

2. Install Python dependencies:
```bash
pip install -r requirements.txt
```

3. Copy and configure environment variables:
```bash
cp .env.example .env
# Edit .env with your database credentials
```

4. Configure MySQL for binlog:
```sql
-- Add to MySQL configuration (my.cnf)
[mysqld]
log-bin=mysql-bin
binlog-format=ROW
server-id=1
binlog-row-image=FULL
```

### Docker Installation

```bash
# Start all services (MySQL, PostgreSQL, CDC Replicator)
docker-compose up -d

# View logs
docker-compose logs -f cdc-replicator

# Stop services
docker-compose down
```

## 🔧 Configuration

Edit `config.yaml` to configure the replication:

```yaml
mysql:
  host: localhost
  port: 3306
  user: debezium
  password: dbz
  database: source_db

postgres:
  host: localhost
  port: 5432
  user: postgres
  password: postgres
  database: target_db

application:
  batch_size: 100
  max_retries: 3
  retry_delay: 5
```

## 🏃 Usage

### Running Locally

```bash
# Run with default configuration
python run_replicator.py

# Run with custom configuration
python run_replicator.py --config /path/to/config.yaml
```

### Running with Docker

```bash
# Start the entire stack
docker-compose up -d

# View replicator logs
docker-compose logs -f cdc-replicator

# Scale replicator (if needed)
docker-compose up -d --scale cdc-replicator=2
```

## 📊 Testing the Pipeline

1. Start the replicator
2. Make changes to the MySQL database:

```sql
-- Connect to MySQL
mysql -h localhost -u debezium -pdbz source_db

-- Insert a new user
INSERT INTO users (username, email) VALUES ('test_user', 'test@example.com');

-- Update a user
UPDATE users SET email = 'newemail@example.com' WHERE username = 'john_doe';

-- Delete a user
DELETE FROM users WHERE username = 'test_user';
```

3. Verify changes in PostgreSQL:

```sql
-- Connect to PostgreSQL
psql -h localhost -U postgres -d target_db

-- Check replicated data
SELECT * FROM users;
```

## 🏗️ Architecture

```
┌──────────┐         ┌─────────────────┐         ┌────────────┐
│  MySQL   │────────>│  CDC Replicator │────────>│ PostgreSQL │
│ (Source) │ Binlog  │   Python App    │  SQL    │  (Target)  │
└──────────┘         └─────────────────┘         └────────────┘
                              │
                              ▼
                     ┌─────────────────┐
                     │ Offset Storage  │
                     │   (File-based)  │
                     └─────────────────┘
```

### Components

1. **Debezium Connector** (`cdc_replicator/debezium.py`)
   - Reads MySQL binlog events
   - Manages offset storage for fault tolerance
   - Converts events to CDC format

2. **CDC Event Processor** (`cdc_replicator/processor.py`)
   - Processes CDC events
   - Batches events for efficiency
   - Implements retry logic

3. **Database Managers** (`cdc_replicator/database.py`)
   - Manages MySQL and PostgreSQL connections
   - Provides idempotent operation execution

4. **Configuration** (`cdc_replicator/config.py`)
   - Loads configuration from YAML and environment variables
   - Manages application settings

## 🔍 How It Works

### CDC Event Flow

1. **Capture**: MySQL binlog reader captures INSERT, UPDATE, DELETE operations
2. **Transform**: Events are transformed to Debezium-compatible CDC format
3. **Process**: Events are batched and validated
4. **Apply**: Changes are applied to PostgreSQL with idempotency guarantees
5. **Commit**: Offsets are persisted for resumability

### Idempotency

The replicator ensures idempotency through:
- `INSERT ... ON CONFLICT DO UPDATE` for inserts
- Primary key-based updates and deletes
- Offset management for exactly-once processing semantics

### At-Least-Once Delivery

- Offsets are saved periodically to disk
- On restart, replication resumes from last saved offset
- Duplicate events are handled idempotently

## 📝 Project Structure

```
SimpleCDCReplicationProject/
├── cdc_replicator/
│   ├── __init__.py
│   ├── main.py          # Main application entry point
│   ├── config.py        # Configuration management
│   ├── database.py      # Database connection managers
│   ├── debezium.py      # Binlog reader and CDC connector
│   └── processor.py     # CDC event processor
├── config.yaml          # Application configuration
├── .env.example         # Environment variables template
├── requirements.txt     # Python dependencies
├── Dockerfile           # Docker image definition
├── docker-compose.yml   # Docker Compose setup
├── init-mysql.sql       # MySQL initialization script
├── init-postgres.sql    # PostgreSQL initialization script
├── run_replicator.py    # CLI entry point
└── README.md            # This file
```

## 🐛 Troubleshooting

### Binlog Not Enabled

If you see errors about binlog not being enabled:

```sql
-- Check if binlog is enabled
SHOW VARIABLES LIKE 'log_bin';

-- Enable binlog (requires MySQL restart)
-- Add to my.cnf:
[mysqld]
log-bin=mysql-bin
binlog-format=ROW
```

### Connection Issues

```bash
# Test MySQL connection
mysql -h localhost -u debezium -pdbz -e "SELECT 1"

# Test PostgreSQL connection
psql -h localhost -U postgres -d target_db -c "SELECT 1"
```

### Permission Issues

```sql
-- Grant necessary permissions to debezium user
GRANT REPLICATION SLAVE, REPLICATION CLIENT ON *.* TO 'debezium'@'%';
GRANT SELECT ON source_db.* TO 'debezium'@'%';
FLUSH PRIVILEGES;
```

## 🔐 Security Considerations

- Store credentials in environment variables or secure vaults
- Use SSL/TLS for database connections in production
- Limit database user permissions to minimum required
- Regularly rotate database passwords
- Monitor and audit replication logs

## 📈 Performance Tuning

- Adjust `batch_size` in configuration for throughput optimization
- Use connection pooling for high-volume scenarios
- Monitor offset lag and processing rate
- Consider partitioning large tables
- Optimize PostgreSQL for write-heavy workloads

## 🤝 Contributing

Contributions are welcome! Please feel free to submit a Pull Request.

## 📄 License

This project is licensed under the MIT License - see the LICENSE file for details.

## 🙏 Acknowledgments

- Inspired by [Debezium](https://debezium.io/) CDC platform
- Uses [mysql-replication](https://github.com/julien-duponchelle/python-mysql-replication) for binlog reading

## 📞 Support

For issues and questions, please open an issue on GitHub.
