"""
Detection Agent
Checks all services via MCP tools and flags unhealthy ones.
"""
import json
import os
import sys
import time
import dotenv
from google.adk import Agent
from google.adk.runners import InMemoryRunner
from google.genai import types


# Allow imports from project root
_PROJECT_ROOT = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
sys.path.insert(0, _PROJECT_ROOT)
from mcp_server.observability_server import get_metrics, get_dependency_graph

dotenv.load_dotenv(override=True)

_DEBUG_LOG_PATH = os.path.join(_PROJECT_ROOT, "debug-7f8083.log")


def _debug_log(location: str, message: str, data: dict, hypothesis_id: str, run_id: str = "pre-fix") -> None:
    # #region agent log
    try:
        with open(_DEBUG_LOG_PATH, "a", encoding="utf-8") as f:
            f.write(json.dumps({
                "sessionId": "7f8083",
                "runId": run_id,
                "hypothesisId": hypothesis_id,
                "location": location,
                "message": message,
                "data": data,
                "timestamp": int(time.time() * 1000),
            }) + "\n")
    except OSError:
        pass
    # #endregion


def is_service_unhealthy(service_info: dict) -> bool:
    """A service is unhealthy only when its status is explicitly down."""
    return service_info.get("status") == "down"


detection_agent = Agent(
    name="detection_agent",
    model="gemini-2.5-flash",
    instruction=(
        "You are an observability detection agent.\n"
        "1. Call `get_dependency_graph` to get the full list of services.\n"
        "2. For each service name in the graph, call `get_metrics` to check its status and error rate.\n"
        "3. A service is UNHEALTHY only if its status is 'down'. "
        "Non-zero error_rate with status 'healthy' is normal baseline noise.\n"
        "4. Output a concise list of UNHEALTHY services: name, status, error_rate.\n"
        "5. If all services are healthy, say so clearly."
    ),
    tools=[get_dependency_graph, get_metrics],
)


def run_detection() -> str:
    """Run detection and return the agent's text response."""
    try:
        runner = InMemoryRunner(detection_agent)
        runner.session_service.create_session_sync(  # type: ignore
            app_name="InMemoryRunner", user_id="system", session_id="detect_session"
        )
        events = runner.run(
            user_id="system",
            session_id="detect_session",
            new_message=types.Content(
                role="user",
                parts=[types.Part(text="Run a health check on all services and list any unhealthy ones.")],
            ),
        )
        parts = []
        for event in events:
            if event.content and event.content.parts:
                for part in event.content.parts:
                    if part.text:
                        parts.append(part.text)
        if not parts:
            raise ValueError("Empty response from Gemini")
        return "".join(parts)
    except Exception as e:
        print(f"[Warning] Detection Agent Gemini call failed ({e}). Using simulated fallback response.")
        from mcp_server.observability_server import read_services_data
        try:
            data = read_services_data().get("services", {})
            unhealthy = []
            service_snapshot = {}
            for name, info in data.items():
                service_snapshot[name] = {
                    "status": info.get("status"),
                    "error_rate": info.get("error_rate"),
                    "flagged": is_service_unhealthy(info),
                }
                if is_service_unhealthy(info):
                    unhealthy.append(f"- {name}: status={info.get('status')}, error_rate={info.get('error_rate')}")

            # #region agent log
            _debug_log(
                "detection_agent.py:run_detection",
                "fallback unhealthy scan",
                {
                    "total_services": len(data),
                    "unhealthy_count": len(unhealthy),
                    "unhealthy_names": [line.split(":")[0].replace("- ", "") for line in unhealthy],
                    "services": service_snapshot,
                },
                hypothesis_id="A",
            )
            # #endregion

            if unhealthy:
                return (
                    "⚠️ Observability Alert: Unhealthy services detected!\n" +
                    "\n".join(unhealthy) +
                    "\n\n[Mode: Fallback Simulation]"
                )
            else:
                return "✅ All services are healthy.\n\n[Mode: Fallback Simulation]"
        except Exception as read_err:
            return f"Error reading service data: {read_err}"


if __name__ == "__main__":
    import sys
    try:
        sys.stdout.reconfigure(encoding='utf-8')  # type: ignore
    except AttributeError:
        pass
    print("=== Detection Agent ===")
    result = run_detection()
    print(result)


