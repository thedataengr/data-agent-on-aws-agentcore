# Data Agent

Data Agent is a data analytics AI agent built to run on AWS Bedrock AgentCore Runtime. It uses LangGraph, Gemini tool calling, and a PGVector-backed schema-document index to answer natural-language data questions with database evidence and business context.

---

## 🏋️‍♂️ Capabilities

- Lists available PostgreSQL tables.
- Fetches table schemas, row counts, and null counts.
- Generate and runs read-only `SELECT` queries for investigation.
- Searches schema documentation through PGVector RAG.
- Preserves per-session graph state with LangGraph `MemorySaver`.
- Exposes an `/index_docs` HTTP route to build or rebuild the schema-document vector index by reading doc from S3.

The agent is intended to stay read-only for analytical workflows. The SQL tool rejects non-`SELECT` statements.

---

## 🛠️ Tech Stack
* **Language:** Python 3.14+
* **Database:** PostgreSQL
* **Vector Store:** PGVector
* **ORM / SQL Layer:** SQLAlchemy
* **LLM:** Gemini
* **Agent Framework:** LangGraph
* **Agent Hosting Platform:** AWS Bedrock AgentCore

---

## Architecture

![Data Agent Architecture](docs/architecture.svg)

---

## 📂 Project Structure

```text
data_agent/
├── main.py                  # Bedrock AgentCore app, invoke handler, /index_docs route
├── config.py                # Environment and AWS Secrets Manager configuration
├── invoke_agent.py          # Interactive deployed-runtime invoker
├── graphs/
│   └── dq_agent_graph.py    # LangGraph agent/tool loop
├── src/
│   ├── database.py          # SQLAlchemy PostgreSQL connection and query execution
│   ├── db_inspector.py      # Table/schema/count inspection helpers
│   ├── lc_tools.py          # LangChain tools exposed to Gemini
│   ├── prompts.py           # System prompt
│   └── vector_store.py      # PGVector store and schema-doc indexing
├── docs/
│   ├── architecture.svg     # Architecture diagram
│   └── schema_docs.md       # Example schema documentation
├── scripts/
│   └── setup_db.sql         # Sample PostgreSQL tables and rows
├── .env.example
├── pyproject.toml
└── uv.lock
```

---

## 📋 Prerequisites

- **Python 3.14** (AgentCore `PYTHON_3_14` runtime).
- **uv** for dependency installation.
- **AWS account** with credentials configured locally for development.
- **PostgreSQL** database for analytics queries (read access).
- **PGVector** support for schema-document embeddings 
  - Use a separate PostgreSQL database/schema with write access (can be changed to read access after doc indexing).
- Access to **AWS Secrets Manager** to store: 
  - PostgreSQL username and password.
  - Gemini API key and model name.
- **S3 bucket** for schema documentation indexing.
- **Node.js 20+** installed. The AgentCore CLI is distributed as an npm package.
- **AWS CDK** installed. The CLI uses the AWS CDK to deploy resources.

---

## ⚙️ Setup

1. **Clone the repository**
   ```bash
   git clone https://github.com/thedataengr/data-agent-on-aws-agentcore.git
   cd data-agent-on-aws-agentcore
   ```

2. **Create and activate a virtual environment**
   ```bash
   python -m venv .venv
   ```

   Windows:
   ```bash
   .venv\Scripts\activate
   ```

   macOS / Linux:
   ```bash
   source .venv/bin/activate
   ```

3. **Install dependencies**
   ```bash
   uv sync
   ```

