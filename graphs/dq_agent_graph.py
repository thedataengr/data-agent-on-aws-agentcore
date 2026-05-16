from langchain_core.messages import SystemMessage
from langchain_google_genai import ChatGoogleGenerativeAI
from langgraph.checkpoint.memory import MemorySaver
from langgraph.graph import END, MessagesState, StateGraph
from langgraph.prebuilt import ToolNode

from src.lc_tools import build_lc_tools
from src.prompts import DQ_AGENT_TOOL_PROMPT

def build_dq_agent(inspector, db, llm_conf, ai_model=None, vector_store=None, checkpointer=None) -> tuple:
    """Build the compiled agent graph and its tool set."""
    tools = build_lc_tools(inspector, db, vector_store)

    llm = ChatGoogleGenerativeAI(
        model=ai_model or llm_conf["model"],
        temperature=0,
        google_api_key=llm_conf["api_key"],
    )
    llm_with_tools = llm.bind_tools(tools)

    def agent_node(state: MessagesState) -> dict:
        messages = [SystemMessage(content=DQ_AGENT_TOOL_PROMPT)] + state["messages"]
        response = llm_with_tools.invoke(messages)
        return {"messages": [response]}

    def route_tools(state: MessagesState):
        last_message = state["messages"][-1]
        if hasattr(last_message, "tool_calls") and last_message.tool_calls:
            return "tools"
        return END

    workflow = StateGraph(MessagesState)
    workflow.add_node("agent", agent_node)
    workflow.add_node("tools", ToolNode(tools, handle_tool_errors=True))

    workflow.set_entry_point("agent")
    workflow.add_conditional_edges(
        "agent",
        route_tools,
        {
            "tools": "tools",
            END: END,
        },
    )
    workflow.add_edge("tools", "agent")

    graph = workflow.compile(checkpointer=checkpointer or MemorySaver())
    return graph, tools
