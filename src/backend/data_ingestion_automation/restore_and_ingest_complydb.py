#!/usr/bin/env python3
"""
Enhanced Database Restore Automation Script
Creates database and restores from backup using TOML configuration file
Supports regulator-based directory selection for parallel/sequential restores
Includes resource management, retry mechanisms, and failure handling
"""

import subprocess
import sys
import time
import os
import psutil
import threading
from pathlib import Path
from concurrent.futures import ThreadPoolExecutor, as_completed, TimeoutError
from typing import List, Dict, Tuple, Optional
import re
from dataclasses import dataclass
from src.backend.utils.config_parser import parse_arguments, validate_config_files
from src.backend.non_functional_block.data_pipeline.utils.logging_config import logger
from dynaconf import Dynaconf

logger = logger.bind(phase="text_db_ingestion")


@dataclass
class ResourceLimits:
    """Resource limits for controlling parallel execution"""
    max_memory_usage_percent: float = 85.0
    max_cpu_usage_percent: float = 90.0
    min_free_memory_gb: float = 2.0
    check_interval_seconds: int = 30


@dataclass
class RetryConfig:
    """Configuration for retry mechanisms"""
    max_attempts: int = 3
    base_delay_seconds: float = 30.0
    backoff_multiplier: float = 2.0
    timeout_seconds: int = 3600  # 1 hour timeout per regulator


class ResourceMonitor:
    """Monitor system resources to prevent overload"""
    
    def __init__(self, limits: ResourceLimits):
        self.limits = limits
        self._stop_monitoring = threading.Event()
        self._resource_warning = False
        
    def get_system_stats(self) -> Dict[str, float]:
        """Get current system resource usage"""
        memory = psutil.virtual_memory()
        cpu_percent = psutil.cpu_percent(interval=1)
        
        return {
            'memory_percent': memory.percent,
            'memory_free_gb': memory.available / (1024**3),
            'cpu_percent': cpu_percent
        }
    
    def is_system_overloaded(self) -> Tuple[bool, str]:
        """Check if system is overloaded"""
        stats = self.get_system_stats()
        
        if stats['memory_percent'] > self.limits.max_memory_usage_percent:
            return True, f"High memory usage: {stats['memory_percent']:.1f}%"
        
        if stats['memory_free_gb'] < self.limits.min_free_memory_gb:
            return True, f"Low free memory: {stats['memory_free_gb']:.1f}GB"
        
        if stats['cpu_percent'] > self.limits.max_cpu_usage_percent:
            return True, f"High CPU usage: {stats['cpu_percent']:.1f}%"
        
        return False, ""
    
    def calculate_optimal_workers(self, total_regulators: int) -> int:
        """Calculate optimal number of workers based on system resources"""
        stats = self.get_system_stats()
        
        # Get CPU count
        cpu_count = psutil.cpu_count(logical=False) or 2
        
        # Base calculation on available memory (assume ~2GB per worker)
        memory_based_workers = max(1, int(stats['memory_free_gb'] / 2))
        
        # Base calculation on CPU (leave some cores free)
        cpu_based_workers = max(1, cpu_count - 1)
        
        # Take the minimum to be conservative
        optimal_workers = min(memory_based_workers, cpu_based_workers, total_regulators)
        
        logger.info(f"System stats: {stats['memory_free_gb']:.1f}GB free, {stats['cpu_percent']:.1f}% CPU")
        logger.info(f"Calculated optimal workers: {optimal_workers} (memory: {memory_based_workers}, CPU: {cpu_based_workers})")
        
        return optimal_workers


