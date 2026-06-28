"""
Recommendation Agent
Takes root cause analysis text, generates a fix recommendation
and a structured incident report.
"""
import os
import sys
import json
import dotenv
from datetime import datetime
from google.adk import Agent
from google.adk.runners import InMemoryRunner
from google.genai import types

sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.abspath(__file__))))
from mcp_server.observability_server import get_logs

dotenv.load_dotenv(override=True)

recommendation_agent = Agent(
    name="recommendation_agent",
    model="gemini-2.5-flash",
    instruction=(
        "You are an incident response recommendation agent.\n"
        "Given a root cause analysis, you will:\n"
        "1. Optionally call `get_logs` on the root cause service to read recent error logs.\n"
        "2. Generate a structured incident report in this EXACT JSON format:\n\n"
        "```json\n"
        "{\n"
        '  "title": "Incident: <root cause service> Outage",\n'
        '  "severity": "P1 - Critical",\n'
        '  "root_cause": "<service name and brief reason>",\n'
        '  "affected_services": ["list", "of", "services"],\n'
        '  "propagation_chain": "<chain from logs, e.g. database -> auth-api -> payment-api -> frontend>",\n'
        '  "fix": "<concrete numbered remediation steps>",\n'
        '  "timestamp": "<ISO 8601 timestamp>"\n'
        "}\n"
        "```\n\n"
        "Use realistic, actionable fix steps. Be specific about the root cause service. "
        "Return ONLY the JSON block, no extra commentary."
    ),
    tools=[get_logs],
)


def run_recommendation(rca_analysis: str) -> dict:
    """Generate a structured incident report from root cause analysis text."""
    try:
        runner = InMemoryRunner(recommendation_agent)
        runner.session_service.create_session_sync(  # type: ignore
            app_name="InMemoryRunner", user_id="system", session_id="rec_session"
        )
        prompt = (
            f"Here is the root cause analysis:\n\n{rca_analysis}\n\n"
            "Generate a structured incident report JSON."
        )
        events = runner.run(
            user_id="system",
            session_id="rec_session",
            new_message=types.Content(
                role="user",
                parts=[types.Part(text=prompt)],
            ),
        )
        raw_parts = []
        for event in events:
            if event.content and event.content.parts:
                for part in event.content.parts:
                    if part.text:
                        raw_parts.append(part.text)

        raw = "".join(raw_parts)
        if not raw:
            raise ValueError("Empty response from Gemini")

        # Extract the JSON block from the response
        start = raw.find("{")
        end = raw.rfind("}") + 1
        if start >= 0 and end > start:
            report = json.loads(raw[start:end])
        else:
            report = {"raw_response": raw}
    except Exception as e:
        print(f"[Warning] Recommendation Agent Gemini call failed ({e}). Using simulated fallback response.")
        

        # Check if the RCA analysis mentions database
        if "database" in rca_analysis.lower():
            report = {
                "title": "Incident: database Outage",
                "severity": "P1 - Critical",
                "root_cause": "database (Connection timeout / disk full on DB service)",
                "affected_services": ["frontend", "payment-api", "auth-api", "database"],
                "propagation_chain": "database -> auth-api -> payment-api -> frontend",
                "fix": "1. Check database server resource utilization (disk space, CPU, memory).\n2. Restart the PostgreSQL/MySQL database daemon.\n3. Verify database connection pool configuration on auth-api.",
                "timestamp": datetime.now().isoformat()
            }
        else:
            report = {
                "title": "Incident: Service Outage",
                "severity": "P2 - High",
                "root_cause": "Unknown service failure",
                "affected_services": ["frontend"],
                "propagation_chain": "unknown",
                "fix": "1. Inspect error logs for the failing service.\n2. Restart the failing service instance.",
                "timestamp": datetime.now().isoformat()
            }

    # Always stamp with current time if missing
    if "timestamp" not in report or not report["timestamp"]:
        report["timestamp"] = datetime.now().isoformat()

    return report


if __name__ == "__main__":
    import sys
    try:
        sys.stdout.reconfigure(encoding='utf-8')  # type: ignore
    except AttributeError:
        pass
    print("=== Recommendation Agent ===")
    sample_rca = (
        "Propagation chain: frontend -> payment-api -> auth-api -> database\n"
        "Root cause: database\n"
        "All affected services: frontend, payment-api, auth-api, database"
    )
    report = run_recommendation(sample_rca)
    print(json.dumps(report, indent=2))


