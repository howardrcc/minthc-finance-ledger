#!/usr/bin/env python3
"""
Finance Ledger - Professional Transaction Processing System

Entry point for the command-line interface.
"""
import sys
import os
from pathlib import Path

# Add src directory to Python path
project_root = Path(__file__).parent
src_path = project_root / "src"
sys.path.insert(0, str(src_path))

def main():
    """Main entry point."""
    try:
        from cli.commands import main as cli_main
        return cli_main()
    except ImportError as e:
        print(f"Error: Failed to import CLI modules: {e}")
        print("Please ensure you're running from the project root directory.")
        return 1
    except KeyboardInterrupt:
        print("\nOperation cancelled by user.")
        return 130


if __name__ == '__main__':
    exit_code = main()
    sys.exit(exit_code)