"""CLI for the Icebreaker Bomb Practical Assistant Agent."""

import sys
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent))

from dotenv import load_dotenv
from langgraph.types import Command

from agent.graph import build_graph

load_dotenv()


def main():
  print("Icebreaker Bomb Assistant (CLI)")
  print("Type 'quit' or 'exit' to leave.\n")

  graph = build_graph()
  thread_id = "cli-session"

  while True:
    try:
      user_input = input("You: ").strip()
    except (EOFError, KeyboardInterrupt):
      print("\nGoodbye!")
      break

    if not user_input:
      continue
    if user_input.lower() in {"quit", "exit"}:
      print("Goodbye!")
      break

    config = {"configurable": {"thread_id": thread_id}}

    try:
      result = graph.invoke({"messages": [("user", user_input)]}, config)
    except Exception as exc:
      print(f"Error: {exc}")
      continue

    while True:
      if result.get("__interrupt__"):
        for item in result["__interrupt__"]:
          payload = item.value if hasattr(item, "value") else item
          if isinstance(payload, dict):
            print(f"\nAssistant: {payload.get('message', payload)}")
          else:
            print(f"\nAssistant: {payload}")

        answer = input("Approve destructive action? (yes/no): ").strip().lower()
        approved = answer in {"yes", "y", "true"}
        result = graph.invoke(Command(resume={"approved": approved}), config)
        continue

      last = result["messages"][-1]
      if hasattr(last, "content") and last.content:
        print(f"\nAssistant: {last.content}\n")
      break


if __name__ == "__main__":
  main()
