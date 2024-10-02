#### User Guide to Enable Demo of Text To SQL and ELLM Framework

1. **Repo Details**:
   - Clone the repository from GitHub `https://github.com/dataeaze-io/ellm.git`.
   - Change branch to : `feature/sqleaze`.
   - Navigate to the project directory :  `<local-dir>/ellm`.
   ---

2. **List of Steps to Perform to Enable UI-Based Demo**:
   - Install dependencies using `install` function in ellm.sh: `./ellm.sh install`.
   - Start the backend using `start` function in ellm.sh: `./ellm.sh start`.
   - Access the UI at `http://localhost:5000/`.
   Here's an alternate way to perform the steps for enabling a UI-based demo:


**Alternate Way :List of Steps to Perform to Enable UI-Based Demo**:

1. **Conda Environment Setup**:
   - Create and activate a Conda environment from the `environment.yml` file:
     ```bash
     conda env create -f environment.yml
     conda activate bot #in this case environment name is bot
     ```

2. **Frontend Setup**:
   - Navigate to the frontend directory:
     ```bash
     cd frontend
     ```
   - Install the necessary npm packages:
     ```bash
     npm install
     ```
   - Build the frontend:
     ```bash
     npm run build
     ```

3. **Run Backend**:
   - Navigate back to the project root and run the backend using Python:
     ```bash
     python3 backend/wsgi.py
     ```


---
3. **List of Steps to Enable for New Database at Backend**:
   - Update the database and other configuration in `config/on_premise_config.toml` and `config/.secrets.toml`.
   - Ensure the new database schema is compatible with the existing framework see code examples at end for this document.
   - Restart the backend to apply the new configuration.
   - --

#### How to Use the API Framework

1. **Endpoints**:
   - `/chat`: Renders the chat display.
   - `/generate_token`: Generates a token for authentication.
   - `/`: Renders the index page.
   - `/sql`: Used to genereate sql query of given question and return execution results.  

2. **Example API Call**:
   - To generate a token, send a POST request to `/generate_token` with the necessary session data.
   ---

#### Developer Guide for Text To SQL

1. **Details of Classes**:
   - `DZSQLEaze`: Main application class that initializes and configures the Flask app.
   - `DZSQLEazeChatBot`: Custom chatbot class for handling chat-related functionalities.
   - `Sql`: Handles SQL command execution, including user input processing, schema extraction, and query generation.
   - `SQLQueryGenerator_langgraph`: Generates SQL queries using a language model.


2. **Flow Diagram**:
    - **Request Handling**:
       - User sends a request to an endpoint.
       - The corresponding method in `DZSQLEaze` handles the request.
    
    - **Chat Handling**:
       - `DZSQLEazeChatBot` handles chat-related functionalities.
       - It interacts with the user, processes chat inputs, and provides responses.
    
    - **SQL Command Execution**:
       - The `Sql` class handles SQL command execution.
       - It processes user input, generates SQL queries using a language model, executes the queries, and returns the results.

### Detailed Flow

1. **Request Handling in `DZSQLEaze`**:
   - The `DZSQLEaze` class initializes the Flask application and registers routes.
   - When a request is sent to an endpoint like `/chat`, the corresponding method (`chat_display`) in `DZSQLEaze` handles it.

2. **Chat Handling in `DZSQLEazeChatBot`**:
   - The `DZSQLEazeChatBot` class is responsible for chat-related functionalities.
   - It processes chat inputs and interacts with the user to provide responses.

3. **SQL Command Execution in `Sql`**:
   - The `Sql` class, which inherits from `DZCommand`, handles SQL command execution.
   - It processes user input, generates SQL queries using the `SQLQueryGenerator_langgraph` class, executes the queries, and returns the results as a JSON response.

```mermaid
graph LR
    style DZSQLEaze fill:#add8e6,stroke:#333,stroke-width:2px;
    style DZSQLEazeChatBot fill:#add8e6,stroke:#333,stroke-width:2px;
    style Sql fill:#add8e6,stroke:#333,stroke-width:2px;
    style SQLQueryGenerator_langgraph fill:#add8e6,stroke:#333,stroke-width:2px;

    %% Define nodes
    UserRequest(User Request)
    DZSQLEaze(DZSQLEaze\nHandles Flask app initialization, request routing)
    DZSQLEazeChatBot(DZSQLEazeChatBot\nHandles chat functionalities)
    Sql(Sql\nExecutes SQL commands)
    SQLQueryGenerator_langgraph(SQLQueryGenerator_langgraph\nGenerates SQL queries using language model)

    %% Define connections
    UserRequest -->|1. Request to Flask app| DZSQLEaze
    DZSQLEaze -->|2. Forward to chatbot| DZSQLEazeChatBot
    DZSQLEazeChatBot -->|3. Forward to /sql command| Sql
    Sql -->|4. Generate SQL query| SQLQueryGenerator_langgraph
    SQLQueryGenerator_langgraph -->|5. Return SQL query| Sql
    Sql -->|6. Execute query and return results| DZSQLEazeChatBot
    DZSQLEazeChatBot -->|7. Send final response| DZSQLEaze
    DZSQLEaze -->|8. Return response to user| UserRequest
```

