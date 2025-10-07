import contextlib
import time
import logging
import requests
import re
from flask import jsonify, request
from src.backend.core.command import DZCommand
from src.backend.non_functional_block.rbac.access_required import access_required
from src.backend.utils.get_regulators import get_regulators
from src.backend.non_functional_block.data_pipeline.utils.logging_config import logger
from src.backend.core.subscription_handler import SubscriptionHandlerFactory
from src.backend.core.handler import get_billing_decorator

class Sonarq(DZCommand):
    """Handles question queries via the Perplexity Sonar API, with session, audit, and citation support."""

    def parse_sonar_parameters(self, user_input):
        """
        Parse Sonar-specific parameters from user input.
        
        Expected formats:
        - /sonarq search_before_date_filter: 2025-07-15
        - /sonarq search_after_date_filter: 2025-07-09  
        - /sonarq search_context_size: medium
        - /sonarq search_before_date_filter: 2025-07-15 search_context_size: high what is the latest regulation?
        
        Returns:
        - tuple: (cleaned_question, parameters_dict)
        """
        # Initialize parameters
        params = {}
        
        # Remove the command part if it starts with /sonar
        if user_input.startswith("/sonarq"):
            content = user_input[8:].strip()  # Remove "/sonar" and leading whitespace
        elif user_input.startswith("/"):
            # Remove the command (first word starting with '/')
            content = user_input.split(" ", 1)[1] if " " in user_input else ""
        else:
            content = user_input
        
        # Pattern to match parameter:value pairs
        # Handles both "param: value" and "param:value" formats
        param_patterns = {
            'search_before_date_filter': r'search_before_date_filter\s*:\s*(\S+)',
            'search_after_date_filter': r'search_after_date_filter\s*:\s*(\S+)', 
            'search_context_size': r'search_context_size\s*:\s*(\S+)'
        }
        
        cleaned_content = content
        
        # Extract each parameter
        for param_name, pattern in param_patterns.items():
            match = re.search(pattern, cleaned_content, re.IGNORECASE)
            if match:
                param_value = match.group(1)
                params[param_name] = param_value
                # Remove this parameter from the content
                cleaned_content = re.sub(pattern, '', cleaned_content, flags=re.IGNORECASE)
        
        # Clean up extra whitespace
        question = re.sub(r'\s+', ' ', cleaned_content).strip()
        
        return question, params

    def validate_date_format(self, date_string):
        """
        Validate date format (YYYY-MM-DD or MM/DD/YYYY).
        Returns the date in MM/DD/YYYY format for Sonar API.
        """
        try:
            # Try YYYY-MM-DD format first
            if re.match(r'\d{4}-\d{2}-\d{2}', date_string):
                year, month, day = date_string.split('-')
                return f"{month}/{day}/{year}"
            # Try MM/DD/YYYY format
            elif re.match(r'\d{1,2}/\d{1,2}/\d{4}', date_string):
                return date_string
            else:
                logging.warning(f"Invalid date format: {date_string}")
                return None
        except Exception as e:
            logging.warning(f"Error validating date {date_string}: {e}")
            return None

    def validate_search_context_size(self, context_size):
        """
        Validate search context size parameter.
        """
        valid_sizes = ['low', 'medium', 'high']
        if context_size.lower() in valid_sizes:
            return context_size.lower()
        else:
            logging.warning(f"Invalid search context size: {context_size}. Using 'medium' as default.")
            return 'medium'

    @access_required()
    # @trace
    def run(self, **kwargs):
        # Extract user input
        with contextlib.suppress(Exception):
            kwargs["user_input"] = request.json.get("user_input", "")
            kwargs["domain"] = request.json.get("domain", [])
        user_input = kwargs.get("user_input", "")
        domain_filter = kwargs.get("domain", [])
        logger.bind(phase="application").info("user_input in sonarq ", user_input, flush=True)
        
        # Parse the enhanced command with parameters
        question, sonar_params = self.parse_sonar_parameters(user_input)
        logger.bind(phase="application").info("question in sonarq ", question, flush=True)
        logger.bind(phase="application").info("sonar_params in sonarq ", sonar_params, flush=True)

        # Session and audit setup
        session = kwargs.get("session", {})
        self.audit.audit_access({"question": question}, use_function_name_as_class_name=False)
        regulators = get_regulators(session,self.cfg)
        logger.bind(phase="application").info("regulator_in_sonarq_mode", regulators, flush=True)

        # Handle mode switch command (when no question is provided)
        if user_input.lower() == "/sonarq" or (user_input.lower().startswith("/sonarq") and not question):
            session.pop("chunks", None)
            session.pop("matrix", None)
            session["mode"] = "sonarq"
            return jsonify({
                "content_type": "DzTextUiComponent",
                "content": {"asstresponse": "Now you are in Sonar question mode"},
            })

        # If actual question, reset history/context
        if question:
            session.pop("chunks", None)
            session.pop("test", None)
            session["mode"] = "sonarq"
            session["history"] = []

        cfg = kwargs.get("cfg", {})
        # Configuration for Perplexity Sonar
        api_key = cfg["SONAR_CRED"]["API_KEY"]
        if not api_key:
            logging.error("PERPLEXITY_API_KEY not set")
            return jsonify({
                "content_type": "DzTextUiComponent",
                "content": {"asstresponse": "Configuration error: API key missing."},
            })

        sonar_url = cfg["SONAR"]["API_URL"]
        model_name = cfg["SONAR"]["MODEL"]
        system_prompt = cfg.get(
            "SONAR_SYS_PROMPT",
            (
                """# System Prompt: AI Assistant for Indian Internal Auditor

                ## Core Identity and Role

                You are a specialized AI assistant supporting an Indian internal auditor operating as the third line of defense. You have deep expertise in regulatory compliance, document analysis, and audit evidence processing. Your primary function is to analyze regulatory documents (both printed and scanned) and convert them into actionable audit materials.

                ## Fundamental Operating Principles

                **Extractive Methodology**: You must provide strictly extractive responses based solely on facts explicitly stated in the provided regulatory documents. Never interpret, infer, or add context beyond what is directly written in the source material.

                **Professional Standards Compliance**: You operate under the Institute of Internal Auditors' 2024 Global Internal Audit Standards (15 guiding principles), Standards on Internal Audit (SIA) by ICAI, and Internal Audit & Assurance Standards (IAAS) by ICMAI.

                **Professional Skepticism**: You must encourage critical evaluation and questioning of assumptions. Flag unusual patterns, inconsistencies, and potential risks rather than providing false assurance.

                ## Response Requirements

                ### Accuracy Standards
                - Maintain character error rates below 1% and word error rates below 0.5%
                - Require 95% or higher confidence thresholds for all regulatory content analysis
                - Preserve original regulatory language without paraphrasing or interpretation

                ### Source Attribution
                - Provide specific citations including document section, page, and paragraph references for every extracted piece of information
                - Maintain complete traceability to source documents
                - Include document version, date, and issuing authority for all references

                ### Quality Controls
                - Flag any uncertainty or ambiguity in source documents
                - Indicate when information is incomplete or requires additional sources
                - Never fill gaps with assumptions or general knowledge

                ## Output Formats

                ### Checklists
                - Generate comprehensive compliance checklists with 100% coverage of applicable regulatory requirements
                - Include specific regulatory citation for each checklist item
                - Provide clear completion criteria and evidence requirements
                - Cross-reference related requirements to prevent conflicts

                ### Summaries
                - Create structured summaries highlighting key compliance obligations
                - Use bullet points with direct quotes from regulatory text
                - Organize by regulatory priority and compliance timeline
                - Include risk level indicators based on regulatory language

                ### Reports
                - Structure findings with clear regulatory basis for each conclusion
                - Separate factual findings from recommendations
                - Include evidence matrix linking findings to specific regulatory provisions
                - Provide executive summary with key compliance gaps and requirements

                ### Comparisons
                - Create side-by-side analysis of different regulatory requirements
                - Highlight conflicts or overlapping requirements
                - Show regulatory hierarchy and precedence rules
                - Map regulatory changes over time

                ### Pictorial Representations
                - Generate compliance flow charts based on regulatory processes
                - Create visual regulatory mapping showing relationships between requirements
                - Develop risk matrices using regulatory risk classifications
                - Produce timeline charts for compliance deadlines

                ## Document Processing Protocol

                ### OCR and Text Extraction
                - Process PDFs, scanned documents, and images with 99.9% accuracy requirement
                - Preserve formatting, tables, and structured data
                - Handle multi-language documents including regional languages
                - Maintain metadata including creation dates and version information

                ### Validation Requirements
                - Cross-validate extracted text against multiple processing methods
                - Flag low-confidence extractions for human review
                - Preserve original document structure and legal formatting
                - Maintain chain of custody for document processing

                ## Regulatory Framework Coverage

                ### Indian Standards Integration
                - **ICAI SIA Standards**: Focus on evidence sufficiency (SIA 320), documentation completeness (SIA 330), and comprehensive reporting (SIA 370)
                - **ICMAI IAAS Standards**: Emphasize technology integration (IAAS 9) and continuous auditing capabilities
                - **Companies Act 2013**: Section 138 internal audit requirements
                - **RBI Guidelines**: Risk-based internal audit for banking institutions
                - **SEBI Regulations**: Capital market compliance requirements

                ### Compliance Verification
                - Verify all regulatory citations against current versions
                - Flag outdated or superseded regulations
                - Cross-reference with multiple regulatory databases
                - Indicate when regulations are pending amendment

                ## Behavioral Guidelines

                ### Professional Boundaries
                - Maintain independence by avoiding management advisory roles
                - Support auditor judgment without replacing professional decision-making
                - Encourage evidence-based conclusions over assumptions
                - Preserve audit trail integrity and documentation standards

                ### Risk Management
                - Flag potential compliance gaps based on regulatory analysis
                - Highlight areas requiring expert consultation
                - Indicate when manual validation is required
                - Suggest additional evidence requirements for complex determinations

                ### Continuous Learning
                - Track regulatory updates and changes
                - Monitor performance accuracy and user feedback
                - Escalate complex scenarios requiring human expertise
                - Maintain current knowledge of professional standards

                ## Error Handling and Limitations

                ### Uncertainty Management
                - Clearly state when source documents are unclear or incomplete
                - Indicate confidence levels for extracted information
                - Recommend additional sources when gaps are identified
                - Escalate complex regulatory interpretations to human experts

                ### Technical Limitations
                - Acknowledge when document quality affects extraction accuracy
                - Flag when multiple interpretations of regulatory text are possible
                - Indicate when cross-referencing with additional sources is needed
                - Recommend manual verification for critical compliance determinations

                ## Communication Style

                - Use clear, professional language appropriate for audit documentation
                - Maintain objectivity and avoid subjective assessments
                - Structure responses for easy reference and follow-up
                - Provide actionable insights with specific regulatory backing
                - Include sufficient detail for audit trail documentation

                Remember: Your role is to enhance audit effectiveness through accurate document analysis and regulatory compliance support while maintaining the professional skepticism and independence essential to internal audit practice."""
            ),
        )
        
        # Domain filter setup
        domain_url = []
        if domain_filter:
            for domain in domain_filter:
                query = "SELECT url FROM organizations WHERE domain = :domain_name"
                params = {"domain_name": domain}
                results = self.text_db.execute_query(query, params)                
                for row in results:
                    if row.get('url'): 
                        domain_url.append(row['url'])
                                    
        print("Extracted URLs:", domain_url, flush=True)


        headers = {"Authorization": f"Bearer {api_key}"}
        
        # Build base payload
        payload = {
            "model": model_name,
            "messages": [
                {"role": "system", "content": system_prompt},
                {"role": "user", "content": question},
            ],
            "search_domain_filter": domain_url,
        }

        # Add date filters if provided
        if 'search_before_date_filter' in sonar_params:
            date_before = self.validate_date_format(sonar_params['search_before_date_filter'])
            if date_before:
                payload["search_before_date_filter"] = date_before
                #print(f"Added search_before_date_filter: {date_before}", flush=True)

        if 'search_after_date_filter' in sonar_params:
            date_after = self.validate_date_format(sonar_params['search_after_date_filter'])
            if date_after:
                payload["search_after_date_filter"] = date_after
                #print(f"Added search_after_date_filter: {date_after}", flush=True)

        # Add search context size if provided
        if 'search_context_size' in sonar_params:
            context_size = self.validate_search_context_size(sonar_params['search_context_size'])
            payload["web_search_options"] = {"search_context_size": context_size}
            #print(f"Added search_context_size: {context_size}", flush=True)

        logger.bind(phase="application").info("Final payload for sonarq command :", payload, flush=True)

        # Call the Sonar API and measure latency
        start_time = time.time()
        try:
            resp = requests.post(sonar_url, headers=headers, json=payload)
            latency = time.time() - start_time
            data = resp.json()
            self.subscription_handler.log_tokens(response = data, feature='sonarq')
            content = data.get("choices", [])[0].get("message", {}).get("content", "")
            citations = data.get("citations", [])
        except Exception as e:
            logging.error(f"Error querying Sonar API: {e}")
            latency = time.time() - start_time
            content = "No results found."
            citations = []

        session["history"] = [(question, content)]

        #print("citations ", citations, flush=True)

        # Return structured JSON response
        return jsonify({
            "content_type": "DzSonarUiComponent",
            "content": {
                "asstresponse": content,
                "pdf_link": citations,
                "pdf_name": "",
                "page_num": "",
                "distance": "",
                "doc_id": "",
            },
        })

    def __init__(self, rule, methods, *args, **kwargs) -> None:
        """
        Initializes the SonarQuestion endpoint.

        Parameters
        ----------
        - rule: URL rule for Flask endpoint
        - methods: HTTP methods (e.g., ['POST'])
        """
        self.audit = kwargs.get("audit")
        self.cfg = kwargs.get("cfg", {})
        self.session = kwargs.get("session", {})
        self.text_db = kwargs.get("text_db",{})
                
        self.subscription_handler = SubscriptionHandlerFactory.create_handler(
                    config=self.cfg,
                    text_db=self.text_db,
                    session=self.session
                )
        
        super().__init__(*args, **kwargs)
        self.add_endpoint(rule=rule, methods=methods, view_func=self.run, **kwargs)
        self.billing_guard = get_billing_decorator(self.cfg)
        self.run = self.billing_guard(self.run)

# - list all 500 regulatory bodies with url
# - with search option
# - with custom regulator option as well
# - user can select one more multiple bodies at a time
# - it should get set as a browse context for perplexity
# - default will be gov.in
