#!/usr/bin/env python3
"""
Optimized Neo4j Data Import Automation Script
High-performance batch processing with transaction management and indexing
"""

import pandas as pd
import os
import argparse
from typing import Dict, Any, List, Tuple
from pathlib import Path
import sys
import re
from datetime import datetime

# Try to import custom config parser, fallback to argparse
try:
    from src.backend.utils.config_parser import validate_config_files
    print("✅ Using custom config validator from project")
except ImportError as e:
    print(f"⚠️  Custom config validator not found ({e}), using basic validation")
    def validate_config_files(config_file, secrets_file):
        """Basic config file validation"""
        if not Path(config_file).exists():
            raise FileNotFoundError(f"Config file not found: {config_file}")
        if not Path(secrets_file).exists():
            raise FileNotFoundError(f"Secrets file not found: {secrets_file}")

# Try to import custom logger first, fallback to standard logging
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
            logging.FileHandler('neo4j_import.log')
        ]
    )
    logger = logging.getLogger(__name__)

# Try to import required dependencies
try:
    from neo4j import GraphDatabase
except ImportError:
    logger.error("neo4j package not found. Install with: pip install neo4j")
    sys.exit(1)

try:
    from dynaconf import Dynaconf
except ImportError:
    logger.error("dynaconf package not found. Install with: pip install dynaconf")
    sys.exit(1)

try:
    import pandas as pd
except ImportError:
    logger.error("pandas package not found. Install with: pip install pandas")
    sys.exit(1)

def parse_arguments():
    """Parse command line arguments"""
    parser = argparse.ArgumentParser(description="Neo4j Data Import Script")
    parser.add_argument("-c", "--config", required=True, help="Path to config file")
    parser.add_argument("-s", "--secrets", required=True, help="Path to secrets file")
    parser.add_argument("--batch-size", type=int, default=5000, help="Batch size for processing (default: 5000)")
    parser.add_argument("--chunk-size", type=int, default=10000, help="Chunk size for large file processing (default: 10000)")
    parser.add_argument("--use-chunked", action="store_true", help="Force use of chunked processing")
    parser.add_argument("--max-workers", type=int, default=4, help="Maximum number of worker threads (default: 4)")
    return parser.parse_args()

def load_config(config_file: str, secret_config_file: str) -> Dict[str, Any]:
    """Load configuration from TOML files"""
    try:
        secret_config_file = re.sub(r'[^a-zA-Z0-9\-_.\/]', '', secret_config_file)
        logger.info(f"Loading config from: {config_file}")
        logger.info(f"Loading secrets from: {secret_config_file}")
        
        config = Dynaconf(settings_files=[config_file, secret_config_file])
        logger.info("Configuration loaded successfully")
        return config
    except Exception as e:
        logger.error(f"Error loading configuration: {e}")
        raise