### Example Code Blocks

#### DZSQLEaze Class

```python
class DZSQLEaze(DZApplication):
    def __init__(self, import_name, config_file, secret_config_file, static_folder, static_url_path, **kwargs):
        super().__init__(import_name, config_file, secret_config_file, static_folder, static_url_path, **kwargs)
        self.app = Flask(import_name, static_folder=static_folder, static_url_path=static_url_path)
        self.cfg = Dynaconf(settings_files=[config_file, secret_config_file])
        self.app_configuration()
        self.register_routes()

    def app_configuration(self):
        self.app.secret_key = self.cfg.COMPLIEAZE_SECRET_KEY
        self.app.config["DEBUG"] = True
        self.app.config["SESSION_PERMANENT"] = False
        self.app.config["SESSION_TYPE"] = "filesystem"
        self.app.config["SESSION_USE_SIGNER"] = True
        self.app.after_request(self.allow_cors)
        self.app.wsgi_app = ProxyFix(self.app.wsgi_app, x_for=1, x_proto=1, x_host=1, x_prefix=1)
        Session(self.app)

    def allow_cors(self, response):
        response.headers["Access-Control-Allow-Origin"] = "*"
        response.headers["Access-Control-Allow-Headers"] = "Content-Type"
        return response

    def register_routes(self):
        self.app.route("/chat")(self.chat_display)
        self.app.route("/")(self.index)
        self.app.route("/generate_token", methods=["POST"])(self.generate_token)

    def chat_display(self):
        return send_file("frontend/build/index.html")

    def index(self):
        return send_file("frontend/build/index.html")

    def generate_token(self):
        with contextlib.suppress(Exception):
            try:
                email = session["profile"].get("email")
            except KeyError:
                return jsonify({"token": "Unable to generate token. Please try again."})
        payload = {"username": email, "exp": datetime.datetime.utcnow() + datetime.timedelta(hours=1)}
        secret_key = "dummy_key"
        token = jwt.encode(payload, secret_key, algorithm="HS256")
        return jsonify({"token": token})

    def run_app(self):
        return self.app.run(host="127.0.0.1", port=5000)

    def check_app_config(self, config_file, secret_config_file, static_folder="frontend/build"):
        if (Path(config_file).exists() and Path(secret_config_file).exists() and Path(config_file).is_file() and
                Path(secret_config_file).is_file() and Path(config_file).stat().st_size > 0 and
                Path(secret_config_file).stat().st_size > 0 and Path(static_folder).exists() and
                Path(static_folder).is_dir() and (Path(static_folder) / "index.html").exists()):
            pass
        else:
            raise FileNotFoundError("Config file not found.")
```

#### Sql Class

```python
class Sql(DZCommand):
    def __init__(self, rule, methods, *args, **kwargs):
        super().__init__(*args, **kwargs)
        self.add_endpoint(rule=rule, methods=methods, view_func=self.run, **kwargs)

    def run(self, **kwargs):
        try:
            kwargs["user_input"] = request.json["user_input"]
            user_input = kwargs.get("user_input", None)
            if user_input is None:
                raise ValueError("user_input is not provided")
            if isinstance(user_input, str):
                user_input = user_input.split()
            config = kwargs["cfg"]
            db_type = config.RDBMS.DATA.RDBMS_NAME
            db_uri = f"{db_type}://{config.RDBMS.DATA.USERNAME}:{config.RDBMS_PASSWORD.DATA_PASSWORD}@{config.RDBMS.DATA.HOST}:{config.RDBMS.DATA.PORT}/{config.RDBMS.DATA.DATABASE_NAME}"
            db = CompliDataBase(db_uri)
            inspector = db.get_inspector()
            schema = db.get_schema(inspector)
            schema_str = ""
            for table_name, columns in schema.items():
                columns_str = ",\n    ".join([f"{col_name} {col_type}" for col_name, col_type in columns])
                schema_str += f"CREATE TABLE {table_name} (\n    {columns_str}\n);\n\n"
            description = "Schema extracted from the database"
            llm_generator = SQLQueryGenerator_langgraph(schema=schema_str, description=description)
            user_input.pop(0)
            user_question = " ".join(user_input)
            query_result = asyncio.run(llm_generator.generate_sql_query_langgraph(user_question))
            if not query_result:
                raise ValueError("Generated query is empty or invalid")
            with db.engine.connect() as conn:
                cursor = conn.execute(text(query_result))
                result_df = pd.DataFrame(cursor.fetchall(), columns=cursor.keys())
                result_df = result_df.fillna("-")
            if result_df.empty and not result_df.index.any():
                column_names = list(result_df.columns)
                no_data_df = pd.DataFrame(["-"] * len(column_names)).transpose()
                no_data_df.columns = column_names
                result_json = no_data_df.to_json(orient='records')
            else:
                result_json = result_df.to_json(orient='records')
            response = jsonify({"content_type": "DzGraphUiComponent", "content": {"sql_query": query_result, "asstresponse": result_json}})
            return response
        except Exception as e:
            return jsonify({"content_type": "DzTextUiComponent", "content": {"asstresponse": f"<p>An error occurred: {str(e)}</p>"}})
```
#### DZSQLEazeChatBot Class

