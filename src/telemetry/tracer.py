import os
import time
import logging
from functools import wraps
from typing import Callable, Any
from langsmith import trace

logger = logging.getLogger("SentinelTelemetry")


def setup_telemetry():
    """Configures LangSmith environment variables for automated tracing."""
    if os.getenv("LANGCHAIN_TRACING_V2") == "true":
        logger.info("LangSmith tracing enabled for Sentinel Platform.")


def trace_mcp_tool(tool_name: str) -> Callable:
    """
    Decorator that instruments MCP tools with LangSmith tracing
    and logs execution latency.
    """

    def decorator(func: Callable) -> Callable:
        @wraps(func)
        def wrapper(*args, **kwargs) -> Any:
            setup_telemetry()
            start_time = time.perf_counter()

            # Wrap tool execution in a LangSmith run context
            with trace(name=f"MCP_Tool_{tool_name}", run_type="tool", inputs={"args": args, "kwargs": kwargs}) as run:
                try:
                    result = func(*args, **kwargs)
                    duration_ms = (time.perf_counter() - start_time) * 1000
                    logger.info(f"Tool [{tool_name}] executed in {duration_ms:.2f}ms")

                    if run:
                        run.end(outputs={"result": str(result)})
                    return result

                except Exception as e:
                    duration_ms = (time.perf_counter() - start_time) * 1000
                    logger.error(f"Tool [{tool_name}] failed after {duration_ms:.2f}ms: {e}")
                    if run:
                        run.end(error=str(e))
                    raise e

        return wrapper

    return decorator