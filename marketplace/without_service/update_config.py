import toml
import os
import re

# Get the directory where this script is located
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
settings_conf = os.path.join(BASE_DIR, "settings.conf")

# ----------------------------
# Function to read settings.conf
# ----------------------------
def load_settings(conf_path):
    settings = {}
    with open(conf_path, "r") as f:
        for line in f:
            line = line.strip()
            if not line or line.startswith("#"):
                continue
            match = re.match(r'(\w+)="([^"]*)"', line)
            if match:
                key, value = match.groups()
                settings[key] = value
    return settings

# ----------------------------
# Load paths from settings.conf
# ----------------------------
settings = load_settings(settings_conf)

source_file = settings.get("CFG_PATH")
secrets_file = settings.get("SECRETS_PATH")
azure_config_file = settings.get("CONFIG_PATH")

# ----------------------------
# Load all TOML configurations
# ----------------------------
with open(source_file, "r") as src:
    source_config = toml.load(src)

with open(secrets_file, "r") as sec:
    secrets_config = toml.load(sec)

with open(azure_config_file, "r") as azure_file:
    azure_config = toml.load(azure_file)

# ----------------------------
# Extract values from source_config.toml
# ----------------------------
dnsName = f"https://{source_config['dnsName']}"
tenantID = source_config['tenantID']
postgres_host = source_config['postgresHost']
azure_endpoint = source_config['openaiEndpoint']
openai_key = source_config["openaiKey"]
azure_search_endpoint = source_config['azureSearchEndpoint']
azure_search_key = source_config["azureSearchKey"]
clientID = source_config['clientID']
clientSecretKey = source_config["clientSecretKey"]
subscriptionID = source_config['subscriptionID']
resourceGroup = source_config['resourceGroup']
emailID = source_config['emailID']
managedApplicationName = source_config['managedApplicationName']
doc_intelligence_endpoint = source_config['docIntelligenceEndpoint']
doc_intelligence_key = source_config["docIntelligenceKey"]
checklist_creation_endpoint = source_config["checklistCreationEndpoint"]
checklist_creation_api_key = source_config["checklistCreationApiKey"]
compare_document_endpoint = source_config["compareDocumentEndpoint"]
compare_document_api_key = source_config["compareDocumentApiKey"]
question_answering_endpoint = source_config["questionAnsweringEndpoint"]
question_answering_api_key = source_config["questionAnsweringApiKey"]
references_changes_endpoint = source_config["referenceChangesEndpoint"]
references_changes_api_key = source_config["referenceChangesApiKey"]
checklist_creation_endpoint_name = source_config["checklistCreationEndpointName"]
compare_document_endpoint_name = source_config["compareDocumentEndpointName"]
question_answering_endpoint_name = source_config["questionAnsweringEndpointName"]
reference_changes_endpoint_name = source_config["referenceChangesEndpointName"]
public_regulators = source_config.get("enabledRegulators", [])
default_model_endpoint = source_config["defaultModelEndpoint"]
default_model_api_key = source_config["defaultModelApiKey"]
default_model_endpoint_name = source_config["defaultModelEndpointName"]
default_model_model_provider = source_config["defaultModelModelProvider"]
default_model_service_provider = source_config["defaultModelServiceProvider"]
checklist_creation_service_provider = source_config["checklistCreationServiceProvider"]
reference_changes_service_provider = source_config["referenceChangesServiceProvider"]
compare_document_service_provider = source_config["compareDocumentServiceProvider"]
question_answering_service_provider = source_config["questionAnsweringServiceProvider"]
checklist_creation_model_provider = source_config["checklistCreationModelProvider"]
reference_changes_model_provider = source_config["referenceChangesModelProvider"]
compare_document_model_provider = source_config["compareDocumentModelProvider"]
question_answering_model_provider = source_config["questionAnsweringModelProvider"]

# ----------------------------
# Update secrets.toml
# ----------------------------
secrets_config["RDBMS_PASSWORD"]["TEXTDB_PASSWORD"] = tenantID
secrets_config["RDBMS_PASSWORD"]["USER_PASSWORD"] = tenantID
secrets_config["MICROSOFT"]["MICROSOFT_CONSUMER_SECRET"] = clientSecretKey
secrets_config["AZURE"]["AZURE_KEY"] = openai_key
secrets_config["AZURE"]["AZURE_EMBED_KEY"] = openai_key
secrets_config["AZURE"]["DEFAULT"] = default_model_api_key
secrets_config["AZURE"]["CEREBRAS"] = default_model_api_key
secrets_config["AZURE"]["CHECKLIST_CREATION"] = checklist_creation_api_key
secrets_config["AZURE"]["COMPARE_DOCUMENT"] = compare_document_api_key
secrets_config["AZURE"]["QUESTION_ANSWERING"] = question_answering_api_key
secrets_config["AZURE"]["REFERENCES_CHANGES"] = references_changes_api_key
secrets_config["AZURE"]["AZURE_SEARCH_KEY"] = azure_search_key
secrets_config["AZURE"]["NEO4J_PASSWORD"] = tenantID
secrets_config["AZURE"]["DOCUMENT_INTELLIGENCE_KEY"] = doc_intelligence_key