```python
class DZSQLEazeChatBot(DzChatBot):
    def __init__(self, config, session, app, meter, auth_handler):
        super().__init__(config, session, app, meter, auth_handler)
        self.config = config
        self.session = session
        self.app = app
        self.meter = meter
        self.auth_handler = auth_handler

    def handle_message(self, message):
        # Implement the logic to handle incoming chat messages
        pass

    def send_response(self, response):
        # Implement the logic to send a response back to the user
        pass
```
#### SQLQueryGenerator_langgraph Class

```python
class SQLQueryGenerator_langgraph:
    def __init__(self, schema, description):
        self.schema = schema
        self.description = description
        self.llm = create_llm()
        self.graph = self._create_graph()

    def _create_graph(self):
        writing_assistant_prompt = ChatPromptTemplate.from_messages([
            ("system", """You are a pgsql SQL query writer.
            Generate the best pgsql SQL query possible for the user's request.
            If the user provides critique, respond with a revised version of your previous attempts.
            If critique has no suggestions or has "good bye" in message then stop conversation and give final SQL query.
            Always use ```sql delimiter to start sql query
            """),
            MessagesPlaceholder(variable_name="messages"),
        ])
        reflection_prompt = ChatPromptTemplate.from_messages([
            ("system", f"""Check if the SQL query has valid pgsql syntax using the provided schema: {self.schema}.
            Validate: 
            1. Check if a single query is generated without comments.
            2. Check if column names and table names are from the given schema only. 
            3. Check if column names and table names are relevant to the question. 
            4. Accuracy of joins. 
            5. Use to_char():: YYYY-MM-DD to convert date.
            6. Ensure all used functions are available in PGSQL. 
            7. Fulfillment of preconditions.
            8. Ensure the query is without comments. Remove comments if any.
            Please keep the reflector message short and concise. 
            Provide feedback listing any errors or approve the query. If no errors are detected, end the conversation with the words GOOD BYE."""),
            MessagesPlaceholder(variable_name="messages"),
        ])
        generate = writing_assistant_prompt | self.llm
        reflect = reflection_prompt | self.llm
        async def generation_node(state):
            response = await generate.ainvoke({"messages": state})
            return state + [AIMessage(content=response.content), HumanMessage(content="Please provide detailed recommendations for improvement.")]
        async def reflection_node(messages):
            response = await reflect.ainvoke({"messages": messages})
            return messages + [AIMessage(content=response.content), HumanMessage(content="I've received your recommendations. Please proceed with the next step.")]
        graph = MessageGraph()
        graph.add_node("generate", generation_node)
        graph.add_node("reflect", reflection_node)
        graph.set_entry_point("generate")
        def should_continue(state):
            if len(state) > 6:
                return END
            return "reflect"
        graph.add_conditional_edges("generate", should_continue)
        graph.add_edge("reflect", "generate")
        return graph.compile()

    async def generate_sql_query_langgraph(self, prompt):
        final_sql_query = None
        async for event in self.graph.astream([
            HumanMessage(content=f"Given an input question, first create a syntactically correct SQLite query. "
                                 f"Use only necessary columns and ensure the column names are from schema. "
                                 f"Refer to the description for understanding columns. Remember the query should be executable in sqlite3. "
                                 f"Always keep the SQL query in the format ```sql SQL query ```"
                                 f"QUESTION: {prompt} "
                                 f"Use columns from SCHEMA: {self.schema} "
                                 f"Description: {self.description} "
                                 f"SQL Query: ")
        ]):
            if isinstance(event, AIMessage):
                if "GOOD BYE" in event.content:
                    match = re.search(r"```sql(.*?)```", event.content, re.DOTALL)
                    if match:
                        final_sql_query = match.group(1).strip()
                    break
            elif isinstance(event, dict):
                full_loop = []
                for message_type in ['generate', 'reflect']:
                    if message_type in event:
                        full_loop.extend(event[message_type])
                match = re.search(r"```sql(.*?)```", str(message), re.DOTALL)
                if match:
                    final_sql_query = match.group(1).strip()
        if final_sql_query:
            query_with_newlines = final_sql_query.replace('\\n', ' ')
            formatted_query = sqlparse.format(query_with_newlines, reindent=True, keyword_case='upper')
            return formatted_query
        return None
```

#### on_premise_config.toml
```
# on_premise_config.toml

# Link to the Bedrock OpenAI compatible proxy
bedrock_openai_compatible_link = "YOUR_BEDROCK_OPENAI_COMPATIBLE_LINK"

# Name of the Bedrock model to be used
bedrock_model_name = "meta.llama3-70b-instruct-v1:0"
TOKEN = "Microsoft"


[RDBMS.DATA]
# Configuration for the RDBMS data connection
RDBMS_NAME = 'postgresql'
USERNAME = 'realestate_user'
HOST = 'localhost'
PORT = '5432'
DATABASE_NAME = "realestate"

[RDBMS.USER]
# Configuration for the RDBMS user connection
RDBMS_NAME = 'postgresql'
USERNAME = 'postgres'
HOST = 'localhost'
PORT = '5432'
DATABASE_NAME = "user_data"

[AUTHENTICATION]
# URIs for authentication redirection
AUTHORIZED_REDIRECT_URI = "http://localhost:5000/chat"
LOGIN_URI = "http://localhost:5000/login"
LOGOUT_URI = "http://localhost:5000/logout"

[AUTHENTICATION.GOOGLE]
# Google authentication configuration
AUTHENTICATION_TYPE = "google"
AUTHENTICATION_CLASS_NAME = "DzGoogleAuth"
GOOGLE_CLIENT_ID = "YOUR_GOOGLE_CLIENT_ID"
REDIRECT_URI = "http://localhost:5000/authorize"
ACCESS_TOKEN_URL = "YOUR_ACCESS_TOKEN_URL"

[AUTHENTICATION.MICROSOFT]
ACCESS_TOKEN_URL = "YOUR_ACCESS_TOKEN_URL"
AUTHENTICATION_TYPE = "microsoft"
AUTHORIZE_URL = "YOUR_AUTHORIZE_URL"
MICROSOFT_CONSUMER_KEY = "89bb8465-4857-4d90-a79c-61c7130e69dc"
REVOKE_ENDPOINT = "https://login.microsoftonline.com/e4ca7ce8-c04d-4047-b712-020b9ab3fb1c/oauth2/v2.0/logout"
BASE_URL = "https://graph.microsoft.com/v1.0/"
USER_INFO = "https://graph.microsoft.com/v1.0/"
REDIRECT_URI = "https://complieaze-ai.privatelink.search.windows.net/microsoft/authorize"


[LICENSE]
REGION = ""
AUDIENCE = ""
DISCOVERY_URL = ""
ROLEARN = ''
LICENSEARN = ''
BENEFICIERY = ""
PRODUCT = ''
ISSUERKEY = ""
```

#### .secrets.toml
```
COMPLIEAZE_SECRET_KEY = "YOUR_SECRET_KEY"

bedrock_key = "YOUR_BEDROCK_KEY"

[GOOGLE]
GOOGLE_CLIENT_SECRET = "YOUR_GOOGLE_CLIENT_SECRET"

[MICROSOFT]
MICROSOFT_CONSUMER_SECRET = "YOUR_MICROSOFT_CONSUMER_SECRET"

[RDBMS_PASSWORD]
TEXTDB_PASSWORD = 'YOUR_PASSWORD'
USER_PASSWORD = 'YOUR_PASSWORD'
DATA_PASSWORD = 'YOUR_PASSWORD'


[ON_PREMISE]
NEO4J_PASSWORD = "YOUR_PASSWORD"
OPENAI_API_KEY = 'YOUR_OPENAI'

[AZURE]
AZURE_KEY = ''
AZURE_SEARCH_KEY = ""
NEPTUNE_PASSWORD = "YOUR_PASSWORD"


[AWS]
ACCESS_ID = 'YOUR_ACCESS_ID'
ACCESS_KEY = "YOUR_ACCESS_KEY" #Tony's access key and secret access key
NEO4J_PASSWORD = "YOUR_PASSWORD"
NEPTUNE_PASSWORD = "YOUR_PASSWORD"
RBI_NEO4J_PASSWORD = "YOUR_PASSWORD"

[GCP]
API_KEY = ""
GCP_CREDENTIALS = 'YOR_CREDENTIALS'
NEPTUNE_PASSWORD = "YOUR_PASSWORD"
```

#### SQL Queries for DB user schema:
```
-- Create the database first
CREATE DATABASE user_data;

-- Connect to the database
\c user_data;

-- Table chat_master
CREATE TABLE chat_master (
    chat_id SERIAL PRIMARY KEY,
    username VARCHAR,
    chatname VARCHAR,
    message JSONB,
    creation_date TIMESTAMPTZ DEFAULT CURRENT_TIMESTAMP,
    update_date TIMESTAMPTZ DEFAULT CURRENT_TIMESTAMP
);

-- Table chat_question_master
CREATE TABLE chat_question_master (
    question_id SERIAL PRIMARY KEY,
    chat_id INTEGER REFERENCES chat_master(chat_id),
    question TEXT,
    answer TEXT,
    is_answer_returned BOOLEAN,
    user_feedback_incorrect_flag BOOLEAN,
    user_feedback_irrelevant_flag BOOLEAN,
    creation_date TIMESTAMPTZ DEFAULT CURRENT_TIMESTAMP,
    update_date TIMESTAMPTZ DEFAULT CURRENT_TIMESTAMP
);

-- Table cfg_users
CREATE TABLE cfg_users (
    user_id SERIAL PRIMARY KEY,
    user_name VARCHAR UNIQUE NOT NULL,
    firstname VARCHAR NOT NULL,
    lastname VARCHAR NOT NULL,
    login_type VARCHAR,
    creation_ts TIMESTAMPTZ DEFAULT CURRENT_TIMESTAMP NOT NULL
);

-- Table user_actions_audit
CREATE TABLE user_actions_audit (
    audit_record_id SERIAL PRIMARY KEY,
    user_id TEXT,
    action VARCHAR,
    action_ts TIMESTAMPTZ,
    action_status VARCHAR,
    action_error VARCHAR,
    action_details VARCHAR,
    creation_ts TIMESTAMPTZ DEFAULT CURRENT_TIMESTAMP,
    update_ts TIMESTAMPTZ DEFAULT CURRENT_TIMESTAMP
);

-- Table audit_llm_metering2
CREATE TABLE audit_llm_metering2 (
    audit_token_usage_id SERIAL PRIMARY KEY,
    user_id TEXT,
    date TIMESTAMPTZ,
    input_tokens INTEGER,
    output_tokens INTEGER,
    questions_count INTEGER,
    vector_db_access VARCHAR
);

-- Table unique_users
CREATE TABLE unique_users (
    user_id SERIAL PRIMARY KEY,
    login_type TEXT,
    login_username TEXT UNIQUE,
    first_login_date_ts TIMESTAMPTZ DEFAULT CURRENT_TIMESTAMP,
    creation_ts TIMESTAMPTZ DEFAULT CURRENT_TIMESTAMP,
    update_ts TIMESTAMPTZ DEFAULT CURRENT_TIMESTAMP
);

-- Table cfg_plans_master
CREATE TABLE cfg_plans_master (
    plan_id SERIAL PRIMARY KEY,
    plan_name VARCHAR
);

-- Table cfg_plan_details
CREATE TABLE cfg_plan_details (
    plan_id INTEGER REFERENCES cfg_plans_master(plan_id),
    limiting_kpi VARCHAR,
    limit_kpi_value INTEGER,
    PRIMARY KEY (plan_id, limiting_kpi)
);

-- Table cfg_user_plan_mapping
CREATE TABLE cfg_user_plan_mapping (
    user_id TEXT PRIMARY KEY,
    plan_id INTEGER REFERENCES cfg_plans_master(plan_id)
);

-- Table circular_actions
CREATE TABLE circular_actions (
    id SERIAL PRIMARY KEY,
    user_id VARCHAR,
    circular_number VARCHAR(255),
    action_status VARCHAR(50),
    comment VARCHAR,
    date DATE
);

-- Table rbac_admins
CREATE TABLE rbac_admins (
    admin_id SERIAL PRIMARY KEY,
    admin_username VARCHAR(255) UNIQUE NOT NULL
);

```"cr3lwNe4jOp-GAJ5_4tczb1oEAxtt2WCF6URxI-MVhM
---
#### How critic method works (SQLQueryGenerator_langgraph Class)
Let's break it down step by step.

SQL query generator uses a graph-based approach with LangChain and LangGraph.

1. Class Structure:
The main class is `SQLQueryGenerator_langgraph`. It takes a schema and description as input and initializes an AI language model (LLM) and a graph for query generation.

2. Graph Creation:
The `_create_graph` method sets up the structure for generating and refining SQL queries. This is where the magic happens! 

Let's visualize this graph:
```



```mermaid
graph TD
    A[Start] --> B[Generate SQL Query]
    B --> C{Should Continue?}
    C -->|Yes| D[Reflect on Query]
    D --> B
    C -->|No| E[End]

```

This diagram shows the basic flow of the query generation process. Let's break down each component:

3. Nodes in the Graph:
   a. Generate Node: This node uses the AI model to generate or revise a SQL query based on the input or previous feedback.
   b. Reflect Node: This node analyzes the generated query, checking for errors and providing feedback.

4. Prompt Templates:
   - Writing Assistant Prompt: Instructs the AI to generate a PostgreSQL query based on the user's request.
   - Reflection Prompt: Guides the AI in checking the validity and quality of the generated query.

5. Conditional Logic:
The `should_continue` function decides whether to continue the loop (reflect and generate again) or end the process.

6. Query Generation Process:
   a. The process starts with a user prompt.
   b. The generate node creates an initial SQL query.
   c. The reflect node analyzes this query for errors and suggests improvements.
   d. If improvements are needed, the process loops back to the generate node.
   e. This cycle continues until a satisfactory query is produced or a maximum number of iterations is reached.

7. Final Output:
The process extracts the final SQL query from the AI's response, formats it for readability, and returns it.

Now, let's look at an example of how this might work in practice:

User Input: "Show me the total sales for each product in 2023."

1. Generate Node:
   Output: 
   ```sql
   SELECT product_name, SUM(sales_amount) as total_sales
   FROM sales
   WHERE EXTRACT(YEAR FROM sale_date) = 2023
   GROUP BY product_name;
   ```

2. Reflect Node:
   Feedback: "The query looks good, but we should use to_char() for date conversion as specified. Also, make sure 'product_name' and 'sales_amount' are in the schema."

3. Generate Node (Revision):
   ```sql
   SELECT p.name, SUM(s.amount) as total_sales
   FROM products p
   JOIN sales s ON p.id = s.product_id
   WHERE to_char(s.date, 'YYYY') = '2023'
   GROUP BY p.name;
   ```

4. Reflect Node:
   Feedback: "The query looks correct and follows the schema. GOOD BYE"

5. Final Output: The revised query is returned as the final result.

This approach allows for iterative improvement of SQL queries, leveraging AI to generate and refine queries based on specific schemas and requirements. It's particularly useful for complex queries or when working with unfamiliar database structures.


Certainly! I'd be happy to explain this section in more detail. This is a Mermaid diagram that represents the flow of the SQL query generation and refinement process. Let's break it down step by step:



```mermaid
graph TD
    A[Start] --> B[Generate SQL Query]
    B --> C{Should Continue?}
    C -->|Yes| D[Reflect on Query]
    D --> B
    C -->|No| E[End]
    
    subgraph "Generate SQL Query"
    B1[Receive input or feedback]
    B2[Use AI to create/revise query]
    B3[Output SQL query]
    B1 --> B2 --> B3
    end
    
    subgraph "Reflect on Query"
    D1[Analyze query]
    D2[Check for errors]
    D3[Provide feedback]
    D1 --> D2 --> D3
    end
    
    subgraph "Should Continue?"
    C1{Max iterations reached?}
    C2{Satisfactory query?}
    C1 -->|No| C2
    C1 -->|Yes| E
    C2 -->|No| D
    C2 -->|Yes| E
    end

```

#### Code walk through

### Explanation of `llm_generator.py`

#### Imports
```python
import re
from pprint import pprint
import sqlparse
from typing import List, Sequence
from langchain_core.messages import HumanMessage, AIMessage, BaseMessage
from langchain_core.prompts import ChatPromptTemplate, MessagesPlaceholder
from langgraph.graph import MessageGraph, END
from .llm_config import create_llm
```
- **re**: Regular expression operations.
- **pprint**: Pretty-printing for data structures.
- **sqlparse**: SQL parsing library.
- **typing**: Type hinting for lists and sequences.
- **langchain_core.messages**: Message classes for human and AI interactions.
- **langchain_core.prompts**: Templates for chat prompts.
- **langgraph.graph**: Graph structure for message flow.
- **create_llm**: Function to create a language model instance.

#### Class Definition
```python
class SQLQueryGenerator_langgraph:
    def __init__(self, schema, description):
        self.schema = schema
        self.description = description
        self.llm = create_llm()  # Use the create_llm function to initialize
        self.graph = self._create_graph()
```
- **`__init__`**: Initializes the class with schema and description, creates an LLM instance, and sets up the message graph.

#### Graph Creation
```python
    def _create_graph(self):
        writing_assistant_prompt = ChatPromptTemplate.from_messages([
            ("system", """You are a pgsql SQL query writer.
            Generate the best pgsql SQL query possible for the user's request.
            If the user provides critique, respond with a revised version of your previous attempts.
            If critique has no suggestions or has "good bye" in message then stop conversation and give final SQL query.
            Always use ```sql delimiter to start sql query
            """),
            MessagesPlaceholder(variable_name="messages"),
        ])
```
- **writing_assistant_prompt**: Template for generating SQL queries based on user input.

