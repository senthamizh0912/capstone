import os
import json

BASE_DIR = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
SERVICES_JSON_PATH = os.path.join(BASE_DIR, "data", "services.json")

HEALTHY_STATE = {
  "services": {
    "frontend": {
      "status": "healthy",
      "error_rate": 0.02,
      "logs": [
        "[INFO] 2026-06-20T12:00:00Z Frontend listening on port 80",
        "[INFO] 2026-06-20T12:00:05Z HTTP GET /index - 200 OK",
        "[INFO] 2026-06-20T12:00:10Z HTTP POST /checkout - success"
      ],
      "dependencies": ["payment-api"]
    },
    "payment-api": {
      "status": "healthy",
      "error_rate": 0.01,
      "logs": [
        "[INFO] 2026-06-20T12:00:00Z Payment API listening on port 8080",
        "[INFO] 2026-06-20T12:00:08Z Processing payment for tx_94827",
        "[INFO] 2026-06-20T12:00:09Z Payment authorized successfully"
      ],
      "dependencies": ["auth-api", "cache"]
    },
    "auth-api": {
      "status": "healthy",
      "error_rate": 0.005,
      "logs": [
        "[INFO] 2026-06-20T12:00:00Z Auth API listening on port 8081",
        "[INFO] 2026-06-20T12:00:08Z Token request received for user_12",
        "[INFO] 2026-06-20T12:00:08Z JWT generated successfully"
      ],
      "dependencies": ["database"]
    },
    "database": {
      "status": "healthy",
      "error_rate": 0.0,
      "logs": [
        "[INFO] 2026-06-20T12:00:00Z Database started on port 5432",
        "[INFO] 2026-06-20T12:00:08Z Query executed: SELECT * FROM users WHERE id = $1",
        "[INFO] 2026-06-20T12:00:09Z Query executed: INSERT INTO transactions (id, status) VALUES ($1, $2)"
      ],
      "dependencies": []
    },
    "cache": {
      "status": "healthy",
      "error_rate": 0.001,
      "logs": [
        "[INFO] 2026-06-20T12:00:00Z Cache started on port 6379",
        "[INFO] 2026-06-20T12:00:05Z Cache hit for key 'session:active'",
        "[INFO] 2026-06-20T12:00:10Z Cache set key 'user:12:profile'"
      ],
      "dependencies": []
    }
  }
}

OUTAGE_STATE = {
  "services": {
    "frontend": {
      "status": "down",
      "error_rate": 0.6,
      "logs": [
        "[INFO] 2026-06-20T12:01:03Z Frontend receiving checkout request",
        "[ERROR] 2026-06-20T12:01:04Z Call to payment-api failed with HTTP 500 Internal Server Error",
        "[CRITICAL] 2026-06-20T12:01:08Z System failure page shown to user. Outage detected."
      ],
      "dependencies": ["payment-api"]
    },
    "payment-api": {
      "status": "down",
      "error_rate": 0.7,
      "logs": [
        "[INFO] 2026-06-20T12:01:02Z Initiating purchase for tx_94828",
        "[ERROR] 2026-06-20T12:01:03Z Call to auth-api failed with HTTP 503 Service Unavailable",
        "[WARNING] 2026-06-20T12:01:07Z Payment processing failed due to upstream auth errors"
      ],
      "dependencies": ["auth-api", "cache"]
    },
    "auth-api": {
      "status": "down",
      "error_rate": 0.9,
      "logs": [
        "[INFO] 2026-06-20T12:01:01Z Authenticating request for user_94",
        "[ERROR] 2026-06-20T12:01:02Z Database connection timeout after 3000ms",
        "[CRITICAL] 2026-06-20T12:01:06Z Database is unreachable. Auth services degraded."
      ],
      "dependencies": ["database"]
    },
    "database": {
      "status": "down",
      "error_rate": 1.0,
      "logs": [
        "[ERROR] 2026-06-20T12:01:00Z PostgreSQL connection pool exhausted",
        "[CRITICAL] 2026-06-20T12:01:05Z Database server is not responding to heartbeats",
        "[ERROR] 2026-06-20T12:01:10Z Out of memory: Kill process (postgres)"
      ],
      "dependencies": []
    },
    "cache": {
      "status": "healthy",
      "error_rate": 0.001,
      "logs": [
        "[INFO] 2026-06-20T12:01:00Z Connection established from payment-api",
        "[INFO] 2026-06-20T12:01:10Z Cache hit for key 'config:routing'"
      ],
      "dependencies": []
    }
  }
}

def set_healthy():
    with open(SERVICES_JSON_PATH, "w") as f:
        json.dump(HEALTHY_STATE, f, indent=2)
    print("System set to HEALTHY state.")

def set_outage():
    with open(SERVICES_JSON_PATH, "w") as f:
        json.dump(OUTAGE_STATE, f, indent=2)
    print("System set to DATABASE OUTAGE state.")

if __name__ == "__main__":
    import sys
    if len(sys.argv) > 1 and sys.argv[1] == "healthy":
        set_healthy()
    else:
        set_outage()
