import toml
import os

# ====== NEW: Dynamic settings.conf loading ======
# Get the directory where this script is located
BASE_DIR = os.path.dirname(os.path.abspath(__file__))
settings_conf = os.path.join(BASE_DIR, "settings.conf")

# Load settings.conf if available, else fallback to defaults
def load_settings(conf_path):
    settings = {}
    if os.path.exists(conf_path):
        with open(conf_path, "r") as f:
            for line in f:
                line = line.strip()
                if not line or line.startswith("#"):
                    continue
                # Match KEY="VALUE"
                parts = line.split("=", 1)
                if len(parts) == 2:
                    key = parts[0].strip()
                    value = parts[1].strip().strip('"')
                    settings[key] = value
    return settings

settings = load_settings(settings_conf)

# ====== FILE PATHS (now dynamic from settings.conf) ======
source_file = settings.get("CFG_PATH", "/home/azureuser/config.toml")
secrets_file = settings.get("SECRETS_PATH", "/home/azureuser/config/.secrets.toml")
azure_config_file = settings.get("CONFIG_PATH", "/home/azureuser/config/azure_config.toml")

# ====== REST OF YOUR SCRIPT (UNCHANGED LOGIC) ======

# Utility to safely get keys
def get_required(config, key, config_name):
    if key not in config or config[key] in [None, ""]:
        raise ValueError(f"Missing or empty required key '{key}' in {config_name}")
    return config[key]

# Load TOML files
with open(source_file, "r") as f:
    source_config = toml.load(f)
with open(secrets_file, "r") as f:
    secrets_config = toml.load(f)
with open(azure_config_file, "r") as f:
    azure_config = toml.load(f)


# ========== REQUIRED KEYS VALIDATION ==========
required_keys = [
    "dnsName", "tenantID", "postgresHost", "openaiEndpoint", "openaiKey",
    "azureSearchEndpoint", "azureSearchKey", "clientID", "clientSecretKey",
    "subscriptionID", "resourceGroup", "emailID",
    "docIntelligenceEndpoint", "docIntelligenceKey",
    "checklistCreationEndpoint", "checklistCreationApiKey",
    "compareDocumentEndpoint", "compareDocumentApiKey",
    "questionAnsweringEndpoint", "questionAnsweringApiKey",
    "referenceChangesEndpoint", "referenceChangesApiKey",
    "checklistCreationModelName", "compareDocumentModelName",
    "questionAnsweringModelName", "referenceChangesModelName",
    "checklistCreationEndpointName", "compareDocumentEndpointName",
    "questionAnsweringEndpointName", "referenceChangesEndpointName",
    "defaultModelEndpointName", "defaultModelApiKey", "defaultModelName"
]

for key in required_keys:
    get_required(source_config, key, "config.toml")


# ========== LOAD COMMON VARIABLES ==========
dnsName = f"https://{get_required(source_config, 'dnsName', 'config.toml')}"
tenantID = get_required(source_config, 'tenantID', 'config.toml')
postgres_host = get_required(source_config, 'postgresHost', 'config.toml')
clientID = get_required(source_config, 'clientID', 'config.toml')
clientSecretKey = get_required(source_config, 'clientSecretKey', 'config.toml')
emailID = get_required(source_config, 'emailID', 'config.toml')
subscriptionID = get_required(source_config, 'subscriptionID', 'config.toml')
resourceGroup = get_required(source_config, 'resourceGroup', 'config.toml')
managedApplicationName = get_required(source_config, 'managedApplicationName', 'config.toml')
openai_key = get_required(source_config, 'openaiKey', 'config.toml')
azure_endpoint = get_required(source_config, 'openaiEndpoint', 'config.toml')
azure_search_endpoint = get_required(source_config, 'azureSearchEndpoint', 'config.toml')
azure_search_key = get_required(source_config, 'azureSearchKey', 'config.toml')
doc_intelligence_endpoint = get_required(source_config, 'docIntelligenceEndpoint', 'config.toml')
doc_intelligence_key = get_required(source_config, 'docIntelligenceKey', 'config.toml')
public_regulators = source_config.get("enabledRegulators", [])
default_model_endpoint = get_required(source_config, 'defaultModelEndpointName', 'config.toml')
default_model_apikey = get_required(source_config, 'defaultModelApiKey', 'config.toml')

# ========== SECRETS CONFIG ==========
usecase_api_keys = {
    "CHECKLIST_CREATION": "checklistCreationApiKey",
    "COMPARE_DOCUMENT": "compareDocumentApiKey",
    "QUESTION_ANSWERING": "questionAnsweringApiKey",
    "REFERENCES_CHANGES": "referenceChangesApiKey",
}

secrets_config_updates = {
    ("RDBMS_PASSWORD", "TEXTDB_PASSWORD"): tenantID,
    ("RDBMS_PASSWORD", "USER_PASSWORD"): tenantID,
    ("AZURE", "AZURE_KEY"): openai_key,
    ("AZURE", "AZURE_EMBED_KEY"): openai_key,
    ("AZURE", "DEFAULT"): default_model_apikey,
    ("AZURE", "AZURE_SEARCH_KEY"): azure_search_key,
    ("AZURE", "NEO4J_PASSWORD"): tenantID,
    ("AZURE", "DOCUMENT_INTELLIGENCE_KEY"): doc_intelligence_key,
    ("MICROSOFT", "MICROSOFT_CONSUMER_SECRET"): clientSecretKey,
}

