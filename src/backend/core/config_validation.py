# import tomllib
from typing import Any, Dict, List, Union
from pydantic import BaseModel, field_validator
from enum import Enum


class PlatformType(str, Enum):
    AZURE = "AZURE"
    AWS = "AWS"


class GraphDBType(str, Enum):
    NEO4J = "NEO4J"


class AuthenticationType(str, Enum):
    GOOGLE = "google"
    MICROSOFT = "microsoft"


class RDBMSType(str, Enum):
    POSTGRESQL = "postgresql"


class WorkflowType(str, Enum):
    SINGLEAGENT = "singleagent"
    MULTIAGENT = "multiagent"


class BasicPlanCount(BaseModel):
    checklist: int
    question: int
    changes: int
    refernces: int
    comparedoc: int
    action: int
    compliance: int
    circualr: int
    upload_doc: int


class DataIngestion(BaseModel):
    RBI_COUNT: int
    SEBI_COUNT: int
    IRDAI_COUNT: int
    NFRA_COUNT: int
    IBBI_COUNT: int
    FSDC_COUNT: int
    NPCI_COUNT: int
    EXPECTED_NODES: int
    EXPECTED_RELATIONSHIPS: int
    RBI_INDEX_COUNT: int
    SEBI_INDEX_COUNT: int
    IRDAI_INDEX_COUNT: int
    NFRA_INDEX_COUNT: int
    IBBI_INDEX_COUNT: int
    FSDC_INDEX_COUNT: int
    NPCI_INDEX_COUNT: int

class Audit(BaseModel):
    excluded_usernames: List[str]


class DocCompare(BaseModel):
    UPLOAD_FOLDER: str
    WORD_COUNT_LIMIT: int
    APPLY_WORD_COUNT_CHECK: bool
    EMBEDDING_MODEL: str


class GoogleAuth(BaseModel):
    AUTHENTICATION_TYPE: str
    AUTHENTICATION_CLASS_NAME: str
    GOOGLE_CLIENT_ID: str
    REDIRECT_URI: str
    ACCESS_TOKEN_URL: str
    AUTHORIZED_REDIRECT_URI: str


class MicrosoftAuth(BaseModel):
    ACCESS_TOKEN_URL: str
    AUTHENTICATION_TYPE: str
    AUTHORIZE_URL: str
    MICROSOFT_CONSUMER_KEY: str
    REVOKE_ENDPOINT: str
    BASE_URL: str
    USER_INFO: str
    REDIRECT_URI: str
    ERROR_REDIRECT_URI: str
    CONCURRENT_LOGIN_URI: str
    JWKS_URI: str


class Authentication(BaseModel):
    AUTHORIZED_REDIRECT_URI: str
    GOOGLE: GoogleAuth
    MICROSOFT: MicrosoftAuth


class BasicPlan(BaseModel):
    checklist: int
    question: int
    changes: int
    refernces: int
    comparedoc: int
    action: int
    compliance: int
    circualr: int
    upload_doc: int


class RateLimiter(BaseModel):
    RATE_LIMITS: int


class Compression(BaseModel):
    ENABLE: bool
    TOKEN_THRESHOLD: int


class UsageReportEmail(BaseModel):
    SENDER_EMAIL: str
    SENDER_PASSWORD: str
    RECEIVER_EMAIL: List[str]
    EXCEL_FILENAME: str
    DB_URL_COMPLY: str
    DB_URL_USER_TEXTDB: str


class SMTP(BaseModel):
    SMTP_EMAIL: str
    SMTP_HOST: str
    SMTP_PASSWORD: str
    SMTP_PORT: int


class License(BaseModel):
    REGION: str
    AUDIENCE: str
    DISCOVERY_URL: str
    ROLEARN: str
    LICENSEARN: str
    BENEFICIERY: str
    PRODUCT: str
    ISSUERKEY: str


class Agent(BaseModel):
    ENABLED: str
    WORKFLOW: str
    WORKFLOW_IMPLEMENTATION: str
    AGENT_MODEL: str


class Commands(BaseModel):
    VALID_COMMANDS: List[str]


class RDBMSUser(BaseModel):
    CLASS_NAME: str
    RDBMS_NAME: str
    USERNAME: str
    HOST: str
    PORT: str
    DATABASE_NAME: str