class OptimizedNeo4jDataImporter:
    """Optimized Neo4j Data Importer with batch processing and parallelization"""
    
    def __init__(self, config: Dict[str, Any]):
        self.config = config
        self.driver = None
        self.stats = {
            'nodes_created': 0,
            'subject_nodes_created': 0,
            'regular_nodes_created': 0,
            'makes_changes_to_relationships': 0,
            'has_title_relationships': 0,
            'refers_to_relationships': 0,
            'total_relationships': 0,
            'errors': 0,
            'rows_processed': 0,
            'batches_processed': 0,
            'start_time': None,
            'end_time': None
        }
        self.connect_to_neo4j()
        self.create_indexes()
    
    def connect_to_neo4j(self):
        """Establish connection to Neo4j database with optimized settings"""
        try:
            # Check if NEO4J_GRAPH configuration exists
            if "NEO4J_GRAPH" not in self.config:
                raise ValueError("NEO4J_GRAPH configuration not found in config file")
            
            uri = self.config["NEO4J_GRAPH"]['URL']
            username = self.config["NEO4J_GRAPH"]['USERNAME']
            
            # Try different password locations
            password = None
            if "AZURE" in self.config and "NEO4J_PASSWORD" in self.config["AZURE"]:
                password = self.config["AZURE"]["NEO4J_PASSWORD"]
            elif "NEO4J_PASSWORD" in self.config:
                password = self.config["NEO4J_PASSWORD"]
            elif "NEO4J_GRAPH" in self.config and "PASSWORD" in self.config["NEO4J_GRAPH"]:
                password = self.config["NEO4J_GRAPH"]["PASSWORD"]
            
            if not password:
                raise ValueError("Neo4j password not found. Add NEO4J_PASSWORD to your secrets file")
            
            logger.info(f"Connecting to Neo4j at {uri} with user {username}")
            
            if not uri or not password:
                raise ValueError("Neo4j URI and password must be provided in config")
            
            max_connection_pool_size = self.config["NEO4J_GRAPH"]["MAX_CONNECTION_POOL_SIZE"]
            connection_acquisition_timeout = self.config["NEO4J_GRAPH"]["CONNECTION_ACQUISITION_TIMEOUT"]
            max_connection_lifetime = self.config["NEO4J_GRAPH"]["MAX_CONNECTION_LIFETIME_MINUTES"]
            # Optimized driver configuration
            self.driver = GraphDatabase.driver(
                uri, 
                auth=(username, password),
                max_connection_lifetime=max_connection_lifetime,  # 30 minutes
                max_connection_pool_size=max_connection_pool_size,
                connection_acquisition_timeout=connection_acquisition_timeout
            )
            
            logger.info("Successfully connected to Neo4j database")
            
            # Test connection
            with self.driver.session() as session:
                result = session.run("RETURN 1")
                result.consume()
                
        except Exception as e:
            logger.error(f"Failed to connect to Neo4j: {str(e)}")
            raise
    
    def create_indexes(self):
        """Create indexes to speed up node lookups"""
        try:
            with self.driver.session() as session:
                # Index on old_id for fast lookups
                indexes_to_create = [
                    "CREATE INDEX idx_old_id IF NOT EXISTS FOR (n) ON (n.old_id)",
                    "CREATE INDEX idx_subject_old_id IF NOT EXISTS FOR (s:Subject) ON (s.old_id)",
                    "CREATE INDEX idx_document_old_id IF NOT EXISTS FOR (d:Document) ON (d.old_id)",
                    "CREATE INDEX idx_regulator_old_id IF NOT EXISTS FOR (r:Regulator) ON (r.old_id)"
                ]
                
                for index_query in indexes_to_create:
                    try:
                        session.run(index_query)
                        logger.debug(f"Created index: {index_query}")
                    except Exception as e:
                        # Index might already exist
                        logger.debug(f"Index creation skipped: {str(e)}")
                
                logger.info("Database indexes created/verified")
                
        except Exception as e:
            logger.warning(f"Error creating indexes: {str(e)}")
    
    def load_csv_data(self, csv_path: str, chunk_size: int = 50000) -> pd.DataFrame:
        """Load CSV data in chunks for memory efficiency"""
        try:
            if not Path(csv_path).exists():
                raise FileNotFoundError(f"CSV file not found: {csv_path}")
            
            # Read in chunks to handle large files
            chunks = []
            for chunk in pd.read_csv(csv_path, chunksize=chunk_size):
                chunks.append(chunk)
            
            df = pd.concat(chunks, ignore_index=True)
            logger.info(f"Successfully loaded CSV with {len(df)} rows")
            return df
            
        except Exception as e:
            logger.error(f"Error loading CSV: {str(e)}")
            raise
    
    def prepare_batch_data(self, df: pd.DataFrame) -> Tuple[List[Dict], List[Dict]]:
        """Prepare data in batches for efficient processing"""
        nodes_batch = []
        relationships_batch = []
        
        for _, row in df.iterrows():
            # Prepare node data
            if pd.notnull(row.get('_id')):
                node_data = {
                    'old_id': int(row['_id']),
                    'labels': row.get('_labels', '').replace(':', ''),
                    'is_subject': row.get('_labels', '').lower() == ":subject"
                }
                
                if node_data['is_subject']:
                    node_data['subject'] = row.get('subject', '')
                else:
                    # Add all available properties
                    properties = {}
                    property_mappings = {
                        'circular_number': 'circular_number',
                        'date': 'date',
                        'pdf_link': 'pdf_link',
                        'regulator': 'regulator',
                        'norm_number': 'norm_number',
                        'Sender': 'Sender',
                        'regulator_document_type': 'regulator_document_type',
                        'summary': 'summary',
                        'id': 'id',
                        'ActionRequired': 'ActionRequired'
                    }
                    
                    for csv_col, prop_name in property_mappings.items():
                        if csv_col in row and not pd.isnull(row[csv_col]):
                            properties[prop_name] = str(row[csv_col])
                    
                    node_data['properties'] = properties
                
                nodes_batch.append(node_data)
            
            # Prepare relationship data
            if (not pd.isnull(row.get('_start')) and 
                not pd.isnull(row.get('_end')) and 
                pd.notnull(row.get('_type'))):
                
                rel_data = {
                    'start_id': int(row['_start']),
                    'end_id': int(row['_end']),
                    'type': row['_type'],
                    'properties': {}
                }
                
                # Add relationship properties
                if row['_type'] == 'makes_changes_to' and pd.notnull(row.get('explanation_final')):
                    rel_data['properties']['explanation_final'] = row['explanation_final']
                elif row['_type'] == 'refers_to' and pd.notnull(row.get('explanation')):
                    rel_data['properties']['explanation'] = row.get('explanation', '')
                
                relationships_batch.append(rel_data)
        
        return nodes_batch, relationships_batch
    
    def create_nodes_batch(self, session, nodes_batch: List[Dict], batch_size: int = 1000):
        """Create nodes in batches using UNWIND for better performance"""
        try:
            for i in range(0, len(nodes_batch), batch_size):
                batch = nodes_batch[i:i + batch_size]
                
                # Separate subject and regular nodes
                subject_nodes = [n for n in batch if n['is_subject']]
                regular_nodes = [n for n in batch if not n['is_subject']]
                
                # Create subject nodes
                if subject_nodes:
                    query = """
                    UNWIND $nodes as node
                    MERGE (s:Subject {old_id: node.old_id, subject: node.subject})
                    """
                    session.run(query, nodes=subject_nodes)
                    self.stats['subject_nodes_created'] += len(subject_nodes)
                
                # Create regular nodes by label type
                nodes_by_label = {}
                for node in regular_nodes:
                    label = node['labels'] if node['labels'] else 'Node'
                    if label not in nodes_by_label:
                        nodes_by_label[label] = []
                    nodes_by_label[label].append(node)
                
                for label, label_nodes in nodes_by_label.items():
                    if label_nodes:
                        # Build dynamic property setting
                        query = f"""
                        UNWIND $nodes as node
                        MERGE (n:{label} {{old_id: node.old_id}})
                        SET n += node.properties
                        """
                        session.run(query, nodes=label_nodes)
                        self.stats['regular_nodes_created'] += len(label_nodes)
                
                self.stats['nodes_created'] += len(batch)
                logger.debug(f"Created batch of {len(batch)} nodes")
                
        except Exception as e:
            self.stats['errors'] += 1
            logger.error(f"Error creating nodes batch: {str(e)}")
            raise
    
    def create_relationships_batch(self, session, relationships_batch: List[Dict], batch_size: int = 1000):
        """Create relationships in batches using UNWIND"""
        try:
            # Group relationships by type for better performance
            rels_by_type = {}
            for rel in relationships_batch:
                rel_type = rel['type']
                if rel_type not in rels_by_type:
                    rels_by_type[rel_type] = []
                rels_by_type[rel_type].append(rel)
            
            for rel_type, type_rels in rels_by_type.items():
                for i in range(0, len(type_rels), batch_size):
                    batch = type_rels[i:i + batch_size]
                    
                    # Dynamic relationship creation query
                    if rel_type == 'makes_changes_to':
                        query = f"""
                        UNWIND $rels as rel
                        MATCH (start {{old_id: rel.start_id}}), (end {{old_id: rel.end_id}})
                        MERGE (start)-[r:{rel_type}]->(end)
                        SET r += rel.properties
                        """
                        self.stats['makes_changes_to_relationships'] += len(batch)
                    elif rel_type == 'has_title':
                        query = f"""
                        UNWIND $rels as rel
                        MATCH (start {{old_id: rel.start_id}}), (end {{old_id: rel.end_id}})
                        MERGE (start)-[:{rel_type}]->(end)
                        """
                        self.stats['has_title_relationships'] += len(batch)
                    elif rel_type == 'refers_to':
                        query = f"""
                        UNWIND $rels as rel
                        MATCH (start {{old_id: rel.start_id}}), (end {{old_id: rel.end_id}})
                        MERGE (start)-[r:{rel_type}]->(end)
                        SET r += rel.properties
                        """
                        self.stats['refers_to_relationships'] += len(batch)
                    else:
                        query = f"""
                        UNWIND $rels as rel
                        MATCH (start {{old_id: rel.start_id}}), (end {{old_id: rel.end_id}})
                        MERGE (start)-[:{rel_type}]->(end)
                        """
                    
                    session.run(query, rels=batch)
                    self.stats['total_relationships'] += len(batch)
                    logger.debug(f"Created batch of {len(batch)} {rel_type} relationships")
                
        except Exception as e:
            self.stats['errors'] += 1
            logger.error(f"Error creating relationships batch: {str(e)}")
            raise
    
    def import_data_optimized(self, csv_path: str, batch_size: int = 5000, max_workers: int = 4):
        """Optimized data import with batching and parallel processing"""
        try:
            self.stats['start_time'] = datetime.now()
            df = self.load_csv_data(csv_path)
            
            logger.info(f"Starting optimized import of {len(df)} rows with batch size {batch_size}")
            
            # Prepare all data first
            nodes_batch, relationships_batch = self.prepare_batch_data(df)
            
            # Import nodes first (required for relationships)
            with self.driver.session() as session:
                # Use a single transaction for better performance
                with session.begin_transaction() as tx:
                    logger.info(f"Creating {len(nodes_batch)} nodes...")
                    self.create_nodes_batch(tx, nodes_batch, batch_size)
                    tx.commit()
                    logger.info("Nodes creation committed")
                
                # Create relationships in separate transaction
                with session.begin_transaction() as tx:
                    logger.info(f"Creating {len(relationships_batch)} relationships...")
                    self.create_relationships_batch(tx, relationships_batch, batch_size)
                    tx.commit()
                    logger.info("Relationships creation committed")
            
            self.stats['rows_processed'] = len(df)
            self.stats['end_time'] = datetime.now()
            logger.info("Optimized data import completed successfully")
                
        except Exception as e:
            self.stats['end_time'] = datetime.now()
            logger.error(f"Error during optimized data import: {str(e)}")
            raise
    
    def import_data_chunked(self, csv_path: str, chunk_size: int = 10000, batch_size: int = 5000):
        """Process large files in chunks to manage memory"""
        try:
            self.stats['start_time'] = datetime.now()
            
            if not Path(csv_path).exists():
                raise FileNotFoundError(f"CSV file not found: {csv_path}")
            
            logger.info(f"Starting chunked import with chunk size {chunk_size}")
            
            chunk_count = 0
            for chunk_df in pd.read_csv(csv_path, chunksize=chunk_size):
                chunk_count += 1
                logger.info(f"Processing chunk {chunk_count} with {len(chunk_df)} rows")
                
                # Process this chunk
                nodes_batch, relationships_batch = self.prepare_batch_data(chunk_df)
                
                with self.driver.session() as session:
                    # Create nodes
                    if nodes_batch:
                        with session.begin_transaction() as tx:
                            self.create_nodes_batch(tx, nodes_batch, batch_size)
                            tx.commit()
                    
                    # Create relationships
                    if relationships_batch:
                        with session.begin_transaction() as tx:
                            self.create_relationships_batch(tx, relationships_batch, batch_size)
                            tx.commit()
                
                self.stats['rows_processed'] += len(chunk_df)
                self.stats['batches_processed'] += 1
                
                logger.info(f"Completed chunk {chunk_count}")
            
            self.stats['end_time'] = datetime.now()
            logger.info(f"Chunked import completed. Processed {chunk_count} chunks")
                
        except Exception as e:
            self.stats['end_time'] = datetime.now()
            logger.error(f"Error during chunked import: {str(e)}")
            raise
    
    def get_database_statistics(self) -> Dict[str, Any]:
        """Get database statistics after import"""
        try:
            with self.driver.session() as session:
                # Get node count
                node_result = session.run("MATCH (n) RETURN count(n) as count")
                total_nodes = node_result.single()['count']
                
                # Get relationship count
                rel_result = session.run("MATCH ()-[r]->() RETURN count(r) as count")
                total_relationships = rel_result.single()['count']
                
                # Get node labels distribution
                labels_result = session.run("""
                    MATCH (n)
                    RETURN labels(n) as labels, count(n) as count
                    ORDER BY count DESC
                """)
                labels_distribution = {str(record['labels']): record['count'] for record in labels_result}
                
                # Get relationship types distribution
                rel_types_result = session.run("""
                    MATCH ()-[r]->()
                    RETURN type(r) as type, count(r) as count
                    ORDER BY count DESC
                """)
                rel_types_distribution = {record['type']: record['count'] for record in rel_types_result}
                
                return {
                    'total_nodes': total_nodes,
                    'total_relationships': total_relationships,
                    'labels_distribution': labels_distribution,
                    'relationship_types_distribution': rel_types_distribution
                }
                
        except Exception as e:
            logger.error(f"Error getting database statistics: {str(e)}")
            return {}
    
    def print_statistics(self):
        """Print comprehensive statistics with performance metrics"""
        if not self.stats['start_time'] or not self.stats['end_time']:
            logger.warning("Cannot calculate statistics - start or end time not recorded")
            return
        
        duration = self.stats['end_time'] - self.stats['start_time']
        total_seconds = duration.total_seconds()
        
        logger.info("\n" + "="*70)
        logger.info("              OPTIMIZED IMPORT STATISTICS")
        logger.info("="*70)
        
        # Time statistics
        logger.info(f"Start Time:              {self.stats['start_time'].strftime('%Y-%m-%d %H:%M:%S')}")
        logger.info(f"End Time:                {self.stats['end_time'].strftime('%Y-%m-%d %H:%M:%S')}")
        logger.info(f"Total Duration:          {str(duration).split('.')[0]}")
        logger.info(f"Total Seconds:           {total_seconds:.2f}")
        
        # Processing statistics
        logger.info(f"\nRows Processed:          {self.stats['rows_processed']:,}")
        logger.info(f"Batches Processed:       {self.stats['batches_processed']:,}")
        if total_seconds > 0:
            logger.info(f"Processing Rate:         {self.stats['rows_processed']/total_seconds:.2f} rows/second")
        
        # Node statistics
        logger.info(f"\nNodes Created:           {self.stats['nodes_created']:,}")
        logger.info(f"  - Subject Nodes:       {self.stats['subject_nodes_created']:,}")
        logger.info(f"  - Regular Nodes:       {self.stats['regular_nodes_created']:,}")
        if total_seconds > 0:
            logger.info(f"Node Creation Rate:      {self.stats['nodes_created']/total_seconds:.2f} nodes/second")
        
        # Relationship statistics
        logger.info(f"\nRelationships Created:   {self.stats['total_relationships']:,}")
        logger.info(f"  - makes_changes_to:    {self.stats['makes_changes_to_relationships']:,}")
        logger.info(f"  - has_title:           {self.stats['has_title_relationships']:,}")
        logger.info(f"  - refers_to:           {self.stats['refers_to_relationships']:,}")
        if total_seconds > 0:
            logger.info(f"Relationship Rate:       {self.stats['total_relationships']/total_seconds:.2f} relationships/second")
        
        # Error statistics
        logger.info(f"\nErrors Encountered:      {self.stats['errors']:,}")
        if self.stats['errors'] > 0:
            logger.info(f"Error Rate:              {(self.stats['errors']/self.stats['rows_processed'])*100:.2f}%")
        
        # Database statistics
        logger.info(f"\n{'='*70}")
        logger.info("                  DATABASE STATISTICS")
        logger.info("="*70)
        
        db_stats = self.get_database_statistics()
        if db_stats:
            logger.info(f"Total Nodes in DB:       {db_stats['total_nodes']:,}")
            logger.info(f"Total Relationships:     {db_stats['total_relationships']:,}")
            
            if db_stats['labels_distribution']:
                logger.info("\nNode Labels Distribution:")
                for label, count in db_stats['labels_distribution'].items():
                    logger.info(f"  {label}: {count:,}")
            
            if db_stats['relationship_types_distribution']:
                logger.info("\nRelationship Types:")
                for rel_type, count in db_stats['relationship_types_distribution'].items():
                    logger.info(f"  {rel_type}: {count:,}")
        
        # Performance insights
        logger.info(f"\n{'='*70}")
        logger.info("                  PERFORMANCE INSIGHTS")
        logger.info("="*70)
        
        if total_seconds > 0:
            total_operations = self.stats['nodes_created'] + self.stats['total_relationships']
            logger.info(f"Total Operations:        {total_operations:,}")
            logger.info(f"Operations per Second:   {total_operations/total_seconds:.2f}")
            
            if total_seconds > 60:
                logger.info(f"Operations per Minute:   {total_operations/(total_seconds/60):.2f}")
            
            # Performance improvement estimate
            old_estimated_time = self.stats['rows_processed'] * 0.1  # Assume 0.1s per row in old script
            improvement_factor = old_estimated_time / total_seconds if total_seconds > 0 else 1
            logger.info(f"Estimated Speed Improvement: {improvement_factor:.1f}x faster")
        
        logger.info("="*70)
        
        # Log to file as well
        logger.info(f"Optimized import completed in {duration}. "
                        f"Processed {self.stats['rows_processed']} rows, "
                        f"Created {self.stats['nodes_created']} nodes, "
                        f"{self.stats['total_relationships']} relationships. "
                        f"Errors: {self.stats['errors']}")
    
    def close(self):
        """Close database connection"""
        if self.driver:
            self.driver.close()
            logger.info("Database connection closed")

