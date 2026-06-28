
import json
import sys
import os
import dotenv

dotenv.load_dotenv(override=True)

# Ensure project root on path
_PROJECT_ROOT = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, _PROJECT_ROOT)

# ADK docs use GOOGLE_API_KEY; project .env uses GEMINI_API_KEY
if not os.environ.get("GOOGLE_API_KEY") and os.environ.get("GEMINI_API_KEY"):
    os.environ["GOOGLE_API_KEY"] = os.environ["GEMINI_API_KEY"]

from agents.detection_agent import run_detection
from agents.rootcause_agent import run_rootcause
from agents.recommendation_agent import run_recommendation


def run_pipeline(trigger_service: str = "frontend") -> dict:
    """
    Run the full incident response pipeline.

    Args:
        trigger_service: The service that was initially reported as failing.

    Returns:
        A dict with detection, rca, and incident_report keys.
    """
    print("\n" + "=" * 60)
    print("  SENTRYOPS — INCIDENT RESPONSE PIPELINE")
    print("=" * 60)

    # Step 1: Detection
    print("\n[1/3] Running Detection Agent...")
    detection_result = run_detection()
    print(detection_result)

    # Step 2: Root Cause Analysis
    print("\n[2/3] Running Root Cause Agent...")
    rca_result = run_rootcause(trigger_service)
    print(rca_result)

    # Step 3: Recommendation
    print("\n[3/3] Running Recommendation Agent...")
    incident_report = run_recommendation(rca_result)

    print("\n" + "=" * 60)
    print("  FINAL INCIDENT REPORT")
    print("=" * 60)
    print(json.dumps(incident_report, indent=2))

    return {
        "detection": detection_result,
        "rca": rca_result,
        "incident_report": incident_report,
    }


if __name__ == "__main__":
    import sys
    try:
        sys.stdout.reconfigure(encoding='utf-8')  # type: ignore
    except AttributeError:
        pass
    from utils.outage_simulator import set_outage
    set_outage()
    run_pipeline(trigger_service="frontend")

