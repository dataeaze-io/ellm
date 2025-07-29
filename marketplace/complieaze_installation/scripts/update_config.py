#!/usr/bin/env python3
"""
Configuration Generator Script
Uses variables from settings.conf for dynamic path configuration
"""

import toml
import os
import subprocess
from pathlib import Path

def load_settings_variables():
    """Load variables from settings.conf bash file"""
    try:
        # Source the settings.conf file and extract variables
        result = subprocess.run(
            ['bash', '-c', 'source settings.conf && env'],
            capture_output=True,
            text=True,
            cwd=os.path.dirname(os.path.abspath(__file__))  # Look for settings.conf in script directory
        )
        
        if result.returncode != 0:
            raise Exception(f"Failed to source settings.conf: {result.stderr}")
        
        # Parse environment variables
        env_vars = {}
        for line in result.stdout.split('\n'):
            if '=' in line and not line.startswith('_'):
                key, value = line.split('=', 1)
                env_vars[key] = value
        
        return env_vars
    except Exception as e:
        print(f"Warning: Could not load settings.conf: {e}")
        print("Falling back to default paths...")
        return {}

def get_config_paths(settings_vars):
    """Get configuration file paths from settings or fallback to defaults"""
    
    # Try to get paths from settings.conf
    if settings_vars:
        source_file = settings_vars.get('CFG_PATH', '/home/azureuser/config.toml')
        secrets_file = settings_vars.get('SECRETS_PATH', '/home/azureuser/config/.secrets.toml')
        azure_config_file = settings_vars.get('CONFIG_PATH', '/home/azureuser/config/azure_config.toml')
        azure_home = settings_vars.get('AZURE_HOME', '/home/azureuser')
    else:
        # Fallback to dynamic path detection
        azure_home = str(Path.home())
        source_file = os.path.join(azure_home, "config.toml")
        secrets_file = os.path.join(azure_home, "config", ".secrets.toml")
        azure_config_file = os.path.join(azure_home, "config", "azure_config.toml")
    
    return source_file, secrets_file, azure_config_file, azure_home

# Utility to safely get keys
def get_required(config, key, config_name):
    if key not in config or config[key] in [None, ""]:
        raise ValueError(f"Missing or empty required key '{key}' in {config_name}")
    return config[key]

