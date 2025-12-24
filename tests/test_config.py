"""
Unit tests for configuration management
"""
import os
import tempfile
import unittest
from pathlib import Path

from cdc_replicator.config import Config


class TestConfig(unittest.TestCase):
    """Test configuration loading and management"""
    
    def setUp(self):
        """Set up test fixtures"""
        self.config_content = """
mysql:
  host: testhost
  port: 3306
  user: testuser
  password: testpass
  database: testdb

postgres:
  host: pghost
  port: 5432
  user: pguser
  password: pgpass
  database: pgdb

application:
  batch_size: 50
  max_retries: 5
"""
        
        # Create temporary config file
        self.config_file = tempfile.NamedTemporaryFile(
            mode='w',
            suffix='.yaml',
            delete=False
        )
        self.config_file.write(self.config_content)
        self.config_file.close()
    
    def tearDown(self):
        """Clean up test fixtures"""
        if os.path.exists(self.config_file.name):
            os.unlink(self.config_file.name)
    
    def test_load_config(self):
        """Test loading configuration from file"""
        config = Config(self.config_file.name)
        
        self.assertEqual(config.mysql['host'], 'testhost')
        self.assertEqual(config.mysql['port'], 3306)
        self.assertEqual(config.postgres['host'], 'pghost')
        self.assertEqual(config.application['batch_size'], 50)
    
    def test_get_method(self):
        """Test get method with dot notation"""
        config = Config(self.config_file.name)
        
        self.assertEqual(config.get('mysql.host'), 'testhost')
        self.assertEqual(config.get('postgres.port'), 5432)
        self.assertEqual(config.get('nonexistent.key', 'default'), 'default')
    
    def test_property_accessors(self):
        """Test property accessors"""
        config = Config(self.config_file.name)
        
        self.assertIsInstance(config.mysql, dict)
        self.assertIsInstance(config.postgres, dict)
        self.assertIsInstance(config.application, dict)
        
        self.assertEqual(config.mysql['user'], 'testuser')
        self.assertEqual(config.postgres['database'], 'pgdb')


if __name__ == '__main__':
    unittest.main()
