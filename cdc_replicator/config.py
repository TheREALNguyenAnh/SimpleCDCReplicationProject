"""
Configuration management for CDC Replicator
"""
import os
import yaml
from pathlib import Path
from typing import Dict, Any
from dotenv import load_dotenv


class Config:
    """Configuration manager for CDC Replicator"""
    
    def __init__(self, config_path: str = None):
        """
        Initialize configuration
        
        Args:
            config_path: Path to configuration YAML file
        """
        # Load environment variables
        load_dotenv()
        
        # Set default config path
        if config_path is None:
            config_path = os.path.join(
                Path(__file__).parent.parent,
                'config.yaml'
            )
        
        # Load configuration from YAML
        with open(config_path, 'r') as f:
            config_data = yaml.safe_load(f)
        
        # Expand environment variables in config
        self._config = self._expand_env_vars(config_data)
    
    def _expand_env_vars(self, data: Any) -> Any:
        """
        Recursively expand environment variables in configuration
        
        Args:
            data: Configuration data (dict, list, or primitive)
            
        Returns:
            Configuration data with environment variables expanded
        """
        if isinstance(data, dict):
            return {k: self._expand_env_vars(v) for k, v in data.items()}
        elif isinstance(data, list):
            return [self._expand_env_vars(item) for item in data]
        elif isinstance(data, str):
            # Handle ${VAR:default} syntax
            if data.startswith('${') and data.endswith('}'):
                var_expr = data[2:-1]
                if ':' in var_expr:
                    var_name, default = var_expr.split(':', 1)
                    return os.getenv(var_name, default)
                else:
                    return os.getenv(var_expr, data)
            return data
        else:
            return data
    
    def get(self, key: str, default: Any = None) -> Any:
        """
        Get configuration value by dot-separated key
        
        Args:
            key: Dot-separated configuration key (e.g., 'mysql.host')
            default: Default value if key not found
            
        Returns:
            Configuration value
        """
        keys = key.split('.')
        value = self._config
        
        for k in keys:
            if isinstance(value, dict) and k in value:
                value = value[k]
            else:
                return default
        
        return value
    
    @property
    def mysql(self) -> Dict[str, Any]:
        """Get MySQL configuration"""
        return self._config.get('mysql', {})
    
    @property
    def postgres(self) -> Dict[str, Any]:
        """Get PostgreSQL configuration"""
        return self._config.get('postgres', {})
    
    @property
    def debezium(self) -> Dict[str, Any]:
        """Get Debezium configuration"""
        return self._config.get('debezium', {})
    
    @property
    def application(self) -> Dict[str, Any]:
        """Get application configuration"""
        return self._config.get('application', {})
