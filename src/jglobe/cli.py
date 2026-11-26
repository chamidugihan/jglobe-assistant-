import os
import sys
from pathlib import Path
from rich.console import Console
from rich.panel import Panel
from rich.table import Table
from rich.prompt import Prompt, Confirm
from rich.syntax import Syntax
from rich.progress import Progress, SpinnerColumn, TextColumn

from .config import OPENAI_API_KEY, ANTHROPIC_API_KEY, AVAILABLE_MODELS
from .scanner import code_scanner
from .auditor import code_auditor
from .patcher import code_patcher
from .rag_engine import rag_engine
from .model_router import model_router

console = Console()

# Session memory
cli_scan_data = {}
cli_audit_data = {}

def print_banner():
    console.clear()
    banner = """
    ╔══════════════════════════════════════════════════════════════════════════════╗
    ║                 🛡️  J-GLOBE AI ENGINEERING & SECURITY SENTINEL              ║
    ║        Autonomous Code Auditor • OWASP Security Inspector • Auto-Patcher     ║
    ╚══════════════════════════════════════════════════════════════════════════════╝
    """
    console.print(Panel(banner, style="bold cyan", expand=False))
    
    # Credential indicator
    creds = model_router.get_available_credentials()
    openai_status = "[bold green]Active[/bold green]" if creds["openai"] else "[yellow]Not Configured[/yellow]"
    anthropic_status = "[bold green]Active[/bold green]" if creds["anthropic"] else "[yellow]Not Configured[/yellow]"
    
    console.print(f"[*] OpenAI Engine: {openai_status}  |  [*] Anthropic Claude Engine: {anthropic_status}")
    console.print(f"[*] Intelligent Auto-Routing: [bold cyan]Enabled (0% Hallucination Policy)[/bold cyan]\n")

def run_cli_audit():
    global cli_scan_data, cli_audit_data
    console.print("\n[bold cyan]─── 🔍 CODEBASE SECURITY & ARCHITECTURE AUDIT ───[/bold cyan]")
    path_input = Prompt.ask("[bold yellow]Enter Project Directory Path[/bold yellow]", default="D:\\Programing\\AIENGINEER\\Hotels")
    
    if not os.path.exists(path_input):
        console.print(f"[bold red]❌ Error: Path '{path_input}' does not exist.[/bold red]")
        return

    # Model choice
    console.print("\nSelect Reasoning Model:")
    console.print("  [1] ⚡ Auto (AI-Selected Best Model - Recommended)")
    console.print("  [2] OpenAI GPT-4o Mini")
    console.print("  [3] OpenAI GPT-4o")
    console.print("  [4] Anthropic Claude 3.5 Sonnet")
    model_choice = Prompt.ask("Choose model", choices=["1", "2", "3", "4"], default="1")
    model_map = {
        "1": "auto",
        "2": "gpt-4o-mini",
        "3": "gpt-4o",
        "4": "claude-3-5-sonnet-20241022"
    }
    selected_model = model_map[model_choice]

    with Progress(SpinnerColumn(), TextColumn("[progress.description]{task.description}"), transient=True) as progress:
        progress.add_task(description="Scanning directory files & AST heuristics...", total=None)
        scan_res = code_scanner.scan_directory(path_input)

    if "error" in scan_res:
        console.print(f"[bold red]❌ Scan Error: {scan_res['error']}[/bold red]")
        return

    cli_scan_data = scan_res
    console.print(f"[green]✔[/green] Scanned [bold]{scan_res['total_files']}[/bold] files ([bold]{scan_res['total_lines']}[/bold] total lines).")

    with Progress(SpinnerColumn(), TextColumn("[progress.description]{task.description}"), transient=True) as progress:
        progress.add_task(description="Executing Deep AI Audit & RAG Semantic Analysis...", total=None)
        audit_res = code_auditor.run_audit(scan_res["files"], model_id=selected_model)

    if "error" in audit_res:
        console.print(f"[bold red]❌ Audit Error: {audit_res['error']}[/bold red]")
        return

    cli_audit_data = audit_res

    # Display Health Score & Summary
    score = audit_res.get("project_health_score", "N/A")
    score_color = "green" if isinstance(score, int) and score >= 80 else ("yellow" if isinstance(score, int) and score >= 50 else "red")
    
    summary_text = (
        f"[bold]Project Health Score:[/bold] [{score_color} bold]{score} / 100[/{score_color} bold]\n"
        f"[bold]Model Used:[/bold] {audit_res.get('model_used')} ({audit_res.get('routing_note', '')})\n"
        f"[bold]Executive Summary:[/bold] {audit_res.get('executive_summary', '')}"
    )
    console.print(Panel(summary_text, title="📊 AUDIT EXECUTIVE SUMMARY", border_style=score_color))

    # Display Issues Table
    issues = audit_res.get("issues", [])
    if not issues:
        console.print("\n[bold green]🎉 Zero issues found! The codebase meets enterprise standards.[/bold green]")
        return

    table = Table(title=f"Detected Vulnerabilities & Code Issues ({len(issues)} items)", border_style="cyan")
    table.add_column("#", style="dim", width=4)
    table.add_column("Severity", width=12)
    table.add_column("File : Line", style="bold", width=30)
    table.add_column("Category", width=22)
    table.add_column("Issue Title & Risk Description", width=45)

    for idx, iss in enumerate(issues, 1):
        sev = iss.get("severity", "MEDIUM").upper()
        sev_style = {
            "CRITICAL": "[bold red]CRITICAL[/bold red]",
            "HIGH": "[orange3]HIGH[/orange3]",
            "MEDIUM": "[yellow]MEDIUM[/yellow]",
            "LOW": "[blue]LOW[/blue]"
        }.get(sev, sev)

        table.add_row(
            str(idx),
            sev_style,
            f"{iss.get('file')} : L{iss.get('line')}",
            iss.get("category", ""),
            f"[bold]{iss.get('title')}[/bold]\n[dim]{iss.get('description')[:120]}...[/dim]"
        )

    console.print(table)
    console.print("\n[dim]Tip: Use Option [2] from the main menu to auto-patch any of these affected files safely.[/dim]")

