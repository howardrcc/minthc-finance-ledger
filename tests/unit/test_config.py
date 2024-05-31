"""
Unit tests for the configuration module.
"""
import unittest
import tempfile
import os
from pathlib import Path
import sys
import yaml

# Add src to path
sys.path.insert(0, str(Path(__file__).parent.parent.parent / "src"))

from config.config_manager import ConfigManager


class TestConfigManager(unittest.TestCase):
    """Test the configuration manager."""
    
    def setUp(self):
        """Set up test fixtures."""
        # Create a temporary config file
        self.temp_dir = Path(tempfile.mkdtemp())
        self.config_dir = self.temp_dir / "config"
        self.config_dir.mkdir()
        
        # Create minimal test configuration
        self.test_config = {
            'system': {
                'default_currency': 'EUR',
                'encoding': 'utf-8',
                'date_formats': ['%d-%m-%Y', '%Y-%m-%d']
            },
            'paths': {
                'windows': {
                    'working_directory': 'C:\\test\\finance',
                    'data_directory': 'C:\\test\\data',
                    'database_directory': 'C:\\test\\database',
                    'database_filename': 'test.db'
                },
                'linux': {
                    'working_directory': '/home/test/finance',
                    'data_directory': '/home/test/data',
                    'database_directory': '/home/test/database',
                    'database_filename': 'test.db'
                },
                'portable': {
                    'working_directory': './test_workspace',
                    'data_directory': './test_data',
                    'database_directory': './test_database',
                    'database_filename': 'test.db'
                }
            },
            'validation': {
                'enabled': True,
                'strict_mode': False
            },
            'reporting': {
                'vat_rate': 0.21
            },
            'parsers': {
                'asn': {
                    'enabled': True,
                    'encoding': 'utf-8'
                },
                'ing': {
                    'enabled': False
                }
            },
            'logging': {
                'level': 'INFO',
                'console': {'enabled': True}
            }
        }
        
        # Write test config
        settings_file = self.config_dir / "settings.yaml"
        with open(settings_file, 'w') as f:
            yaml.dump(self.test_config, f)
        
        # Create test categorization rules
        self.test_rules = {
            'rules': {
                'bank_costs': {
                    'category': 'bankkosten',
                    'priority': 1,
                    'conditions': [
                        {'field': 'description', 'operator': 'contains', 'values': ['Kosten gebruik']}
                    ]
                }
            }
        }
        
        rules_file = self.config_dir / "categorization_rules.yaml"
        with open(rules_file, 'w') as f:
            yaml.dump(self.test_rules, f)
        
        # Save original directory and change to temp directory
        self.original_cwd = Path.cwd()
        os.chdir(self.temp_dir)
    
    def tearDown(self):
        """Clean up test fixtures."""
        os.chdir(self.original_cwd)
        
        # Clean up temp files
        import shutil
        if self.temp_dir.exists():
            shutil.rmtree(self.temp_dir)
    
    def test_config_loading(self):
        """Test basic configuration loading."""
        config = ConfigManager()
        
        # Test basic access
        self.assertEqual(config.get('system.default_currency'), 'EUR')
        self.assertEqual(config.get('system.encoding'), 'utf-8')
        self.assertTrue(config.get('validation.enabled'))
        self.assertFalse(config.get('validation.strict_mode'))
    
    def test_get_with_default(self):
        """Test getting configuration with default values."""
        config = ConfigManager()
        
        # Existing value
        self.assertEqual(config.get('system.default_currency'), 'EUR')
        
        # Non-existing value with default
        self.assertEqual(config.get('nonexistent.key', 'default_value'), 'default_value')
        
        # Non-existing value without default
        self.assertIsNone(config.get('nonexistent.key'))
    
    def test_parser_config(self):
        """Test parser-specific configuration."""
        config = ConfigManager()
        
        # Test enabled parser
        asn_config = config.get_parser_config('asn')
        self.assertTrue(asn_config.get('enabled'))
        self.assertEqual(asn_config.get('encoding'), 'utf-8')
        
        # Test disabled parser
        ing_config = config.get_parser_config('ing')
        self.assertFalse(ing_config.get('enabled'))
        
        # Test parser enablement check
        self.assertTrue(config.is_parser_enabled('asn'))
        self.assertFalse(config.is_parser_enabled('ing'))
        self.assertFalse(config.is_parser_enabled('nonexistent'))
    
    def test_categorization_rules(self):
        """Test categorization rules access."""
        config = ConfigManager()
        
        rules = config.get_categorization_rules()
        self.assertIn('rules', rules)
        self.assertIn('bank_costs', rules['rules'])
        
        bank_rule = rules['rules']['bank_costs']
        self.assertEqual(bank_rule['category'], 'bankkosten')
        self.assertEqual(bank_rule['priority'], 1)
    
    def test_convenience_methods(self):
        """Test convenience methods."""
        config = ConfigManager()
        
        self.assertEqual(config.get_vat_rate(), 0.21)
        self.assertEqual(config.get_default_currency(), 'EUR')
        
        date_formats = config.get_date_formats()
        self.assertIsInstance(date_formats, list)
        self.assertIn('%d-%m-%Y', date_formats)
    
    def test_logging_config(self):
        """Test logging configuration."""
        config = ConfigManager()
        
        log_config = config.get_logging_config()
        self.assertEqual(log_config.get('level'), 'INFO')
        self.assertTrue(log_config.get('console', {}).get('enabled'))
    
    def test_validation_config(self):
        """Test validation configuration."""
        config = ConfigManager()
        
        val_config = config.get_validation_config()
        self.assertTrue(val_config.get('enabled'))
        self.assertFalse(val_config.get('strict_mode'))
    
    def test_environment_variable_override(self):
        """Test environment variable overrides."""
        # Set environment variable
        os.environ['FINANCE_LOG_LEVEL'] = 'DEBUG'
        os.environ['FINANCE_STRICT_VALIDATION'] = 'true'
        
        try:
            # Create a new config manager instance to pick up env vars
            config = ConfigManager()
            config.reload_config()  # Force reload to pick up env vars
            
            # Check overrides
            self.assertEqual(config.get('logging.level'), 'DEBUG')
            self.assertTrue(config.get('validation.strict_mode'))
            
        finally:
            # Clean up environment variables
            del os.environ['FINANCE_LOG_LEVEL']
            del os.environ['FINANCE_STRICT_VALIDATION']
    
    def test_path_resolution(self):
        """Test platform-specific path resolution."""
        config = ConfigManager()
        
        # Get resolved paths (will be platform-specific)
        resolved_paths = config.get('paths.resolved')
        self.assertIsNotNone(resolved_paths)
        
        # Should have all required path keys
        required_keys = ['working_directory', 'data_directory', 'database_directory', 'database_filename']
        for key in required_keys:
            self.assertIn(key, resolved_paths)
    
    def test_database_path_construction(self):
        """Test database path construction."""
        config = ConfigManager()
        
        db_path = config.get_database_path()
        self.assertIsInstance(db_path, Path)
        self.assertTrue(str(db_path).endswith('test.db'))
    
    def test_directory_methods(self):
        """Test directory path methods."""
        config = ConfigManager()
        
        data_dir = config.get_data_directory()
        working_dir = config.get_working_directory()
        
        self.assertIsInstance(data_dir, Path)
        self.assertIsInstance(working_dir, Path)
    
    def test_config_dump(self):
        """Test configuration dumping for debugging."""
        config = ConfigManager()
        
        config_dump = config.dump_config()
        self.assertIsInstance(config_dump, dict)
        self.assertIn('system', config_dump)
        self.assertIn('paths', config_dump)
        
        # Should be a copy, not reference
        config_dump['system']['default_currency'] = 'USD'
        self.assertEqual(config.get('system.default_currency'), 'EUR')  # Original unchanged


if __name__ == '__main__':
    unittest.main()