```python
        reflection_prompt = ChatPromptTemplate.from_messages([
            ("system", f"""Check if the SQL query has valid pgsql syntax using the provided schema: {self.schema}.
            Validate:
            1. Check if a single query is generated without comments.
            2. Check if column names and table names are from the given schema only.
            3. Check if column names and table names are relevant to the question.
            4. Accuracy of joins.
            5. Use to_char():: YYYY-MM-DD to convert date.
            6. Ensure all used functions are available in PGSQL.
            7. Fulfillment of preconditions.
            8. Ensure the query is without comments. Remove comments if any.
            Please keep the reflector message short and concise. 
            Provide feedback listing any errors or approve the query. If no errors are detected, end the conversation with the words GOOD BYE."""),
            MessagesPlaceholder(variable_name="messages"),
        ])
```
- **reflection_prompt**: Template for validating the generated SQL query against the schema.

```python
        generate = writing_assistant_prompt | self.llm
        reflect = reflection_prompt | self.llm
```
- **generate**: Combines the writing assistant prompt with the LLM.
- **reflect**: Combines the reflection prompt with the LLM.

#### Generation and Reflection Nodes
```python
        async def generation_node(state: Sequence[BaseMessage]):
            response = await generate.ainvoke({"messages": state})
            return state + [AIMessage(content=response.content), HumanMessage(content="Please provide detailed recommendations for improvement.")]
```
- **generation_node**: Generates an SQL query and asks for recommendations.

