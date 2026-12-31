import os
from typing import Any

from langchain_core.messages import HumanMessage, SystemMessage
from langchain_openai import ChatOpenAI

from app.prompts import SYSTEM_PROMPT, ComplaintClassification
from app.tools import TOOLS


def get_llm(model: str = "gpt-4o-mini", temperature: float = 0.0) -> ChatOpenAI:
    """Initialize the chat model from environment variables."""
    api_key = os.getenv("OPENAI_API_KEY")
    return ChatOpenAI(model=model, temperature=temperature, api_key=api_key)


def get_llm_with_tools(model: str = "gpt-4o-mini") -> Any:
    """Return the LLM bound to all registered hostel agent tools."""
    return get_llm(model=model).bind_tools(TOOLS)


def classify_with_structured_output(
    raw_message: str, model: str = "gpt-4o-mini"
) -> ComplaintClassification:
    """Classify a student complaint into a validated Pydantic schema."""
    llm = get_llm(model=model).with_structured_output(ComplaintClassification)
    messages = [
        SystemMessage(content=SYSTEM_PROMPT),
        HumanMessage(content=f"Classify this hostel complaint:\n\n{raw_message}"),
    ]
    return llm.invoke(messages)


def run_tool_call_demo(user_message: str, model: str = "gpt-4o-mini") -> Any:
    """Send a message to the tool-bound LLM and return its tool-calling response."""
    llm_with_tools = get_llm_with_tools(model=model)
    messages = [
        SystemMessage(content=SYSTEM_PROMPT),
        HumanMessage(content=user_message),
    ]
    return llm_with_tools.invoke(messages)