def run_cli_patcher():
    global cli_scan_data, cli_audit_data
    console.print("\n[bold cyan]─── ⚡ ONE-CLICK AUTO-PATCHER & CODE REMEDIATION ───[/bold cyan]")
    
    issues = cli_audit_data.get("issues", [])
    if not issues or not cli_scan_data:
        console.print("[yellow]⚠️ No active audit report found. Please run an Audit (Option 1) first.[/yellow]")
        return

    # Extract affected files
    affected_files = sorted(list(set(iss.get("file") for iss in issues if iss.get("file"))))
    console.print("\nAffected Files Available for Remediation:")
    for idx, f in enumerate(affected_files, 1):
        iss_count = sum(1 for iss in issues if iss.get("file") == f)
        console.print(f"  [{idx}] {f} [dim]({iss_count} issues)[/dim]")

    console.print(f"\n[bold green]  [A] 🚀 BATCH REMEDIATE & HARDEN ALL {len(affected_files)} AFFECTED FILES (Recommended)[/bold green]")
    console.print("[dim]  [R] 🔄 Revert all files from .bak backups[/dim]")

    valid_choices = ["A", "a", "R", "r"] + [str(i) for i in range(1, len(affected_files) + 1)]
    choice = Prompt.ask("\nSelect option or file index", choices=valid_choices, default="A").upper()

    # Revert All
    if choice == "R":
        root_dir = cli_scan_data.get("root_path")
        if not root_dir:
            console.print("[red]❌ Unknown root directory.[/red]")
            return
        revert_res = code_patcher.revert_all_backups(root_dir)
        if revert_res.get("success"):
            console.print(f"[bold green]✔ {revert_res['message']}[/bold green]")
        else:
            console.print(f"[bold red]❌ {revert_res.get('error', 'Revert failed')}[/bold red]")
        return

    # Batch Remediate All
    if choice == "A":
        if not Confirm.ask(f"[bold yellow]Batch remediate and harden all {len(affected_files)} files with automated .bak backups?[/bold yellow]", default=True):
            console.print("[dim]Batch remediation cancelled.[/dim]")
            return

        with Progress(SpinnerColumn(), TextColumn("[progress.description]{task.description}"), transient=True) as progress:
            progress.add_task(description=f"Batch remediating {len(affected_files)} files...", total=None)
            batch_res = code_auditor.batch_remediate_project(
                cli_scan_data.get("files", []),
                issues,
                model_id="auto"
            )

        if "error" in batch_res:
            console.print(f"[bold red]❌ Batch Error: {batch_res['error']}[/bold red]")
            return

        console.print(f"\n[bold green]✔ {batch_res['message']}[/bold green]")
        for item in batch_res.get("remediated", []):
            console.print(f"  [green]✔[/green] {item['file']} [dim]({item['issues_fixed']} issues fixed - backed up as .bak)[/dim]")

        if batch_res.get("failed"):
            for fl in batch_res.get("failed", []):
                console.print(f"  [red]✖[/red] {fl['file']}: {fl.get('error')}")
        return

    # Individual file patch
    selected_file = affected_files[int(choice) - 1]

    # Find file object
    file_obj = next((f for f in cli_scan_data.get("files", []) if f["relative_path"] == selected_file), None)
    if not file_obj:
        console.print(f"[bold red]❌ Error: File '{selected_file}' not found in scan.[/bold red]")
        return

    related_issues = [iss for iss in issues if iss.get("file") == selected_file]

    with Progress(SpinnerColumn(), TextColumn("[progress.description]{task.description}"), transient=True) as progress:
        progress.add_task(description=f"Rewriting & remediating '{selected_file}'...", total=None)
        patch_res = code_auditor.generate_full_file_patch(selected_file, file_obj["content"], related_issues, model_id="auto")

    if "error" in patch_res:
        console.print(f"[bold red]❌ Patch Generation Error: {patch_res['error']}[/bold red]")
        return

    patched_content = patch_res["patched_content"]
    diff_res = code_patcher.preview_patch(file_obj["absolute_path"], patched_content)

    console.print(Panel(diff_res["diff"], title=f"UNIFIED DIFF PREVIEW: {selected_file}", border_style="yellow"))

    if Confirm.ask(f"[bold green]Apply this patch to '{selected_file}' with automated .bak backup?[/bold green]", default=True):
        apply_res = code_patcher.apply_patch(file_obj["absolute_path"], patched_content)
        if apply_res.get("success"):
            console.print(f"\n[bold green]✔ {apply_res['message']}[/bold green]")
        else:
            console.print(f"\n[bold red]❌ Failed to apply patch: {apply_res.get('error')}[/bold red]")
    else:
        console.print("[dim]Patch application cancelled by user.[/dim]")