class RDBMSTextDB(BaseModel):
    CLASS_NAME: str
    RDBMS_NAME: str
    USERNAME: str
    HOST: str
    PORT: str
    DATABASE_NAME: str
    PROTOCOL: str
    ENDPOINT: str
    DEFAULT_DATABASE_NAME: str
    POOL_PRE_PING: str
    POOL_RECYCLE: int
    SECTION_EXTRACTOR: str
    SECTION_EXTRACTION_URL: str
    SECTION_EXTRACTION_BASE_URL: str


class Webhook(BaseModel):
    DATABASE_URL: str
    WEBHOOK_SECRET: str
    TENANT_ID: str
    CLIENT_ID: str
    CLIENT_SECRET: str


class SaasDeployment(BaseModel):
    TRIAL_PLAN: str
    TRIAL_PLAN_LIMIT: int
    API_VERSION: str
    BASE_URL: str
    MICROSOFT_LOGIN_URL: str
    AZURE_MARKETPLACE_SCOPE: str
    TEMPORAL_URL: str
    SAAS_BASE_URL: str


class ModelConfig(BaseModel):
    MODEL_API: str
    MODEL_ID: str
    MODEL_NAME: str
    BASE_URL: str
    OPENAI_API_VERSION: str
    TEMPERATURE: float
    MAX_TOKENS: int
    RATE_LIMITS: int
    PROVIDER: str
    ENABLE_THINKING: bool
    SEPARATE_REASONING: bool
    SERVICE_PROVIDER: str


class Cerebras(BaseModel):
    MODEL_NAME: str
    TEMPERATURE: float
    MAX_TOKENS: int
    BASE_URL: str
    PROVIDER: str
    SERVICE_PROVIDER: str


class Embedding(BaseModel):
    MODEL_API: str
    AZURE_DEPLOYMENT: str
    AZURE_ENDPOINT: str
    OPENAI_API_VERSION: str
    CHUNK_SIZE: int


class OCR(BaseModel):
    DOCUMENT_INTELLIGENCE_ENDPOINT: str
    LAYOUT_MODEL_NAME: str
    READ_MODEL_NAME: str
    WORD_COUNT_LIMIT: int


class Vector(BaseModel):
    VECTOR_STORE_API: str
    AZURE_SEARCH_ENDPOINT: str
    SOURCE_AZURE_SEARCH_ENDPOINT: str
    INDEX_NAME: List[str]
    RETRIEVE_NO_CHUNKS: int
    SERVERLESS: str
    LOCALHOST: str
    BULK_SIZE: int
    ENGINE: str
    TOTAL_TOKEN_LIMIT: int
    REGULATOR_DOCUMENT_TYPE: List[str]
    THRESHOLD: float


class Neo4jGraph(BaseModel):
    GRAPH_DATABASE_API: str
    USERNAME: str
    URL: str

class ContactUs(BaseModel):
    EMAIL_SEND: str
    EMAIL_SMTP_PORT: str
    EMAIL_SMTP_SERVER: str
    EMAIL_USER: str


class Templates(BaseModel):
    CHECKLIST_TEMPLATE: str
    SYSTEM_PROMPT_RAG: str
    RAG_TEMPLATE: str
    AGENT_PROMPT_TEMPLATE: str
    HELP_MESSAGE: str
    INVITE_USER_MESSAGE: str
    EXPLANATION_PROMPT: str

class DataIngestionETA(BaseModel):
    TEXT_DATABASE: int
    VECTOR_DATABASE: int
    GRAPH_DATABASE: int
    
class GunicornConfig(BaseModel):
    """Configuration for Gunicorn worker memory-based scaling"""
    TOTAL_MEMORY_MB: int
    MEMORY_PER_WORKER_MB: int

    @field_validator("TOTAL_MEMORY_MB")
    @classmethod
    def validate_total_memory_mb(cls, v):
        if v < 1024:
            raise ValueError("TOTAL_MEMORY_MB must be at least 1024 (1GB)")
        return v

    @field_validator("MEMORY_PER_WORKER_MB")
    @classmethod
    def validate_memory_per_worker_mb(cls, v):
        if v < 50:
            raise ValueError("MEMORY_PER_WORKER_MB must be at least 50 MB")
    