```python
        async def reflection_node(messages: Sequence[BaseMessage]) -> List[BaseMessage]:
            response = await reflect.ainvoke({"messages": messages})
            return messages + [AIMessage(content=response.content), HumanMessage(content="I've received your recommendations. Please proceed with the next step.")]
```
- **reflection_node**: Validates the SQL query and provides feedback.

#### Graph Setup
```python
        graph = MessageGraph()
        graph.add_node("generate", generation_node)
        graph.add_node("reflect", reflection_node)
        graph.set_entry_point("generate")
```
- **graph**: Initializes the message graph and adds nodes for generation and reflection.

```python
        def should_continue(state: List[BaseMessage]):
            if len(state) > 6:
                return END
            return "reflect"
```
- **should_continue**: Determines if the process should continue or end.

```python
        graph.add_conditional_edges("generate", should_continue)
        graph.add_edge("reflect", "generate")
        return graph.compile()
```
- **graph.add_conditional_edges**: Adds conditional edges to the graph.
- **graph.add_edge**: Adds an edge from reflection to generation.
- **graph.compile**: Compiles the graph.

#### Generate SQL Query
```python
    async def generate_sql_query_langgraph(self, prompt):
        final_sql_query = None
        async for event in self.graph.astream([
            HumanMessage(content=f"Given an input question, first create a syntactically correct SQLite query. "
                                 f"Use only necessary columns and ensure the column names are from schema. "
                                 f"Refer to the description for understanding columns. Remember the query should be executable in sqlite3. "
                                 f"Always keep the SQL query in the format ```sql SQL query ```"
                                 f"QUESTION: {prompt} "
                                 f"Use columns from SCHEMA: {self.schema} "
                                 f"Description: {self.description} "
                                 f"SQL Query: ")
        ]):
            if isinstance(event, AIMessage):
                if "GOOD BYE" in event.content:
                    match = re.search(r"```sql(.*?)```", event.content, re.DOTALL)
                    if match:
                        final_sql_query = match.group(1).strip()
                    break
            elif isinstance(event, dict):
                full_loop = []

                for message_type in ['generate', 'reflect']:
                    if message_type in event:
                        full_loop.extend(event[message_type])

                print("==================================================================================")
                print("Final Complete Loop:")
                for message in full_loop:
                    pprint(message)
                    print("--------------------------------------")
                    match = re.search(r"```sql(.*?)```", str(message), re.DOTALL)
                    if match:
                        final_sql_query = match.group(1).strip()

        if final_sql_query:
            query_with_newlines = final_sql_query.replace('\\n', ' ')
            formatted_query = sqlparse.format(query_with_newlines, reindent=True, keyword_case='upper')
            return formatted_query
        return None
```
- **generate_sql_query_langgraph**: Generates an SQL query based on the prompt, validates it, and returns the formatted query.

