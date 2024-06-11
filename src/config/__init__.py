"""
Configuration management module for the finance ledger system.
"""

from .config_manager import ConfigManager, get_config, setup_logging

__all__ = ['ConfigManager', 'get_config', 'setup_logging']