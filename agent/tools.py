"""LangChain tools for the Icebreaker Bomb Practical Assistant Agent."""

import requests
from langchain_core.tools import tool

from agent.storage import add_question, delete_question, list_questions

DESTRUCTIVE_TOOLS = {"delete_icebreaker_question"}


@tool
def add_icebreaker_question(category: str, question: str) -> str:
  """Adds a new icebreaker question to the Icebreaker Bomb game database.

  Args:
      category: Category label such as fun, deep, party, or work.
      question: The icebreaker question text to store.
  """
  q = add_question(category.strip(), question.strip())
  return f"Added question #{q['id']} [{q['category']}]: {q['text']}"


@tool
def list_icebreaker_questions(category: str = "") -> str:
  """Lists all icebreaker questions, optionally filtered by category.

  Args:
      category: Optional category filter. Leave empty to list all questions.
  """
  cat = category.strip() or None
  questions = list_questions(cat)
  if not questions:
    return "No questions found."
  lines = [f"#{q['id']} [{q['category']}] {q['text']}" for q in questions]
  return "\n".join(lines)


@tool
def delete_icebreaker_question(question_id: int) -> str:
  """Deletes an icebreaker question by ID. This is a destructive action.

  Args:
      question_id: Numeric ID of the question to remove permanently.
  """
  removed = delete_question(question_id)
  if removed is None:
    return f"No question found with ID {question_id}."
  return f"Deleted question #{removed['id']}: {removed['text']}"


@tool
def get_weather(city: str) -> str:
  """Fetches current weather for a city using the free Open-Meteo API.

  Args:
      city: City name, e.g. Tbilisi or London.
  """
  geo = requests.get(
    "https://geocoding-api.open-meteo.com/v1/search",
    params={"name": city, "count": 1},
    timeout=10,
  )
  geo.raise_for_status()
  results = geo.json().get("results")
  if not results:
    return f"Could not find city: {city}"

  lat, lon, name, country = (
    results[0]["latitude"],
    results[0]["longitude"],
    results[0]["name"],
    results[0].get("country", ""),
  )
  weather = requests.get(
    "https://api.open-meteo.com/v1/forecast",
    params={
      "latitude": lat,
      "longitude": lon,
      "current": "temperature_2m,weather_code,wind_speed_10m",
    },
    timeout=10,
  )
  weather.raise_for_status()
  current = weather.json()["current"]
  temp = current["temperature_2m"]
  wind = current["wind_speed_10m"]
  return f"Weather in {name}, {country}: {temp}°C, wind {wind} km/h (code {current['weather_code']})"


@tool
def get_random_activity(participants: int = 1) -> str:
  """Suggests a random group activity from the free Bored API.

  Args:
      participants: Number of people joining the activity.
  """
  resp = requests.get(
    "https://bored.api.lewagon.com/api/activity",
    params={"participants": max(1, participants)},
    timeout=10,
  )
  resp.raise_for_status()
  data = resp.json()
  return (
    f"Activity: {data.get('activity', 'N/A')}\n"
    f"Type: {data.get('type', 'N/A')}\n"
    f"Participants: {data.get('participants', participants)}\n"
    f"Price: {data.get('price', 0)} | Accessibility: {data.get('accessibility', 0)}"
  )


@tool
def search_topic(query: str) -> str:
  """Searches Wikipedia for a short summary about a topic (free API).

  Args:
      query: Topic or keyword to look up.
  """
  from langchain_community.tools import WikipediaQueryRun
  from langchain_community.utilities import WikipediaAPIWrapper

  wiki = WikipediaQueryRun(api_wrapper=WikipediaAPIWrapper(top_k_results=1, doc_content_chars_max=500))
  return wiki.run(query)


ALL_TOOLS = [
  add_icebreaker_question,
  list_icebreaker_questions,
  delete_icebreaker_question,
  get_weather,
  get_random_activity,
  search_topic,
]