#### Data Flow In Critic Flow
The code you provided employs a conversation-based flow for generating and validating SQL queries using a **MessageGraph**. The data flow transitions between various states, primarily consisting of **messages** exchanged between the user (human) and the AI (assistant). Let's break down the different data states, focusing on the content of the messages at every stage, state transitions (edges), and responses.

### Key Objects and Concepts:
- **BaseMessage**: The foundational class for all messages (human and AI messages).
- **HumanMessage**: Represents messages sent by the user or prompt-related content input.
- **AIMessage**: Represents responses from the language model (LLM).
- **MessageGraph**: A directed graph that models the conversation flow between the user and AI, with nodes representing conversation steps.
- **States**: Represent a collection (sequence) of messages.
- **Edges**: Define the transition between nodes (steps in the conversation) based on conditions.
- **Events**: Each event corresponds to a node execution, representing either a query generation or a reflection step.

Now, let's explore each **state**, **edge**, and **response content** in the flow:

---

### 1. **Initial State: HumanMessage - User Input**
   - **Message Content**: The conversation starts with a **HumanMessage** representing the user's input question or query request.
   - **Data at this stage**:
     ```python
     HumanMessage(content="Given an input question, first create a syntactically correct SQLite query. 
     Use only necessary columns and ensure the column names are from schema. 
     Refer to the description for understanding columns. 
     QUESTION: How many sales were made in the last quarter?
     SCHEMA: <schema definition>
     DESCRIPTION: <description>")
     ```

   **State**: `["HumanMessage"]` (Single HumanMessage in the list)
   
   **Next Step**: The state transitions to the **`generate`** node.

