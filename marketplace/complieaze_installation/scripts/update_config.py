import toml

# Utility to safely get keys
def get_required(config, key, config_name):
    if key not in config or config[key] in [None, ""]:
        raise ValueError(f"Missing or empty required key '{key}' in {config_name}")
    return config[key]

# File paths
source_file = "/home/azureuser/config.toml"
secrets_file = "/home/azureuser/config/.secrets.toml"
azure_config_file = "/home/azureuser/config/azure_config.toml"

# Load TOML files
with open(source_file, "r") as f:
    source_config = toml.load(f)
with open(secrets_file, "r") as f:
    secrets_config = toml.load(f)
with open(azure_config_file, "r") as f:
    azure_config = toml.load(f)

# ========== REQUIRED KEYS VALIDATION ==========
required_keys = [
    "dns_name", "tenant_id", "postgresHost", "openaiEndpoint", "openaiKey",
    "azureSearchEndpoint", "azureSearchKey", "client_id", "client_secret_key",
    "subscription_id", "resource_group", "application_name", "email_id",
    "docIntelligenceEndpoint", "docIntelligenceKey",
    "checklistCreationEndpoint", "checklistCreationApiKey",
    "compareDocumentEndpoint", "compareDocumentApiKey",
    "questionAnsweringEndpoint", "questionAnsweringApiKey",
    "referenceChangesEndpoint", "referenceChangesApiKey",
    "checklistCreationModelName", "compareDocumentModelName",
    "questionAnsweringModelName", "referenceChangesModelName",
    "checklistCreationEndpointName", "compareDocumentEndpointName",
    "questionAnsweringEndpointName", "referenceChangesEndpointName"
]

for key in required_keys:
    get_required(source_config, key, "config.toml")

# ========== LOAD COMMON VARIABLES ==========
dns_name = f"https://{get_required(source_config, 'dns_name', 'config.toml')}"
tenant_id = get_required(source_config, 'tenant_id', 'config.toml')
postgres_host = get_required(source_config, 'postgresHost', 'config.toml')
client_id = get_required(source_config, 'client_id', 'config.toml')
client_secret_key = get_required(source_config, 'client_secret_key', 'config.toml')
email_id = get_required(source_config, 'email_id', 'config.toml')
subscription_id = get_required(source_config, 'subscription_id', 'config.toml')
resource_group = get_required(source_config, 'resource_group', 'config.toml')
application_name = get_required(source_config, 'application_name', 'config.toml')
openai_key = get_required(source_config, 'openaiKey', 'config.toml')
azure_endpoint = get_required(source_config, 'openaiEndpoint', 'config.toml')
azure_search_endpoint = get_required(source_config, 'azureSearchEndpoint', 'config.toml')
azure_search_key = get_required(source_config, 'azureSearchKey', 'config.toml')
doc_intelligence_endpoint = get_required(source_config, 'docIntelligenceEndpoint', 'config.toml')
doc_intelligence_key = get_required(source_config, 'docIntelligenceKey', 'config.toml')
public_regulators = source_config.get("enabled_regulators", [])

# ========== USE CASES ==========

usecase_api_keys = {
    "CHECKLIST_CREATION": "checklistCreationApiKey",
    "COMPARE_DOCUMENT": "compareDocumentApiKey",
    "QUESTION_ANSWERING": "questionAnsweringApiKey",
    "REFERENCES_CHANGES": "referenceChangesApiKey",
}
usecase_model_names = {
    "CHECKLIST_CREATION": "checklistCreationModelName",
    "COMPARE_DOCUMENT": "compareDocumentModelName",
    "QUESTION_ANSWERING": "questionAnsweringModelName",
    "REFERENCES_CHANGES": "referenceChangesModelName",
}
usecase_endpoint_names = {
    "CHECKLIST_CREATION": "checklistCreationEndpointName",
    "COMPARE_DOCUMENT": "compareDocumentEndpointName",
    "QUESTION_ANSWERING": "questionAnsweringEndpointName",
    "REFERENCES_CHANGES": "referenceChangesEndpointName",
}
usecase_endpoints = {
    "CHECKLIST_CREATION": "checklistCreationEndpoint",
    "COMPARE_DOCUMENT": "compareDocumentEndpoint",
    "QUESTION_ANSWERING": "questionAnsweringEndpoint",
    "REFERENCES_CHANGES": "referenceChangesEndpoint",
}

chat_openai_models = {"Phi-4-multimodal-instruct", "DeepSeek-V3-0324"}

def get_model_api(model_name):
    return "ChatOpenAI" if model_name in chat_openai_models else "AzureChatOpenAI"

def get_model_endpoint(model_name, base_endpoint):
    return base_endpoint + "/v1" if model_name in chat_openai_models else base_endpoint