def run_cli_architect():
    console.print("\n[bold cyan]─── 🎨 SECURITY ARCHITECT & FEATURE STUDIO ───[/bold cyan]")
    req = Prompt.ask("[bold yellow]What feature, security protocol, or UI design do you want to build?[/bold yellow]")
    if not req.strip():
        return

    with Progress(SpinnerColumn(), TextColumn("[progress.description]{task.description}"), transient=True) as progress:
        progress.add_task(description="Architecting production-ready implementation...", total=None)
        res = code_auditor.design_architecture_or_feature(req, "Enterprise Application Codebase", model_id="auto")

    if "error" in res:
        console.print(f"[bold red]❌ Error: {res['error']}[/bold red]")
        return

    console.print(Panel(res["result"], title="ARCHITECTURE & IMPLEMENTATION SPECIFICATION", border_style="green"))

def run_cli_rag_search():
    console.print("\n[bold cyan]─── 📚 HUGGINGFACE RAG STANDARDS EXPLORER ───[/bold cyan]")
    query = Prompt.ask("[bold yellow]Enter query to search security / OOP standards[/bold yellow]", default="SQL injection")
    
    docs = rag_engine.retrieve_standards(query, top_k=3)
    if not docs:
        console.print("[yellow]No matching standards found.[/yellow]")
        return

    for idx, d in enumerate(docs, 1):
        panel_content = (
            f"[bold]Standard ID:[/bold] {d.get('id')}  |  [bold]Category:[/bold] {d.get('category')}  |  [bold]Similarity:[/bold] {d.get('similarity_score')}\n\n"
            f"[bold]Description:[/bold]\n{d.get('description')}\n\n"
            f"[bold]Vulnerability Patterns:[/bold]\n• " + "\n• ".join(d.get('patterns', [])) + "\n\n"
            f"[bold green]Enterprise Remediation:[/bold green]\n{d.get('remediation')}"
        )
        console.print(Panel(panel_content, title=f"Standard #{idx}: {d.get('name')}", border_style="cyan"))

