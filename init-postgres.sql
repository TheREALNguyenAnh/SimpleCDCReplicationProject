-- PostgreSQL Initialization Script
-- The CDC replicator will automatically create tables based on MySQL schema
-- This script sets up any additional PostgreSQL-specific configurations

-- Create extension for UUID if needed
CREATE EXTENSION IF NOT EXISTS "uuid-ossp";

-- You can add additional PostgreSQL-specific setup here
-- The tables will be created automatically by the CDC replicator
