#!/usr/bin/env python3
"""
Database Restore Automation Script
Creates database and restores from backup using TOML configuration file
Supports regulator-based directory selection for parallel/sequential restores
"""

import subprocess
import sys
import time
import os
from pathlib import Path
import logging
from concurrent.futures import ThreadPoolExecutor, as_completed
from typing import List, Dict, Tuple
import re
import argparse
from src.backend.utils.config_parser import parse_arguments,validate_config_files

try:
    from src.backend.non_functional_block.data_pipeline.utils.logging_config import logger
    # Bind the phase once for this module
    logger = logger.bind(phase="database_ingestion_automation")
    print("✅ Using custom logger from project")
except ImportError as e:
    print(f"⚠️  Custom logger not found ({e}), using standard logging")
    import logging
    logging.basicConfig(
        level=logging.INFO,
        format='%(asctime)s - %(name)s - %(levelname)s - %(message)s',
        handlers=[
            logging.StreamHandler(sys.stdout),
            logging.FileHandler('database_restore.log')
        ]
    )
    logger = logging.getLogger(__name__)

# Try to import required dependencies
try:
    import toml
except ImportError:
    logger.error("toml package not found. Install with: pip install toml")
    sys.exit(1)

try:
    from dynaconf import Dynaconf
except ImportError:
    logger.error("dynaconf package not found. Install with: pip install dynaconf")
    sys.exit(1)




