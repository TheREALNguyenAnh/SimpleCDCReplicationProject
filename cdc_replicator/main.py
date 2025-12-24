"""
Main CDC Replicator Application
"""
import logging
import signal
import sys
import time
from pathlib import Path

from cdc_replicator.config import Config
from cdc_replicator.database import MySQLConnection, PostgreSQLConnection
from cdc_replicator.debezium import DebeziumConnector
from cdc_replicator.processor import CDCEventProcessor


# Configure logging
logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
    handlers=[
        logging.StreamHandler(sys.stdout),
        logging.FileHandler('cdc_replicator.log')
    ]
)

logger = logging.getLogger(__name__)


class CDCReplicator:
    """Main CDC Replication Application"""
    
    def __init__(self, config_path: str = None):
        """
        Initialize CDC Replicator
        
        Args:
            config_path: Path to configuration file
        """
        logger.info("Initializing CDC Replicator")
        
        # Load configuration
        self.config = Config(config_path)
        
        # Set log level from config
        log_level = self.config.application.get('log_level', 'INFO')
        logging.getLogger().setLevel(getattr(logging, log_level))
        
        # Initialize database connections
        self.mysql = MySQLConnection(self.config.mysql)
        self.postgres = PostgreSQLConnection(self.config.postgres)
        
        # Initialize CDC components
        self.debezium = DebeziumConnector(
            self.config.debezium,
            self.config.mysql
        )
        self.processor = CDCEventProcessor(
            self.postgres,
            self.config.application
        )
        
        # Signal handling for graceful shutdown
        self.running = False
        signal.signal(signal.SIGINT, self._signal_handler)
        signal.signal(signal.SIGTERM, self._signal_handler)
    
    def _signal_handler(self, signum, frame):
        """Handle shutdown signals"""
        logger.info(f"Received signal {signum}, shutting down gracefully...")
        self.running = False
        self.stop()
    
    def start(self):
        """Start CDC replication"""
        logger.info("=" * 80)
        logger.info("Starting CDC Replicator")
        logger.info(f"Source: MySQL at {self.config.mysql['host']}:{self.config.mysql['port']}")
        logger.info(f"Target: PostgreSQL at {self.config.postgres['host']}:{self.config.postgres['port']}")
        logger.info("=" * 80)
        
        self.running = True
        
        try:
            # Test database connections
            logger.info("Testing database connections...")
            mysql_conn = self.mysql.connect()
            logger.info("✓ MySQL connection established")
            
            postgres_conn = self.postgres.connect()
            logger.info("✓ PostgreSQL connection established")
            
            # Start Debezium connector
            logger.info("Starting CDC connector...")
            self.debezium.start(self._handle_cdc_event)
            
        except KeyboardInterrupt:
            logger.info("Interrupted by user")
            self.stop()
        except Exception as e:
            logger.error(f"Error during replication: {e}", exc_info=True)
            self.stop()
            raise
    
    def _handle_cdc_event(self, event: dict):
        """
        Handle CDC event from Debezium
        
        Args:
            event: CDC event
        """
        try:
            self.processor.process_event(event)
        except Exception as e:
            logger.error(f"Error processing event: {e}", exc_info=True)
    
    def stop(self):
        """Stop CDC replication"""
        logger.info("Stopping CDC Replicator...")
        
        # Stop Debezium connector
        self.debezium.stop()
        
        # Flush any remaining events
        logger.info("Flushing remaining events...")
        self.processor.flush_buffer()
        
        # Print statistics
        stats = self.processor.get_stats()
        logger.info("=" * 80)
        logger.info("CDC Replicator Statistics:")
        logger.info(f"  Events received: {stats.get('events_received', 0)}")
        logger.info(f"  Events processed: {stats.get('events_processed', 0)}")
        logger.info(f"  Events dropped: {stats.get('events_dropped', 0)}")
        logger.info(f"  Errors: {stats.get('errors', 0)}")
        logger.info("=" * 80)
        
        # Close database connections
        self.mysql.close()
        self.postgres.close()
        
        logger.info("CDC Replicator stopped")


def main():
    """Main entry point"""
    import argparse
    
    parser = argparse.ArgumentParser(
        description='CDC Replicator - Replicate MySQL changes to PostgreSQL'
    )
    parser.add_argument(
        '--config',
        default='config.yaml',
        help='Path to configuration file (default: config.yaml)'
    )
    
    args = parser.parse_args()
    
    # Create and start replicator
    replicator = CDCReplicator(args.config)
    replicator.start()


if __name__ == '__main__':
    main()
