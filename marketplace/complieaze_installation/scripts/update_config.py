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

# Update the secrets.toml values
secrets_config["MICROSOFT"]["MICROSOFT_CONSUMER_SECRET"] = source_config["clinet_secret_key"]
secrets_config["AZURE"]["AZURE_KEY"] = source_config["openaiKey"]
secrets_config["AZURE"]["AZURE_SEARCH_KEY"] = source_config["azureSearchKey"]

# Write the updated secrets.toml back
with open(secrets_file, "w") as sec:
    toml.dump(secrets_config, sec)

print(f"Updated {secrets_file} successfully!")

# Update the required fields
dns_name = f"https://{source_config['dns_name']}"
tenant_id = source_config['tenant_id']
postgres_host = source_config['postgresHost']
azure_endpoint = source_config['openaiEndpoint']
azure_search_endpoint = source_config['azureSearchEndpoint']
client_id = source_config['client_id']

# Domain
azure_config["DOMAIN"] = dns_name

# AUTHENTICATION
azure_config["AUTHENTICATION"]["AUTHORIZED_REDIRECT_URI"] = f"{dns_name}/chat"

azure_config["AUTHENTICATION"]["MICROSOFT"]["ACCESS_TOKEN_URL"] = f"https://login.microsoftonline.com/{tenant_id}/oauth2/v2.0/token"
azure_config["AUTHENTICATION"]["MICROSOFT"]["AUTHORIZE_URL"] = f"https://login.microsoftonline.com/{tenant_id}/oauth2/v2.0/authorize"
azure_config["AUTHENTICATION"]["MICROSOFT"]["REVOKE_ENDPOINT"] = f"https://login.microsoftonline.com/{tenant_id}/oauth2/v2.0/logout"
azure_config["AUTHENTICATION"]["MICROSOFT"]["MICROSOFT_CONSUMER_KEY"] = client_id
azure_config["AUTHENTICATION"]["MICROSOFT"]["REDIRECT_URI"] = f"{dns_name}/microsoft/authorize"
azure_config["AUTHENTICATION"]["MICROSOFT"]["ERROR_REDIRECT_URI"] = f"{dns_name}/access_denied"

# RDBMS.USER and RDBMS.TEXTDB HOST
azure_config["RDBMS"]["USER"]["HOST"] = postgres_host
azure_config["RDBMS"]["TEXTDB"]["HOST"] = postgres_host
    
# AZURE_ENDPOINT for GENERATOR and EMBEDDING
azure_config["GENERATOR"]["AZURE_ENDPOINT"] = azure_endpoint
azure_config["EMBEDDING"]["AZURE_ENDPOINT"] = azure_endpoint

# AZURE_SEARCH_ENDPOINT
azure_config["VECTOR"]["AZURE_SEARCH_ENDPOINT"] = azure_search_endpoint

# Write the updated azure_config.toml back
with open(azure_config_file, "w") as azure_file:
    toml.dump(azure_config, azure_file)

print(f"Updated {azure_config_file} successfully!")