---

### 2. **Node 1: Generation Node - Writing Assistant Prompt**
   - **Node Execution**: The AI processes the user’s input with the `writing_assistant_prompt`. This prompt template instructs the AI to generate an SQL query based on the user’s question.
   - **Input to LLM (Data)**:
     ```python
     {
       "messages": [
         HumanMessage(content="How many sales were made in the last quarter? ...") 
       ]
     }
     ```

   **AI Response (AIMessage)**: The AI generates an SQL query in response.
   ```python
   AIMessage(content="```sql SELECT COUNT(*) FROM sales WHERE date >= '2023-04-01' AND date <= '2023-06-30';```")
   ```

   **State**: 
   ```python
   [
     HumanMessage(content="..."), 
     AIMessage(content="```sql SELECT COUNT(*) FROM sales ...```")
   ]
   ```

   **Next Step**: Transition to the **reflection node** to check the query.

---

### 3. **Node 2: Reflection Node - Reflection Prompt**
   - **Node Execution**: The generated SQL query is validated against the schema using the **reflection prompt**. The AI checks for issues with table and column names, SQL syntax, and more.
   - **Input to LLM (Data)**:
     ```python
     {
       "messages": [
         HumanMessage(content="How many sales were made in the last quarter? ..."),
         AIMessage(content="```sql SELECT COUNT(*) FROM sales ...```")
       ]
     }
     ```

   **AI Response (AIMessage)**: The AI provides a reflection on the query’s correctness.
   ```python
   AIMessage(content="The column `sales` does not exist in the schema. Please correct it.")
   ```

   **State**: 
   ```python
   [
     HumanMessage(content="..."), 
     AIMessage(content="```sql SELECT COUNT(*) FROM sales ...```"), 
     AIMessage(content="The column `sales` does not exist...")
   ]
   ```

   **Next Step**: Transition back to the **generation node** for a corrected query (as the condition was met for reflection).

