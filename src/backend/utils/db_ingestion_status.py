from src.backend.utils.get_regulators import get_regulators
from flask import jsonify
from src.backend.non_functional_block.data_pipeline.utils.logging_config import logger

logger = logger.bind(phase="application")

def handle_textdb_failure(kwargs):
        """Handles fallback logic when RAG fails.

        This checks ingestion status for regulators and provides a user-friendly response.
        """
        try:
            cfg = kwargs.get("cfg", {})
            session = kwargs.get("session")
            regulators = get_regulators(session,cfg)  # e.g., "rbi", "ibbi"
            if regulators:
                regulator_key = regulators.upper()  # "RBI"
                required_key = f"{regulator_key}_COUNT"

                # Pull required count from [DATA_INGESTION] section
                data_ing_cfg = cfg.get("DATA_INGESTION", {}) or {}
                min_required = int(data_ing_cfg.get(required_key, 0))

                # Query current ingested docs for this regulator
                result = kwargs["text_db"].execute_query(
                    "SELECT count(*) AS cnt FROM docmeta "
                    "WHERE meta->>'doc_type' = 'document' AND regulator = :regulator",
                    {"regulator": regulators},
                )
                current_count = int(result[0]["cnt"]) if result else 0
                logger.info(f"Ingestion status for '{regulators}': {current_count}/{min_required} documents ingested.")
                # If not enough yet, inform the user that ingestion is in progress
                if current_count < min_required:
                    return jsonify(
                        {
                            "content_type": "DzTextUiComponent",
                            "content": {
                                "asstresponse": (
                                    f"Data ingestion is in progress for regulator {regulators.upper()}. "
                                )
                            },
                        }
                    )
        except Exception as inner:
            logger.warning(f"Ingestion check failed: {inner}")

def check_graph_db_ingestion_status(kwargs):
        """Check node and relationship counts vs config."""
        try:
            cfg = kwargs.get("cfg", {})
            graph_db = kwargs.get("graph_db", {})
            expected_nodes = int(cfg["DATA_INGESTION"]["EXPECTED_NODES"])
            expected_rels = int(cfg["DATA_INGESTION"]["EXPECTED_RELATIONSHIPS"])

            node_count = graph_db.run_query("MATCH (n) RETURN count(n) AS NodeCount")[0]["NodeCount"]
            rel_count = graph_db.run_query("MATCH ()-[r]->() RETURN count(r) AS RelationshipCount")[0]["RelationshipCount"]
            logger.info(f"Graph DB Ingestion Status - Nodes: {node_count}/{expected_nodes}, Relationships: {rel_count}/{expected_rels}")
            if node_count < expected_nodes and rel_count < expected_rels:
                return jsonify(
                        {
                            "content_type": "DzTextUiComponent",
                            "content": {
                                "asstresponse": "Data ingestion is in progress."
                            },
                        }
                    )
            else:
                return jsonify(
                {
                    "content_type": "DzTextUiComponent",
                    "content": {
                        "asstresponse": "No relationships/changes for this document.",
                    },
                },
            )
        except Exception as e:
            logger.warning(f"Ingestion check failed: {e}")