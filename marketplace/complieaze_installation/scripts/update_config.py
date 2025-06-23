

import toml

# Paths to the files
source_file = "/home/azureuser/config.toml"
secrets_file = "/home/azureuser/config/.secrets.toml"
azure_config_file = "/home/azureuser/config/azure_config.toml"

# Read the source config.toml
with open(source_file, "r") as src:
    source_config = toml.load(src)

# Read the existing secrets.toml
with open(secrets_file, "r") as sec:
    secrets_config = toml.load(sec)
    
    # Read the existing azure_config.toml
with open(azure_config_file, "r") as azure_file:
    azure_config = toml.load(azure_file)


# Update the required fields
dns_name = f"https://{source_config['dns_name']}"
tenant_id = source_config['tenant_id']
postgres_host = source_config['postgresHost']
azure_endpoint = source_config['openaiEndpoint']
openai_key = source_config["openaiKey"]
azure_search_endpoint = source_config['azureSearchEndpoint']
azure_search_key = source_config["azureSearchKey"]
client_id = source_config['client_id']
client_secret_key = source_config["client_secret_key"]
subscription_id = source_config['subscription_id']
resource_group = source_config['resource_group']
application_name = source_config['application_name']
email_id = source_config['email_id']
doc_intelligence_indpoint = source_config['docIntelligenceEndpoint']
doc_intelligence_key = source_config["docIntelligenceKey"]
checklist_creation_endpoint = source_config["checklistCreationEndpoint"]
checklist_creation_api_key = source_config["checklistCreationApiKey"]
compare_document_endpoint = source_config["compareDocumentEndpoint"]
compare_document_api_key = source_config["compareDocumentApiKey"]
question_answering_endpoint = source_config["questionAnsweringEndpoint"]
question_answering_api_key = source_config["questionAnsweringApiKey"]
references_changes_endpoint = source_config["referenceChangesEndpoint"]
references_changes_api_key = source_config["referenceChangesApiKey"]
checklist_creation_model_name = source_config["checklistCreationModelName"]
compare_document_model_name = source_config["compareDocumentModelName"]
question_answering_model_name = source_config["questionAnsweringModelName"]
reference_changes_model_name = source_config["referenceChangesModelName"]
checklist_creation_endpoint_name = source_config["checklistCreationEndpointName"]
compare_document_endpoint_name = source_config["compareDocumentEndpointName"]
question_answering_endpoint_name = source_config["questionAnsweringEndpointName"]
reference_changes_endpoint_name = source_config["referenceChangesEndpointName"]



# Update the secrets.toml values
secrets_config["RDBMS_PASSWORD"]["TEXTDB_PASSWORD"] = tenant_id
secrets_config["RDBMS_PASSWORD"]["USER_PASSWORD"] = tenant_id
secrets_config["MICROSOFT"]["MICROSOFT_CONSUMER_SECRET"] = client_secret_key
secrets_config["AZURE"]["AZURE_KEY"] = openai_key
secrets_config["AZURE"]["AZURE_GENERATOR_KEY"] = openai_key
secrets_config["AZURE"]["AZURE_EMBED_KEY"] = openai_key
secrets_config["AZURE"]["DEFAULT"] = openai_key
# secrets_config["AZURE"]["CHECKLIST_CREATION_API_KEY"] = checklist_creation_api_key
# secrets_config["AZURE"]["COMPARE_DOCUMENT_API_KEY"] = compare_document_api_key
# secrets_config["AZURE"]["QUESTION_ANSWERING_API_KEY"] = question_answering_api_key
# secrets_config["AZURE"]["REFERENCES_CHANGES_API_KEY"] = references_changes_api_key
secrets_config["AZURE"]["CHECKLIST_CREATION"] = checklist_creation_api_key
secrets_config["AZURE"]["COMPARE_DOCUMENT"] = compare_document_api_key
secrets_config["AZURE"]["QUESTION_ANSWERING"] = question_answering_api_key
secrets_config["AZURE"]["REFERENCES_CHANGES"] = references_changes_api_key
secrets_config["AZURE"]["AZURE_SEARCH_KEY"] = azure_search_key
secrets_config["AZURE"]["NEO4J_PASSWORD"] = tenant_id
secrets_config["AZURE"]["DOCUMENT_INTELLIGENCE_KEY"] = doc_intelligence_key
# Write the updated secrets.toml back
with open(secrets_file, "w") as sec:
    toml.dump(secrets_config, sec)

