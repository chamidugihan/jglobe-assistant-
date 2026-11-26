import os
import sys
import json
import socket
import argparse
import subprocess
from http.server import HTTPServer, BaseHTTPRequestHandler
from pathlib import Path

PORT = 8080
CURRENT_DIR = str(Path(__file__).resolve().parent)

HTML_PAGE = """<!DOCTYPE html>
<html lang="en">
<head>
    <meta charset="UTF-8">
    <title>J-GLOBE Remote Terminal Console</title>
    <style>
        body {
            background-color: #0c0c0c;
            color: #cccccc;
            font-family: 'Consolas', 'Courier New', monospace;
            margin: 0;
            padding: 20px;
            display: flex;
            flex-direction: column;
            height: 92vh;
        }
        #header {
            color: #00ff66;
            margin-bottom: 10px;
            font-size: 14px;
            border-bottom: 1px solid #333;
            padding-bottom: 8px;
        }
        #terminal {
            flex-grow: 1;
            background-color: #111;
            border: 1px solid #333;
            border-radius: 4px;
            padding: 15px;
            overflow-y: auto;
            white-space: pre-wrap;
            font-size: 14px;
            line-height: 1.4;
        }
        .cmd-line { color: #00ff66; font-weight: bold; }
        .out-line { color: #cccccc; margin-bottom: 10px; }
        .err-line { color: #ff5555; }
        #input-container {
            display: flex;
            margin-top: 12px;
            gap: 8px;
        }
        #prompt-label {
            color: #00ff66;
            font-weight: bold;
            line-height: 38px;
        }
        #cmd-input {
            flex-grow: 1;
            background-color: #1a1a1a;
            color: #00ff66;
            border: 1px solid #444;
            border-radius: 4px;
            padding: 8px 12px;
            font-family: inherit;
            font-size: 15px;
            outline: none;
        }
        #cmd-input:focus { border-color: #00ff66; }
        button {
            background-color: #0066cc;
            color: white;
            border: none;
            padding: 8px 18px;
            border-radius: 4px;
            font-family: inherit;
            font-weight: bold;
            cursor: pointer;
        }
        button:hover { background-color: #0052a3; }
        .preset-bar {
            margin-top: 8px;
            display: flex;
            gap: 8px;
        }
        .preset-btn {
            background-color: #222;
            color: #aaa;
            border: 1px solid #444;
            padding: 4px 10px;
            font-size: 12px;
        }
        .preset-btn:hover { background-color: #333; color: white; }
    </style>
</head>
<body>
    <div id="header">
        🛡️ <strong>J-GLOBE Sentinel — Remote Terminal Console</strong> | Active Session: Host PC
    </div>
    <div id="terminal">Welcome to J-GLOBE Remote Terminal Session.
Type 'help' or enter any J-GLOBE / PowerShell command below.
══════════════════════════════════════════════════════════════════════</div>
    
    <div class="preset-bar">
        <button class="preset-btn" onclick="sendPreset('python main.py --help')">main.py --help</button>
        <button class="preset-btn" onclick="sendPreset('python main.py --audit &quot;D:\\Programing\\AIENGINEER\\Hotels\\src&quot;')">Audit Hotels</button>
        <button class="preset-btn" onclick="sendPreset('dir')">dir</button>
        <button class="preset-btn" onclick="clearTerm()">clear</button>
    </div>

    <div id="input-container">
        <span id="prompt-label">PS&gt;</span>
        <input type="text" id="cmd-input" placeholder="Type command here..." autofocus autocomplete="off" />
        <button onclick="sendCommand()">Run</button>
    </div>

    <script>
        const term = document.getElementById('terminal');
        const input = document.getElementById('cmd-input');
        let history = [];
        let historyIdx = -1;

        input.addEventListener('keydown', function(e) {
            if (e.key === 'Enter') {
                sendCommand();
            } else if (e.key === 'ArrowUp') {
                if (history.length > 0 && historyIdx < history.length - 1) {
                    historyIdx++;
                    input.value = history[history.length - 1 - historyIdx];
                }
            } else if (e.key === 'ArrowDown') {
                if (historyIdx > 0) {
                    historyIdx--;
                    input.value = history[history.length - 1 - historyIdx];
                } else if (historyIdx === 0) {
                    historyIdx = -1;
                    input.value = '';
                }
            }
        });

        function clearTerm() {
            term.innerHTML = "Terminal cleared.\\n══════════════════════════════════════════════════════════════════════";
        }

        function sendPreset(cmd) {
            input.value = cmd;
            sendCommand();
        }

        async function sendCommand() {
            const cmd = input.value.trim();
            if (!cmd) return;

            history.push(cmd);
            historyIdx = -1;
            input.value = '';

            term.innerHTML += `\\n<span class="cmd-line">PS&gt; ${cmd}</span>\\n`;
            term.scrollTop = term.scrollHeight;

            if (cmd.toLowerCase() === 'clear' || cmd.toLowerCase() === 'cls') {
                clearTerm();
                return;
            }

            try {
                const response = await fetch('/run', {
                    method: 'POST',
                    headers: { 'Content-Type': 'application/json' },
                    body: JSON.stringify({ command: cmd })
                });
                const data = await response.json();
                if (data.output) {
                    term.innerHTML += `<span class="out-line">${escapeHtml(data.output)}</span>\\n`;
                }
                if (data.error) {
                    term.innerHTML += `<span class="err-line">${escapeHtml(data.error)}</span>\\n`;
                }
            } catch (err) {
                term.innerHTML += `<span class="err-line">Connection Error: ${err}</span>\\n`;
            }
            term.scrollTop = term.scrollHeight;
        }

        function escapeHtml(text) {
            const div = document.createElement('div');
            div.innerText = text;
            return div.innerHTML;
        }
    </script>
</body>
</html>
"""

