"""Answer one test question with a fresh-context agent"""

import os
from pathlib import Path

from dotenv import load_dotenv
from langfuse.langchain import CallbackHandler

REPO = Path(__file__).resolve().parents[1]
os.environ["CHROMA_DIR"] = str(REPO / "active_learning/data/chroma")
load_dotenv(REPO / ".env")

from langchain.agents import create_agent
from langchain.chat_models import init_chat_model
from langchain.tools import tool

from active_learning.cells import read_location
from src.constants import MODEL_NAME, REASONING
from src.memory.semantic_search import search
from Answer_assess.src.assess import Assessor

SYSTEM = """You are an expert in harmonizing agricultural field-trial data to the ICASA standard.
Answer the question as the domain expert would. Use the source cells and the lessons.
Use the search tool if you need processing rules.
Reply with a clear decision first, then a short rationale (2-4 sentences)."""

model = init_chat_model(MODEL_NAME, reasoning=REASONING, use_responses_api=True, temperature=0)
assessor = Assessor()


@tool
def search_playbook(query: str) -> str:
    """Search the processing playbook. Returns the 5 most relevant rules."""
    hits = search("playbook", query)
    return "\n\n".join(f"{h['metadata']['title']}\n{h['metadata']['guidance']}" for h in hits)


agent = create_agent(model, tools=[search_playbook], system_prompt=SYSTEM)


def answer(item, lessons):
    prompt = (f"Lessons:\n{chr(10).join(lessons) or '(none yet)'}\n\n"
              f"Question:\n{item['question']}\n\n"
              f"Location:\n{item['location']}\n\n"
              f"Source cells:\n{read_location(item['location'])}")
    result = agent.invoke({"messages": [{"role": "user", "content": prompt}]},
                      config={"callbacks": [CallbackHandler()]})
    return result["messages"][-1].text


def score(item, lessons):
    ai_answer = answer(item, lessons)
    result = assessor.assess(question=item["question"], ai_answer=ai_answer,
                             human_answer=item["human_answer"])
    return {"ID": item["ID"], "ai_answer": ai_answer, **result}