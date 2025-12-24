"""
Unit tests for CDC Event Processor
"""
import unittest
from unittest.mock import Mock, MagicMock, patch

from cdc_replicator.processor import CDCEventProcessor


class TestCDCEventProcessor(unittest.TestCase):
    """Test CDC event processing"""
    
    def setUp(self):
        """Set up test fixtures"""
        self.postgres_conn = Mock()
        self.config = {
            'batch_size': 2,
            'max_retries': 3,
            'retry_delay': 1
        }
        self.processor = CDCEventProcessor(self.postgres_conn, self.config)
    
    def test_process_event_buffering(self):
        """Test event buffering"""
        event1 = {
            'payload': {
                'op': 'c',
                'after': {'id': 1, 'name': 'test1'},
                'source': {
                    'table': 'users',
                    'db': 'testdb'
                }
            }
        }
        
        self.processor.process_event(event1)
        self.assertEqual(len(self.processor.event_buffer), 1)
        self.assertEqual(self.processor.stats['events_received'], 1)
    
    def test_batch_processing(self):
        """Test batch processing when buffer is full"""
        cursor_mock = MagicMock()
        context_manager_mock = MagicMock()
        context_manager_mock.__enter__.return_value = cursor_mock
        context_manager_mock.__exit__.return_value = False
        self.postgres_conn.cursor.return_value = context_manager_mock
        
        # Add events to fill buffer
        for i in range(3):
            event = {
                'payload': {
                    'op': 'c',
                    'after': {'id': i, 'name': f'test{i}'},
                    'source': {
                        'table': 'users',
                        'db': 'testdb'
                    }
                }
            }
            self.processor.process_event(event)
        
        # Buffer should be empty after batch processing (batch_size is 2)
        self.assertEqual(len(self.processor.event_buffer), 1)
    
    def test_get_stats(self):
        """Test statistics retrieval"""
        # Process an event first to populate stats
        event = {
            'payload': {
                'op': 'c',
                'after': {'id': 1, 'name': 'test'},
                'source': {
                    'table': 'users',
                    'db': 'testdb'
                }
            }
        }
        self.processor.process_event(event)
        
        stats = self.processor.get_stats()
        self.assertIsInstance(stats, dict)
        self.assertIn('events_received', stats)
        self.assertEqual(stats['events_received'], 1)
    
    def test_infer_column_type(self):
        """Test column type inference"""
        self.assertEqual(self.processor._infer_column_type(None), "TEXT")
        self.assertEqual(self.processor._infer_column_type(True), "BOOLEAN")
        self.assertEqual(self.processor._infer_column_type(42), "BIGINT")
        self.assertEqual(self.processor._infer_column_type(3.14), "DOUBLE PRECISION")
        self.assertEqual(self.processor._infer_column_type("test"), "TEXT")


if __name__ == '__main__':
    unittest.main()