with open(secrets_file, "w") as sec:
    toml.dump(secrets_config, sec)

# ----------------------------
# Update azure_config.toml
# ----------------------------
azure_config["TENANT_ID"] = tenantID
azure_config["CLIENT_ID"] = clientID
azure_config["CLIENT_SECRET"] = clientSecretKey
azure_config["RESOURCE_URI"] = managedApplicationName
RESOURCE = "https://management.azure.com/"
API_VERSION = "2018-08-31"
azure_config["TOKEN_URL"] = f"http://169.254.169.254/metadata/identity/oauth2/token?api-version=2018-02-01&resource={RESOURCE}"
azure_config["API_URL"] = f"https://marketplaceapi.microsoft.com/api/usageEvent?api-version={API_VERSION}"
azure_config["POSTGRES_HOST"] = postgres_host
azure_config["DOMAIN"] = dnsName
azure_config["USAGE_REPORT_EMAIL"]["RECEIVER_EMAIL"] = emailID

# AUTHENTICATION
azure_config["AUTHENTICATION"]["AUTHORIZED_REDIRECT_URI"] = f"{dnsName}/chat"
azure_config["AUTHENTICATION"]["MICROSOFT"]["ACCESS_TOKEN_URL"] = f"https://login.microsoftonline.com/{tenantID}/oauth2/v2.0/token"
azure_config["AUTHENTICATION"]["MICROSOFT"]["AUTHORIZE_URL"] = f"https://login.microsoftonline.com/{tenantID}/oauth2/v2.0/authorize"
azure_config["AUTHENTICATION"]["MICROSOFT"]["REVOKE_ENDPOINT"] = f"https://login.microsoftonline.com/{tenantID}/oauth2/v2.0/logout"
azure_config["AUTHENTICATION"]["MICROSOFT"]["JWKS_URI"] = f"https://login.microsoftonline.com/{tenantID}/discovery/v2.0/keys"
azure_config["AUTHENTICATION"]["MICROSOFT"]["MICROSOFT_CONSUMER_KEY"] = clientID
azure_config["AUTHENTICATION"]["MICROSOFT"]["REDIRECT_URI"] = f"{dnsName}/microsoft/authorize"
azure_config["AUTHENTICATION"]["MICROSOFT"]["ERROR_REDIRECT_URI"] = f"{dnsName}/access_denied"

# RDBMS
azure_config["RDBMS"]["USER"]["HOST"] = postgres_host
azure_config["RDBMS"]["TEXTDB"]["HOST"] = postgres_host
azure_config["RDBMS"]["TEXTDB"]["ENDPOINT"] = f"postgres:{tenantID}@{postgres_host}:5432"

# Default and Model Configurations
azure_config["DEFAULT"]["BASE_URL"] = default_model_endpoint
azure_config["DEFAULT"]["MODEL_NAME"] = default_model_endpoint_name
azure_config["DEFAULT"]["SERVICE_PROVIDER"] = default_model_service_provider
azure_config["DEFAULT"]["PROVIDER"] = default_model_model_provider

azure_config["CEREBRAS"] = {
    "BASE_URL": default_model_endpoint,
    "MODEL_NAME": default_model_endpoint_name,
    "SERVICE_PROVIDER": default_model_service_provider,
    "PROVIDER": default_model_model_provider
}

azure_config["CHECKLIST_CREATION"] = {
    "BASE_URL": checklist_creation_endpoint,
    "MODEL_NAME": checklist_creation_endpoint_name,
    "SERVICE_PROVIDER": checklist_creation_service_provider,
    "PROVIDER": checklist_creation_model_provider
}

azure_config["REFERENCES_CHANGES"] = {
    "BASE_URL": references_changes_endpoint,
    "MODEL_NAME": reference_changes_endpoint_name,
    "SERVICE_PROVIDER": reference_changes_service_provider,
    "PROVIDER": reference_changes_model_provider
}

azure_config["COMPARE_DOCUMENT"] = {
    "BASE_URL": compare_document_endpoint,
    "MODEL_NAME": compare_document_endpoint_name,
    "SERVICE_PROVIDER": compare_document_service_provider,
    "PROVIDER": compare_document_model_provider
}

azure_config["QUESTION_ANSWERING"] = {
    "BASE_URL": question_answering_endpoint,
    "MODEL_NAME": question_answering_endpoint_name,
    "SERVICE_PROVIDER": question_answering_service_provider,
    "PROVIDER": question_answering_model_provider
}

# Embedding, Search, OCR
azure_config["EMBEDDING"]["AZURE_ENDPOINT"] = azure_endpoint
azure_config["VECTOR"]["AZURE_SEARCH_ENDPOINT"] = azure_search_endpoint
azure_config["OCR"]["DOCUMENT_INTELLIGENCE_ENDPOINT"] = doc_intelligence_endpoint

# Regulators
azure_config["PUBLIC_REGULATORS"] = public_regulators

# ----------------------------
# Save updated azure_config.toml
# ----------------------------
with open(azure_config_file, "w") as azure_file:
    toml.dump(azure_config, azure_file)