print(f"Updated {secrets_file} successfully!")


#Plan and Resource Details
azure_config["TENANT_ID"] = tenant_id
azure_config["CLIENT_ID"] = client_id
azure_config["CLIENT_SECRET"] = client_secret_key
azure_config["RESOURCE_URI"] = f"/subscriptions/{subscription_id}/resourceGroups/{resource_group}/providers/Microsoft.Solutions/applications/{application_name}"
RESOURCE = "https://management.azure.com/"
API_VERSION = "2018-08-31"
azure_config["TOKEN_URL"] = f"http://169.254.169.254/metadata/identity/oauth2/token?api-version=2018-02-01&resource={RESOURCE}"
azure_config["API_URL"] = f"https://marketplaceapi.microsoft.com/api/usageEvent?api-version={API_VERSION}"
azure_config["POSTGRES_HOST"] = postgres_host

# Domain
azure_config["DOMAIN"] = dns_name

azure_config["USAGE_REPORT_EMAIL"]["RECEIVER_EMAIL"] = email_id

# AUTHENTICATION
azure_config["AUTHENTICATION"]["AUTHORIZED_REDIRECT_URI"] = f"{dns_name}/chat"

azure_config["AUTHENTICATION"]["MICROSOFT"]["ACCESS_TOKEN_URL"] = f"https://login.microsoftonline.com/{tenant_id}/oauth2/v2.0/token"
azure_config["AUTHENTICATION"]["MICROSOFT"]["AUTHORIZE_URL"] = f"https://login.microsoftonline.com/{tenant_id}/oauth2/v2.0/authorize"
azure_config["AUTHENTICATION"]["MICROSOFT"]["REVOKE_ENDPOINT"] = f"https://login.microsoftonline.com/{tenant_id}/oauth2/v2.0/logout"
azure_config["AUTHENTICATION"]["MICROSOFT"]["JWKS_URI"] = f"https://login.microsoftonline.com/{tenant_id}/discovery/v2.0/keys"
azure_config["AUTHENTICATION"]["MICROSOFT"]["MICROSOFT_CONSUMER_KEY"] = client_id
azure_config["AUTHENTICATION"]["MICROSOFT"]["REDIRECT_URI"] = f"{dns_name}/microsoft/authorize"
azure_config["AUTHENTICATION"]["MICROSOFT"]["ERROR_REDIRECT_URI"] = f"{dns_name}/access_denied"

# RDBMS.USER and RDBMS.TEXTDB HOST
azure_config["RDBMS"]["USER"]["HOST"] = postgres_host
azure_config["RDBMS"]["TEXTDB"]["HOST"] = postgres_host
azure_config["RDBMS"]["TEXTDB"]["ENDPOINT"] = f"postgres:{source_config['tenant_id']}@{source_config['postgresHost']}:5432"

# AZURE_ENDPOINT for GENERATOR 
# azure_config["GENERATOR"]["AZURE_ENDPOINT"] = azure_endpoint
# azure_config["GENERATOR"]["GENERAL"]["AZURE_ENDPOINT"] = azure_endpoint


# Supported ChatOpenAI model names
chat_openai_models = {"Phi-4-multimodal-instruct", "DeepSeek-V3-0324"}
# Utility function to determine API type
def get_model_api(model_name):
    return "ChatOpenAI" if model_name in chat_openai_models else "AzureChatOpenAI"
# Set MODEL_API for each use case based on model name
azure_config["USECASE"]["CHECKLIST_CREATION"]["MODEL_API"] = get_model_api(checklist_creation_model_name)
azure_config["USECASE"]["COMPARE_DOCUMENT"]["MODEL_API"] = get_model_api(compare_document_model_name)
azure_config["USECASE"]["QUESTION_ANSWERING"]["MODEL_API"] = get_model_api(question_answering_model_name)
azure_config["USECASE"]["REFERENCES_CHANGES"]["MODEL_API"] = get_model_api(reference_changes_model_name)

