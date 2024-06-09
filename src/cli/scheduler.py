"""
Scheduling functionality for automated transaction processing.
"""
import json
import uuid
import subprocess
import sys
from datetime import datetime, timedelta
from pathlib import Path
from typing import Dict, Any, Optional
import logging

try:
    import schedule
    import time
    SCHEDULE_AVAILABLE = True
except ImportError:
    SCHEDULE_AVAILABLE = False
    schedule = None


class ScheduleManager:
    """Manages scheduled processing tasks."""
    
    def __init__(self, config):
        self.config = config
        self.logger = logging.getLogger(__name__)
        self.schedule_file = self.config.get_working_directory() / "schedules.json"
        
        if not SCHEDULE_AVAILABLE:
            raise ImportError("Schedule package not available. Install with: pip install schedule")
    
    def schedule_daily(self, time_str: str = "09:00") -> str:
        """Schedule daily processing."""
        schedule_id = str(uuid.uuid4())[:8]
        
        job_config = {
            'id': schedule_id,
            'type': 'daily',
            'time': time_str,
            'command': self._get_process_command(),
            'description': f'Daily processing at {time_str}',
            'created_at': datetime.now().isoformat(),
            'next_run': self._calculate_next_run('daily', time_str).isoformat()
        }
        
        self._save_schedule(schedule_id, job_config)
        self.logger.info(f"Scheduled daily processing: {schedule_id}")
        
        return schedule_id
    
    def schedule_weekly(self, time_str: str = "09:00", day: str = "monday") -> str:
        """Schedule weekly processing."""
        schedule_id = str(uuid.uuid4())[:8]
        
        job_config = {
            'id': schedule_id,
            'type': 'weekly',
            'time': time_str,
            'day': day,
            'command': self._get_process_command(),
            'description': f'Weekly processing on {day.title()} at {time_str}',
            'created_at': datetime.now().isoformat(),
            'next_run': self._calculate_next_run('weekly', time_str, day).isoformat()
        }
        
        self._save_schedule(schedule_id, job_config)
        self.logger.info(f"Scheduled weekly processing: {schedule_id}")
        
        return schedule_id
    
    def list_schedules(self) -> Dict[str, Dict[str, Any]]:
        """List all scheduled jobs."""
        if not self.schedule_file.exists():
            return {}
        
        try:
            with open(self.schedule_file, 'r') as f:
                return json.load(f)
        except Exception as e:
            self.logger.error(f"Failed to load schedules: {e}")
            return {}
    
    def remove_schedule(self, schedule_id: str) -> bool:
        """Remove a scheduled job."""
        schedules = self.list_schedules()
        
        if schedule_id in schedules:
            del schedules[schedule_id]
            self._save_all_schedules(schedules)
            self.logger.info(f"Removed schedule: {schedule_id}")
            return True
        
        return False
    
    def run_scheduler_daemon(self):
        """Run the scheduler daemon (blocking)."""
        self.logger.info("Starting scheduler daemon...")
        
        # Load and register all schedules
        schedules = self.list_schedules()
        
        for schedule_id, job_config in schedules.items():
            self._register_schedule_job(job_config)
        
        self.logger.info(f"Loaded {len(schedules)} scheduled jobs")
        
        # Run scheduler
        while True:
            try:
                schedule.run_pending()
                time.sleep(60)  # Check every minute
            except KeyboardInterrupt:
                self.logger.info("Scheduler daemon stopped")
                break
            except Exception as e:
                self.logger.error(f"Scheduler error: {e}")
                time.sleep(60)
    
    def _register_schedule_job(self, job_config: Dict[str, Any]):
        """Register a job with the schedule library."""
        job_type = job_config.get('type')
        time_str = job_config.get('time', '09:00')
        command = job_config.get('command', [])
        
        if job_type == 'daily':
            schedule.every().day.at(time_str).do(self._execute_command, command)
        elif job_type == 'weekly':
            day = job_config.get('day', 'monday')
            getattr(schedule.every(), day).at(time_str).do(self._execute_command, command)
    
    def _execute_command(self, command: list):
        """Execute a scheduled command."""
        try:
            self.logger.info(f"Executing scheduled command: {' '.join(command)}")
            
            result = subprocess.run(
                command,
                capture_output=True,
                text=True,
                timeout=3600  # 1 hour timeout
            )
            
            if result.returncode == 0:
                self.logger.info("Scheduled command completed successfully")
                if result.stdout:
                    self.logger.debug(f"Command output: {result.stdout}")
            else:
                self.logger.error(f"Scheduled command failed with code {result.returncode}")
                if result.stderr:
                    self.logger.error(f"Command error: {result.stderr}")
                    
        except subprocess.TimeoutExpired:
            self.logger.error("Scheduled command timed out")
        except Exception as e:
            self.logger.error(f"Failed to execute scheduled command: {e}")
    
    def _get_process_command(self) -> list:
        """Get the command to run for processing."""
        python_exe = sys.executable
        cli_script = Path(__file__).parent.parent.parent / "finance_ledger.py"
        data_dir = self.config.get_data_directory()
        
        return [
            python_exe,
            str(cli_script),
            "process",
            str(data_dir),
            "--bank", "asn"  # Default to ASN
        ]
    
    def _calculate_next_run(self, job_type: str, time_str: str, day: str = None) -> datetime:
        """Calculate when a job will next run."""
        now = datetime.now()
        time_parts = time_str.split(':')
        hour, minute = int(time_parts[0]), int(time_parts[1])
        
        if job_type == 'daily':
            next_run = now.replace(hour=hour, minute=minute, second=0, microsecond=0)
            if next_run <= now:
                next_run += timedelta(days=1)
        
        elif job_type == 'weekly':
            days_of_week = {
                'monday': 0, 'tuesday': 1, 'wednesday': 2, 'thursday': 3,
                'friday': 4, 'saturday': 5, 'sunday': 6
            }
            
            target_day = days_of_week.get(day.lower(), 0)
            days_ahead = target_day - now.weekday()
            
            if days_ahead <= 0:  # Target day already happened this week
                days_ahead += 7
            
            next_run = now + timedelta(days=days_ahead)
            next_run = next_run.replace(hour=hour, minute=minute, second=0, microsecond=0)
        
        else:
            next_run = now + timedelta(hours=1)  # Default fallback
        
        return next_run
    
    def _save_schedule(self, schedule_id: str, job_config: Dict[str, Any]):
        """Save a single schedule."""
        schedules = self.list_schedules()
        schedules[schedule_id] = job_config
        self._save_all_schedules(schedules)
    
    def _save_all_schedules(self, schedules: Dict[str, Dict[str, Any]]):
        """Save all schedules to file."""
        try:
            self.schedule_file.parent.mkdir(parents=True, exist_ok=True)
            with open(self.schedule_file, 'w') as f:
                json.dump(schedules, f, indent=2)
        except Exception as e:
            self.logger.error(f"Failed to save schedules: {e}")


