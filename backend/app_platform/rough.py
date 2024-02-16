# # Import Azure OpenAI
# # from azure_openai import AzureOpenAI
# from langchain_openai import AzureOpenAI
# from langchain_openai import AzureChatOpenAI
# # from langchain.chat_models import ChatOpenAI, AzureChatOpenAI



# # Create an instance of Azure OpenAI
# # Replace the deployment name with your own
# llm = AzureOpenAI(
#     deployment_name="llmgpt-4-1106-preview-model",
#     model_name="gpt-4",
#     api_key="f23a7691b04041cd9ef03e9b652606a0",
#     api_version = '1106-Preview',
#     azure_endpoint = 'https://enterprisellm.openai.azure.com/'
# )

# # Run the LLM
# # llm("Tell me a joke")

# print(llm)


#####>.........................


from azure.core.credentials import AzureKeyCredential
from azure.search.documents import SearchServiceClient

# Replace with your Azure Search service endpoint and API key
endpoint = "https://llmazuresearch.search.windows.net"
api_key = "nyP2D8pKBvNDlNLQD1Jb85Tpe6EF6iYzu1455OMKlUAzSeCVotO9"

# Replace with your index name and fields
index_name = "your-index-name"
fields = [
    {"name": "id", "type": "Edm.String", "key": True, "searchable": False},
    {"name": "title", "type": "Edm.String", "searchable": True, "sortable": True},
    {"name": "content", "type": "Edm.String", "searchable": True}
]

# Create a SearchServiceClient object
credential = AzureKeyCredential(api_key)
client = SearchServiceClient(endpoint=endpoint, credential=credential)

# Create the index
index = client.create_index(index_name=index_name, fields=fields)

print("Index created:", index)