class DatabaseRestoreManager:
    def __init__(self, config_file, secret_config_file):
        self.config_file = config_file
        self.secret_config_file = secret_config_file
        self.config = self.load_config()
        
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
    
    def run_command(self, command, description):
        """Execute a command and return success status"""
        logger.info(f"Starting: {description}")
        logger.info(f"Command: {' '.join(command)}")
        
        start_time = time.time()
        
        try:
            result = subprocess.run(
                command,
                capture_output=True,
                text=True,
                check=True
            )
            
            end_time = time.time()
            duration = end_time - start_time
            
            logger.info(f"✅ {description} completed successfully in {duration:.2f} seconds")
            
            if result.stdout.strip():
                logger.info(f"Output: {result.stdout.strip()}")
                
            return True, duration
            
        except subprocess.CalledProcessError as e:
            end_time = time.time()
            duration = end_time - start_time
            
            logger.error(f"❌ {description} failed after {duration:.2f} seconds")
            logger.error(f"Error code: {e.returncode}")
            logger.error(f"Error output: {e.stderr}")
            
            return False, duration
        except FileNotFoundError as e:
            logger.error(f"❌ Command not found: {command[0]}")
            logger.error("Make sure PostgreSQL client tools are installed:")
            logger.error("  Ubuntu/Debian: sudo apt-get install postgresql-client")
            logger.error("  CentOS/RHEL: sudo yum install postgresql-client")
            logger.error("  macOS: brew install postgresql")
            return False, 0
    
    def check_regulator_directory(self, regulator: str) -> bool:
        """Verify regulator-specific dump directory exists"""
        base_dump_path = Path(self.config['DUMP_DIRECTORY'])
        regulator = regulator.lower()
        regulator_dump_path = base_dump_path / regulator
        
        if not regulator_dump_path.exists():
            logger.error(f"Regulator dump directory does not exist: {regulator_dump_path}")
            return False
            
        if not regulator_dump_path.is_dir():
            logger.error(f"Regulator dump path is not a directory: {regulator_dump_path}")
            return False
            
        logger.info(f"✅ Regulator dump directory verified: {regulator_dump_path}")
        return True
    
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
    
    def restore_regulator_database(self, regulator: str) -> Tuple[bool, float, str]:
        """Restore database from regulator-specific dump directory"""
        logger.info(f"Starting restore for regulator: {regulator}")
        
        # Get regulator-specific config
        reg_config = self.get_regulator_config(regulator)
        
        # Build regulator dump directory path
        base_dump_path = Path(self.config['DUMP_DIRECTORY'])
        regulator_dump_path = base_dump_path / regulator
        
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
        
        # Add the regulator dump directory at the end
        command.append(str(regulator_dump_path))
        
        success, duration = self.run_command_ignore_errors(
            command, 
            f"Restoring {regulator} data from {regulator_dump_path}"
        )
        
        return success, duration, regulator
    
    def run_command_ignore_errors(self, command, description):
        """Execute a command but consider it successful even if there are some errors"""
        logger.info(f"Starting: {description}")
        logger.info(f"Command: {' '.join(command)}")
        
        start_time = time.time()
        
        try:
            result = subprocess.run(
                command,
                capture_output=True,
                text=True,
                check=False  # Don't raise exception on non-zero exit
            )
            
            end_time = time.time()
            duration = end_time - start_time
            
            # Check if the error is only about transaction_timeout
            if result.returncode != 0:
                stderr_lower = result.stderr.lower()
                if "transaction_timeout" in stderr_lower and "errors ignored on restore" in stderr_lower:
                    logger.warning(f"⚠️  {description} completed with transaction_timeout warnings (ignored) in {duration:.2f} seconds")
                    logger.warning(f"Warning output: {result.stderr}")
                    return True, duration
                else:
                    logger.error(f"❌ {description} failed after {duration:.2f} seconds")
                    logger.error(f"Error code: {result.returncode}")
                    logger.error(f"Error output: {result.stderr}")
                    return False, duration
            else:
                logger.info(f"✅ {description} completed successfully in {duration:.2f} seconds")
                
                if result.stdout.strip():
                    logger.info(f"Output: {result.stdout.strip()}")
                    
                return True, duration
                
        except FileNotFoundError as e:
            logger.error(f"❌ Command not found: {command[0]}")
            logger.error("Make sure PostgreSQL client tools are installed")
            return False, 0
        except Exception as e:
            end_time = time.time()
            duration = end_time - start_time
            logger.error(f"❌ {description} failed with exception after {duration:.2f} seconds: {e}")
            return False, duration
    
    def restore_regulators_parallel(self, regulators: List[str]) -> Dict[str, Tuple[bool, float]]:
        """Restore multiple regulators in parallel"""
        max_workers = min(
            self.config.get('max_parallel_regulators', 2),
            len(regulators)
        )
        
        logger.info(f"Starting parallel restore for {len(regulators)} regulators with {max_workers} workers")
        
        results = {}
        
        with ThreadPoolExecutor(max_workers=max_workers) as executor:
            # Submit all restore tasks
            future_to_regulator = {
                executor.submit(self.restore_regulator_database, regulator): regulator
                for regulator in regulators
            }
            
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
    
    def restore_regulators_sequential(self, regulators: List[str]) -> Dict[str, Tuple[bool, float]]:
        """Restore regulators one by one"""
        logger.info(f"Starting sequential restore for {len(regulators)} regulators")
        
        results = {}
        
        for regulator in regulators:
            logger.info(f"Processing regulator: {regulator}")
            success, duration, _ = self.restore_regulator_database(regulator)
            results[regulator] = (success, duration)
            
            if success:
                logger.info(f"✅ Regulator {regulator} restore completed successfully")
            else:
                logger.error(f"❌ Regulator {regulator} restore failed")
        
        return results
    
    def run_restore_process(self):
        """Main method to run the complete restore process"""
        logger.info("=" * 80)
        logger.info("DATABASE RESTORE AUTOMATION STARTED")
        logger.info("=" * 80)
        
        total_start_time = time.time()
        
        # Check PostgreSQL tools
        if not self.check_postgresql_tools():
            logger.error("PostgreSQL tools not available. Aborting.")
            return False
        
        # Set password
        self.set_pgpassword()
        
        # Check all regulator directories
        regulators = self.config['PUBLIC_REGULATORS']
        valid_regulators = []
        
        for regulator in regulators:
            regulator = regulator.lower()
            if self.check_regulator_directory(regulator):
                valid_regulators.append(regulator)
            else:
                logger.warning(f"Skipping regulator {regulator} due to missing directory")
        
        if not valid_regulators:
            logger.error("No valid regulator directories found. Aborting.")
            return False
        
        logger.info(f"Found {len(valid_regulators)} valid regulators: {valid_regulators}")
        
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
        if self.config.get('parallel_restore', True):
            results = self.restore_regulators_parallel(valid_regulators)
        else:
            results = self.restore_regulators_sequential(valid_regulators)
        
        # Analyze results
        successful_regulators = [reg for reg, (success, _) in results.items() if success]
        failed_regulators = [reg for reg, (success, _) in results.items() if not success]
        
        total_end_time = time.time()
        total_duration = total_end_time - total_start_time
        
        logger.info("=" * 80)
        logger.info("RESTORE PROCESS SUMMARY")
        logger.info("=" * 80)
        logger.info(f"Total regulators processed: {len(valid_regulators)}")
        logger.info(f"Successful restores: {len(successful_regulators)}")
        logger.info(f"Failed restores: {len(failed_regulators)}")
        
        if successful_regulators:
            logger.info(f"✅ Successfully restored: {', '.join(successful_regulators)}")
        
        if failed_regulators:
            logger.error(f"❌ Failed to restore: {', '.join(failed_regulators)}")
        
        # Individual regulator timings
        for regulator, (success, duration) in results.items():
            status = "✅" if success else "❌"
            logger.info(f"{status} {regulator}: {duration:.2f} seconds")
        
        logger.info(f"Total execution time: {total_duration:.2f} seconds")
        logger.info("=" * 80)
        
        # Return success if at least one regulator was restored successfully
        return len(successful_regulators) > 0

def main():
    """Main function"""
    try:
        # Parse command line arguments
        args = parse_arguments()
        
        logger.info("Starting Database Restore Script")
        logger.info(f"Config file: {args.config}")
        logger.info(f"Secrets file: {args.secrets}")
        
        # Validate configuration files
        validate_config_files(args.config, args.secrets)
        
        # Create restore manager and run the process
        logger.info("Creating DatabaseRestoreManager...")
        restore_manager = DatabaseRestoreManager(args.config, args.secrets)
        logger.info("✅ DatabaseRestoreManager created successfully")
        
        success = restore_manager.run_restore_process()
        
        if success:
            logger.info("Database restore process completed successfully")
        else:
            logger.error("Database restore process failed")
        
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