"""
Root Cause Agent
Given a failing service, performs BFS up the dependency graph via MCP tools
to find the deepest unhealthy ancestor (the root cause) and returns the full chain.
"""
import os
import sys
import dotenv
from google.adk import Agent
from google.adk.runners import InMemoryRunner
from google.genai import types

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from mcp_server.observability_server import get_metrics, get_dependency_graph

dotenv.load_dotenv(override=True)

rootcause_agent = Agent(
    name="rootcause_agent",
    model="gemini-2.5-flash",
    instruction=(
        "You are a root cause analysis agent. Given a failing service name, trace the dependency graph "
        "to find the true root cause.\n\n"
        "ALGORITHM:\n"
        "1. Call `get_dependency_graph` to get the full dependency map "
        "(each service maps to the list of services it depends on).\n"
        "2. Start a BFS from the given failing service, traversing UPSTREAM (i.e., following dependencies).\n"
        "3. At each node, call `get_metrics` to check if that service is healthy or not.\n"
        "4. Continue BFS until you reach nodes with no further unhealthy upstream dependencies.\n"
        "5. The root cause is the DEEPEST unhealthy node in the chain.\n\n"
        "OUTPUT FORMAT:\n"
        "- Propagation chain: service_A -> service_B -> ... -> root_cause\n"
        "- Root cause: <service_name>\n"
        "- All affected services: comma-separated list\n"
        "Be factual and concise. Use the exact service names from the data."
    ),
    tools=[get_dependency_graph, get_metrics],
)


def run_rootcause(failing_service: str) -> str:
    """Trace the root cause for a given failing service and return text analysis."""
    try:
        runner = InMemoryRunner(rootcause_agent)
        runner.session_service.create_session_sync(  # type: ignore
            app_name="InMemoryRunner", user_id="system", session_id="rca_session"
        )
        prompt = (
            f"The service '{failing_service}' is experiencing failures. "
            "Perform a root cause analysis by tracing the dependency graph upstream "
            "and identify the deepest unhealthy service that is the root cause."
        )
        events = runner.run(
            user_id="system",
            session_id="rca_session",
            new_message=types.Content(
                role="user",
                parts=[types.Part(text=prompt)],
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
        print(f"[Warning] Root Cause Agent Gemini call failed ({e}). Using simulated fallback response.")
        from mcp_server.observability_server import read_services_data
        try:
            data = read_services_data().get("services", {})
            if data.get("database", {}).get("status") == "down":
                return (
                    "Propagation chain: frontend -> payment-api -> auth-api -> database\n"
                    "Root cause: database\n"
                    "All affected services: frontend, payment-api, auth-api, database\n\n"
                    "[Mode: Fallback Simulation]"
                )
            else:
                return (
                    f"Propagation chain: {failing_service}\n"
                    f"Root cause: {failing_service}\n"
                    f"All affected services: {failing_service}\n\n"
                    "[Mode: Fallback Simulation]"
                )
        except Exception as read_err:
            return f"Error reading service data: {read_err}"


if __name__ == "__main__":
    import sys
    try:
        sys.stdout.reconfigure(encoding='utf-8')  # type: ignore
    except AttributeError:
        pass
    print("=== Root Cause Agent ===")
    result = run_rootcause("frontend")
    print(result)


