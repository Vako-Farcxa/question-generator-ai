# Icebreaker Bomb Practical Assistant Agent

## Project Title & Description

**Icebreaker Bomb Practical Assistant Agent**

This agent powers the Icebreaker Bomb party game by managing icebreaker questions (add, list, delete with human approval), suggesting random group activities via the Bored API, fetching live weather from Open-Meteo for event planning, and looking up topic summaries on Wikipedia. It uses LangGraph with SQLite-backed memory for multi-turn conversations and Groq or Gemini as the LLM (free tier).

## Setup Instructions

```bash
pip install -r requirements.txt
```

Copy the environment template and add your API key:

```bash
copy .env.example .env
```

```
LLM_PROVIDER="groq"
GROQ_API_KEY=""
```

**Recommended:** [Groq](https://console.groq.com) — free tier.

**Groq `tool_use_failed` fix:** The agent automatically skips the system prompt for Groq (Groq breaks when system + many tools are combined). Restart Jupyter kernel after updating code.

Alternatives:
- **Gemini** — `LLM_PROVIDER=gemini` + `GOOGLE_API_KEY` from [Google AI Studio](https://aistudio.google.com/apikey) (most reliable tool calling)
- **DeepSeek** — requires topped-up balance (402 = insufficient credits)
- **Ollama** — local, no key (`ollama serve`)

## Run

**Jupyter Notebook (tests & evaluation):**

```bash
jupyter notebook icebreaker_agent.ipynb
```

**Streamlit UI:**

```bash
streamlit run app.py
```

**CLI:**

```bash
python main.py
```

## Tools

| Tool | Description |
|------|-------------|
| `add_icebreaker_question` | Adds a new question to the game database |
| `list_icebreaker_questions` | Lists questions, optionally by category |
| `delete_icebreaker_question` | Deletes a question (requires approval) |
| `get_weather` | Current weather via Open-Meteo |
| `get_random_activity` | Random activity via Bored API |
| `search_topic` | Wikipedia summary lookup |

## Architecture

- **State:** `AgentState` with `messages` (LangGraph `add_messages` reducer)
- **Graph:** `agent` → (`approval` if destructive | `tools` | `END`) → `agent`
- **Memory:** SQLite checkpointer (`checkpoints.sqlite`)
- **Approval:** `interrupt()` before destructive deletes

## External APIs

1. Open-Meteo (weather + geocoding) — no key
2. Bored API (activities) — no key
3. Wikipedia — no key
4. DeepSeek (LLM) — optional; Groq free tier recommended instead

## License

MIT — course final project submission.