def main():
    print("=== Configuration Generator Starting ===")
    
    # Load settings from settings.conf
    print("Loading settings from settings.conf...")
    settings_vars = load_settings_variables()
    
    if settings_vars:
        print(f"✅ Loaded {len(settings_vars)} variables from settings.conf")
        print(f"AZURE_HOME: {settings_vars.get('AZURE_HOME', 'Not found')}")
        print(f"CONFIG_PATH: {settings_vars.get('CONFIG_PATH', 'Not found')}")
        print(f"SECRETS_PATH: {settings_vars.get('SECRETS_PATH', 'Not found')}")
        print(f"CFG_PATH: {settings_vars.get('CFG_PATH', 'Not found')}")
    else:
        print("⚠️  Using fallback path detection")
    
    # Get configuration file paths
    source_file, secrets_file, azure_config_file, azure_home = get_config_paths(settings_vars)
    
    print(f"\nUsing configuration paths:")
    print(f"Source config: {source_file}")
    print(f"Secrets file: {secrets_file}")
    print(f"Azure config: {azure_config_file}")
    print(f"Azure home: {azure_home}")
    
    # Ensure config directory exists
    config_dir = os.path.dirname(secrets_file)
    os.makedirs(config_dir, exist_ok=True)
    print(f"✅ Ensured config directory exists: {config_dir}")
    
    # Verify source file exists
    if not os.path.exists(source_file):
        raise FileNotFoundError(f"Source configuration file not found: {source_file}")
    
    # Load TOML files
    print("\nLoading TOML configuration files...")
    with open(source_file, "r") as f:
        source_config = toml.load(f)
    print(f"✅ Loaded source config from {source_file}")
    
    # Load existing secrets file or create empty dict
    if os.path.exists(secrets_file):
        with open(secrets_file, "r") as f:
            secrets_config = toml.load(f)
        print(f"✅ Loaded existing secrets from {secrets_file}")
    else:
        secrets_config = {}
        print(f"📝 Creating new secrets file at {secrets_file}")
    
    # Load existing azure config file or create empty dict
    if os.path.exists(azure_config_file):
        with open(azure_config_file, "r") as f:
            azure_config = toml.load(f)
        print(f"✅ Loaded existing azure config from {azure_config_file}")
    else:
        azure_config = {}
        print(f"📝 Creating new azure config file at {azure_config_file}")

    # ========== REQUIRED KEYS VALIDATION ==========
    print("\nValidating required configuration keys...")
    required_keys = [
        "dnsName", "tenantID", "postgresHost", "openaiEndpoint", "openaiKey",
        "azureSearchEndpoint", "azureSearchKey", "clientID", "clientSecretKey",
        "subscriptionID", "resourceGroup", "applicationName", "emailID",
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
    print(f"✅ All {len(required_keys)} required keys validated")

    # ========== LOAD COMMON VARIABLES ==========
    print("\nExtracting common variables...")
    dnsName = f"https://{get_required(source_config, 'dnsName', 'config.toml')}"
    tenantID = get_required(source_config, 'tenantID', 'config.toml')
    postgres_host = get_required(source_config, 'postgresHost', 'config.toml')
    clientID = get_required(source_config, 'clientID', 'config.toml')
    clientSecretKey = get_required(source_config, 'clientSecretKey', 'config.toml')
    emailID = get_required(source_config, 'emailID', 'config.toml')
    subscriptionID = get_required(source_config, 'subscriptionID', 'config.toml')
    resourceGroup = get_required(source_config, 'resourceGroup', 'config.toml')
    applicationName = get_required(source_config, 'applicationName', 'config.toml')
    openai_key = get_required(source_config, 'openaiKey', 'config.toml')
    azure_endpoint = get_required(source_config, 'openaiEndpoint', 'config.toml')
    azure_search_endpoint = get_required(source_config, 'azureSearchEndpoint', 'config.toml')
    azure_search_key = get_required(source_config, 'azureSearchKey', 'config.toml')
    doc_intelligence_endpoint = get_required(source_config, 'docIntelligenceEndpoint', 'config.toml')
    doc_intelligence_key = get_required(source_config, 'docIntelligenceKey', 'config.toml')
    public_regulators = source_config.get("enabledRegulators", [])
    default_model_endpoint = get_required(source_config, 'defaultModelEndpointName', 'config.toml')
    default_model_apikey = get_required(source_config, 'defaultModelApiKey', 'config.toml')
    print("✅ Common variables extracted")

    # ========== SECRETS CONFIG ==========
    print("\nUpdating secrets configuration...")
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
        ("AZURE", "AZURE_GENERATOR_KEY"): default_model_apikey,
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
    print(f"✅ Updated {secrets_file}")

    # ========== AZURE CONFIG ==========
    print("\nUpdating Azure configuration...")
    azure_config["TENANT_ID"] = tenantID
    azure_config["CLIENT_ID"] = clientID
    azure_config["CLIENT_SECRET"] = clientSecretKey
    azure_config["RESOURCE_URI"] = f"/subscriptions/{subscriptionID}/resourceGroups/{resourceGroup}/providers/Microsoft.Solutions/applications/{applicationName}"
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
    print("Configuring model sections...")
    model_name_keys = {
        "DEFAULT": "defaultModelName",
        "GENERATOR": "defaultModelName",
        "CHECKLIST_CREATION": "checklistCreationModelName",
        "COMPARE_DOCUMENT": "compareDocumentModelName",
        "QUESTION_ANSWERING": "questionAnsweringModelName",
        "REFERENCES_CHANGES": "referenceChangesModelName",
    }

    model_endpoint_keys = {
        "DEFAULT": "defaultModelEndpointName",
        "GENERATOR": "defaultModelEndpointName",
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

    for section, model_name_key in model_name_keys.items():
        model_name = get_required(source_config, model_name_key, "config.toml")
        model_endpoint = get_required(source_config, model_endpoint_keys[section], "config.toml")

        section_config = model_config_base.copy()
        section_config["MODEL_NAME"] = model_name
        section_config["BASE_URL"] = model_endpoint
        azure_config[section] = section_config

    # EMBEDDING, OCR, VECTOR
    azure_config.setdefault("EMBEDDING", {})["AZURE_ENDPOINT"] = azure_endpoint
    azure_config.setdefault("VECTOR", {})["AZURE_SEARCH_ENDPOINT"] = azure_search_endpoint
    azure_config.setdefault("OCR", {})["DOCUMENT_INTELLIGENCE_ENDPOINT"] = doc_intelligence_endpoint

    # PUBLIC REGULATORS
    azure_config["PUBLIC_REGULATORS"] = public_regulators

    # Save
    with open(azure_config_file, "w") as f:
        toml.dump(azure_config, f)
    print(f"✅ Updated {azure_config_file}")
    
    print("\n=== Configuration Generation Completed Successfully ===")
    print(f"📁 Files updated:")
    print(f"   • {secrets_file}")
    print(f"   • {azure_config_file}")
    print(f"🏠 Base directory: {azure_home}")

if __name__ == "__main__":
    main()