def get_local_ip():
    try:
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        s.connect(("8.8.8.8", 80))
        ip = s.getsockname()[0]
        s.close()
        return ip
    except Exception:
        return "127.0.0.1"

class TerminalHandler(BaseHTTPRequestHandler):
    def do_GET(self):
        self.send_response(200)
        self.send_header("Content-Type", "text/html; charset=utf-8")
        self.end_headers()
        self.wfile.write(HTML_PAGE.encode("utf-8"))

    def do_POST(self):
        if self.path == "/run":
            content_length = int(self.headers.get("Content-Length", 0))
            body = self.rfile.read(content_length)
            try:
                data = json.loads(body.decode("utf-8"))
                cmd = data.get("command", "").strip()

                # Execute inside CURRENT_DIR
                res = subprocess.run(
                    ["powershell.exe", "-Command", cmd],
                    cwd=CURRENT_DIR,
                    capture_output=True,
                    text=True,
                    timeout=90
                )
                output = res.stdout if res.stdout else ""
                error = res.stderr if res.stderr else ""

                resp_payload = {"output": output, "error": error, "exit_code": res.returncode}
            except subprocess.TimeoutExpired:
                resp_payload = {"output": "", "error": "[TIMEOUT] Command took longer than 90 seconds."}
            except Exception as e:
                resp_payload = {"output": "", "error": str(e)}

            self.send_response(200)
            self.send_header("Content-Type", "application/json; charset=utf-8")
            self.end_headers()
            self.wfile.write(json.dumps(resp_payload).encode("utf-8"))
        else:
            self.send_response(404)
            self.end_headers()

    def log_message(self, format, *args):
        # Silence routine HTTP access logs
        return

def main():
    parser = argparse.ArgumentParser(description="J-GLOBE Remote Web Terminal Server")
    parser.add_argument("--port", type=int, default=8080, help="Terminal port (default: 8080)")
    args = parser.parse_args()

    local_ip = get_local_ip()
    server = HTTPServer(("0.0.0.0", args.port), TerminalHandler)

    print("=" * 65)
    print("💻  J-GLOBE REMOTE WEB TERMINAL SERVER STARTED")
    print("=" * 65)
    print(f"[*] Local Host URL  : http://127.0.0.1:{args.port}")
    print(f"[*] Wi-Fi / LAN URL : http://{local_ip}:{args.port}")
    print("[*] Colleagues can open this URL in their browser to run commands!")
    print("[*] Access terminates immediately when you close this terminal (Ctrl+C).")
    print("=" * 65)

    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\n[!] Remote Terminal Server stopped.")

if __name__ == "__main__":
    main()