class DatabaseRestoreManager:
    def __init__(self, config_file, secret_config_file):
        self.config_file = config_file
        self.secret_config_file = secret_config_file
        self.config = self.load_config()
        self.resource_monitor = ResourceMonitor(
            ResourceLimits(
                max_memory_usage_percent=self.config.get('max_memory_usage_percent', 85.0),
                max_cpu_usage_percent=self.config.get('max_cpu_usage_percent', 90.0),
                min_free_memory_gb=self.config.get('min_free_memory_gb', 2.0)
            )
        )
        self.retry_config = RetryConfig(
            max_attempts=self.config.get('max_retry_attempts', 3),
            base_delay_seconds=self.config.get('retry_delay_seconds', 30.0),
            timeout_seconds=self.config.get('regulator_timeout_seconds', 3600)
        )
        
    def load_config(self):
        """Load configuration using Dynaconf"""
        try:
            # Clean secret config filename to prevent injection
            self.secret_config_file = re.sub(r'[^a-zA-Z0-9\-_.\/]', '', self.secret_config_file)
            logger.info(f"Loading config from: {self.config_file}")
            logger.info(f"Loading secrets from: {self.secret_config_file}")

            # Use Dynaconf to load settings from both config files
            config = Dynaconf(settings_files=[self.config_file, self.secret_config_file])
            logger.info("Configuration loaded successfully")

            # Extract database connection details from config 
            try:
                self.host = str(config["RDBMS"]["TEXTDB"]["HOST"])
                self.username = str(config["RDBMS"]["TEXTDB"]["USERNAME"])
                self.password = str(config["RDBMS_PASSWORD"]["TEXTDB_PASSWORD"])
                self.port = int(config["RDBMS"]["TEXTDB"]["PORT"])
                self.database_name = str(config["RDBMS"]["TEXTDB"]["DATABASE_NAME"])
            except KeyError as e:
                logger.error(f"Missing required configuration key: {e}")
                logger.error("Required config structure:")
                logger.error("[RDBMS.TEXTDB] - HOST, USERNAME, PORT, DATABASE_NAME")
                logger.error("[RDBMS_PASSWORD] - TEXTDB_PASSWORD")
                sys.exit(1)

            # Validate regulator list
            if 'PUBLIC_REGULATORS' not in config or not config['PUBLIC_REGULATORS']:
                logger.error("No regulators specified in config")
                logger.error("Add PUBLIC_REGULATORS = ['regulator1', 'regulator2'] to your config file")
                sys.exit(1)

            # Validate dump directory
            if 'DUMP_DIRECTORY' not in config:
                logger.error("DUMP_DIRECTORY not specified in config")
                sys.exit(1)

            logger.info(f"Database: {self.database_name}@{self.host}:{self.port}")
            logger.info(f"Regulators: {config['PUBLIC_REGULATORS']}")
            logger.info(f"Dump directory: {config['DUMP_DIRECTORY']}")
            
            return config

        except Exception as e:
            logger.error(f"Error loading config: {e}")
            import traceback
            traceback.print_exc()
            sys.exit(1)

    def set_pgpassword(self):
        """Set PGPASSWORD environment variable"""
        os.environ['PGPASSWORD'] = self.password
        logger.info("PostgreSQL password environment variable set")
    
    def get_dump_size(self, regulator_dump_path: Path) -> float:
        """Get size of dump directory in GB"""
        try:
            total_size = 0
            for dirpath, dirnames, filenames in os.walk(regulator_dump_path):
                for filename in filenames:
                    filepath = os.path.join(dirpath, filename)
                    total_size += os.path.getsize(filepath)
            return total_size / (1024**3)  # Convert to GB
        except Exception as e:
            logger.warning(f"Could not calculate dump size for {regulator_dump_path}: {e}")
            return 0.0
    
    def estimate_memory_requirement(self, dump_size_gb: float) -> float:
        """Estimate memory requirement based on dump size"""
        # Rule of thumb: pg_restore uses ~1.5-2x the dump size in memory
        return dump_size_gb * 2.0
    
    def wait_for_resources(self, required_memory_gb: float = 0) -> bool:
        """Wait until system resources are available"""
        max_wait_time = 300  # 5 minutes
        start_wait = time.time()
        
        while time.time() - start_wait < max_wait_time:
            overloaded, reason = self.resource_monitor.is_system_overloaded()
            stats = self.resource_monitor.get_system_stats()
            
            if not overloaded and stats['memory_free_gb'] >= (required_memory_gb + self.resource_monitor.limits.min_free_memory_gb):
                return True
            
            logger.info(f"Waiting for resources: {reason}, Required memory: {required_memory_gb:.1f}GB")
            time.sleep(10)
        
        logger.warning(f"Timeout waiting for resources after {max_wait_time} seconds")
        return False
    
    def run_command_ignore_errors(self, command, description):
        """Run a command and treat known benign pg_restore errors as success."""
        logger.info(f"Starting: {description}")
        logger.info(f"Command: {' '.join(command)}")
        start_time = time.time()

        try:
            result = subprocess.run(
                command,
                capture_output=True,
                text=True,
                check=False  # never raise; we'll classify errors ourselves
            )
            duration = time.time() - start_time

            if result.returncode == 0:
                logger.info(f"✅ {description} completed successfully in {duration:.2f} seconds")
                if result.stdout.strip():
                    logger.info(f"Output: {result.stdout.strip()}")
                return True, duration

            # --- classify stderr ---
            stderr_lower = (result.stderr or "").lower()

            # Benign/expected when restoring into a DB that already has schema/data
            ignorable_patterns = (
                "relation", "already exists",
                "duplicate key value violates unique constraint",
                "multiple primary keys",           # trying to re-add PKs
                "errors ignored on restore"        # pg_restore summary line
            )

            # Truly fatal patterns (connection, perms, missing tools, bad dump, etc.)
            fatal_patterns = (
                "could not connect", "permission denied",
                "no such file or directory", "fatal:",
                "role does not exist", "database does not exist",
                "invalid input syntax", "out of memory",
                "terminating connection", "canceling statement"
            )

            is_ignorable = any(pat in stderr_lower for pat in ignorable_patterns)
            is_fatal     = any(pat in stderr_lower for pat in fatal_patterns)

            if is_ignorable and not is_fatal:
                logger.warning(f"⚠️  {description} finished with ignorable restore errors "
                            f"(treating as success) in {duration:.2f}s")
                logger.warning(result.stderr.strip())
                return True, duration

            # Special-case: transaction timeout but pg_restore still reports “errors ignored…”
            if "transaction_timeout" in stderr_lower and "errors ignored on restore" in stderr_lower:
                logger.warning(f"⚠️  {description} completed with transaction_timeout warnings "
                            f"(ignored) in {duration:.2f}s")
                logger.warning(result.stderr.strip())
                return True, duration

            # Otherwise, real failure
            logger.error(f"❌ {description} failed after {duration:.2f} seconds")
            logger.error(f"Error code: {result.returncode}")
            logger.error(f"Error output: {result.stderr}")
            return False, duration

        except FileNotFoundError:
            logger.error(f"❌ Command not found: {command[0]}")
            logger.error("Make sure PostgreSQL client tools are installed")
            return False, 0
        except Exception as e:
            duration = time.time() - start_time
            logger.error(f"❌ {description} failed with exception after {duration:.2f} seconds: {e}")
            return False, duration

        
    
    def run_command(self, command, description):
        """Execute a command and return success status (legacy method)"""
        return self.run_command_ignore_errors(command, description)
    
    def check_regulator_directory(self, regulator: str) -> Tuple[bool, float]:
        """Verify regulator-specific dump directory exists and get its size"""
        base_dump_path = Path(self.config['DUMP_DIRECTORY'])
        regulator = regulator.lower()
        regulator_dump_path = base_dump_path / regulator
        
        if not regulator_dump_path.exists():
            logger.error(f"Regulator dump directory does not exist: {regulator_dump_path}")
            return False, 0.0
            
        if not regulator_dump_path.is_dir():
            logger.error(f"Regulator dump path is not a directory: {regulator_dump_path}")
            return False, 0.0
        
        dump_size_gb = self.get_dump_size(regulator_dump_path)
        logger.info(f"✅ Regulator dump directory verified: {regulator_dump_path} (Size: {dump_size_gb:.2f}GB)")
        return True, dump_size_gb
    
    def check_postgresql_tools(self):
        """Check if PostgreSQL tools are available"""
        tools = ['dropdb', 'createdb', 'pg_restore']
        missing_tools = []
        
        for tool in tools:
            try:
                subprocess.run([tool, '--version'], capture_output=True, check=True)
                logger.info(f"✅ {tool} is available")
            except (subprocess.CalledProcessError, FileNotFoundError):
                missing_tools.append(tool)
                logger.error(f"❌ {tool} is not available")
        
        if missing_tools:
            logger.error("Missing PostgreSQL tools. Install with:")
            logger.error("  Ubuntu/Debian: sudo apt-get install postgresql-client")
            logger.error("  CentOS/RHEL: sudo yum install postgresql-client")
            logger.error("  macOS: brew install postgresql")
            return False
        
        return True
    
    def drop_database(self):
        """Drop existing database if specified"""
        if not self.config.get('DROP_EXISTING', False):
            logger.info("Skipping database drop (DROP_EXISTING = False)")
            return True, 0
            
        command = [
            'dropdb',
            '-h', self.host,
            '-p', str(self.port),
            '-U', self.username,
            '--if-exists',
            self.database_name
        ]
        
        return self.run_command(command, f"Dropping database '{self.database_name}'")
    
    def create_database(self):
        """Create the database"""
        if not self.config.get('CREATE_DATABASE', True):
            logger.info("Database creation skipped (CREATE_DATABASE = False)")
            return True, 0
            
        command = [
            'createdb',
            '-h', self.host,
            '-p', str(self.port),
            '-U', self.username,
            self.database_name
        ]
        
        return self.run_command(command, f"Creating database '{self.database_name}'")
    
    def get_regulator_config(self, regulator: str) -> Dict:
        """Get regulator-specific configuration, merging with global config"""
        regulator_config = dict(self.config)
        
        # Override with regulator-specific settings if they exist
        if 'regulator_specific_settings' in self.config:
            regulator_specific = self.config['regulator_specific_settings'].get(regulator, {})
            regulator_config.update(regulator_specific)
        
        return regulator_config
    
    def calculate_parallel_jobs(self, dump_size_gb: float, available_memory_gb: float) -> int:
        """Calculate optimal number of parallel jobs for pg_restore based on resources"""
        # Conservative estimation: 512MB per parallel job + base overhead
        memory_per_job_gb = 0.5
        base_overhead_gb = 1.0
        
        # Calculate max jobs based on memory
        max_jobs_memory = max(1, int((available_memory_gb - base_overhead_gb) / memory_per_job_gb))
        
        # Calculate max jobs based on CPU (leave some cores free)
        cpu_count = psutil.cpu_count(logical=False) or 2
        max_jobs_cpu = max(1, cpu_count - 1)
        
        # Use the minimum and cap at reasonable limits
        optimal_jobs = min(max_jobs_memory, max_jobs_cpu, 8)  # Cap at 8 jobs
        
        # For very large dumps, reduce parallelism
        if dump_size_gb > 10:
            optimal_jobs = min(optimal_jobs, 4)
        elif dump_size_gb > 50:
            optimal_jobs = min(optimal_jobs, 2)
        
        logger.info(f"Calculated parallel jobs for {dump_size_gb:.2f}GB dump: {optimal_jobs}")
        return optimal_jobs
    
    def restore_regulator_database_with_retry(self, regulator: str, dump_size_gb: float) -> Tuple[bool, float, str]:
        """Restore database with retry mechanism and resource management"""
        for attempt in range(self.retry_config.max_attempts):
            logger.info(f"Restore attempt {attempt + 1}/{self.retry_config.max_attempts} for regulator: {regulator}")
            
            # Wait for resources before attempting
            stats = self.resource_monitor.get_system_stats()
            required_memory = self.estimate_memory_requirement(dump_size_gb)
            
            if not self.wait_for_resources(required_memory):
                logger.warning(f"Insufficient resources for {regulator}, attempt {attempt + 1}")
                if attempt < self.retry_config.max_attempts - 1:
                    delay = self.retry_config.base_delay_seconds * (self.retry_config.backoff_multiplier ** attempt)
                    logger.info(f"Waiting {delay} seconds before retry...")
                    time.sleep(delay)
                    continue
                else:
                    return False, 0, regulator
            
            success, duration, reg_name = self.restore_regulator_database(regulator, dump_size_gb)
            
            if success:
                return True, duration, reg_name
            
            # If failed and not the last attempt, wait before retrying
            if attempt < self.retry_config.max_attempts - 1:
                delay = self.retry_config.base_delay_seconds * (self.retry_config.backoff_multiplier ** attempt)
                logger.warning(f"Retrying {regulator} in {delay} seconds...")
                time.sleep(delay)
        
        logger.error(f"All retry attempts failed for regulator: {regulator}")
        return False, 0, regulator
    
    def restore_regulator_database(self, regulator: str, dump_size_gb: float) -> Tuple[bool, float, str]:
        """Restore database from regulator-specific dump directory"""
        logger.info(f"Starting restore for regulator: {regulator} (Size: {dump_size_gb:.2f}GB)")
        
        # Get regulator-specific config
        reg_config = self.get_regulator_config(regulator)
        
        # Build regulator dump directory path
        base_dump_path = Path(self.config['DUMP_DIRECTORY'])
        regulator_dump_path = base_dump_path / regulator
        
        # Calculate optimal parallel jobs based on available resources
        stats = self.resource_monitor.get_system_stats()
        parallel_jobs = self.calculate_parallel_jobs(dump_size_gb, stats['memory_free_gb'])
        
        # Override with config if specified
        configured_jobs = reg_config.get('PARALLEL_JOBS', self.config.get('PARALLEL_JOBS'))
        if configured_jobs:
            parallel_jobs = min(parallel_jobs, configured_jobs)
        
        command = [
            'pg_restore',
            '-h', self.host,
            '-p', str(self.port),
            '-U', self.username,
            '-j', str(reg_config.get('PARALLEL_JOBS', self.config.get('PARALLEL_JOBS', 4))),
            '-Fd',                          # Format: Directory
            '--no-owner',                   # Skip ownership assignments
            '--no-acl',                     # Skip access control lists (GRANTs)
            '--no-comments',               # Skip comments
            '-d', self.database_name
        ]
        
        # Add optional flags based on configuration
        if reg_config.get('RESTORE_DATA_ONLY', False):
            command.append('--data-only')
        elif reg_config.get('RESTORE_SCHEMA_ONLY', False):
            command.append('--schema-only')
        
        if reg_config.get('VERBOSE', False):
            command.append('--verbose')
        
        # Add single transaction mode for consistency (optional)
        if reg_config.get('SINGLE_TRANSACTION', False):
            command.append('--single-transaction')
        
        # Add the regulator dump directory at the end
        command.append(str(regulator_dump_path))
        
        success, duration = self.run_command_ignore_errors(
            command, 
            f"Restoring {regulator} data from {regulator_dump_path}",
        )
        
        return success, duration, regulator
    
    def prioritize_regulators(self, regulator_sizes: Dict[str, float]) -> List[str]:
        """Prioritize regulators for processing (smaller first to free up resources)"""
        # Sort by size (smallest first) for better resource management
        sorted_regulators = sorted(regulator_sizes.items(), key=lambda x: x[1])
        prioritized = [reg for reg, _ in sorted_regulators]
        
        logger.info("Regulator processing order (by size):")
        for regulator, size in sorted_regulators:
            logger.info(f"  {regulator}: {size:.2f}GB")
        
        return prioritized
    
    def restore_regulators_adaptive_parallel(self, regulators: List[str], regulator_sizes: Dict[str, float]) -> Dict[str, Tuple[bool, float]]:
        """Restore multiple regulators with adaptive parallelism based on resources"""
        # Calculate optimal number of workers
        optimal_workers = self.resource_monitor.calculate_optimal_workers(len(regulators))
        max_workers = min(
            self.config.get('max_parallel_regulators', optimal_workers),
            optimal_workers,
            len(regulators)
        )
        
        logger.info(f"Starting adaptive parallel restore for {len(regulators)} regulators with {max_workers} workers")
        
        results = {}
        
        # Prioritize regulators by size
        prioritized_regulators = self.prioritize_regulators(regulator_sizes)
        
        with ThreadPoolExecutor(max_workers=max_workers) as executor:
            # Submit tasks with resource management
            future_to_regulator = {}
            
            for regulator in prioritized_regulators:
                # Check if we should limit submission based on resources
                overloaded, reason = self.resource_monitor.is_system_overloaded()
                if overloaded:
                    logger.warning(f"System overloaded ({reason}), processing {regulator} sequentially")
                    # Process remaining regulators sequentially
                    remaining_regulators = [r for r in prioritized_regulators if r not in results]
                    sequential_results = self.restore_regulators_sequential(remaining_regulators, regulator_sizes)
                    results.update(sequential_results)
                    break
                
                dump_size = regulator_sizes[regulator]
                future = executor.submit(self.restore_regulator_database_with_retry, regulator, dump_size)
                future_to_regulator[future] = regulator
            
            # Process completed tasks
            for future in as_completed(future_to_regulator):
                regulator = future_to_regulator[future]
                try:
                    success, duration, reg_name = future.result()
                    results[regulator] = (success, duration)
                    
                    if success:
                        logger.info(f"✅ Regulator {regulator} restore completed successfully")
                    else:
                        logger.error(f"❌ Regulator {regulator} restore failed")

                except Exception as e:
                    logger.error(f"❌ Regulator {regulator} restore failed with exception: {e}")
                    results[regulator] = (False, 0)
        
        return results
    
    def restore_regulators_sequential(self, regulators: List[str], regulator_sizes: Dict[str, float]) -> Dict[str, Tuple[bool, float]]:
        """Restore regulators one by one with resource management"""
        logger.info(f"Starting sequential restore for {len(regulators)} regulators")
        
        results = {}
        
        # Prioritize regulators by size
        prioritized_regulators = self.prioritize_regulators(regulator_sizes)
        
        for regulator in prioritized_regulators:
            logger.info(f"Processing regulator: {regulator}")
            
            dump_size = regulator_sizes[regulator]
            success, duration, _ = self.restore_regulator_database_with_retry(regulator, dump_size)
            results[regulator] = (success, duration)
            
            if success:
                logger.info(f"✅ Regulator {regulator} restore completed successfully")
            else:
                logger.error(f"❌ Regulator {regulator} restore failed")
                
                # Check if we should continue with other regulators
                if self.config.get('stop_on_failure', False):
                    logger.error("Stopping restoration process due to failure (stop_on_failure = True)")
                    break

        return results
    
    def validate_restored_data(self, regulator: str) -> bool:
        """Basic validation that data was restored for a regulator"""
        try:
            # Simple check: connect and verify we have some tables
            command = [
                'psql',
                '-h', self.host,
                '-p', str(self.port),
                '-U', self.username,
                '-d', self.database_name,
                '-t',  # Tuples only
                '-c', "SELECT COUNT(*) FROM information_schema.tables WHERE table_schema = 'public';"
            ]
            
            result = subprocess.run(command, capture_output=True, text=True, check=True)
            table_count = int(result.stdout.strip())
            
            if table_count > 0:
                logger.info(f"✅ Validation passed for {regulator}: {table_count} tables found")
                return True
            else:
                logger.warning(f"⚠️  Validation concern for {regulator}: No tables found")
                return False
                
        except Exception as e:
            logger.warning(f"⚠️  Could not validate {regulator}: {e}")
            return False
    
    def run_restore_process(self):
        """Main method to run the complete restore process"""
        logger.info("=" * 80)
        logger.info("DATABASE RESTORE AUTOMATION STARTED")
        logger.info("=" * 80)
        
        total_start_time = time.time()
        
        # Check system resources
        stats = self.resource_monitor.get_system_stats()
        logger.info(f"System resources - Memory: {stats['memory_percent']:.1f}% used, CPU: {stats['cpu_percent']:.1f}%, Free RAM: {stats['memory_free_gb']:.1f}GB")
        
        # Check PostgreSQL tools
        if not self.check_postgresql_tools():
            logger.error("PostgreSQL tools not available. Aborting.")
            return False
        
        # Set password
        self.set_pgpassword()
        
        # Check all regulator directories and get sizes
        regulators = self.config['PUBLIC_REGULATORS']
        valid_regulators = {}  # regulator -> size mapping
        
        for regulator in regulators:
            regulator = regulator.lower()
            is_valid, dump_size = self.check_regulator_directory(regulator)
            if is_valid:
                valid_regulators[regulator] = dump_size
            else:
                logger.warning(f"Skipping regulator {regulator} due to missing directory")

        if not valid_regulators:
            logger.error("No valid regulator directories found. Aborting.")
            return False
        
        total_dump_size = sum(valid_regulators.values())
        logger.info(f"Found {len(valid_regulators)} valid regulators, total size: {total_dump_size:.2f}GB")
        
        # Check if we have enough disk space and memory
        stats = self.resource_monitor.get_system_stats()
        total_estimated_memory = sum(self.estimate_memory_requirement(size) for size in valid_regulators.values())
        
        if stats['memory_free_gb'] < total_estimated_memory:
            logger.warning(f"Total estimated memory requirement ({total_estimated_memory:.1f}GB) exceeds available memory ({stats['memory_free_gb']:.1f}GB)")
            logger.warning("Forcing sequential processing to prevent system overload")
            force_sequential = True
        else:
            force_sequential = False
        
        # Step 1: Drop database (if specified)
        success, duration = self.drop_database()
        if not success:
            logger.error("Failed to drop database. Aborting.")
            return False
        
        # Step 2: Create database
        success, duration = self.create_database()
        if not success:
            logger.error("Failed to create database. Aborting.")
            return False
        
        # Step 3: Restore regulators data
        if self.config.get('parallel_restore', True) and not force_sequential:
            results = self.restore_regulators_adaptive_parallel(list(valid_regulators.keys()), valid_regulators)
        else:
            results = self.restore_regulators_sequential(list(valid_regulators.keys()), valid_regulators)
        
        # Step 4: Validate restored data (optional)
        if self.config.get('validate_after_restore', False):
            logger.info("Running post-restore validation...")
            validation_results = {}
            for regulator in results.keys():
                if results[regulator][0]:  # Only validate successful restores
                    validation_results[regulator] = self.validate_restored_data(regulator)
        
        # Analyze results
        successful_regulators = [reg for reg, (success, _) in results.items() if success]
        failed_regulators = [reg for reg, (success, _) in results.items() if not success]
        
        total_end_time = time.time()
        total_duration = total_end_time - total_start_time
        
        # Generate detailed summary
        self.generate_summary_report(
            valid_regulators, results, successful_regulators, 
            failed_regulators, total_duration, total_dump_size
        )
        
        # Return success if at least one regulator was restored successfully
        return len(successful_regulators) > 0
    
    def generate_summary_report(self, valid_regulators: Dict[str, float], results: Dict[str, Tuple[bool, float]], 
                              successful_regulators: List[str], failed_regulators: List[str], 
                              total_duration: float, total_dump_size: float):
        """Generate a comprehensive summary report"""
        logger.info("=" * 80)
        logger.info("RESTORE PROCESS SUMMARY")
        logger.info("=" * 80)
        
        # Overall statistics
        logger.info(f"Total regulators processed: {len(valid_regulators)}")
        logger.info(f"Total data size processed: {total_dump_size:.2f}GB")
        logger.info(f"Successful restores: {len(successful_regulators)}")
        logger.info(f"Failed restores: {len(failed_regulators)}")
        logger.info(f"Success rate: {len(successful_regulators)/len(valid_regulators)*100:.1f}%")
        logger.info(f"Total execution time: {total_duration:.2f} seconds ({total_duration/60:.1f} minutes)")
        
        # Calculate processing rates
        if successful_regulators:
            successful_data_size = sum(valid_regulators[reg] for reg in successful_regulators)
            successful_duration = sum(results[reg][1] for reg in successful_regulators)
            if successful_duration > 0:
                avg_processing_rate = successful_data_size / (successful_duration / 3600)  # GB/hour
                logger.info(f"Average processing rate: {avg_processing_rate:.2f} GB/hour")
        
        # Individual regulator details
        logger.info("\nIndividual Regulator Results:")
        logger.info("-" * 60)
        for regulator in sorted(valid_regulators.keys()):
            if regulator in results:
                success, duration = results[regulator]
                size = valid_regulators[regulator]
                status = "✅ SUCCESS" if success else "❌ FAILED"
                rate = f"{size/(duration/3600):.2f} GB/h" if duration > 0 and size > 0 else "N/A"
                logger.info(f"{status} | {regulator:15} | {size:8.2f}GB | {duration:8.1f}s | {rate}")
        
        # System resource summary
        final_stats = self.resource_monitor.get_system_stats()
        logger.info(f"\nFinal system state:")
        logger.info(f"Memory usage: {final_stats['memory_percent']:.1f}%, Free: {final_stats['memory_free_gb']:.1f}GB")
        logger.info(f"CPU usage: {final_stats['cpu_percent']:.1f}%")
        
        if successful_regulators:
            logger.info(f"✅ Successfully restored: {', '.join(successful_regulators)}")
        
        if failed_regulators:
            logger.error(f"❌ Failed to restore: {', '.join(failed_regulators)}")
            logger.error("Check logs above for specific error details")
        
        logger.info("=" * 80)
        
        # Write summary to file if configured
        if self.config.get('write_summary_file', False):
            self.write_summary_file(valid_regulators, results, total_duration, total_dump_size)
    
    def write_summary_file(self, valid_regulators: Dict[str, float], results: Dict[str, Tuple[bool, float]], 
                          total_duration: float, total_dump_size: float):
        """Write summary to a file"""
        try:
            summary_file = Path(self.config.get('summary_file_path', 'restore_summary.txt'))
            timestamp = time.strftime("%Y-%m-%d %H:%M:%S")
            
            with open(summary_file, 'w') as f:
                f.write(f"Database Restore Summary - {timestamp}\n")
                f.write("=" * 60 + "\n")
                f.write(f"Database: {self.database_name}\n")
                f.write(f"Host: {self.host}:{self.port}\n")
                f.write(f"Total execution time: {total_duration:.2f} seconds\n")
                f.write(f"Total data size: {total_dump_size:.2f}GB\n\n")
                
                f.write("Regulator Results:\n")
                f.write("-" * 40 + "\n")
                for regulator, (success, duration) in results.items():
                    size = valid_regulators[regulator]
                    status = "SUCCESS" if success else "FAILED"
                    f.write(f"{status:7} | {regulator:15} | {size:8.2f}GB | {duration:8.1f}s\n")
            
            logger.info(f"Summary written to: {summary_file}")
            
        except Exception as e:
            logger.warning(f"Could not write summary file: {e}")