class CronScheduleManager:
    """Alternative scheduler using system cron (Linux/macOS)."""
    
    def __init__(self, config):
        self.config = config
        self.logger = logging.getLogger(__name__)
    
    def schedule_daily(self, time_str: str = "09:00") -> str:
        """Schedule using cron."""
        hour, minute = time_str.split(':')
        command = self._get_process_command()
        
        cron_entry = f"{minute} {hour} * * * {' '.join(command)}"
        
        # Add to crontab
        try:
            # Get current crontab
            result = subprocess.run(['crontab', '-l'], capture_output=True, text=True)
            current_cron = result.stdout if result.returncode == 0 else ""
            
            # Add new entry
            new_cron = current_cron + f"\n# Finance Ledger Daily Processing\n{cron_entry}\n"
            
            # Write back to crontab
            proc = subprocess.Popen(['crontab', '-'], stdin=subprocess.PIPE, text=True)
            proc.communicate(input=new_cron)
            
            if proc.returncode == 0:
                self.logger.info(f"Added cron job: {cron_entry}")
                return "cron_daily"
            else:
                raise subprocess.CalledProcessError(proc.returncode, "crontab")
                
        except Exception as e:
            self.logger.error(f"Failed to add cron job: {e}")
            raise
    
    def _get_process_command(self) -> list:
        """Get the command for cron execution."""
        python_exe = sys.executable
        cli_script = Path(__file__).parent.parent.parent / "finance_ledger.py"
        data_dir = self.config.get_data_directory()
        
        return [
            python_exe,
            str(cli_script),
            "process",
            str(data_dir),
            ">>", "/var/log/finance-ledger.log", "2>&1"
        ]


def get_scheduler(config, prefer_cron: bool = False):
    """Get appropriate scheduler for the platform."""
    import platform
    
    if prefer_cron and platform.system() in ['Linux', 'Darwin']:
        return CronScheduleManager(config)
    elif SCHEDULE_AVAILABLE:
        return ScheduleManager(config)
    else:
        raise ImportError("No scheduler available. Install 'schedule' package or use system cron.")