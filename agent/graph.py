"""LangGraph state and agent graph for Icebreaker Bomb assistant."""

import os
import sqlite3
from typing import Annotated, Literal

from dotenv import load_dotenv
from langchain_core.messages import AIMessage, HumanMessage, SystemMessage, ToolMessage
from langchain_openai import ChatOpenAI
from langgraph.checkpoint.sqlite import SqliteSaver
from langgraph.graph import END, START, StateGraph
from langgraph.graph.message import add_messages
from langgraph.prebuilt import ToolNode
from langgraph.types import Command, interrupt
from typing_extensions import TypedDict

from agent.tools import ALL_TOOLS, DESTRUCTIVE_TOOLS

load_dotenv()

SYSTEM_PROMPT = """You are the Icebreaker Bomb Practical Assistant Agent.
You help manage icebreaker questions for a party game app, suggest activities,
look up facts, and check weather for event planning.

Rules:
- Use tools when needed instead of guessing.
- For delete_icebreaker_question: the system will ask the human for approval first.
  Do not claim a question was deleted until the tool actually runs.
- Be friendly, concise, and helpful.
"""


class AgentState(TypedDict):
  messages: Annotated[list, add_messages]


def _get_llm():
  provider = os.getenv("LLM_PROVIDER", "groq").lower()

  if provider == "deepseek":
    return ChatOpenAI(
      model="deepseek-chat",
      api_key=os.getenv("DEEPSEEK_API_KEY", ""),
      base_url="https://api.deepseek.com",
      temperature=0.3,
    )

  if provider == "gemini":
    from langchain_google_genai import ChatGoogleGenerativeAI

    return ChatGoogleGenerativeAI(
      model=os.getenv("GEMINI_MODEL", "gemini-2.0-flash"),
      google_api_key=os.getenv("GOOGLE_API_KEY", ""),
      temperature=0.3,
    )

  if provider == "groq":
    from langchain_groq import ChatGroq

    return ChatGroq(
      model=os.getenv("GROQ_MODEL", "llama-3.3-70b-versatile"),
      api_key=os.getenv("GROQ_API_KEY", ""),
      temperature=0.3,
    )

  if provider == "ollama":
    return ChatOpenAI(
      model=os.getenv("OLLAMA_MODEL", "llama3.1"),
      api_key="ollama",
      base_url=os.getenv("OLLAMA_BASE_URL", "http://localhost:11434/v1"),
      temperature=0.3,
    )

  raise ValueError(f"Unknown LLM_PROVIDER: {provider}. Use groq, gemini, deepseek, or ollama.")


def _uses_groq_tool_workaround() -> bool:
  return os.getenv("LLM_PROVIDER", "groq").lower() == "groq"


def _prepare_messages(messages: list) -> list:
  """Groq often fails tool calls when a system message or long prefix is present."""
  messages = list(messages)

  if _uses_groq_tool_workaround():
    # Keep conversation history only; tool docstrings carry enough guidance for Groq.
    return [m for m in messages if not isinstance(m, SystemMessage)]

  if not messages or not isinstance(messages[0], SystemMessage):
    return [SystemMessage(content=SYSTEM_PROMPT), *messages]
  return messages


def _bind_tools():
  llm = _get_llm()
  if _uses_groq_tool_workaround():
    return llm.bind_tools(ALL_TOOLS, parallel_tool_calls=False)
  return llm.bind_tools(ALL_TOOLS)


def agent_node(state: AgentState) -> dict:
  messages = _prepare_messages(state["messages"])
  response = _bind_tools().invoke(messages)
  return {"messages": [response]}


def _pending_destructive_tool(state: AgentState) -> bool:
  last = state["messages"][-1]
  if not isinstance(last, AIMessage) or not last.tool_calls:
    return False
  return any(tc["name"] in DESTRUCTIVE_TOOLS for tc in last.tool_calls)


def approval_node(state: AgentState) -> Command[Literal["tools", "agent"]]:
  last = state["messages"][-1]
  tool_call = next(tc for tc in last.tool_calls if tc["name"] in DESTRUCTIVE_TOOLS)
  args = tool_call["args"]
  qid = args.get("question_id", "?")

  decision = interrupt(
    {
      "action": "delete_icebreaker_question",
      "question_id": qid,
      "message": (
        f"⚠️ Destructive action requested: delete question #{qid}.\n"
        "Reply with approval payload: {'approved': true} or {'approved': false}"
      ),
    }
  )

  approved = False
  if isinstance(decision, dict):
    approved = bool(decision.get("approved"))
  elif isinstance(decision, str):
    approved = decision.strip().lower() in {"yes", "y", "true", "approve", "approved"}

  if approved:
    return Command(goto="tools")

  cancel = ToolMessage(
    content="Action cancelled by user. Question was NOT deleted.",
    tool_call_id=tool_call["id"],
  )
  return Command(goto="agent", update={"messages": [cancel]})


def route_after_agent(state: AgentState) -> Literal["approval", "tools", "end"]:
  last = state["messages"][-1]
  if not isinstance(last, AIMessage) or not last.tool_calls:
    return "end"
  if _pending_destructive_tool(state):
    return "approval"
  return "tools"


def build_graph(db_path: str = "checkpoints.sqlite"):
  tool_node = ToolNode(ALL_TOOLS)
  builder = StateGraph(AgentState)
  builder.add_node("agent", agent_node)
  builder.add_node("approval", approval_node)
  builder.add_node("tools", tool_node)
  builder.add_edge(START, "agent")
  builder.add_conditional_edges("agent", route_after_agent, {
    "approval": "approval",
    "tools": "tools",
    "end": END,
  })
  builder.add_edge("tools", "agent")

  conn = sqlite3.connect(db_path, check_same_thread=False)
  checkpointer = SqliteSaver(conn)
  return builder.compile(checkpointer=checkpointer)


def get_mermaid_png(graph=None, output_path: str = "agent_graph.png") -> bytes:
  g = graph or build_graph()
  png = g.get_graph().draw_mermaid_png()
  with open(output_path, "wb") as f:
    f.write(png)
  return png


def invoke_agent(graph, user_input: str, thread_id: str = "default"):
  config = {"configurable": {"thread_id": thread_id}}
  return graph.invoke({"messages": [("user", user_input)]}, config)


def resume_agent(graph, decision: dict | str, thread_id: str = "default"):
  config = {"configurable": {"thread_id": thread_id}}
  payload = decision if isinstance(decision, dict) else {"approved": decision}
  return graph.invoke(Command(resume=payload), config)
