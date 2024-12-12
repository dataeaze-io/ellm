# # from azure.identity import DefaultAzureCredential
# # from azure.graphrbac import GraphRbacManagementClient
# # import os

# # Replace with your Azure Active Directory (AAD) tenant ID and Subscription ID
# # tenant_id = os.getenv("AZURE_TENANT_ID")
# # subscription_id = os.getenv("AZURE_SUBSCRIPTION_ID")
# subscription_id = '838c3968-215b-4059-88d6-a04de20ce595'
# tenant_id = 'e4ca7ce8-c04d-4047-b712-020b9ab3fb1c'

# #from azure.common.credentials import ServicePrincipalCredentials
# from azure.graphrbac import GraphRbacManagementClient
# import os

# # Retrieve Azure AD tenant, client, and secret from environment variables
# # tenant_id = os.getenv("AZURE_TENANT_ID")
# client_id = os.getenv("AZURE_CLIENT_ID")
# client_secret = os.getenv("AZURE_CLIENT_SECRET")

# # Authenticate using Service Principal credentials
# credentials = ServicePrincipalCredentials(
#     client_id=client_id,
#     secret=client_secret,
#     tenant=tenant_id
# )

# # Initialize Graph API client
# graph_client = GraphRbacManagementClient(credentials, tenant_id)

# # Define app registration details
# app_name = "MyPythonApp"
# homepage_url = "http://localhost:5000"
# identifier_uris = ["http://localhost:5000/api"]

# try:
#     # Create the application
#     app_registration = graph_client.applications.create({
#         "display_name": app_name,
#         "homepage": homepage_url,
#         "identifier_uris": identifier_uris,
#         "available_to_other_tenants": False,
#         "reply_urls": [homepage_url]
#     })

#     # Output the application details
#     print(f"App Registration '{app_registration.display_name}' created successfully!")
#     print("Application ID:", app_registration.app_id)
#     print("Object ID:", app_registration.object_id)

# except Exception as e:
#     print("Failed to create app registration:", str(e))


# from azure.identity import DefaultAzureCredential
# from azure.mgmt.resource import SubscriptionClient

# credential = DefaultAzureCredential()
# subscription_client = SubscriptionClient(credential)

# for subscription in subscription_client.subscriptions.list():
#     print(subscription.subscription_id, subscription.display_name)

# from azure.identity import ManagedIdentityCredential
# from azure.graphrbac import GraphRbacManagementClient
# from azure.graphrbac.models import ApplicationCreateParameters

# # Create a ManagedIdentityCredential instance (this will use the system-assigned managed identity of the VM)
# credential = ManagedIdentityCredential()

# # Tenant ID and GraphRbacManagementClient initialization
# tenant_id = "e4ca7ce8-c04d-4047-b712-020b9ab3fb1c"  # Your tenant ID
# graph_client = GraphRbacManagementClient(credential, tenant_id)

# # Define app registration details
# app_name = "MyAppFromPython"
# homepage_url = "http://localhost:5000"

# # Create a new application registration
# app_create_params = ApplicationCreateParameters(
#     display_name=app_name,
#     homepage=homepage_url,
#     identifier_uris=[homepage_url],  # Optional - URI for the app
# )

# # Create the application in Azure AD
# created_app = graph_client.applications.create(app_create_params)

# print(f"App registration created successfully! App ID: {created_app.app_id}")


# from msal import PublicClientApplication
from msal import ConfidentialClientApplication

# Azure Service Principal details
TENANT_ID = "e4ca7ce8-c04d-4047-b712-020b9ab3fb1c"
CLIENT_ID = "42c49cb6-4bde-48e3-87d6-794568ca58b0"
CLIENT_SECRET = "8T-8Q~sVIBn56elR9NogPPIympaUd-seqg~1BcKU"
REDIRECT_URI = "https://localhost:5000/microsoft/authorize"

# MSAL application instance
app = ConfidentialClientApplication(
    client_id=CLIENT_ID,
    authority=f"https://login.microsoftonline.com/{TENANT_ID}",
    client_credential=CLIENT_SECRET,
)

# Generate the authorization request URL
auth_url = app.get_authorization_request_url(
    scopes=["https://graph.microsoft.com/.default"],  # Replace with required scopes
    redirect_uri=REDIRECT_URI,
)

print(f"Go to the following URL to authenticate: {auth_url}")