class ConfigValidator(BaseModel):
    """Main configuration validator"""
    
    # Root level fields
    RESOURCE_URI: str
    PLAN_DIMENSION: str
    PLAN_ID: str
    WORKSPACE: bool
    SUPPORTED_FILE_EXTENSIONS: List[str]
    TOKEN_USAGE_METRIC: str
    PLATFORM: str
    APPLICATION_TYPE: str
    DOMAIN: str
    GRAPH_DB: str
    TOKEN: str
    LICENSE_PLATFORM: str
    LOBS_LIST: List[str]
    WEBPAGES: List[str]
    TOKEN_LIMIT: int
    MAX_TOKEN_VALUE: int
    DATABASE_UPDATE_SCRIPT: str
    ENABLE_LICENSE_VALIDATION: bool
    CHECKLIST_PROMPT_VERSION: str
    REGULATOR_LIMIT: str
    FALLBACK_MODEL: bool
    OPERATIONS_LIST: List[str]
    PUBLIC_REGULATORS: List[str]
    CHECKLIST_COMMAND: List[str]
    UPLOAD_PIPELINE_CONFIG: str
    SECTION_EXTRACTION_URL: str
    PLAN: str
    DISABLE_VECTOR_DB: bool
    DISABLE_GRAPH_DB: bool
    DEPLOYMENT: str
    SERVICE: str
    
    # Nested sections
    BASIC_PLAN_COUNT: BasicPlanCount
    DATA_INGESTION: DataIngestion
    AUDIT: Audit
    DOCCOMPARE: DocCompare
    AUTHENTICATION: Authentication
    BASIC: Dict[str, BasicPlan]  # BASIC.PLAN
    RATE_LIMITER: RateLimiter
    COMPRESSION: Compression
    SMTP: SMTP
    LICENSE: License
    AGENT: Agent
    COMMANDS: Commands
    RDBMS: Dict[str, Union[RDBMSUser, RDBMSTextDB]]  # RDBMS.USER and RDBMS.TEXTDB
    WEBHOOK: Webhook
    SAAS_DEPLOYMENT: SaasDeployment
    DEFAULT: ModelConfig
    QUESTION_ANSWERING: ModelConfig
    COMPARE_DOCUMENT: ModelConfig
    CHECKLIST_CREATION: ModelConfig
    REFERENCES_CHANGES: ModelConfig
    CEREBRAS: Cerebras
    EMBEDDING: Embedding
    OCR: OCR
    VECTOR: Vector
    NEO4J_GRAPH: Neo4jGraph
    CONTACTUS: ContactUs
    TEMPLATES: Templates
    DATA_INGESTION_ETA: DataIngestionETA
    GUNICORN: GunicornConfig

    @field_validator('TOKEN_USAGE_METRIC')
    @classmethod
    def validate_token_usage_metric(cls, v: str) -> str:
        valid_values = ["input", "output", "total"]
        if v not in valid_values:
            raise ValueError(f"TOKEN_USAGE_METRIC must be one of {valid_values}")
        return v

    @field_validator('SUPPORTED_FILE_EXTENSIONS')
    @classmethod
    def validate_file_extensions(cls, v: List[str]) -> List[str]:
        for ext in v:
            if not ext.startswith('.'):
                raise ValueError(f"File extension must start with '.': {ext}")
        return v


def validate_config(config: Any) -> tuple[bool, str]:
    """
    Validate TOML configuration file.
    
    Args:
        config_path: Path to the TOML configuration file
        
    Returns:
        tuple: (validation_status: bool, message: str)
    """
    try:
        # If input is a file path, read the TOML file
        # 
        config_data = config.as_dict()
        ConfigValidator.model_validate(config_data)
        return True, "Configuration validation successful."   
    except FileNotFoundError:
        return False, "Configuration file not found."
    
    # except tomllib.TOMLDecodeError as e:
    #     return False, f"TOML Decode Error: {e}"
    
    except Exception as e:
        return False, f"Validation Error: {e}"


# # Example usage
# if __name__ == "__main__":
#     # Validate the configuration
#     from dynaconf import Dynaconf   
    
#     settings = Dynaconf(settings_files=["/home/vaishnavi/Dataeaze/marketplace/config/azure_config.toml"])
#     config = settings
#     is_valid,message = validate_config(config)
    
#     print(f"Validation Status: {is_valid}")
#     print(f"Message: {message}")