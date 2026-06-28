"""
web_server.py — SentryOps API and Static File Server
"""
import http.server
import json
import os
import sys
import urllib.parse
from datetime import datetime

# Add project root to path
sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))

from utils.outage_simulator import set_outage, set_healthy
from mcp_server.observability_server import read_services_data
from main import run_pipeline

PORT = 8000

class SentryOpsHandler(http.server.SimpleHTTPRequestHandler):
    def end_headers(self):
        # Disable caching for API and static files during development
        self.send_header('Cache-Control', 'no-store, no-cache, must-revalidate, max-age=0')
        self.send_header('Pragma', 'no-cache')
        self.send_header('Expires', '0')
        super().end_headers()

    def do_GET(self):
        parsed_url = urllib.parse.urlparse(self.path)
        path = parsed_url.path

        if path == "/api/services":
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.end_headers()
            try:
                data = read_services_data()
                self.wfile.write(json.dumps(data).encode("utf-8"))
            except Exception as e:
                self.wfile.write(json.dumps({"error": str(e)}).encode("utf-8"))

        elif path == "/api/logs":
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.end_headers()
            audit_log_path = os.path.join(os.path.dirname(os.path.abspath(__file__)), "audit.log")
            if os.path.exists(audit_log_path):
                try:
                    with open(audit_log_path, "r", encoding="utf-8") as f:
                        lines = f.readlines()
                    # Return last 30 log lines
                    self.wfile.write(json.dumps({"logs": lines[-30:]}).encode("utf-8"))
                except Exception as e:
                    self.wfile.write(json.dumps({"logs": [f"Error reading logs: {str(e)}"]}).encode("utf-8"))
            else:
                self.wfile.write(json.dumps({"logs": ["No audit logs found yet. Run a tool call or the pipeline to generate logs."]}).encode("utf-8"))

        else:
            # Fallback to serving files
            if path == "/":
                self.path = "/index.html"
            super().do_GET()

    def do_POST(self):
        parsed_url = urllib.parse.urlparse(self.path)
        path = parsed_url.path

        if path == "/api/simulate-outage":
            set_outage()
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.end_headers()
            self.wfile.write(json.dumps({"status": "success", "message": "System set to OUTAGE state (Database down)"}).encode("utf-8"))

        elif path == "/api/simulate-healthy":
            set_healthy()
            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.end_headers()
            self.wfile.write(json.dumps({"status": "success", "message": "System set to HEALTHY state"}).encode("utf-8"))

        elif path == "/api/run-pipeline":
            # Read trigger service if any
            content_length = int(self.headers.get('Content-Length', 0))
            trigger_service = "frontend"
            if content_length > 0:
                try:
                    body = json.loads(self.rfile.read(content_length).decode('utf-8'))
                    trigger_service = body.get("trigger_service", "frontend")
                except:
                    pass

            self.send_response(200)
            self.send_header("Content-Type", "application/json")
            self.end_headers()

            # We capture standard output to stream real-time logs to the UI
            import io
            old_stdout = sys.stdout
            sys.stdout = mystdout = io.StringIO()

            try:
                pipeline_result = run_pipeline(trigger_service=trigger_service)
                console_output = mystdout.getvalue()
                response_data = {
                    "status": "success",
                    "console": console_output,
                    "result": pipeline_result
                }
            except Exception as e:
                console_output = mystdout.getvalue() + f"\n[CRITICAL ERROR] Pipeline execution failed: {str(e)}"
                response_data = {
                    "status": "failed",
                    "console": console_output,
                    "error": str(e)
                }
            finally:
                sys.stdout = old_stdout

            self.wfile.write(json.dumps(response_data).encode("utf-8"))

        else:
            self.send_response(404)
            self.send_header("Content-Type", "application/json")
            self.end_headers()
            self.wfile.write(json.dumps({"error": "Endpoint not found"}).encode("utf-8"))

def run_server():
    # Use ThreadingHTTPServer to handle concurrency gracefully (e.g. streaming log checks while pipeline runs)
    server_class = http.server.ThreadingHTTPServer
    handler_class = SentryOpsHandler
    server_address = ('', PORT)
    
    print(f"\n============================================================")
    print(f"   SENTRYOPS WEB SERVER STARTING ON PORT {PORT}")
    print(f"   URL: http://localhost:{PORT}")
    print(f"============================================================\n")
    
    httpd = server_class(server_address, handler_class)
    try:
        httpd.serve_forever()
    except KeyboardInterrupt:
        print("\nShutting down server...")
        httpd.server_close()

if __name__ == "__main__":
    try:
        sys.stdout.reconfigure(encoding='utf-8')  # type: ignore
    except AttributeError:
        pass
    run_server()
