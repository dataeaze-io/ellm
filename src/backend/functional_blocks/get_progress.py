import time
from flask import jsonify
from azure.core.credentials import AzureKeyCredential
from azure.search.documents import SearchClient
from azure.search.documents.indexes import SearchIndexClient
from src.backend.non_functional_block.data_pipeline.utils.logging_config import logger

logger = logger.bind(phase="application")
class GetIngestionProgress:
    def __init__(self,cfg,text_db,app,graph_db=None):
        self.app=app
        self.cfg = cfg
        self.text_db = text_db
        self.graph_db = graph_db
        self.target_endpoint = self.cfg.get("VECTOR", {}).get("AZURE_SEARCH_ENDPOINT")
        self.target_key = self.cfg.get("AZURE", {}).get("AZURE_SEARCH_KEY")
        self.register_routes()

    
    def register_routes(self):
        self.app.route("/ingestion_progress", methods=["GET"])(self.get_combined_progress)
        self.app.route("/graph_ingestion_progress", methods=["GET"])(self.get_graph_ingestion_progress)

    
    def get_ingestion_progress(self):
        """
        API endpoint to check data ingestion progress for public regulators.

        Checks ingestion progress for all public regulators defined in config.
        Calculates overall progress percentage based on total document counts.

        Returns:
            JSON response with ingestion status for all public regulators
        """
        try:
            # Get public regulators from config
            public_regulators = self.cfg.get("PUBLIC_REGULATORS", [])
            logger.info(f"Public regulators from config: {public_regulators}")

            if not public_regulators:
                return jsonify({
                    "status": "error",
                    "message": "No public regulators configured."
                }), 400

            # Pull data ingestion config
            data_ing_cfg = self.cfg.get("DATA_INGESTION", {}) or {}

            # Get total document count across all regulators
            total_docs_query = """
                SELECT count(*) AS cnt
                FROM docmeta
                WHERE meta->>'doc_type' = 'document'
            """
            total_docs_result = self.text_db.execute_query(total_docs_query)
            total_current_count = int(total_docs_result[0]["cnt"]) if total_docs_result else 0

            logger.info(f"Total documents in database: {total_current_count}")

            # Collect progress for each public regulator
            regulators_progress = []
            overall_status = "completed"  # Assume completed unless we find otherwise
            total_required_count = 0

            for regulator in public_regulators:
                regulator_lower = regulator.lower()
                regulator_upper = regulator.upper()
                required_key = f"{regulator_upper}_COUNT"

                logger.info(f"Checking ingestion for {regulator_upper}, config key: {required_key}")

                # Get required count from config
                min_required = int(data_ing_cfg.get(required_key, 0))
                total_required_count += min_required

                # Query current ingested docs for this regulator
                query = """
                    SELECT count(*) AS cnt
                    FROM docmeta
                    WHERE meta->>'doc_type' = 'document'
                    AND regulator = :regulator
                """
                result = self.text_db.execute_query(query, {"regulator": regulator_lower})
                current_count = int(result[0]["cnt"]) if result else 0

                logger.info(f"Regulator {regulator_upper}: {current_count}/{min_required} documents")

                # Calculate progress percentage for individual regulator
                progress_percentage = 0
                if min_required > 0:
                    progress_percentage = round((current_count / min_required) * 100, 2)

                # Determine status for this regulator
                if current_count >= min_required:
                    reg_status = "completed"
                elif current_count > 0:
                    reg_status = "in_progress"
                    overall_status = "in_progress"
                else:
                    reg_status = "not_started"
                    overall_status = "in_progress"  # Consider not_started as still in progress overall

                regulators_progress.append({
                    "regulator": regulator_upper,
                    "status": reg_status,
                    "current_count": current_count,
                    "required_count": min_required,
                    "progress_percentage": progress_percentage
                })

            # Calculate overall progress percentage based on total documents
            overall_progress_percentage = 0
            if total_required_count > 0:
                overall_progress_percentage = round((total_current_count / total_required_count) * 100, 2)

            logger.info(f"Overall progress: {total_current_count}/{total_required_count} documents ({overall_progress_percentage}%)")

            # Calculate ETA (Estimated Time to Completion)
            eta_seconds = None
            eta_formatted = "Calculating..."

            if overall_status == "in_progress" and total_required_count > 0:
                # Total ingestion time: 5 minutes 3 seconds = 303 seconds
                baseline_total_time = self.cfg["DATA_INGESTION_ETA"]["TEXT_DATABASE"]  # seconds for complete ingestion

                # Calculate remaining time based on progress percentage
                # If we're at X% progress, remaining time = total_time * (100 - X) / 100
                if overall_progress_percentage > 0:
                    remaining_percentage = 100 - overall_progress_percentage
                    eta_seconds = int((baseline_total_time * remaining_percentage) / 100)

                    # Format ETA as MM:SS or HH:MM:SS
                    if eta_seconds < 60:
                        eta_formatted = f"{eta_seconds}s"
                    elif eta_seconds < 3600:
                        minutes = eta_seconds // 60
                        seconds = eta_seconds % 60
                        eta_formatted = f"{minutes}m {seconds}s"
                    else:
                        hours = eta_seconds // 3600
                        minutes = (eta_seconds % 3600) // 60
                        eta_formatted = f"{hours}h {minutes}m"
                else:
                    eta_formatted = "Calculating..."
            elif overall_status == "completed":
                eta_formatted = "Completed"
                eta_seconds = 0

            # Generate overall message
            completed_count = sum(1 for r in regulators_progress if r["status"] == "completed")
            total_count = len(regulators_progress)

            if overall_status == "completed":
                message = f"Data ingestion completed for all {total_count} public regulators."
            else:
                message = f"Data ingestion in progress: {total_current_count}/{total_required_count} documents ingested ({overall_progress_percentage}%). ETA: {eta_formatted}"

            return {
                "status": overall_status,
                "message": message,
                "total_regulators": total_count,
                "completed_regulators": completed_count,
                "total_current_count": total_current_count,
                "total_required_count": total_required_count,
                "overall_progress_percentage": overall_progress_percentage,
                "eta_seconds": eta_seconds,
                "eta_formatted": eta_formatted,
                "regulators": regulators_progress
            }

        except Exception as e:
            logger.error(f"Error in get_ingestion_progress: {e}", exc_info=True)
            return {"status": "error", "message": "Failed to fetch ingestion progress."}, 500

    
    def get_azure_search_migration_progress(self):
        """
        Check Azure AI Search migration progress by comparing current counts
        with expected index counts defined in config (e.g. RBI_INDEX_COUNT).
        """
        try:
            public_regulators = self.cfg.get("PUBLIC_REGULATORS", [])
            if not public_regulators:
                return {"status": "error", "message": "No public regulators configured."}, 400

            data_ing_cfg = self.cfg.get("DATA_INGESTION", {}) or {}

            total_expected_docs = 0
            total_current_docs = 0
            regulators_progress = []
            overall_status = "completed"

            for regulator in public_regulators:
                reg_upper = regulator.upper()
                reg_lower = regulator.lower()
                index_name = f"{reg_lower}_index"

                # ✅ Fetch expected count directly from DATA_INGESTION config
                expected_key = f"{reg_upper}_INDEX_COUNT"
                expected_count = int(data_ing_cfg.get(expected_key, 0))
                total_expected_docs += expected_count

                try:
                    credential = AzureKeyCredential(self.target_key)
                    client = SearchClient(endpoint=self.target_endpoint, index_name=index_name, credential=credential)
                    results = client.search(search_text="*", include_total_count=True, top=0)
                    current_count = results.get_count() or 0
                except Exception as e:
                    logger.warning(f"⚠️ Failed to get count for {index_name}: {e}")
                    current_count = 0

                total_current_docs += current_count
                progress_percentage = round((current_count / expected_count) * 100, 2) if expected_count > 0 else 0

                if current_count >= expected_count and expected_count > 0:
                    reg_status = "completed"
                elif current_count > 0:
                    reg_status = "in_progress"
                    overall_status = "in_progress"
                else:
                    reg_status = "not_started"
                    overall_status = "in_progress"

                regulators_progress.append({
                    "regulator": reg_upper,
                    "status": reg_status,
                    "index_name": index_name,
                    "current_count": current_count,
                    "expected_count": expected_count,
                    "progress_percentage": progress_percentage
                })

            overall_progress_percentage = (
                round((total_current_docs / total_expected_docs) * 100, 2)
                if total_expected_docs > 0 else 0
            )

            eta_seconds = None
            eta_formatted = "Calculating..."
            if overall_status == "in_progress" and overall_progress_percentage > 0:
                baseline_total_time = self.cfg["DATA_INGESTION_ETA"]["VECTOR_DATABASE"]  # baseline seconds
                remaining_percentage = 100 - overall_progress_percentage
                eta_seconds = int((baseline_total_time * remaining_percentage) / 100)
                if eta_seconds < 60:
                    eta_formatted = f"{eta_seconds}s"
                elif eta_seconds < 3600:
                    eta_formatted = f"{eta_seconds // 60}m {eta_seconds % 60}s"
                else:
                    eta_formatted = f"{eta_seconds // 3600}h {(eta_seconds % 3600) // 60}m"
            elif overall_status == "completed":
                eta_seconds = 0
                eta_formatted = "Completed"

            message = (
                f"Azure Search migration completed for all {len(regulators_progress)} regulators."
                if overall_status == "completed"
                else f"Data migration in progress: {total_current_docs}/{total_expected_docs} documents migrated ({overall_progress_percentage}%). ETA: {eta_formatted}"
            )

            return {
                "status": overall_status,
                "message": message,
                "total_regulators": len(regulators_progress),
                "completed_regulators": sum(1 for r in regulators_progress if r["status"] == "completed"),
                "total_current_count": total_current_docs,
                "total_expected_count": total_expected_docs,
                "overall_progress_percentage": overall_progress_percentage,
                "eta_seconds": eta_seconds,
                "eta_formatted": eta_formatted,
                "regulators": regulators_progress
            }, 200

        except Exception as e:
            logger.error(f"Error in get_azure_search_migration_progress: {e}", exc_info=True)
            return {"status": "error", "message": "Failed to fetch Azure Search migration progress."}, 500
        
    
    def get_graph_ingestion_progress(self):
        """
        API endpoint to check graph database ingestion progress.

        Checks current node and relationship counts vs. expected counts in config.
        Calculates overall progress percentage, ETA, and status message.
        Only incomplete components contribute to overall progress percentage.
        """
        try:
            data_ing_cfg = self.cfg.get("DATA_INGESTION", {}) or {}
            expected_nodes = int(data_ing_cfg.get("EXPECTED_NODES", 0))
            expected_rels = int(data_ing_cfg.get("EXPECTED_RELATIONSHIPS", 0))

            if not expected_nodes and not expected_rels:
                return jsonify({
                    "status": "error",
                    "message": "Expected node/relationship counts not configured."
                }), 400

            # Run queries on graph DB
            node_result = self.graph_db.run_query("MATCH (n) RETURN count(n) AS NodeCount")
            rel_result = self.graph_db.run_query("MATCH ()-[r]->() RETURN count(r) AS RelationshipCount")

            node_count = int(node_result[0].get("NodeCount", 0)) if node_result else 0
            rel_count = int(rel_result[0].get("RelationshipCount", 0)) if rel_result else 0

            logger.info(f"Graph DB Ingestion Status: Nodes={node_count}/{expected_nodes}, Rels={rel_count}/{expected_rels}")

            # Check completion status for each component
            nodes_complete = node_count >= expected_nodes
            rels_complete = rel_count >= expected_rels

            # Compute individual progress %
            # Show actual percentage, even if it exceeds 100% (to indicate over-ingestion)
            # Only show exactly 100% when count >= expected
            # If incomplete, cap at 99.99% to avoid rounding confusion
            if expected_nodes > 0:
                if nodes_complete:
                    node_progress = 100.0
                else:
                    calculated = round((node_count / expected_nodes) * 100, 2)
                    node_progress = min(calculated, 99.99)  # Cap at 99.99% if not complete
            else:
                node_progress = 0

            if expected_rels > 0:
                if rels_complete:
                    rel_progress = 100.0
                else:
                    calculated = round((rel_count / expected_rels) * 100, 2)
                    rel_progress = min(calculated, 99.99)  # Cap at 99.99% if not complete
            else:
                rel_progress = 0

            # Determine overall status
            if nodes_complete and rels_complete:
                status = "completed"
            elif node_count > 0 or rel_count > 0:
                status = "in_progress"
            else:
                status = "not_started"

            # Calculate overall progress percentage based on INCOMPLETE components only
            incomplete_components = []
            total_incomplete_current = 0
            total_incomplete_expected = 0

            if not nodes_complete:
                incomplete_components.append("nodes")
                total_incomplete_current += node_count
                total_incomplete_expected += expected_nodes

            if not rels_complete:
                incomplete_components.append("relationships")
                total_incomplete_current += rel_count
                total_incomplete_expected += expected_rels

            # Calculate overall progress
            if status == "completed":
                overall_progress_percentage = 100.0
            elif total_incomplete_expected > 0:
                calculated = round((total_incomplete_current / total_incomplete_expected) * 100, 2)
                # Cap at 99.99% if not fully completed to avoid rounding to 100%
                overall_progress_percentage = min(calculated, 99.99)
            else:
                overall_progress_percentage = 0.0

            # ETA Calculation
            eta_seconds = None
            eta_formatted = "Calculating..."
            baseline_total_time = self.cfg["DATA_INGESTION_ETA"]["GRAPH_DATABASE"]  # seconds

            if status == "completed":
                eta_seconds = 0
                eta_formatted = "Completed"
            elif status == "in_progress":
                if overall_progress_percentage > 0:
                    remaining_percentage = 100 - overall_progress_percentage
                    eta_seconds = max(int((baseline_total_time * remaining_percentage) / 100), 0)

                    if eta_seconds < 60:
                        eta_formatted = f"{eta_seconds}s"
                    elif eta_seconds < 3600:
                        eta_formatted = f"{eta_seconds // 60}m {eta_seconds % 60}s"
                    else:
                        eta_formatted = f"{eta_seconds // 3600}h {(eta_seconds % 3600) // 60}m"
                else:
                    eta_formatted = "Calculating..."
            else:  # not_started
                eta_seconds = baseline_total_time
                eta_formatted = "Not started yet"

            # Construct response message
            if status == "completed":
                message = "Graph database ingestion completed successfully."
            elif status == "in_progress":
                message = f"Graph ingestion in progress: {overall_progress_percentage}% completed. ETA: {eta_formatted}"
            else:
                message = "Graph ingestion has not started yet."

            # Build detailed response with component-level details
            graph_components = []

            # Add Nodes component
            # Determine node status: not_started (0), in_progress (0 < count < expected), or completed (count >= expected)
            if nodes_complete:
                node_status = "completed"
            elif node_count > 0:
                node_status = "in_progress"
            else:
                node_status = "not_started"

            graph_components.append({
                "component": "Nodes",
                "status": node_status,
                "current_count": node_count,
                "required_count": expected_nodes,
                "progress_percentage": node_progress
            })

            # Add Relationships component
            # Determine relationship status: not_started (0), in_progress (0 < count < expected), or completed (count >= expected)
            if rels_complete:
                rel_status = "completed"
            elif rel_count > 0:
                rel_status = "in_progress"
            else:
                rel_status = "not_started"

            graph_components.append({
                "component": "Relationships",
                "status": rel_status,
                "current_count": rel_count,
                "required_count": expected_rels,
                "progress_percentage": rel_progress
            })

            response = {
                "status": status,
                "message": message,
                "total_nodes_expected": expected_nodes,
                "total_relationships_expected": expected_rels,
                "current_nodes": node_count,
                "current_relationships": rel_count,
                "node_progress_percentage": node_progress,
                "relationship_progress_percentage": rel_progress,
                "overall_progress_percentage": overall_progress_percentage,
                "eta_seconds": eta_seconds,
                "eta_formatted": eta_formatted,
                "graph_components": graph_components
            }

            return jsonify(response), 200

        except Exception as e:
            logger.error(f"Error checking graph ingestion progress: {e}", exc_info=True)
            return jsonify({
                "status": "error",
                "message": "Failed to fetch graph ingestion progress."
            }), 500
            
    def get_combined_progress(self):
        """Combine both progress reports."""
        db_result = self.get_ingestion_progress()
        azure_result = self.get_azure_search_migration_progress()

        # normalize to dicts if returned as (data, code)
        db_progress = db_result[0] if isinstance(db_result, tuple) else db_result
        azure_progress = azure_result[0] if isinstance(azure_result, tuple) else azure_result

        return jsonify({
            "database_ingestion": db_progress,
            "azure_search_migration": azure_progress
        }), 200