# azure_config["USECASE"]["CHECKLIST_CREATION"]["AZURE_DEPLOYMENT"] = checklist_creation_endpoint_name
# azure_config["USECASE"]["COMPARE_DOCUMENT"]["AZURE_DEPLOYMENT"] = compare_document_endpoint_name
# azure_config["USECASE"]["QUESTION_ANSWERING"]["AZURE_DEPLOYMENT"] = question_answering_endpoint_name
# azure_config["USECASE"]["REFERENCES_CHANGES"]["AZURE_DEPLOYMENT"] = reference_changes_endpoint_name

azure_config["USECASE"]["CHECKLIST_CREATION"]["MODEL"] = checklist_creation_endpoint_name
azure_config["USECASE"]["COMPARE_DOCUMENT"]["MODEL"] = compare_document_endpoint_name
azure_config["USECASE"]["QUESTION_ANSWERING"]["MODEL"] = question_answering_endpoint_name
azure_config["USECASE"]["REFERENCES_CHANGES"]["MODEL"] = reference_changes_endpoint_name


# Add '/v1' for ChatOpenAI models
def get_model_endpoint(model_name, base_endpoint):
    return base_endpoint + "/v1" if model_name in chat_openai_models else base_endpoint
# azure_config["USECASE"]["CHECKLIST_CREATION"]["AZURE_ENDPOINT"] = get_model_endpoint(checklist_creation_model_name, checklist_creation_endpoint)
# azure_config["USECASE"]["COMPARE_DOCUMENT"]["AZURE_ENDPOINT"] = get_model_endpoint(compare_document_model_name, compare_document_endpoint)
# azure_config["USECASE"]["QUESTION_ANSWERING"]["AZURE_ENDPOINT"] = get_model_endpoint(question_answering_model_name, question_answering_endpoint)
# azure_config["USECASE"]["REFERENCES_CHANGES"]["AZURE_ENDPOINT"] = get_model_endpoint(reference_changes_model_name, references_changes_endpoint)
azure_config["USECASE"]["CHECKLIST_CREATION"]["API_BASE"] = get_model_endpoint(checklist_creation_model_name, checklist_creation_endpoint)
azure_config["USECASE"]["COMPARE_DOCUMENT"]["API_BASE"] = get_model_endpoint(compare_document_model_name, compare_document_endpoint)
azure_config["USECASE"]["QUESTION_ANSWERING"]["API_BASE"] = get_model_endpoint(question_answering_model_name, question_answering_endpoint)
azure_config["USECASE"]["REFERENCES_CHANGES"]["API_BASE"] = get_model_endpoint(reference_changes_model_name, references_changes_endpoint)


# Set MODEL_NAME
azure_config["USECASE"]["CHECKLIST_CREATION"]["MODEL_NAME"] = checklist_creation_model_name
azure_config["USECASE"]["COMPARE_DOCUMENT"]["MODEL_NAME"] = compare_document_model_name
azure_config["USECASE"]["QUESTION_ANSWERING"]["MODEL_NAME"] = question_answering_model_name
azure_config["USECASE"]["REFERENCES_CHANGES"]["MODEL_NAME"] = reference_changes_model_name

# AZURE_ENDPOINT for EMBEDDING
azure_config["EMBEDDING"]["AZURE_ENDPOINT"] = azure_endpoint
# azure_config["GENERATOR"]["AZURE_ENDPOINT"] = azure_endpoint
azure_config["GENERATOR"]["API_BASE"] = azure_endpoint
azure_config["USECASE"]["DEFAULT"]["API_BASE"] = azure_endpoint

# AZURE_SEARCH_ENDPOINT
azure_config["VECTOR"]["AZURE_SEARCH_ENDPOINT"] = azure_search_endpoint
# DOC_INTELLIGENCE_ENDPOINT
azure_config["OCR"]["DOCUMENT_INTELLIGENCE_ENDPOINT"] = doc_intelligence_indpoint

# Write the updated azure_config.toml back
with open(azure_config_file, "w") as azure_file:
    toml.dump(azure_config, azure_file)

print(f"Updated {azure_config_file} successfully!")