def run_cli_video_to_web():
    console.print("\n[bold cyan]─── 🎥 VIDEO-TO-WEB UI ARCHITECT (Next.js & Node.js) ───[/bold cyan]")
    video_source = Prompt.ask("[bold yellow]Enter Video Link (YouTube, TikTok, Instagram, FB) or Local MP4 Path[/bold yellow]")
    if not video_source.strip():
        return
    custom_prompt = Prompt.ask("[bold yellow]Enter Customization Details (Brand name, theme, features, APIs)[/bold yellow]", default="Clean modern Next.js 14 App Router website with dark theme and Node.js Express backend API")
    export_path = Prompt.ask("[bold yellow]Export Folder Path[/bold yellow]", default="D:\\Programing\\GeneratedWeb\\MyNextApp")

    from .video_architect import video_architect
    with Progress(SpinnerColumn(), TextColumn("[progress.description]{task.description}"), transient=True) as progress:
        progress.add_task(description="Extracting video frames and reverse-engineering UI with Vision AI...", total=None)
        res = video_architect.reverse_engineer_video(
            video_source=video_source,
            customization_prompt=custom_prompt,
            tech_stack="Next.js 14 App Router + Tailwind CSS + Lucide Icons + Node.js API"
        )

    if "error" in res:
        console.print(f"[bold red]❌ Vision Analysis Error: {res['error']}[/bold red]")
        return

    console.print(Panel(res.get("ui_analysis", "Analyzed UI"), title=f"UI REVERSE ENGINEERING: {res.get('video_title')}", border_style="green"))
    console.print(f"[green]✔[/green] Generated {len(res.get('files', {}))} project files.")

    if Confirm.ask(f"[bold green]Export Next.js & Node.js project to '{export_path}'?[/bold green]", default=True):
        exp_res = video_architect.export_project(res, export_path)
        if exp_res.get("success"):
            console.print(f"\n[bold green]✔ {exp_res['message']}[/bold green]")
            console.print("[dim]Run 'npm install && npm run dev' inside that directory to start the website![/dim]")
        else:
            console.print(f"\n[bold red]❌ Export failed: {exp_res.get('error')}[/bold red]")

def start_interactive_cli():
    """Main CLI event loop."""
    while True:
        print_banner()
        console.print("[bold]MAIN MENU:[/bold]")
        console.print("  [bold cyan][1][/bold cyan] 🔍 Run Deep Codebase Audit (Health Score & OWASP Report)")
        console.print("  [bold cyan][2][/bold cyan] ⚡ One-Click Auto-Patcher & Project Hardener")
        console.print("  [bold cyan][3][/bold cyan] 🎨 Security Architect & Feature Builder Studio")
        console.print("  [bold cyan][4][/bold cyan] 📚 HuggingFace RAG Standards Search (OWASP & SOLID)")
        console.print("  [bold cyan][5][/bold cyan] 🎥 Video-to-Web UI Architect (YouTube, TikTok, IG, FB -> Next.js)")
        console.print("  [bold cyan][6][/bold cyan] 🌐 Launch Enterprise Web Dashboard (Gradio)")
        console.print("  [bold cyan][7][/bold cyan] 🚪 Exit\n")

        choice = Prompt.ask("[bold green]Select an option[/bold green]", choices=["1", "2", "3", "4", "5", "6", "7"], default="1")

        if choice == "1":
            run_cli_audit()
            Prompt.ask("\nPress [bold]Enter[/bold] to return to menu")
        elif choice == "2":
            run_cli_patcher()
            Prompt.ask("\nPress [bold]Enter[/bold] to return to menu")
        elif choice == "3":
            run_cli_architect()
            Prompt.ask("\nPress [bold]Enter[/bold] to return to menu")
        elif choice == "4":
            run_cli_rag_search()
            Prompt.ask("\nPress [bold]Enter[/bold] to return to menu")
        elif choice == "5":
            run_cli_video_to_web()
            Prompt.ask("\nPress [bold]Enter[/bold] to return to menu")
        elif choice == "6":
            console.print("\n[bold green]Launching Web Dashboard on http://127.0.0.1:7860...[/bold green]")
            from .app import build_ui
            demo = build_ui()
            demo.launch(server_name="127.0.0.1", server_port=7860, share=False)
            break
        elif choice == "7":
            console.print("\n[bold cyan]Goodbye from J-GLOBE Sentinel![/bold cyan]")
            break
