"""
Configuration management for the finance ledger system.
"""
import os
import platform
import yaml
from pathlib import Path
from typing import Dict, Any, Optional, List
import logging


class ConfigManager:
    """Manages configuration loading and access."""
    
    _instance = None
    _config = None
    
    def __new__(cls):
        if cls._instance is None:
            cls._instance = super(ConfigManager, cls).__new__(cls)
        return cls._instance
    
    def __init__(self):
        if self._config is None:
            self.reload_config()
    
    def reload_config(self):
        """Reload configuration from files."""
        project_root = self._find_project_root()
        
        # Load main settings
        settings_path = project_root / 'config' / 'settings.yaml'
        if not settings_path.exists():
            raise FileNotFoundError(f"Settings file not found: {settings_path}")
        
        with open(settings_path, 'r', encoding='utf-8') as f:
            self._config = yaml.safe_load(f)
        
        # Load categorization rules
        rules_path = project_root / 'config' / 'categorization_rules.yaml'
        if rules_path.exists():
            with open(rules_path, 'r', encoding='utf-8') as f:
                self._config['categorization'] = yaml.safe_load(f)
        
        # Apply environment variable overrides
        self._apply_env_overrides()
        
        # Resolve platform-specific paths
        self._resolve_paths()
    
    def _find_project_root(self) -> Path:
        """Find the project root directory."""
        current = Path(__file__).parent
        while current != current.parent:
            if (current / 'config' / 'settings.yaml').exists():
                return current
            current = current.parent
        
        # Fallback to current working directory
        return Path.cwd()
    
    def _apply_env_overrides(self):
        """Apply environment variable overrides."""
        # Database settings
        if 'FINANCE_DB_PATH' in os.environ:
            self._config['paths']['database_directory'] = os.environ['FINANCE_DB_PATH']
        
        if 'FINANCE_DATA_PATH' in os.environ:
            self._config['paths']['data_directory'] = os.environ['FINANCE_DATA_PATH']
        
        # Logging level
        if 'FINANCE_LOG_LEVEL' in os.environ:
            self._config['logging']['level'] = os.environ['FINANCE_LOG_LEVEL']
        
        # Validation settings
        if 'FINANCE_STRICT_VALIDATION' in os.environ:
            self._config['validation']['strict_mode'] = os.environ['FINANCE_STRICT_VALIDATION'].lower() == 'true'
    
    def _resolve_paths(self):
        """Resolve platform-specific paths."""
        system = platform.system().lower()
        
        if system == 'windows':
            path_config = self._config['paths']['windows']
        elif system in ['linux', 'darwin']:
            path_config = self._config['paths']['linux']
            # Replace {user} placeholder
            user = os.getenv('USER', 'user')
            for key, value in path_config.items():
                if isinstance(value, str) and '{user}' in value:
                    path_config[key] = value.format(user=user)
        else:
            path_config = self._config['paths']['portable']
        
        # Update the main paths section with resolved paths
        self._config['paths']['resolved'] = path_config
        
        # Ensure directories exist
        for key, path_str in path_config.items():
            if key.endswith('_directory'):
                path = Path(path_str)
                path.mkdir(parents=True, exist_ok=True)
    
    def get(self, key: str, default: Any = None) -> Any:
        """Get a configuration value using dot notation."""
        keys = key.split('.')
        value = self._config
        
        try:
            for k in keys:
                value = value[k]
            return value
        except (KeyError, TypeError):
            return default
    
    def get_database_path(self) -> Path:
        """Get the full database file path."""
        db_dir = Path(self.get('paths.resolved.database_directory'))
        db_file = self.get('paths.resolved.database_filename', 'minthc.db')
        return db_dir / db_file
    
    def get_data_directory(self) -> Path:
        """Get the data directory path."""
        return Path(self.get('paths.resolved.data_directory'))
    
    def get_working_directory(self) -> Path:
        """Get the working directory path."""
        return Path(self.get('paths.resolved.working_directory'))
    
    def get_parser_config(self, bank_name: str) -> Dict[str, Any]:
        """Get configuration for a specific bank parser."""
        return self.get(f'parsers.{bank_name.lower()}', {})
    
    def get_validation_config(self) -> Dict[str, Any]:
        """Get validation configuration."""
        return self.get('validation', {})
    
    def get_categorization_rules(self) -> Dict[str, Any]:
        """Get transaction categorization rules."""
        return self.get('categorization', {})
    
    def get_logging_config(self) -> Dict[str, Any]:
        """Get logging configuration."""
        return self.get('logging', {})
    
    def is_parser_enabled(self, bank_name: str) -> bool:
        """Check if a bank parser is enabled."""
        return self.get(f'parsers.{bank_name.lower()}.enabled', False)
    
    def get_vat_rate(self) -> float:
        """Get the default VAT rate."""
        return self.get('reporting.vat_rate', 0.21)
    
    def get_default_currency(self) -> str:
        """Get the default currency."""
        return self.get('system.default_currency', 'EUR')
    
    def get_date_formats(self) -> List[str]:
        """Get supported date formats."""
        return self.get('system.date_formats', ['%d-%m-%Y', '%Y-%m-%d'])
    
    def dump_config(self) -> Dict[str, Any]:
        """Get a copy of the entire configuration (for debugging)."""
        import copy
        return copy.deepcopy(self._config)


# Global instance
_config_manager = None


def get_config() -> ConfigManager:
    """Get the global configuration manager instance."""
    global _config_manager
    if _config_manager is None:
        _config_manager = ConfigManager()
    return _config_manager


# Convenience functions for common config access
def get_database_path() -> Path:
    """Get the database file path."""
    return get_config().get_database_path()


def get_data_directory() -> Path:
    """Get the data directory path."""
    return get_config().get_data_directory()


def is_validation_enabled() -> bool:
    """Check if validation is enabled."""
    return get_config().get('validation.enabled', True)


def get_vat_rate() -> float:
    """Get the VAT rate."""
    return get_config().get_vat_rate()


# Setup logging based on config
def setup_logging():
    """Setup logging based on configuration."""
    config = get_config()
    log_config = config.get_logging_config()
    
    level = getattr(logging, log_config.get('level', 'INFO').upper())
    format_str = log_config.get('format', '%(asctime)s - %(name)s - %(levelname)s - %(message)s')
    
    # Configure root logger
    logging.basicConfig(
        level=level,
        format=format_str,
        handlers=[]
    )
    
    logger = logging.getLogger('finance_ledger')
    logger.handlers.clear()
    
    # Console handler
    if log_config.get('console', {}).get('enabled', True):
        console_handler = logging.StreamHandler()
        console_level = log_config.get('console', {}).get('level', 'INFO')
        console_handler.setLevel(getattr(logging, console_level.upper()))
        console_handler.setFormatter(logging.Formatter(format_str))
        logger.addHandler(console_handler)
    
    # File handler
    if log_config.get('file', {}).get('enabled', True):
        from logging.handlers import RotatingFileHandler
        
        log_file = log_config.get('file', {}).get('filename', 'finance_ledger.log')
        max_size = log_config.get('file', {}).get('max_size_mb', 10) * 1024 * 1024
        backup_count = log_config.get('file', {}).get('backup_count', 5)
        
        file_handler = RotatingFileHandler(
            log_file,
            maxBytes=max_size,
            backupCount=backup_count
        )
        file_handler.setLevel(level)
        file_handler.setFormatter(logging.Formatter(format_str))
        logger.addHandler(file_handler)
    
    return logger