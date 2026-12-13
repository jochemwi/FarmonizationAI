"""Answer one test question with a fresh-context agent, and score it with the Assessor."""

import os

from dotenv import load_dotenv

from active_learning.constants import MAX_RETRIES, PROCESSING_PLAYBOOK_INDEX, REPO, TIMEOUT_S

os.environ["CHROMA_DIR"] = str(PROCESSING_PLAYBOOK_INDEX)  # must be set before src.memory is imported
load_dotenv(REPO / ".env")

from langchain.agents import create_agent
from langchain.chat_models import init_chat_model
from langchain.tools import tool
from langfuse.langchain import CallbackHandler

from active_learning.cells import read_location
from active_learning.prompts import ANSWER
from Answer_assess.src.assess import Assessor
from src.constants import MODEL_NAME, REASONING
from src.memory.semantic_search import search

model = init_chat_model(MODEL_NAME, reasoning=REASONING, use_responses_api=True, temperature=0,
                        timeout=TIMEOUT_S, max_retries=MAX_RETRIES)
assessor = Assessor()


@tool
def search_playbook(query: str) -> str:
    """Search the processing playbook. Returns the 5 most relevant rules."""
    hits = search("playbook", query)
    return "\n\n".join(f"{h['metadata']['title']}\n{h['metadata']['guidance']}" for h in hits)


agent = create_agent(model, tools=[search_playbook], system_prompt=ANSWER)


def answer(item, lessons):
    """The agent's answer to one test question, given the lessons learned so far."""
    lesson_text = "\n\n".join(lessons) or "(none yet)"
    prompt = (f"Lessons:\n{lesson_text}\n\n"
              f"Question:\n{item['question']}\n\n"
              f"Location:\n{item['location']}\n\n"
              f"Source cells:\n{read_location(item['location'])}")
    result = agent.invoke({"messages": [{"role": "user", "content": prompt}]},
                          config={"callbacks": [CallbackHandler()]})
    return result["messages"][-1].text


def score(item, lessons):
    """Answer one test question and let the Assessor judge it against the human answer."""
    ai_answer = answer(item, lessons)
    result = assessor.assess(question=item["question"], ai_answer=ai_answer,
                             human_answer=item["human_answer"])
    return {"ID": item["ID"], "ai_answer": ai_answer, **result}


# Load the embedding model once, before run.py starts answering in parallel threads.
search("playbook", "warm up")