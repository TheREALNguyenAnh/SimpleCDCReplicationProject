# Quick Start Guide

This guide will help you get the CDC Replicator up and running in 5 minutes.

## Prerequisites

- Docker and Docker Compose installed
- Basic understanding of MySQL and PostgreSQL

## Step 1: Clone and Start

```bash
# Clone the repository
git clone https://github.com/TheREALNguyenAnh/SimpleCDCReplicationProject.git
cd SimpleCDCReplicationProject

# Start all services
docker-compose up -d

# Wait for services to start (about 30 seconds)
sleep 30
```

## Step 2: Verify Services

```bash
# Check if all containers are running
docker-compose ps

# You should see:
# - cdc_mysql (MySQL source)
# - cdc_postgres (PostgreSQL target)
# - cdc_replicator (CDC application)
```

## Step 3: View Replication in Action

```bash
# Watch the replicator logs
docker-compose logs -f cdc-replicator
```

In another terminal:

```bash
# Connect to MySQL and make changes
docker exec -it cdc_mysql mysql -u debezium -pdbz source_db

# Run SQL commands:
INSERT INTO users (username, email) VALUES ('alice', 'alice@example.com');
UPDATE products SET price = 899.99 WHERE id = 1;
DELETE FROM users WHERE username = 'bob_wilson';
```

## Step 4: Verify in PostgreSQL

```bash
# Connect to PostgreSQL
docker exec -it cdc_postgres psql -U postgres -d target_db

# Check replicated data:
SELECT * FROM users;
SELECT * FROM products;
SELECT * FROM orders;
```

You should see the changes replicated from MySQL!

## Step 5: Monitor

```bash
# View replicator statistics in logs
docker-compose logs cdc-replicator | grep "Statistics"

# Check offset storage
docker exec cdc_replicator cat /tmp/cdc/offsets.dat
```

## Common Operations

### Stop the replicator
```bash
docker-compose stop cdc-replicator
```

### Restart the replicator
```bash
docker-compose restart cdc-replicator
```

### Stop all services
```bash
docker-compose down
```

### Clean up (remove data)
```bash
docker-compose down -v
```

## Troubleshooting

### Replicator not starting
```bash
# Check logs for errors
docker-compose logs cdc-replicator

# Common issues:
# - Database not ready: Wait longer for MySQL/PostgreSQL
# - Connection refused: Check network connectivity
```

### Changes not replicating
```bash
# Verify binlog is enabled in MySQL
docker exec cdc_mysql mysql -u root -prootpass -e "SHOW VARIABLES LIKE 'log_bin'"

# Should show: log_bin = ON
```

### Reset and start fresh
```bash
docker-compose down -v
docker-compose up -d
```

## Next Steps

- Read the full [README.md](README.md) for detailed documentation
- Customize configuration in `config.yaml`
- Add your own tables to `init-mysql.sql`
- Check out the architecture and components

## Need Help?

- Check logs: `docker-compose logs -f`
- Review configuration: `cat config.yaml`
- Open an issue on GitHub
