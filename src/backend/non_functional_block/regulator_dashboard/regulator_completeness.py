from flask import Flask, jsonify, request, session
from dynaconf import Dynaconf
from src.backend.core.handler import (
    relationaldb_handler
)

class DZRegulatorCompleteness:
    def __init__(self: "DZRegulatorCompleteness",
                 session: session,
                 app: Flask,
                 cfg: Dynaconf) -> None:
        """Initialize DZRegulatorCompleteness.
        Parameters
        ----------
        - session (session): The Flask session object.
        - app (Flask): The Flask application instance.
        - cfg (Dynaconf): The configuration object.
        Returns
        -------
        None
        """
        self.app = app
        self.session = session
        self.cfg = cfg
        self.text_db = relationaldb_handler(config=cfg)
        self.register_routes()
        
    def register_routes(self: "DZRegulatorCompleteness") -> None:
        """Register routes for the Flask application."""
        self.app.route("/api/regulators/completeness", methods=["GET"])(self.get_overall_completeness)
        self.app.route("/api/regulators/completeness/<string:regulator>", methods=["GET"])(self.get_regulator_completeness)
        self.app.route("/api/regulators/invalids/<string:regulator>", methods=["GET"])(self.get_regulator_invalid)
        self.app.route("/api/regulators/missings/<string:regulator>", methods=["GET"])(self.get_regulator_missing_ingested)
        
    def get_regulator_missing_ingested(self: "DZRegulatorCompleteness", regulator: str) -> jsonify:
        """Get missing ingested data for a specific regulator.
        Parameters
        ----------
        regulator : str
            The name of the regulator.
        Returns
        -------
        jsonify: JSON response containing the missing ingested data of the specified regulator.
        """
        try:
            regulator = regulator.lower()
            missing_data_query = """SELECT meta->>'subject' AS subject,
                                            meta->>'html_link' AS html_link,
                                            meta->>'regulator_document_type' AS regulator_document_type
                                    FROM regdocmeta
                                    WHERE (is_invectordb=FALSE OR is_textdb_prompt_processed=FALSE OR is_ingraphdb=FALSE) AND lower(regulator) = :regulator;
                                """
            print("Missing Data Query:", regulator, flush=True)
            missing_data = self.text_db.execute_query(missing_data_query, params={"regulator": regulator})
            if not missing_data:
                return jsonify({"missing_data": []}), 200
            return jsonify({"missing_data":missing_data}), 200
        except Exception as e:
            return jsonify({"error": str(e)}), 500
        
    def get_regulator_invalid(self, regulator) -> jsonify:  
        """Get invalid data for a specific regulator.
        Parameters
        ----------
        regulator : str
            The name of the regulator.
        Returns
        -------
        jsonify: JSON response containing the invalid data of the specified regulator.
        """
        regulator = regulator.lower()
        try:
            invalid_data_query = """SELECT meta->>'subject' AS subject,
                                            meta->>'html_link' AS html_link,
                                            meta->>'regulator_document_type' AS regulator_document_type,
                                            invalid_reason
                                    FROM regdocmeta
                                    WHERE lower(regulator) = :regulator AND is_intextdb= FALSE;
                                    """
            invalid_data = self.text_db.execute_query(invalid_data_query, params={"regulator": regulator})
            if not invalid_data:
                return jsonify({"invalid_data": []}), 200
            return jsonify({"invalid_data":invalid_data}), 200
        except Exception as e:
            return jsonify({"error": str(e)}), 500
        
    def get_regulator_completeness(self: "DZRegulatorCompleteness", regulator: str) -> jsonify:
        """Get completeness of a specific regulator's data.
        Parameters
        ----------
        regulator : str
            The name of the regulator.
        Returns
        -------
        jsonify: JSON response containing the completeness of the specified regulator.
        """
        try:
            regulator = regulator.lower()
            completeness_query = """WITH latest_docs AS (
                                    SELECT DISTINCT ON (meta->>'regulator_document_type') 
                                        meta->>'regulator_document_type' AS doc_type,
                                        meta->>'html_link' AS html_link,
                                        meta->>'subject' AS subject,
                                        meta->>'date' AS date
                                    FROM regdocmeta
                                    WHERE meta->>'date' IS NOT NULL
                                    AND lower(regulator) = :regulator
                                    AND (
                                        meta->>'date' ~ '^\d{2}-\d{2}-\d{4}' OR
                                        meta->>'date' ~ '^\d{4}$'
                                    )
                                    ORDER BY meta->>'regulator_document_type', 
                                        TO_DATE(
                                            CASE
                                                WHEN meta->>'date' ~ '^\d{4}$' THEN '01-01-' || (meta->>'date')::text
                                                ELSE (meta->>'date')::text
                                            END,
                                            'DD-MM-YYYY'
                                        ) DESC
                                )                                                   
                                SELECT                             
                                    r.meta->>'regulator_document_type' AS regulator_document_type,
                                    COUNT(*) FILTER (WHERE r.is_invalid = FALSE) AS no_valid_doc_on_website,
                                    COUNT(*) FILTER (WHERE r.is_intextdb = TRUE) AS no_pulled_data_successfully,
                                    COUNT(*) FILTER (
                                        WHERE
                                        r.is_intextdb = TRUE AND
                                        r.is_invectordb = TRUE AND
                                        r.is_textdb_checklist_processed = TRUE AND
                                        r.is_textdb_summary_processed = TRUE AND
                                        r.is_ingraphdb = TRUE
                                    ) AS no_successfully_ingested_pulled_data,
                                    jsonb_build_object(
                                        'html_link', l.html_link,
                                        'subject', l.subject,
                                        'date', l.date
                                    ) AS latest_doc_meta
                                FROM regdocmeta r
                                JOIN latest_docs l
                                    ON r.meta->>'regulator_document_type' = l.doc_type
                                WHERE lower(r.regulator) = :regulator
                                AND r.meta->>'date' IS NOT NULL
                                GROUP BY r.meta->>'regulator_document_type', l.html_link, l.subject, l.date;
                                """
            completeness_data = self.text_db.execute_query(completeness_query, params={"regulator": regulator})
            if not completeness_data:
                return jsonify({"regulator_completeness": []}), 200
            return jsonify({"regulator_completeness":completeness_data}), 200
        except Exception as e:
            return jsonify({"error": str(e)}), 500

    def get_overall_completeness(self: "DZRegulatorCompleteness") -> jsonify:
        """Get overall completeness of regulator data.
        Returns
        -------
        jsonify: JSON response containing the overall completeness.
        """
        try:
            completeness_data_query = """
            SELECT 
                regulator AS regulator,
                ROUND(
                    100.0 * COUNT(*) FILTER (
                        WHERE
                            is_intextdb = TRUE AND
                            is_invectordb = TRUE AND
                            is_textdb_checklist_processed = TRUE AND
                            is_textdb_summary_processed = TRUE AND
                            is_ingraphdb = TRUE
                    ) / NULLIF(COUNT(*), 0),
                    2
                ) AS completeness_percentage,
                MAX(modified_at) AS last_updated
            FROM regdocmeta
            GROUP BY regulator;
            """
            completeness_data = self.text_db.execute_query(completeness_data_query)
            print("Completeness Data:", completeness_data, flush=True)
            if not completeness_data:
                return jsonify({"overall_completeness_data": []}), 200
            return jsonify({"overall_completeness_data":completeness_data}), 200
        except Exception as e:
            return jsonify({"error": str(e)}), 500
