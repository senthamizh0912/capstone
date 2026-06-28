import os
import json
import re
from datetime import datetime
from mcp.server.fastmcp import FastMCP

mcp = FastMCP("Observability")

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SERVICES_JSON_PATH = os.path.join(BASE_DIR, "data", "services.json")
AUDIT_LOG_PATH = os.path.join(BASE_DIR, "audit.log")

def log_audit(tool_name: str, args: dict):
    timestamp = datetime.now().isoformat()
    log_line = f"[{timestamp}] Tool: {tool_name} | Args: {args}\n"
    # Ensure audit.log exists and append
    with open(AUDIT_LOG_PATH, "a") as f:
        f.write(log_line)

def sanitize_service_name(service_name: str):
    if not re.match(r"^[a-zA-Z0-9\-]+$", service_name):
        raise ValueError("Invalid service_name format. Alphanumeric and hyphens only.")

def read_services_data():
    with open(SERVICES_JSON_PATH, "r") as f:
        return json.load(f)

@mcp.tool()
def get_metrics(service_name: str) -> str:
    """Get metrics (status and error rate) for a given service.
    
    Args:
        service_name: The name of the service (alphanumeric and hyphens only).
    """
    log_audit("get_metrics", {"service_name": service_name})
    try:
        sanitize_service_name(service_name)
    except ValueError as e:
        return f"Error: {str(e)}"
        
    data = read_services_data()
    services = data.get("services", {})
    if service_name not in services:
        return f"Error: Service '{service_name}' not found."
        
    service = services[service_name]
    return json.dumps({
        "service": service_name,
        "status": service.get("status"),
        "error_rate": service.get("error_rate")
    }, indent=2)

@mcp.tool()
def get_logs(service_name: str) -> str:
    """Get recent log lines for a given service.
    
    Args:
        service_name: The name of the service (alphanumeric and hyphens only).
    """
    log_audit("get_logs", {"service_name": service_name})
    try:
        sanitize_service_name(service_name)
    except ValueError as e:
        return f"Error: {str(e)}"
        
    data = read_services_data()
    services = data.get("services", {})
    if service_name not in services:
        return f"Error: Service '{service_name}' not found."
        
    service = services[service_name]
    logs = service.get("logs", [])
    return "\n".join(logs)

@mcp.tool()
def get_dependency_graph() -> str:
    """Get the dependency graph mapping services to their dependencies."""
    log_audit("get_dependency_graph", {})
    data = read_services_data()
    services = data.get("services", {})
    graph = {name: info.get("dependencies", []) for name, info in services.items()}
    return json.dumps(graph, indent=2)

if __name__ == "__main__":
    mcp.run()