---

### 4. **Conditional Edge: Should Continue**
   - **Condition Logic**: The `should_continue()` function determines whether to proceed with further reflection or terminate the process. 
   - **Condition Check**: 
     - If more than 6 messages are in the state, the process ends (reaches `END`).
     - Otherwise, the state transitions back to the **`generate`** node to allow the AI to correct the query based on feedback.
   - **Data State**:
     ```python
     [
       HumanMessage(content="..."), 
       AIMessage(content="```sql SELECT COUNT(*) FROM sales ...```"), 
       AIMessage(content="The column `sales` does not exist...")
     ]
     ```

   **Next Step**: The conversation moves back to **generation** for another attempt at query creation.

---

### 5. **Loop: Generate -> Reflect (Back and Forth)**
   - **Regenerating Query**: The AI generates a new SQL query incorporating the critique provided in the previous step.
   - **Data at this Stage**:
     - **HumanMessage**: “I’ve received your recommendations. Please proceed with the next step.”
     - **AIMessage**: 
       ```python
       AIMessage(content="```sql SELECT COUNT(*) FROM transactions WHERE date >= '2023-04-01' AND date <= '2023-06-30';```")
       ```

   **State**: 
   ```python
   [
     HumanMessage(content="..."),
     AIMessage(content="```sql SELECT COUNT(*) FROM sales ...```"),
     AIMessage(content="The column `sales` does not exist..."),
     AIMessage(content="```sql SELECT COUNT(*) FROM transactions ...```")
   ]
   ```

   **Next Step**: The AI continues reflecting on the new query until it produces a valid result.

---

### 6. **Final State - Termination (AIMessage with "GOOD BYE")**
   - **Termination Condition**: Once the AI detects that the query is correct, it ends the conversation with the "GOOD BYE" message.
   - **AI Response (Final SQL Query)**:
     ```python
     AIMessage(content="```sql SELECT COUNT(*) FROM transactions WHERE date >= '2023-04-01' AND date <= '2023-06-30';``` GOOD BYE")
     ```

   **State**: 
   ```python
   [
     HumanMessage(content="..."),
     AIMessage(content="```sql SELECT COUNT(*) FROM sales ...```"),
     AIMessage(content="The column `sales` does not exist..."),
     AIMessage(content="```sql SELECT COUNT(*) FROM transactions ...```"),
     AIMessage(content="```sql SELECT COUNT(*) FROM transactions ...``` GOOD BYE")
   ]
   ```

   **Next Step**: The conversation ends, and the final SQL query is extracted from the response.

---

### 7. **Extracting and Formatting Final SQL Query**
   - The SQL query is extracted from the **AIMessage** content using a regex pattern:
     ```python
     match = re.search(r"```sql(.*?)```", event.content, re.DOTALL)
     ```
   - The final SQL query is formatted and returned:
     ```sql
     SELECT COUNT(*)
     FROM transactions
     WHERE date >= '2023-04-01' AND date <= '2023-06-30';
     ```

---

### Summary of Data States and Edges:
1. **Initial State**: A single `HumanMessage` containing the user’s question.
2. **Generation State**: The AI adds an `AIMessage` with the generated SQL query.
3. **Reflection State**: The AI critiques the generated query, adding another `AIMessage` with feedback.
4. **Edge (Should Continue)**: Decides whether to loop back for another query attempt or terminate.
5. **Loop (Generate -> Reflect)**: This loop continues until the AI validates the SQL query correctly.
6. **Termination**: The AI sends a final SQL query with "GOOD BYE", signaling the end.
7. **Final Output**: The final SQL query is extracted and formatted for output.

In each stage, the **BaseMessage** sequence grows with the addition of `HumanMessage` and `AIMessage` objects, facilitating the conversation-driven flow. Each node processes these messages and returns new ones based on the conversation state.
