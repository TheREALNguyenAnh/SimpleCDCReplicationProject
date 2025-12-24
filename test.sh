#!/bin/bash

# Test script for CDC Replicator
# This script sets up test databases and runs integration tests

set -e

echo "CDC Replicator Test Suite"
echo "========================="

# Check if Docker is running
if ! docker info > /dev/null 2>&1; then
    echo "❌ Docker is not running. Please start Docker first."
    exit 1
fi

echo "✓ Docker is running"

# Start test databases
echo "Starting test databases..."
docker-compose up -d mysql postgres

# Wait for databases to be ready
echo "Waiting for databases to be ready..."
sleep 10

# Run unit tests
echo "Running unit tests..."
python -m unittest discover tests -v

echo ""
echo "========================="
echo "✅ All tests passed!"
echo ""
echo "To run the full integration test:"
echo "  1. docker-compose up -d"
echo "  2. python run_replicator.py"
echo "  3. Make changes to MySQL database"
echo "  4. Verify changes in PostgreSQL"