for usecase, config_key in usecase_api_keys.items():
    api_key = get_required(source_config, config_key, "config.toml")
    secrets_config.setdefault("AZURE", {})[usecase] = api_key

for (section, key), value in secrets_config_updates.items():
    secrets_config.setdefault(section, {})[key] = value

with open(secrets_file, "w") as f:
    toml.dump(secrets_config, f)

# ========== AZURE CONFIG ==========
azure_config["TENANT_ID"] = tenantID
azure_config["CLIENT_ID"] = clientID
azure_config["CLIENT_SECRET"] = clientSecretKey
azure_config["managedApplicationName"] = managedApplicationName
azure_config["TOKEN_URL"] = f"http://169.254.169.254/metadata/identity/oauth2/token?api-version=2018-02-01&resource=https://management.azure.com/"
azure_config["API_URL"] = "https://marketplaceapi.microsoft.com/api/usageEvent?api-version=2018-08-31"
azure_config["POSTGRES_HOST"] = postgres_host
azure_config["DOMAIN"] = dnsName
azure_config.setdefault("USAGE_REPORT_EMAIL", {})["RECEIVER_EMAIL"] = emailID

# AUTH
azure_config.setdefault("AUTHENTICATION", {}).setdefault("MICROSOFT", {})
auth = azure_config["AUTHENTICATION"]["MICROSOFT"]
auth.update({
    "ACCESS_TOKEN_URL": f"https://login.microsoftonline.com/{tenantID}/oauth2/v2.0/token",
    "AUTHORIZE_URL": f"https://login.microsoftonline.com/{tenantID}/oauth2/v2.0/authorize",
    "REVOKE_ENDPOINT": f"https://login.microsoftonline.com/{tenantID}/oauth2/v2.0/logout",
    "JWKS_URI": f"https://login.microsoftonline.com/{tenantID}/discovery/v2.0/keys",
    "MICROSOFT_CONSUMER_KEY": clientID,
    "REDIRECT_URI": f"{dnsName}/microsoft/authorize",
    "ERROR_REDIRECT_URI": f"{dnsName}/access_denied",
})
azure_config["AUTHENTICATION"]["AUTHORIZED_REDIRECT_URI"] = f"{dnsName}/chat"

# RDBMS
azure_config.setdefault("RDBMS", {}).setdefault("USER", {})["HOST"] = postgres_host
azure_config["RDBMS"].setdefault("TEXTDB", {})["HOST"] = postgres_host
azure_config["RDBMS"]["TEXTDB"]["ENDPOINT"] = f"postgres:{tenantID}@{postgres_host}:5432"

# ========== MODEL CONFIG PER SECTION ==========
model_name_keys = {
    "DEFAULT": "defaultModelName",
    "CHECKLIST_CREATION": "checklistCreationModelName",
    "COMPARE_DOCUMENT": "compareDocumentModelName",
    "QUESTION_ANSWERING": "questionAnsweringModelName",
    "REFERENCES_CHANGES": "referenceChangesModelName",
}

model_endpoint_keys = {
    "DEFAULT": "defaultModelEndpointName",
    "CHECKLIST_CREATION": "checklistCreationEndpoint",
    "COMPARE_DOCUMENT": "compareDocumentEndpoint",
    "QUESTION_ANSWERING": "questionAnsweringEndpoint",
    "REFERENCES_CHANGES": "referenceChangesEndpoint",
}

model_config_base = {
    "MODEL_API": "AzureChatOpenAI",
    "MODEL_ID": "",
    "OPENAI_API_VERSION": "2024-12-01-preview",
    "TEMPERATURE": 0.01,
    "MAX_TOKENS": 4056,
    "RATE_LIMITS": 1000,
}

chat_openai_models = {"Phi-4", "Phi-4-multimodal-instruct", "DeepSeek-V3-0324"}

for section, model_name_key in model_name_keys.items():
    model_name = get_required(source_config, model_name_key, "config.toml")
    model_endpoint = get_required(source_config, model_endpoint_keys[section], "config.toml")

    section_config = model_config_base.copy()
    section_config["MODEL_NAME"] = model_name

    # Conditionally append "/v1" to BASE_URL
    if model_name in chat_openai_models:
        section_config["BASE_URL"] = model_endpoint.rstrip("/") + "/v1"
    else:
        section_config["BASE_URL"] = model_endpoint
    
    # Merge with existing section instead of overwriting
    existing_section = azure_config.get(section, {})
    existing_section.update(section_config)
    azure_config[section] = existing_section


# EMBEDDING, OCR, VECTOR
azure_config.setdefault("EMBEDDING", {})["AZURE_ENDPOINT"] = azure_endpoint
azure_config.setdefault("VECTOR", {})["AZURE_SEARCH_ENDPOINT"] = azure_search_endpoint
azure_config.setdefault("OCR", {})["DOCUMENT_INTELLIGENCE_ENDPOINT"] = doc_intelligence_endpoint

# PUBLIC REGULATORS
azure_config["PUBLIC_REGULATORS"] = public_regulators

# Save
with open(azure_config_file, "w") as f:
    toml.dump(azure_config, f)