def main():
    """Main function with enhanced error handling"""
    try:
        # Parse command line arguments
        args = parse_arguments()
        
        logger.info("Starting Enhanced Database Restore Script")
        logger.info(f"Config file: {args.config}")
        logger.info(f"Secrets file: {args.secrets}")
        
        # Validate configuration files
        validate_config_files(args.config, args.secrets)
        
        # Check system resources before starting
        memory = psutil.virtual_memory()
        cpu_count = psutil.cpu_count()
        logger.info(f"System: {cpu_count} CPUs, {memory.total/(1024**3):.1f}GB RAM, {memory.percent:.1f}% used")
        
        if memory.percent > 90:
            logger.warning("⚠️  System memory usage is very high (>90%). Consider freeing up memory before proceeding.")
        
        # Create restore manager and run the process
        logger.info("Creating DatabaseRestoreManager...")
        restore_manager = DatabaseRestoreManager(args.config, args.secrets)
        logger.info("✅ DatabaseRestoreManager created successfully")
        
        success = restore_manager.run_restore_process()
        
        if success:
            logger.info("🎉 Database restore process completed successfully")
        else:
            logger.error("💥 Database restore process failed")
        
        sys.exit(0 if success else 1)
        
    except KeyboardInterrupt:
        logger.error("Process interrupted by user")
        sys.exit(1)
    except Exception as e:
        logger.error(f"Unexpected error: {e}")
        import traceback
        traceback.print_exc()
        sys.exit(1)


if __name__ == "__main__":
    main()