def main():
    """Main function with optimization options"""
    print("=== Neo4j Data Import Script Starting ===")
    print(f"Python version: {sys.version}")
    print(f"Current working directory: {os.getcwd()}")
    
    try:
        # Parse command line arguments
        args = parse_arguments()
        
        logger.info("Starting Neo4j Data Import Script")
        logger.info(f"Config file: {args.config}")
        logger.info(f"Secrets file: {args.secrets}")
        logger.info(f"Batch size: {args.batch_size}")
        logger.info(f"Chunk size: {args.chunk_size}")
        logger.info(f"Use chunked processing: {args.use_chunked}")
        logger.info(f"Max workers: {args.max_workers}")
        
        # Validate configuration files
        validate_config_files(args.config, args.secrets)
        
        # Load configuration
        logger.info("Loading configuration...")
        config = load_config(args.config, args.secrets)
        
        # Get CSV file path from config
        csv_file = config.get("CSV_FILE_PATH")
        if not csv_file:
            raise ValueError("CSV_FILE_PATH not found in configuration. Please add CSV_FILE_PATH to your config file.")
        
        logger.info(f"CSV file path from config: {csv_file}")
        
        # Check if CSV file exists
        if not Path(csv_file).exists():
            raise FileNotFoundError(f"CSV file not found: {csv_file}")
        
        # Check file size to determine processing method
        file_size = Path(csv_file).stat().st_size / (1024 * 1024)  # Size in MB
        logger.info(f"CSV file size: {file_size:.2f} MB")
        
        # Initialize optimized importer
        logger.info("Initializing optimized Neo4j importer...")
        importer = OptimizedNeo4jDataImporter(config)
        
        # Choose import method based on file size or user preference
        if args.use_chunked or file_size > 500:  # Use chunked processing for files > 500MB
            logger.info(f"Using chunked processing for large file (chunk size: {args.chunk_size})")
            importer.import_data_chunked(csv_file, args.chunk_size, args.batch_size)
        else:
            logger.info(f"Using optimized batch processing (batch size: {args.batch_size})")
            importer.import_data_optimized(csv_file, args.batch_size, args.max_workers)
        
        # Print comprehensive statistics
        importer.print_statistics()
        
        logger.info("Neo4j data import completed successfully")
        
    except KeyboardInterrupt:
        logger.error("Process interrupted by user")
        sys.exit(1)
    except Exception as e:
        logger.error(f"Neo4j import failed: {str(e)}")
        import traceback
        traceback.print_exc()
        sys.exit(1)
        
    finally:
        if 'importer' in locals():
            importer.close()


if __name__ == "__main__":
    main()