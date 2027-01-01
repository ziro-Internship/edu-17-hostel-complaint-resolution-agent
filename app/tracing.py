"""Optional Langfuse tracing helper for LangGraph runs.

Automatically activates when LANGFUSE_PUBLIC_KEY and LANGFUSE_SECRET_KEY
are configured in the environment. Safely returns an empty config when
keys are absent so local runs and CI tests continue without interruption.
"""
import os
from typing import Any


def get_langfuse_config(
    thread_id: str,
    trace_name: str = "hostel-complaint-agent",
    metadata: dict[str, Any] | None = None,
) -> dict[str, Any]:
    """Return a LangGraph runnable config with Langfuse callbacks if configured."""
    config: dict[str, Any] = {
        "configurable": {"thread_id": thread_id},
        "run_name": trace_name,
    }
    if metadata:
        config["metadata"] = metadata

    public_key = os.getenv("LANGFUSE_PUBLIC_KEY")
    secret_key = os.getenv("LANGFUSE_SECRET_KEY")
    if not (public_key and secret_key):
        return config

    try:
        from langfuse.langchain import CallbackHandler

        handler = CallbackHandler()
        config["callbacks"] = [handler]
    except Exception:
        # Keep tracing non-blocking if Langfuse is not installed or misconfigured.
        pass

    return config