4. **Configure environment variables**

   Create `.env` from `.env.example`:
   ```bash
   cp .env.example .env
   ```

   Fill in:
   ```bash
   DB_HOST=...
   DB_PORT=5432
   DB_NAME=...
   DB_SCHEMA=public
   DB_SECRET_NAME=...
   
   VS_HOST=...
   VS_PORT=5432
   VS_NAME=...
   VS_SCHEMA=public
   VS_SECRET_NAME=...
   VECTOR_DIMENSION=3072
   VECTOR_STORE_TYPE=pg_vector
   
   AWS_REGION=us-east-1
   LLM_SECRET_NAME=...
   ```

   `DB_SECRET_NAME` and `VS_SECRET_NAME` must point to Secrets Manager JSON values with:
   ```json
   {
     "username": "postgres_user",
     "password": "postgres_password"
   }
   ```

   `LLM_SECRET_NAME` must point to a Secrets Manager JSON value with:
   ```json
   {
     "model": "gemini-model-name",
     "api_key": "gemini-api-key"
   }
   ```

The runtime IAM role, or your local AWS credentials during local development, must have access to read the above secrets.

5. **Setup Database**

   Setup a sample database using provided script or use your own database.
   
   To create the sample tables and data:
   ```bash
   psql "postgresql://USER:PASSWORD@HOST:PORT/DB_NAME" -f scripts/setup_db.sql
   ```
   
   The sample schema includes `orders`, `order_items`, `customers`, and `products`, matching `docs/schema_docs.md`.

---

## 🧩 AgentCore Setup
   Install AWS AgentCore CLI.  
   ```bash
   npm install -g @aws/agentcore
   ```
   Verify the installation:
   ```bash
   agentcore --help
   ```
   Create a new AgentCore project
   ```bash
   agentcore create
   ```
   Copy this repo to the code location mentioned in the agentcore.json file. Make sure Entrypoint is specified as `main.py` in the agentcore.json file  

---

## 🏃 Run Locally

   From the AgentCore project root, validate the project:
   
   ```bash
   agentcore validate
   ```
   
   Run the AgentCore app locally:
   
   ```bash
   agentcore dev
   ```
   
   Invoke the local runtime with a JSON payload:
   
   ```bash
   agentcore invoke --payload '{"prompt":"How many orders are pending?","session_id":"local-demo"}'
   ```
---

## 🪂 Deploy

   From the AgentCore project root:
   
   ```bash
   agentcore deploy
   agentcore status
   ```
   
   After deployment, invoke it with the AgentCore CLI:
   ```bash
   agentcore invoke --payload '{"prompt":"What is the total revenue by month?","session_id":"demo"}'
   ```
   
   You can also use `invoke_agent.py` for an interactive loop, but update `AGENTCORE_RUNTIME_ARN` in the .env file to the ARN returned by your deployment before running:
   
   ```bash
   python invoke_agent.py
   ```
---

## Schema-Doc Indexing

   The `/index_docs` route reads a schema-doc markdown file from S3 and stores one record per `## Table:` section in vector-store.
   
   Upload a docs file such as `docs/schema_docs.md` to S3, then call the route while the runtime is running:
   
   ```bash
   curl -X POST http://localhost:8080/index_docs \
     -H "Content-Type: application/json" \
     -d '{
       "doc_type": "schema_docs",
       "s3_bucket": "your-bucket",
       "doc_file_path": "path/to/schema_docs.md"
     }'
   ```
   If you are doing indexing after deployment to AgentCore, use the appropriate agentcore URL. 
   The runtime IAM role, or your local AWS credentials during local development, must have `s3:GetObject` access to that object.

---

## Example Prompts

- `What is the total revenue by month?`
- `Who are the top 5 customers by spend?`
- `Why does the orders table have null customer IDs?`
- `What are the known issues in products?`
- `How many orders are pending?`

---

## Notes

- `main.py` builds the graph at import/startup time, so database, Secrets Manager, and Gemini configuration must be valid before the runtime becomes usable.
- IAM Role assigned to the agent should have access to Secrets Manager to read PostgreSQL and Gemini related secrets.
- The vector store is optional at startup. If PGVector setup fails, the agent still runs without schema-document search.
- The SQL query tool blocks access to common system catalog names and only permits queries whose text starts with `SELECT`.
