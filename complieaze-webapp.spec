# -*- mode: python ; coding: utf-8 -*-
from PyInstaller.utils.hooks import collect_data_files, collect_submodules
import os
import sys

block_cipher = None

hiddenimports = (
    collect_submodules('langchain') +
    collect_submodules('neo4j') +
    collect_submodules('backend') +
    [
        'tiktoken_ext.openai_public', 'tiktoken_ext', 'PrettyTable', 'neo4j', 'neo4j.exceptions', 
        'neo4j._sync.driver', 'neo4j._sync.work', 'neo4j._sync.io', 'neo4j._sync.config', 'neo4j._sync.auth',
        'certifi', 'pytz', 'socket', 'select', 'urllib3', 'cryptography', 'OpenSSL', 'ssl',
        'src.backend.domain.complieaze', 'tiktoken_ext.openai_public', 'tiktoken_ext', 'PrettyTable', 'handle_gracefully', 'date', 'DZUserManagement',
        'Mapping', 'utils.non_functional_block.metering.llm_metering', 'src.backend.non_functional_block.payment_gateway',
        'PromptTemplate', 'FAISS', 'generator_handler', 'Column', 'authentication_handler', 'DzTextDB',
        'src.backend.core.mixin_text_connection', 'ChangesInsightTool', 'src.backend.command.dz_command',
        'Markdown', 'src.backend.utils.authentication.authentication', 'MIMEMultipart', 'app_platform.retrieve.retrieve',
        'DZConversationHandler', 'load_qa_with_sources_chain', 'MIMEBase', 'ReferenceInsightTool', 'Config',
        'BedrockEmbeddings', 'DZUsageLimitControllerHandler', 'AbstractGenrator', 'model', 'AgentType', 'Dynaconf',
        'src.backend.command.command', 'BaseTool', 'PyMuPDFLoader', 'ChatOpenAI', 'DZApplication', 'authlib.integrations.flask_client',
        'ConversationBufferMemory', 'src.backend.app_platform.core.handler', 'get_model', 'PROMPT_RAG', 'Any', 'DZChatHistory',
        'package.', 'DZAbstractAuthentication', 'create_engine', 'get_llm', 'DZIssuewrapper',
        'fuzzywuzzy', 'utils.non_functional_block.browse.abstract_browse', 'sessionmaker', 'timedelta', 'DZAuthentication',
        'MatchingEngine', 'Callable', 'src.backend.core.vectordb',
        'src.backend.utils.non_functional_block.Usage_limit_controller.usage_limit_controller_handler', 'relativedelta', 'HTTPError',
        'CHECKLIST_TEMPLATE', 'Optional', 'rich.prompt', 'Session', 'NoReturn', 'bankereaze.src.backend.deprecated.model',
        'List', 'login_required', 'DZAbstractGenerate', 'src.backend.utils.non_functional_block.audit.llm_audit_manager_handler',
        'Dict', 'src.backend.utils.functional_blocks.state_db_manager', 'retriever', 'domain.support_functional_blocks.issue_wrapper',
        'flask_oauthlib.client', 'Neo4jGraph', 'GoogleGenerativeAIEmbeddings', 'storage', 'NotificationManager', 'DzPlaformClient',
        'get_metadata_list', 'app_platform.platform_service', 'GraphDatabase', 'ListCircularsTool',
        'src.backend.non_functional_block.data_pipeline.core.dataloader', 'src.backend.non_functional_block.data_pipeline.core.datascraper_mixin',
        'Document', 'declarative_base', 'MIMEText', 'DZTokenCounter', 'converter', 'ChatGoogleGenerativeAI', 'DZSupportDashboard',
        'DzChatBot', 'Bedrock', 'ExposeAPIMixin', 'AzureChatOpenAI', 'DZStateDBManager', 'RetrievalQA', 'BaseModel',
        'AzureOpenAIEmbeddings', 'AbstractEmbeddings', 'Path', 'src.backend.utils.non_functional_block.chat_history.llm_core_chat_history_manager_handler',
        'embedding_handler', 'AWSV4SignerAuth', 'DZLLMAuditManagerHandler', 'auth_decorator', 'SentenceTransformer',
        'service_account', 'HuggingFaceTextGenInference', 'DZAbstractRetrieve', 'SearchInsightTool', 'DZUserManagementHandler',
        'unquote', 'DZCompliEazeChatBot', 'VLLMOpenAI', 'DZRAGHandler', 'TYPE_CHECKING', 'LLMChain', 'MatchingEngineIndex',
        'cuda', 'utils.non_functional_block.Usage_limit_controller.usage_limit_controller', 'JSON', 'metadata_handler',
        'AbstractGraphDB', 'DZAbstractRAG', 'DzComplieaze', 'annotations', 'ABC', 'OAuth', 'SystemDateTool',
        'app_platform.generate.generate', 'BeautifulSoup', 'src.backend.utils.non_functional_block.metering.tokens_counter',
        'timezone', 'PyPDFLoader', 'PlatformServiceProvider', 'src.backend.utils.non_functional_block.metering.llm_metering_manager_handler',
        'FileWrapper', 'src.backend.core.embedding', 'redirect', 'DZAbstractBrowseDocument', 'RecursiveCharacterTextSplitter',
        'DZUsageLimitController', 'request', 'bfloat16', 'app_platform.RAG.rag_handler', 'DZCommandHandler',
        'src.backend.utils.non_functional_block.chat_history.llm_chat_history', 'ConversationalRetrievalChain', 'config',
        'DZLLMAuditManager', 'NewNotifcationAnalysis', 'DZChatBot', 'rag_template', 'DZChatHistoryHandler', 'prompts',
        'domain.support_functional_blocks.support_dashboard', 'AzureChatOpenAI', 'AzureOpenAIEmbeddings', 'AbstractEmbeddings','ssl',
        'OpenSSL','neo4j', 'neo4j.exceptions', 'neo4j._sync.driver', 'neo4j._sync.work','langchain.graphs.graph_document','langchain.graphs.graph_store','langchain.graphs.hugegraph',
        'langchain.graphs.kuzu_graph','langchain.graphs.memgraph_graph','langchain.graphs.nebula_graph','langchain.graphs.neo4j_graph','langchain.graphs.neptune_graph','langchain.graphs.networkx_graph',
         'gunicorn',  
        'gunicorn.glogging', 
        'gunicorn.app.base',
        'gunicorn.config',
        'gunicorn.workers',
        'gunicorn.workers.base',
        'gunicorn.workers.sync',
        'gunicorn.workers.ggevent',
        'gunicorn.workers.eventlet',
        'gunicorn.workers.tornado',
        'gunicorn.workers.threads',
        'gunicorn.workers.async',
        'gunicorn.http', 
        'gunicorn.http.wsgi',
        'sqlmodel'
    ]
)

psycopg2_binary = sys.argv[1] if len(sys.argv) > 1 else '.'

a = Analysis(
    ['complieaze-webapp.py'],
    pathex=['backend', 'frontend/build'],
    binaries=[(psycopg2_binary, 'psycopg2')],
    datas=[
    ('backend', 'backend'),
    ('frontend/build', 'frontend/build'),
    ('version/version.txt', 'version')
    ],
    hiddenimports=hiddenimports,
    hookspath=[],
    hooksconfig={},
    runtime_hooks=[],
    excludes=[],
    win_no_prefer_redirects=False,
    win_private_assemblies=False,
    cipher=block_cipher,
    noarchive=False,
    strip=True, 
    upx=True,  
)

pyz = PYZ(a.pure, a.zipped_data, cipher=block_cipher)

exe = EXE(
    pyz,
    a.scripts,
    a.binaries,
    a.zipfiles,
    a.datas,
    [],
    name='complieaze-webapp',
    debug=False,
    bootloader_ignore_signals=False,
    strip=False,
    upx=True,
    upx_exclude=[],
    runtime_tmpdir=None,
    console=True,
    disable_windowed_traceback=False,
    argv_emulation=False,
    target_arch=None,
    codesign_identity=None,
    entitlements_file=None,
)


