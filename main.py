from langchain_core.messages import HumanMessage
from bedrock_agentcore.runtime import BedrockAgentCoreApp
from starlette.responses import JSONResponse
import asyncio

from graphs.dq_agent_graph import build_dq_agent
from src.database import Database
from src.db_inspector import DBInspector
from src.vector_store import get_vector_store, index_schema_docs
from config import Config

app = BedrockAgentCoreApp()
log = app.logger

def extract_message_text(message) -> str | None:
    """Return text content from a LangChain message."""
    content = getattr(message, "content", None)
    if isinstance(content, str):
        return content or None

    if isinstance(content, list):
        parts = []
        for item in content:
            if isinstance(item, str) and item:
                parts.append(item)
            elif isinstance(item, dict):
                text = item.get("text")
                if text:
                    parts.append(text)
            else:
                text = getattr(item, "text", None)
                if text:
                    parts.append(text)
        joined = "\n".join(parts).strip()
        return joined or None

    return None


def create_agent():
    log.info("Starting...")
    config = Config()
    log.info("read config")
    db = Database(config.db_conf)
    if not db.test_connection():
        raise Exception("DB connection failed")

    inspector = DBInspector(db)
    try:
        vector_store = get_vector_store(config.vs_conf, config.llm_conf,"schema_docs")
    except Exception as e:
        vector_store = None
        log.info(f"Vector Store could not be created: {e}")

    graph, _ = build_dq_agent(
        inspector,
        db,
        config.llm_conf,
        vector_store=vector_store
    )
    log.info("Agent ready")

    return graph

try:
    graph = create_agent()
except Exception as e:
    log.error(f"Critical Failure during agent initialization: {e}")
    # failing here prevents a broken agent from going live on AgentCore
    raise

async def run_agent(user_input: str, session_id: str = "default-session"):
    responses = []
    config = {"configurable": {"thread_id": session_id}}

    async for chunk in graph.astream(
        {"messages": [HumanMessage(content=user_input)]},
        config=config,
        stream_mode="values",
    ):
        messages = chunk.get("messages", [])
        if messages:
            last_message = messages[-1]
            if getattr(last_message, "type", None) == "ai":
                responses.append(last_message)

    if not responses:
        return "No response"

    final_response = extract_message_text(responses[-1])

    return final_response if final_response else "No response"


@app.entrypoint
async def invoke(payload, context):
    try:
        log.info("Invoking Agent...")

        user_input = payload.get("prompt", "")
        session_id = payload.get("session_id", "default-session")

        log.info(f"Session: {session_id}")

        if not user_input.strip():
            log.error("Error: Prompt cannot be empty")
            return {"error": "Prompt cannot be empty"}

        response = await run_agent(user_input, session_id)
        log.info("Agent response received")

        return {"response": response}

    except Exception as e:
        log.error(f"Error: {str(e)}")
        return {"error": str(e)}

def build_index_docs(s3_bucket: str, doc_file_path: str) -> int:
    """Run schema documentation indexing"""

    config = Config()
    vs = get_vector_store(config.vs_conf, config.llm_conf, "schema_docs")
    return index_schema_docs(vs, s3_bucket, doc_file_path.strip("/"))

async def index_docs_handler(request):
    """
    The handler function for /index_docs route which can be used to send a request
    to build or rebuild a document index (vectorization of the documents).
    Payload: {
        "doc_type": "schema_docs",
        "s3_bucket": "name of the s3 bucket where document files are stored",
        "doc_file_path": "location of the file that is to be indexed",
        }
    Note: AWS IAM role that runs the agent should have read access to the provided s3 bucket.
    """

    log.info(f"Build index request received...")
    try:
        data = await request.json()
        log.info(f"Request parameters: doc_type - {data['doc_type']}, "
                 f"s3_bucket - {data['s3_bucket']}, doc_file_path - {data['doc_file_path']}")

        if data['doc_type'] == "schema_docs":
            item_count = await asyncio.to_thread(build_index_docs, data["s3_bucket"], data["doc_file_path"])

            log.info(f"request processed...{item_count} items added/updated")
            return JSONResponse({"status": f"{item_count} items added/updated"})
        else:
            log.error(f"Invalid doc type: {data['doc_type']}")
            return JSONResponse({"error": f"{data['doc_type']} is invalid doc_type. doc_type must be 'schema_docs'"})
    except KeyError as e:
        log.error(f"Error: missing parameter: {str(e)}")
        return JSONResponse({"error": f"missing parameter: {str(e)}" })
    except Exception as e:
        log.error(f"Error: {str(e)}")
        return JSONResponse({"error": str(e)})


app.add_route("/index_docs", index_docs_handler, methods=["POST"])


if __name__ == "__main__":
    app.run()

