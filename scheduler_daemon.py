#!/usr/bin/env python3
"""
Finance Ledger Scheduler Daemon

Runs scheduled processing tasks in the background.
"""
import sys
import signal
from pathlib import Path

# Add src directory to Python path
project_root = Path(__file__).parent
src_path = project_root / "src"
sys.path.insert(0, str(src_path))


def signal_handler(signum, frame):
    """Handle shutdown signals."""
    print(f"\nReceived signal {signum}, shutting down scheduler daemon...")
    sys.exit(0)


def main():
    """Run the scheduler daemon."""
    try:
        from config import get_config, setup_logging
        from cli.scheduler import ScheduleManager
        
        # Setup
        config = get_config()
        logger = setup_logging()
        
        # Register signal handlers
        signal.signal(signal.SIGINT, signal_handler)
        signal.signal(signal.SIGTERM, signal_handler)
        
        # Create and run scheduler
        scheduler = ScheduleManager(config)
        
        print("Finance Ledger Scheduler Daemon")
        print("Press Ctrl+C to stop")
        print("-" * 40)
        
        scheduler.run_scheduler_daemon()
        
    except ImportError as e:
        print(f"Error: {e}")
        print("Install required packages: pip install schedule")
        return 1
    except Exception as e:
        print(f"Scheduler daemon failed: {e}")
        return 1
    
    return 0


if __name__ == '__main__':
    exit_code = main()
    sys.exit(exit_code)