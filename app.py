"""Streamlit chat UI for the Icebreaker Bomb Practical Assistant Agent."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

import streamlit as st
from dotenv import load_dotenv
from langgraph.types import Command

from agent.graph import build_graph

load_dotenv()

st.set_page_config(page_title="Icebreaker Bomb Assistant", page_icon="🧊", layout="centered")
st.title("🧊 Icebreaker Bomb Assistant")
st.caption("Manage icebreaker questions, get activity ideas, weather, and Wikipedia facts.")

if "graph" not in st.session_state:
  st.session_state.graph = build_graph()
if "thread_id" not in st.session_state:
  st.session_state.thread_id = "streamlit-session"
if "messages" not in st.session_state:
  st.session_state.messages = []
if "pending_interrupt" not in st.session_state:
  st.session_state.pending_interrupt = None

for msg in st.session_state.messages:
  with st.chat_message(msg["role"]):
    st.markdown(msg["content"])

if st.session_state.pending_interrupt:
  st.warning(st.session_state.pending_interrupt)
  col1, col2 = st.columns(2)
  with col1:
    if st.button("Yes, approve", type="primary"):
      config = {"configurable": {"thread_id": st.session_state.thread_id}}
      result = st.session_state.graph.invoke(
        Command(resume={"approved": True}),
        config,
      )
      st.session_state.pending_interrupt = None
      if result.get("__interrupt__"):
        st.session_state.pending_interrupt = str(result["__interrupt__"])
      else:
        reply = result["messages"][-1].content
        st.session_state.messages.append({"role": "assistant", "content": reply})
      st.rerun()
  with col2:
    if st.button("No, cancel"):
      config = {"configurable": {"thread_id": st.session_state.thread_id}}
      result = st.session_state.graph.invoke(
        Command(resume={"approved": False}),
        config,
      )
      st.session_state.pending_interrupt = None
      reply = result["messages"][-1].content
      st.session_state.messages.append({"role": "assistant", "content": reply})
      st.rerun()

prompt = st.chat_input("Ask about questions, activities, weather...")
if prompt:
  st.session_state.messages.append({"role": "user", "content": prompt})
  config = {"configurable": {"thread_id": st.session_state.thread_id}}

  try:
    result = st.session_state.graph.invoke({"messages": [("user", prompt)]}, config)
  except Exception as exc:
    st.error(str(exc))
    st.stop()

  if result.get("__interrupt__"):
    payload = result["__interrupt__"][0]
    value = payload.value if hasattr(payload, "value") else payload
    if isinstance(value, dict):
      st.session_state.pending_interrupt = value.get("message", str(value))
    else:
      st.session_state.pending_interrupt = str(value)
  else:
    reply = result["messages"][-1].content
    st.session_state.messages.append({"role": "assistant", "content": reply})

  st.rerun()
