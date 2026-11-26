import sys
import socket
import argparse
from pathlib import Path

# Add src to pythonpath
src_dir = Path(__file__).resolve().parent / "src"
if str(src_dir) not in sys.path:
    sys.path.insert(0, str(src_dir))

from jglobe.config import OPENAI_API_KEY, ANTHROPIC_API_KEY
from jglobe.scanner import code_scanner
from jglobe.auditor import code_auditor
from jglobe.cli import start_interactive_cli

def get_local_ip():
    """Gets the local LAN IP for office / Wi-Fi network sharing."""
    try:
        s = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        s.connect(("8.8.8.8", 80))
        ip = s.getsockname()[0]
        s.close()
        return ip
    except Exception:
        return "127.0.0.1"

def main():
    parser = argparse.ArgumentParser(description="J-GLOBE AI Engineering & Security Sentinel")
    parser.add_argument("--cli", action="store_true", help="Launch interactive CMD / CLI Suite")
    parser.add_argument("--web", action="store_true", help="Launch Enterprise Web Dashboard directly")
    parser.add_argument("--share", action="store_true", help="Generate secure temporary public link for team sharing (Gradio Live)")
    parser.add_argument("--audit", type=str, help="Directory path to audit via direct CLI")
    parser.add_argument("--model", type=str, default="auto", help="Model ID to use for audit (or 'auto')")
    parser.add_argument("--port", type=int, default=7860, help="Server port (default: 7860)")
    args = parser.parse_args()

    # Direct CLI scan flag
    if args.audit:
        print("=" * 65)
        print("🛡️  J-GLOBE AI ENGINEERING & SECURITY SENTINEL")
        print("=" * 65)
        print(f"\n[*] Running direct CLI audit on: {args.audit}")
        scan_res = code_scanner.scan_directory(args.audit)
        if "error" in scan_res:
            print(f"[!] Scan Error: {scan_res['error']}")
            return

        print(f"[*] Scanned {scan_res['total_files']} files ({scan_res['total_lines']} lines of code).")
        audit_res = code_auditor.run_audit(scan_res["files"], model_id=args.model)
        if "error" in audit_res:
            print(f"[!] Audit Error: {audit_res['error']}")
            return

        print(f"\n[+] Health Score: {audit_res.get('project_health_score', 'N/A')}/100")
        print(f"[+] Model Used:   {audit_res.get('model_used')} ({audit_res.get('routing_note', '')})")
        print(f"[+] Summary:      {audit_res.get('executive_summary', '')}")
        print(f"[+] Issues found: {len(audit_res.get('issues', []))}")
        for idx, iss in enumerate(audit_res.get('issues', []), 1):
            print(f"  {idx}. [{iss.get('severity')}] {iss.get('file')}:{iss.get('line')} - {iss.get('title')}")
        return

    # Direct Web flag or --share
    if args.web or args.share:
        local_ip = get_local_ip()
        print("\n" + "=" * 65)
        print("🌐  LAUNCHING J-GLOBE ENTERPRISE WEB DASHBOARD")
        print("=" * 65)
        print(f"[*] Local Machine URL:    http://127.0.0.1:{args.port}")
        print(f"[*] Office / Wi-Fi LAN:   http://{local_ip}:{args.port}")
        if args.share:
            print("[*] Generating secure live link for team members...")
        print("[*] Session Access: ACTIVE ONLY WHILE THIS TERMINAL REMAINS OPEN.")
        print("=" * 65 + "\n")

        from jglobe.app import build_ui
        demo = build_ui()
        # Bind to 0.0.0.0 so office colleagues on same Wi-Fi can open http://<your-ip>:7860
        _, local_url, share_url = demo.launch(
            server_name="0.0.0.0", 
            server_port=args.port, 
            share=args.share,
            prevent_thread_lock=True
        )
        print(f"\n[+] Local Machine URL  : {local_url}", flush=True)
        print(f"[+] Office / Wi-Fi LAN : http://{local_ip}:{args.port}", flush=True)
        if share_url:
            print(f"[+] Public Live Share  : {share_url}", flush=True)
        print("=" * 65 + "\n", flush=True)

        share_file = Path(__file__).resolve().parent / "current_share_url.txt"
        with open(share_file, "w") as sf:
            sf.write(f"Local: {local_url}\nShare: {share_url}\nLAN: http://{local_ip}:{args.port}")

        import time
        try:
            while True:
                time.sleep(1)
        except KeyboardInterrupt:
            print("[!] Server stopped.")
        return

    # Direct CLI flag
    if args.cli:
        start_interactive_cli()
        return

    # Default if no arguments: Start Interactive CLI Suite (with option to launch web)
    start_interactive_cli()

if __name__ == "__main__":
    main()