# ========== UPDATE secrets_config ==========
secrets_config_updates = {
    ("RDBMS_PASSWORD", "TEXTDB_PASSWORD"): tenant_id,
    ("RDBMS_PASSWORD", "USER_PASSWORD"): tenant_id,
    ("AZURE", "AZURE_KEY"): openai_key,
    ("AZURE", "AZURE_GENERATOR_KEY"): openai_key,
    ("AZURE", "AZURE_EMBED_KEY"): openai_key,
    ("AZURE", "DEFAULT"): openai_key,
    ("AZURE", "AZURE_SEARCH_KEY"): azure_search_key,
    ("AZURE", "NEO4J_PASSWORD"): tenant_id,
    ("AZURE", "DOCUMENT_INTELLIGENCE_KEY"): doc_intelligence_key,
    ("MICROSOFT", "MICROSOFT_CONSUMER_SECRET"): client_secret_key,
}

# Add usecase API keys
for usecase, config_key in usecase_api_keys.items():
    api_key = get_required(source_config, config_key, "config.toml")
    secrets_config_updates[("AZURE", usecase)] = api_key

# Apply updates to secrets_config
for (section, key), value in secrets_config_updates.items():
    secrets_config.setdefault(section, {})[key] = value

# Write updated secrets.toml
with open(secrets_file, "w") as f:
    toml.dump(secrets_config, f)
print(f"✅ Updated {secrets_file}")

# ========== UPDATE azure_config ==========
azure_config["TENANT_ID"] = tenant_id
azure_config["CLIENT_ID"] = client_id
azure_config["CLIENT_SECRET"] = client_secret_key
azure_config["RESOURCE_URI"] = f"/subscriptions/{subscription_id}/resourceGroups/{resource_group}/providers/Microsoft.Solutions/applications/{application_name}"
azure_config["TOKEN_URL"] = f"http://169.254.169.254/metadata/identity/oauth2/token?api-version=2018-02-01&resource=https://management.azure.com/"
azure_config["API_URL"] = "https://marketplaceapi.microsoft.com/api/usageEvent?api-version=2018-08-31"
azure_config["POSTGRES_HOST"] = postgres_host
azure_config["DOMAIN"] = dns_name
azure_config.setdefault("USAGE_REPORT_EMAIL", {})["RECEIVER_EMAIL"] = email_id

# AUTHENTICATION setup
azure_config.setdefault("AUTHENTICATION", {}).setdefault("MICROSOFT", {})
auth = azure_config["AUTHENTICATION"]["MICROSOFT"]
auth.update({
    "ACCESS_TOKEN_URL": f"https://login.microsoftonline.com/{tenant_id}/oauth2/v2.0/token",
    "AUTHORIZE_URL": f"https://login.microsoftonline.com/{tenant_id}/oauth2/v2.0/authorize",
    "REVOKE_ENDPOINT": f"https://login.microsoftonline.com/{tenant_id}/oauth2/v2.0/logout",
    "JWKS_URI": f"https://login.microsoftonline.com/{tenant_id}/discovery/v2.0/keys",
    "MICROSOFT_CONSUMER_KEY": client_id,
    "REDIRECT_URI": f"{dns_name}/microsoft/authorize",
    "ERROR_REDIRECT_URI": f"{dns_name}/access_denied",
})
azure_config["AUTHENTICATION"]["AUTHORIZED_REDIRECT_URI"] = f"{dns_name}/chat"

# RDBMS settings
azure_config.setdefault("RDBMS", {}).setdefault("USER", {})["HOST"] = postgres_host
azure_config["RDBMS"].setdefault("TEXTDB", {})["HOST"] = postgres_host
azure_config["RDBMS"]["TEXTDB"]["ENDPOINT"] = f"postgres:{tenant_id}@{postgres_host}:5432"

# Endpoints
azure_config.setdefault("EMBEDDING", {})["AZURE_ENDPOINT"] = azure_endpoint
azure_config.setdefault("GENERATOR", {})["API_BASE"] = azure_endpoint
azure_config.setdefault("USECASE", {}).setdefault("DEFAULT", {})["API_BASE"] = azure_endpoint
azure_config.setdefault("VECTOR", {})["AZURE_SEARCH_ENDPOINT"] = azure_search_endpoint
azure_config.setdefault("OCR", {})["DOCUMENT_INTELLIGENCE_ENDPOINT"] = doc_intelligence_endpoint

# Use case-specific settings
for usecase in usecase_api_keys:
    model_name = get_required(source_config, usecase_model_names[usecase], "config.toml")
    endpoint_name = get_required(source_config, usecase_endpoint_names[usecase], "config.toml")
    endpoint = get_required(source_config, usecase_endpoints[usecase], "config.toml")

    azure_config["USECASE"].setdefault(usecase, {})
    azure_config["USECASE"][usecase].update({
        "MODEL_API": get_model_api(model_name),
        "API_BASE": get_model_endpoint(model_name, endpoint),
        "MODEL_NAME": model_name,
        "MODEL": endpoint_name,
    })

# Regulators
azure_config["PUBLIC_REGULATORS"] = public_regulators

# Write updated azure_config.toml
with open(azure_config_file, "w") as f:
    toml.dump(azure_config, f)
print(f"✅ Updated {azure_config_file}")
