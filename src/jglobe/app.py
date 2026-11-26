import os
import sys
import subprocess
import gradio as gr
from pathlib import Path
from typing import Dict, Any, List
from .config import AVAILABLE_MODELS, DEFAULT_MODEL, ROOT_DIR
from .scanner import code_scanner
from .auditor import code_auditor
from .patcher import code_patcher
from .rag_engine import rag_engine
from .video_architect import video_architect

# Session cache
current_scan_data: Dict[str, Any] = {}
current_audit_data: Dict[str, Any] = {}
current_patch_content: str = ""
current_patch_file: str = ""
current_generated_project: Dict[str, Any] = {}
current_modernized_code: str = ""
current_modernized_path: str = ""
current_direct_fix_content: str = ""
current_direct_fix_file: str = ""

def run_project_audit(target_dir: str, model_label: str):
    """Callback for running the full audit on a user project."""
    global current_scan_data, current_audit_data
    if not target_dir or not target_dir.strip():
        return (
            "⚠️ Please enter a valid directory path.",
            "",
            "No scan executed.",
            gr.update(choices=[]),
            ""
        )

    model_id = AVAILABLE_MODELS.get(model_label, "auto")

    # Step 1: Scan files
    scan_res = code_scanner.scan_directory(target_dir.strip())
    if "error" in scan_res:
        return (
            f"❌ **Error:** {scan_res['error']}",
            "",
            "",
            gr.update(choices=[]),
            ""
        )

    current_scan_data = scan_res

    # Step 2: Run AI Audit with RAG & Auto-Router
    audit_res = code_auditor.run_audit(scan_res["files"], model_id=model_id)
    if "error" in audit_res:
        return (
            f"❌ **Audit Failed:** {audit_res['error']}",
            "",
            f"Files scanned: {scan_res['total_files']} ({scan_res['total_lines']} lines of code)",
            gr.update(choices=[]),
            ""
        )

    current_audit_data = audit_res

    # Step 3: Format Report
    score = audit_res.get("project_health_score", "N/A")
    summary = audit_res.get("executive_summary", "")
    issues = audit_res.get("issues", [])
    model_used = audit_res.get("model_used", model_id)
    routing_note = audit_res.get("routing_note", "")

    # Status summary
    header_md = f"""
### 📊 Project Health Score: **{score} / 100**
**Target Path:** `{scan_res['root_path']}`  
**Files Scanned:** {scan_res['total_files']} files | **Total Lines:** {scan_res['total_lines']} lines | **Issues Detected:** {len(issues)}  
**Active Model:** `{model_used}` *({routing_note})*

> **Executive Summary:**  
> {summary}
"""

    # Build detailed issue cards
    issue_cards = []
    file_choices = set()

    for idx, iss in enumerate(issues, 1):
        file = iss.get("file", "unknown")
        file_choices.add(file)
        line = iss.get("line", "N/A")
        sev = iss.get("severity", "MEDIUM").upper()
        cat = iss.get("category", "General")
        title = iss.get("title", "Code Issue")
        desc = iss.get("description", "")
        vuln = iss.get("vulnerable_code", "")
        fix = iss.get("remediation_code", "")

        sev_badge = {
            "CRITICAL": "🔴 **CRITICAL**",
            "HIGH": "🟠 **HIGH**",
            "MEDIUM": "🟡 **MEDIUM**",
            "LOW": "🔵 **LOW**"
        }.get(sev, sev)

        card = f"""
---
#### {idx}. [{sev_badge}] {title}
* **Location:** `{file}` : Line **{line}** | **Category:** `{cat}`
* **Issue Description:**  
  {desc}

**Problematic Code:**
```
{vuln}
```

**Recommended Remediation:**
```
{fix}
```
"""
        issue_cards.append(card)

    issues_md = "\n".join(issue_cards) if issue_cards else "✅ **No critical issues found! Codebase meets clean standards.**"

    # Static heuristic alerts section
    static_alerts = scan_res.get("static_alerts", [])
    static_summary = f"Pre-Scan Static Heuristics: Found {len(static_alerts)} suspicious patterns."

    return (
        header_md,
        issues_md,
        static_summary,
        gr.update(choices=sorted(list(file_choices)), value=sorted(list(file_choices))[0] if file_choices else None),
        f"Ready to remediate {len(file_choices)} affected files."
    )

def prepare_file_patch(selected_file: str, model_label: str):
    """Generates the rewritten patched code for the selected file."""
    global current_scan_data, current_audit_data, current_patch_content, current_patch_file
    if not selected_file:
        return "Please select a file to patch.", "No diff available."

    model_id = AVAILABLE_MODELS.get(model_label, "auto")

    # Find file in scanned data
    file_obj = next((f for f in current_scan_data.get("files", []) if f["relative_path"] == selected_file), None)
    if not file_obj:
        return f"File '{selected_file}' not found in scan records.", ""

    # Find issues related to this file
    related_issues = [
        iss for iss in current_audit_data.get("issues", [])
        if iss.get("file") == selected_file
    ]

    patch_res = code_auditor.generate_full_file_patch(
        selected_file,
        file_obj["content"],
        related_issues,
        model_id=model_id
    )

    if "error" in patch_res:
        return f"❌ {patch_res['error']}", ""

    current_patch_content = patch_res["patched_content"]
    current_patch_file = file_obj["absolute_path"]

    # Generate unified diff preview
    diff_res = code_patcher.preview_patch(current_patch_file, current_patch_content)

    return (
        f"✅ Patch generated for `{selected_file}` resolving {len(related_issues)} issues.\nReview the diff below before applying.",
        f"```diff\n{diff_res['diff']}\n```"
    )

def apply_selected_patch():
    """Applies the staged patch to the file on disk."""
    global current_patch_file, current_patch_content
    if not current_patch_file or not current_patch_content:
        return "⚠️ No staged patch ready. Please generate a patch first."

    res = code_patcher.apply_patch(current_patch_file, current_patch_content)
    if res.get("success"):
        return f"🎉 **{res['message']}**\n(Original file backed up safely as `.bak`)"
    return f"❌ {res.get('error', 'Patching failed.')}"

def revert_selected_file():
    """Restores the selected file from its .bak backup."""
    global current_patch_file
    if not current_patch_file:
        return "⚠️ No file selected."
    res = code_patcher.revert_patch(current_patch_file)
    if res.get("success"):
        return f"🔄 {res['message']}"
    return f"❌ {res.get('error', 'Revert failed.')}"

def batch_remediate_all(model_label: str):
    """Batch remediates and hardens all affected files found in the current audit."""
    global current_scan_data, current_audit_data
    if not current_audit_data or not current_scan_data:
        return "⚠️ No active audit report found. Please run an audit in Tab 1 first."
    
    issues = current_audit_data.get("issues", [])
    files = current_scan_data.get("files", [])
    if not issues:
        return "🎉 Great news! Zero issues were detected in this codebase. No remediation needed."

    model_id = AVAILABLE_MODELS.get(model_label, "auto")
    res = code_auditor.batch_remediate_project(files, issues, model_id=model_id)

    if "error" in res:
        return f"❌ **Batch Remediation Error:** {res['error']}"

    summary_md = [
        f"### 🚀 Full Project Batch Remediation Complete!",
        f"**Status:** {res['message']}",
        f"**Summary:** Successfully patched **{res['total_remediated']} / {res['total_affected']}** affected files.",
        "\n#### 🛠️ Hardened Files & Backups Created:"
    ]
    for r in res.get("remediated", []):
        summary_md.append(f"- ✅ `{r['file']}`: Fixed **{r['issues_fixed']}** issues | *Backup: `{r['backup_path']}`*")

    if res.get("failed"):
        summary_md.append("\n#### ⚠️ Errors Encountered:")
        for fl in res.get("failed", []):
            summary_md.append(f"- ❌ `{fl['file']}`: {fl.get('error')}")

    summary_md.append("\n> 💡 *Note: Every file was safely backed up as `.bak` before modification. You can click 'Revert All from Backups' at any time to restore everything.*")
    return "\n".join(summary_md)

def revert_all_project_backups():
    """Restores all files from .bak in the current project root."""
    global current_scan_data
    if not current_scan_data or not current_scan_data.get("root_path"):
        return "⚠️ Please scan a project first so the root directory is known."

    root_path = current_scan_data["root_path"]
    res = code_patcher.revert_all_backups(root_path)
    if not res.get("success"):
        return f"❌ Failed to revert backups: {res.get('error', res.get('message'))}"
    
    msg = [
        f"### 🔄 {res['message']}",
        f"Restored files ({res['total_restored']}):"
    ]
    for rf in res.get("restored_files", []):
        msg.append(f"- ↩️ `{rf}`")
    return "\n".join(msg)

def run_direct_think_and_fix(code_input: str, file_path_input: str, instructions_input: str, model_label: str):
    """Directly thinks through bugs, security, and OOP patterns, and rewrites the file or entire project in 1 step without running Tab 1."""
    global current_direct_fix_content, current_direct_fix_file, current_scan_data, current_audit_data
    target_path = file_path_input.strip().strip('"').strip("'") if file_path_input else ""
    code_to_fix = code_input.strip() if code_input else ""
    model_id = AVAILABLE_MODELS.get(model_label, "auto")

    # CASE 1: User passed a FULL PROJECT FOLDER PATH (e.g. D:\Projects\ZamoyaERP)
    if target_path and Path(target_path).is_dir():
        scan_res = code_scanner.scan_directory(target_path)
        if "error" in scan_res:
            return f"❌ Scan Error: {scan_res['error']}", "", ""

        current_scan_data = scan_res

        # Deep audit & thinking over discovered files
        audit_res = code_auditor.run_audit(scan_res["files"], model_id=model_id)
        if "error" in audit_res:
            return f"❌ Audit Error: {audit_res['error']}", "", ""

        current_audit_data = audit_res
        issues = audit_res.get("issues", [])

        if not issues:
            return (
                f"🎉 **Great news!** Zero vulnerabilities or crash risks were found in `{target_path}`. The codebase is already enterprise-grade!",
                "No changes needed.",
                "100% Clean Codebase."
            )

        # Batch Remediate and harden all files with .bak backups
        batch_res = code_auditor.batch_remediate_project(scan_res["files"], issues, model_id=model_id)
        if "error" in batch_res:
            return f"❌ Batch Remediation Error: {batch_res['error']}", "", ""

        remediated_items = batch_res.get("remediated", [])
        failed_items = batch_res.get("failed", [])

        remediated_list = "\n".join([f"- ✅ `{r['file']}`: Fixed **{r['issues_fixed']}** issues *(Backup: `{r['backup_path']}`)*" for r in remediated_items])
        failed_list = "\n".join([f"- ⚠️ `{fl['file']}`: {fl.get('error')}" for fl in failed_items]) if failed_items else ""

        summary_md = f"""### 🚀 Full Project Direct Think & Remediate Complete!
**Project Root:** `{scan_res['root_path']}`  
**Files Scanned:** {scan_res['total_files']} files ({scan_res['total_lines']} lines of code)  
**Total Issues Detected & Resolved:** {len(issues)}  
**Project Health Score:** {audit_res.get('project_health_score', 'N/A')} / 100  
**Pipeline Used:** ⚡ OpenAI Deep Thinking ➡️ Claude 3.5 Sonnet Precision Hardening  

#### 🛠️ Hardened Files & Backups Created ({batch_res.get('total_remediated', 0)} files patched):
{remediated_list}
{f'\n#### ⚠️ Errors on some files:\n{failed_list}' if failed_list else ''}

> 💡 *Note: All files have been safely written to disk. Original copies are backed up as `.bak`. Click 'Revert File from Backup' or 'Revert All' at any time to undo.*
"""
        diff_display = f"```\n{batch_res.get('message', 'Batch remediation completed.')}\nSuccessfully patched {len(remediated_items)} of {len(issues)} affected components.\n```"
        status_bar = f"🎉 **Entire Project '{Path(target_path).name}' Cleaned, Remediated & Hardened in 1 Step!**"
        return summary_md, diff_display, status_bar

    # CASE 2: Single File Path or Pasted Code
    if not code_to_fix and target_path:
        p = Path(target_path)
        if p.exists() and p.is_file():
            with open(p, "r", encoding="utf-8", errors="ignore") as f:
                code_to_fix = f.read()
        elif not p.exists():
            return (
                f"❌ **Path not found on the host machine:** `{target_path}`\n\n"
                f"💡 **Remote Team Member Tip:** The J-GLOBE server is running on the host machine. It cannot directly read files on your remote laptop's local disk.\n"
                f"- **To fix your code remotely:** Copy and paste your code into the **'Paste Code to Fix'** box on the left, then click 'Deep Think & Fix'!\n"
                f"- **If fixing a project on the host PC:** Make sure to provide the exact path on the host machine (e.g. `D:\\JGLOBE\\Programming\\zamoya_erp`).",
                "Path does not exist on server.",
                "Target path not found."
            )

    if not code_to_fix:
        return (
            "⚠️ Please enter a project folder path on the server (e.g. `D:\\JGLOBE\\Programming\\zamoya_erp`), a valid file path, or paste code into the editor on the left to fix.",
            "",
            "No code or path provided."
        )

    file_name = Path(target_path).name if target_path else "target_code"

    res = code_auditor.direct_think_and_fix(
        file_path_or_name=file_name,
        file_content=code_to_fix,
        custom_instructions=instructions_input,
        model_id=model_id
    )

    if "error" in res:
        return f"❌ {res['error']}", "", ""

    current_direct_fix_content = res.get("patched_content", "")
    current_direct_fix_file = target_path

    # Compute unified diff if file exists on disk
    if target_path and Path(target_path).exists():
        diff_res = code_patcher.preview_patch(target_path, current_direct_fix_content)
        diff_str = diff_res.get("diff", "No changes detected.")
    else:
        diff_str = "Direct paste mode (Unified diff computed against original input):\n\n" + current_direct_fix_content[:1500] + ("\n... [truncated for display]" if len(current_direct_fix_content) > 1500 else "")

    blueprint_summary = f"""### 🧠 Stage 1: OpenAI Deep Thinking Blueprint
{res.get('blueprint', '')}

---
### ⚡ Stage 2: Claude 3.5 Sonnet Precision Code
**Model Used:** `{res.get('model_used')}` *({res.get('routing_note')})*
Review the Unified Diff below before applying.
"""

    diff_display = f"```diff\n{diff_str}\n```"
    status_bar = f"🎉 **Code successfully remediated & hardened!** Click 'Apply Fix to File' below to write to disk with automated `.bak` backup."

    return blueprint_summary, diff_display, status_bar

def apply_direct_fix_to_file(file_path_input: str):
    """Applies the direct fix to disk with .bak backup."""
    global current_direct_fix_content, current_direct_fix_file
    target_path = file_path_input.strip().strip('"').strip("'") if file_path_input else current_direct_fix_file
    if not target_path:
        return "⚠️ Please specify a target file path to apply the fix."
    if not current_direct_fix_content:
        return "⚠️ No fixed code generated yet. Run 'Deep Think & Fix' first."

    res = code_patcher.apply_patch(target_path, current_direct_fix_content)
    if res.get("success"):
        return f"🎉 **{res['message']}**\n(Original file backed up safely as `.bak`)"
    return f"❌ {res.get('error', 'Failed to apply fix.')}"

def revert_direct_fix_file(file_path_input: str):
    """Reverts the file from its .bak backup."""
    target_path = file_path_input.strip().strip('"').strip("'") if file_path_input else ""
    if not target_path:
        return "⚠️ Please specify the file path to revert."
    res = code_patcher.revert_patch(target_path)
    if res.get("success"):
        return f"🔄 {res['message']}"
    return f"❌ {res.get('error', 'Failed to revert.')}"

def run_video_to_web(video_url: str, video_file: Any, custom_prompt: str, stack_label: str, model_label: str):
    """Callback for analyzing video and generating Next.js / Node.js web app."""
    global current_generated_project
    source = ""
    if video_file is not None:
        source = video_file.name if hasattr(video_file, "name") else str(video_file)
    elif video_url and video_url.strip():
        source = video_url.strip()
    else:
        return (
            [],
            "⚠️ Please provide a video URL (YouTube, TikTok, Instagram, FB) or upload a video file.",
            "", "", "", "", "",
            ""
        )

    model_id = AVAILABLE_MODELS.get(model_label, "auto")
    res = video_architect.reverse_engineer_video(
        video_source=source,
        customization_prompt=custom_prompt,
        tech_stack=stack_label,
        model_id=model_id
    )

    if "error" in res:
        return (
            [],
            f"❌ **Video-to-Web Error:** {res['error']}",
            "", "", "", "", "",
            ""
        )

    current_generated_project = res
    frame_images = res.get("frame_paths", [])
    analysis = f"""### 🎨 UI Reverse Engineering Analysis
**Video Source:** `{res.get('video_title', 'Video Source')}`  
**Model Used:** `{res.get('model_used', 'AI Vision')}`  
**Project Slug:** `{res.get('project_name', 'nextjs-app')}`  

> **Visual Observations & Layout Breakdown:**  
> {res.get('ui_analysis', 'Analyzed design structure.')}
"""

    files = res.get("files", {})
    page_code = files.get("app/page.tsx", "// No app/page.tsx generated")
    navbar_code = files.get("components/Navbar.tsx", files.get("components/Hero.tsx", ""))
    hero_code = files.get("components/Hero.tsx", files.get("components/Features.tsx", ""))
    server_code = files.get("server/server.js", files.get("app/api/route.ts", ""))
    pkg_code = files.get("package.json", "")

    status_msg = f"🎉 **Next.js & Node.js Project Generated Successfully!** ({len(files)} files ready. Review code below or click 'Export Full Project to Folder')"

    return (
        frame_images,
        analysis,
        page_code,
        navbar_code,
        hero_code,
        server_code,
        pkg_code,
        status_msg
    )

def run_export_generated_project(export_dir: str):
    """Exports generated project to disk."""
    global current_generated_project
    if not current_generated_project or "files" not in current_generated_project:
        return "⚠️ No generated project ready to export. Please analyze a video first."

    target_dir = export_dir.strip() if export_dir and export_dir.strip() else "D:\\Programing\\GeneratedWeb\\MyNextApp"
    res = video_architect.export_project(current_generated_project, target_dir)
    if "error" in res:
        return f"❌ {res['error']}"

    files_list = "\n".join([f"- 📄 `{f}`" for f in res.get("written_files", [])])
    return f"""### 🚀 Project Exported Successfully!
**Location:** `{res.get('output_directory')}`  
**Files Generated ({res.get('total_files')}):**  
{files_list}

#### ⚡ How to run your new app:
1. Open PowerShell or Command Prompt:
   ```bash
   cd "{res.get('output_directory')}"
   npm install
   npm run dev
   ```
2. In a second terminal (for the Node.js API):
   ```bash
   node server/server.js
   ```
3. Open your browser at **http://localhost:3000**!
"""

def on_upload_code_file(uploaded_file):
    """Loads content of uploaded file into the code editor."""
    if not uploaded_file:
        return "", ""
    try:
        file_path = uploaded_file.name if hasattr(uploaded_file, "name") else str(uploaded_file)
        p = Path(file_path)
        with open(p, "r", encoding="utf-8", errors="ignore") as f:
            content = f.read()
        return content, p.name
    except Exception as e:
        return f"// Error reading uploaded file: {str(e)}", ""

def load_component_file(file_path: str):
    """Loads file content from project path."""
    if not file_path or not file_path.strip():
        return "Please enter a valid file path."
    p = Path(file_path.strip().strip('"').strip("'"))
    if not p.exists() or not p.is_file():
        return f"File does not exist: {p}"
    try:
        with open(p, "r", encoding="utf-8", errors="ignore") as f:
            return f.read()
    except Exception as e:
        return f"Error reading file: {str(e)}"

def run_modernize_ui(code_input: str, file_path_input: str, style_preset: str, custom_instructions: str, model_label: str):
    """Callback to re-skin and modernize the UI component into a customer-attracting design."""
    global current_modernized_code, current_modernized_path
    code_to_process = code_input.strip() if code_input else ""
    target_path = file_path_input.strip().strip('"').strip("'") if file_path_input else ""

    if not code_to_process and target_path:
        p = Path(target_path)
        if p.exists() and p.is_file():
            with open(p, "r", encoding="utf-8", errors="ignore") as f:
                code_to_process = f.read()

    if not code_to_process:
        return (
            "⚠️ Please paste component code or provide a valid file path.",
            "",
            "No modernization executed."
        )

    model_id = AVAILABLE_MODELS.get(model_label, "auto")
    res = code_auditor.modernize_ui_component(
        component_code=code_to_process,
        style_preset=style_preset,
        custom_instructions=custom_instructions,
        model_id=model_id
    )

    if "error" in res:
        return (
            f"❌ **Error:** {res['error']}",
            "",
            ""
        )

    current_modernized_code = res.get("modernized_code", "")
    current_modernized_path = target_path

    enhancements_list = "\n".join([f"- ✨ {e}" for e in res.get("key_enhancements", [])])
    summary_md = f"""### 🎨 Professional UI/UX Modernization Complete!
**Aesthetic Style:** `{style_preset}`  
**Model Used:** `{res.get('model_used')}` *({res.get('routing_note', '')})*

> **Customer Psychology & Design Philosophy:**  
> {res.get('design_philosophy', '')}

#### 🌟 Key Technological Enhancements:
{enhancements_list}
"""
    status_bar = f"🎉 **Component successfully modernized!** Click 'Apply Modernized Code to File' below to write to disk with automated `.bak` backup."
    return summary_md, current_modernized_code, status_bar

def apply_modernized_code_to_file(target_file_path: str):
    """Applies the modernized code to the target file with automated .bak backup."""
    global current_modernized_code, current_modernized_path
    file_path = target_file_path.strip().strip('"').strip("'") if target_file_path else current_modernized_path
    if not file_path:
        return "⚠️ Please specify a target file path to save the modernized code."
    if not current_modernized_code:
        return "⚠️ No modernized code generated yet. Click 'Modernize UI' first."

    res = code_patcher.apply_patch(file_path, current_modernized_code)
    if res.get("success"):
        return f"🎉 **{res['message']}**\n(Original code backed up safely as `.bak`)"
    return f"❌ {res.get('error', 'Failed to save code.')}"

def revert_modernized_file(target_file_path: str):
    """Restores the file from .bak backup."""
    global current_modernized_path
    file_path = target_file_path.strip().strip('"').strip("'") if target_file_path else current_modernized_path
    if not file_path:
        return "⚠️ Please specify a target file path to revert."
    res = code_patcher.revert_patch(file_path)
    if res.get("success"):
        return f"🔄 {res['message']}"
    return f"❌ {res.get('error', 'Failed to revert.')}"

def design_new_feature(user_prompt: str, model_label: str):
    """Architects a new feature, secure pattern, or modern UI design."""
    if not user_prompt.strip():
        return "Please describe the feature or architectural design you want to build."
    model_id = AVAILABLE_MODELS.get(model_label, "auto")
    summary = current_audit_data.get("executive_summary", "Generic web application codebase")
    res = code_auditor.design_architecture_or_feature(user_prompt, summary, model_id=model_id)
    if "error" in res:
        return f"❌ {res['error']}"
    return res["result"]

def query_rag_knowledge(query_text: str):
    """Searches the HuggingFace RAG knowledge base for security & clean code standards."""
    if not query_text.strip():
        return "Please enter a search query (e.g. 'SQL injection', 'Repository pattern', 'Null crash')."
    docs = rag_engine.retrieve_standards(query_text, top_k=4)
    if not docs:
        return "No matching standards found."

    results = []
    for d in docs:
        results.append(f"""
### 🏷️ [{d.get('id')}] {d.get('name')}
* **Category:** `{d.get('category')}` | **Match Score:** `{d.get('similarity_score', 'N/A')}`
* **Standard Description:**  
  {d.get('description')}
* **Vulnerability & Failure Patterns:**  
  {' • '.join(d.get('patterns', []))}
* **Enterprise Remediation:**  
  {d.get('remediation')}
---
""")
    return "\n".join(results)

def run_web_terminal_command(cmd_input: str):
    """Executes CLI commands in a simulated interactive terminal for remote team members."""
    cmd_clean = cmd_input.strip()
    if not cmd_clean:
        return "$ \n(Please enter a command or click a quick action button below)"
    
    if cmd_clean in ["help", "--help", "-h"]:
        return """$ jglobe --help
╔════════════════════════════════════════════════════════════════════════════╗
║             🛡️  J-GLOBE AI ENGINEERING & SECURITY SENTINEL                ║
║                 Autonomous CLI Terminal Runner v1.0                        ║
╚════════════════════════════════════════════════════════════════════════════╝

AVAILABLE COMMANDS:
  audit <path>       : Run deep security and OOP audit on specified directory
  scan <path>        : Fast heuristic scan (file counts, LOC, AST secret checks)
  rag <query>        : Semantic search through OWASP & SOLID knowledge base
  health             : View status of current loaded audit & health score
  clear              : Reset terminal window
  help               : Display this manual

EXAMPLES:
  audit D:\\Programing\\AIENGINEER\\Hotels\\src
  scan D:\\Programing\\AIENGINEER\\Hotels
  rag SQL injection
  rag Repository pattern
"""
    elif cmd_clean == "clear":
        return "$ Terminal cleared.\n$ Type a command or click a button below:"
    elif cmd_clean == "health":
        if not current_audit_data:
            return "$ health\n[INFO] No audit has been executed in this session yet.\nRun 'audit <path>' to generate health report."
        score = current_audit_data.get("project_health_score", "N/A")
        summary = current_audit_data.get("executive_summary", "")
        issues = current_audit_data.get("issues", [])
        return f"""$ health
[+] Project Health Score : {score} / 100
[+] Active Model         : {current_audit_data.get('model_used')}
[+] Detected Issues      : {len(issues)}
[+] Summary              : {summary}
"""
    elif cmd_clean.startswith("audit ") or cmd_clean.startswith("--audit "):
        target_path = cmd_clean.replace("audit ", "", 1).replace("--audit ", "", 1).strip().strip('"').strip("'")
        if not os.path.exists(target_path):
            return f"$ {cmd_input}\n[ERROR] Path does not exist: {target_path}"
        
        scan_res = code_scanner.scan_directory(target_path)
        if "error" in scan_res:
            return f"$ {cmd_input}\n[SCAN ERROR] {scan_res['error']}"
        
        audit_res = code_auditor.run_audit(scan_res["files"], model_id="auto")
        if "error" in audit_res:
            return f"$ {cmd_input}\n[AUDIT ERROR] {audit_res['error']}"
        
        lines = [
            f"$ {cmd_input}",
            "=" * 60,
            f"[*] TARGET           : {scan_res['root_path']}",
            f"[*] SCANNED FILES    : {scan_res['total_files']} ({scan_res['total_lines']} lines of code)",
            f"[+] HEALTH SCORE     : {audit_res.get('project_health_score')}/100",
            f"[+] MODEL USED       : {audit_res.get('model_used')}",
            f"[+] EXECUTIVE SUMMARY: {audit_res.get('executive_summary')}",
            "=" * 60,
            f"FOUND {len(audit_res.get('issues', []))} ISSUES:"
        ]
        for idx, iss in enumerate(audit_res.get("issues", []), 1):
            lines.append(f"  {idx:2d}. [{iss.get('severity', 'MEDIUM'):8s}] {iss.get('file')}:L{iss.get('line')} - {iss.get('title')}")
            lines.append(f"      Risk: {iss.get('description')[:140]}...")
        return "\n".join(lines)
    elif cmd_clean.startswith("scan ") or cmd_clean.startswith("--scan "):
        target_path = cmd_clean.replace("scan ", "", 1).replace("--scan ", "", 1).strip().strip('"').strip("'")
        scan_res = code_scanner.scan_directory(target_path)
        if "error" in scan_res:
            return f"$ {cmd_input}\n[ERROR] {scan_res['error']}"
        lines = [
            f"$ {cmd_input}",
            f"[*] Target Directory : {scan_res['root_path']}",
            f"[*] Total Files      : {scan_res['total_files']}",
            f"[*] Total LOC        : {scan_res['total_lines']}",
            f"[*] Pre-Check Alerts : {len(scan_res.get('heuristic_findings', []))}",
            "\nDiscovered Files:"
        ]
        for f in scan_res.get("files", [])[:15]:
            lines.append(f"  - {f['relative_path']} ({f['line_count']} lines)")
        if len(scan_res.get("files", [])) > 15:
            lines.append(f"  ... and {len(scan_res.get('files', [])) - 15} more files.")
        return "\n".join(lines)
    elif cmd_clean.startswith("rag ") or cmd_clean.startswith("--rag "):
        query = cmd_clean.replace("rag ", "", 1).replace("--rag ", "", 1).strip()
        docs = rag_engine.retrieve_standards(query, top_k=3)
        if not docs:
            return f"$ {cmd_input}\n[RAG] No matching standards found for '{query}'."
        lines = [f"$ {cmd_input}", f"[RAG] Found {len(docs)} matching standards for '{query}':"]
        for idx, d in enumerate(docs, 1):
            lines.append(f"\n--- [{d.get('id')}] {d.get('name')} ({d.get('category')}) ---")
            lines.append(f"Description: {d.get('description')}")
            lines.append(f"Patterns   : {', '.join(d.get('patterns', []))}")
            lines.append(f"Remediation: {d.get('remediation')}")
        return "\n".join(lines)
    else:
        # Fallback to python main.py runner
        cmd_args = [sys.executable, str(ROOT_DIR / "main.py")] + cmd_clean.split()
        try:
            res = subprocess.run(cmd_args, capture_output=True, text=True, timeout=90)
            out = res.stdout if res.stdout else res.stderr
            return f"$ {cmd_input}\n\n" + out.strip()
        except Exception as e:
            return f"$ {cmd_input}\n[ERROR] Command failed: {str(e)}\nType 'help' for available commands."

# Build Gradio UI
def build_ui():
    custom_theme = gr.themes.Soft(
        primary_hue="blue",
        secondary_hue="slate"
    )

    with gr.Blocks(theme=custom_theme, title="J-GLOBE AI Engineering & Security Sentinel") as demo:
        gr.Markdown("""
# 🛡️ J-GLOBE AI Engineering & Security Sentinel
### *Enterprise Code Auditor, OWASP Cyber-Security Inspector, and Safe Auto-Patcher*
Powered by **Anthropic Claude 3.5 Sonnet**, **OpenAI GPT-4o**, **Intelligent Model Router**, **HuggingFace Embeddings (RAG)**, and **AST Code Heuristics**.
""")

        with gr.Row():
            model_selector = gr.Dropdown(
                choices=list(AVAILABLE_MODELS.keys()),
                value="⚡ Auto (AI-Selected Best Model)",
                label="🧠 Multi-Model AI Engine"
            )

        with gr.Tabs():
            # Tab 1: Codebase Audit
            with gr.Tab("🔍 1. Codebase Auditor & Health Report"):
                with gr.Row():
                    project_path_input = gr.Textbox(
                        label="Project Directory Path on this PC",
                        placeholder="e.g. D:\\Programing\\AIENGINEER\\Hotels  or  C:\\Projects\\POS_System",
                        scale=4
                    )
                    scan_btn = gr.Button("🚀 Run Deep Audit", variant="primary", scale=1)

                static_status = gr.Markdown("")
                health_header = gr.Markdown("### Enter a project directory path above and click 'Run Deep Audit' to begin.")
                audit_report = gr.Markdown("")

            # Tab 2: One-Click Auto-Patcher & Project Hardener
            with gr.Tab("⚡ 2. One-Click Auto-Patcher & Project Hardener"):
                gr.Markdown("""
### 🛠️ Automated Code Remediation & Project Hardening Engine
Remediate an entire project directory or individual file directly in 1 step without scanning first, or batch remediate from a Tab 1 scan.
Every modified file is automatically backed up as `<filename>.bak` prior to saving.
""")
                with gr.Accordion("⚡ Instant Direct Project Folder / File Think & Fix (Standalone - No Tab 1 Scan Needed)", open=True):
                    gr.Markdown("""
Directly scan, deep-think, fix, and harden an **entire project folder** (e.g. `D:\\Projects\\ZamoyaERP`) or an individual code file in **1 single step without needing to run Tab 1 first**.  
**Stage 1 (OpenAI Deep Thinking)** creates the architectural repair blueprint, and **Stage 2 (Claude 3.5 Sonnet)** generates the clean, crash-proof, hardened code with automatic `.bak` backups.
""")
                    with gr.Row():
                        direct_code_input = gr.Code(
                            label="Paste Code to Fix (Optional if providing a Project Folder or File Path on the Right)",
                            language="typescript",
                            lines=8,
                            scale=3
                        )
                        with gr.Column(scale=2):
                            direct_file_path = gr.Textbox(
                                label="Target Project Folder Path OR File Path on this PC",
                                placeholder="e.g. D:\\JGLOBE\\Programming\\zamoya_erp  (or single file: server\\routes\\orders.js)",
                                lines=1
                            )
                            with gr.Row():
                                direct_load_btn = gr.Button("📂 Load from Server Path", size="sm", scale=1)
                            direct_file_upload = gr.File(
                                label="Or Upload File (For Remote Team Members)",
                                file_count="single",
                                file_types=[".js", ".jsx", ".ts", ".tsx", ".py", ".json", ".html", ".css", ".sql", ".prisma"]
                            )
                            direct_custom_notes = gr.Textbox(
                                label="Optional Instructions (Bugs, OOP Patterns, Security)",
                                placeholder="e.g. Fix unhandled promise crashes on button clicks, apply Repository pattern, add input sanitization.",
                                lines=2
                            )
                            direct_fix_btn = gr.Button("🧠 Deep Think & Fix Project / File Instantly (OpenAI ➡️ Claude)", variant="primary")

                    direct_status_bar = gr.Markdown("")
                    direct_blueprint_view = gr.Markdown("")
                    direct_diff_view = gr.Markdown("No fix generated yet.")

                    with gr.Row():
                        direct_apply_btn = gr.Button("✅ Apply Fix to File (Auto-Backup Created)", variant="primary", scale=2)
                        direct_revert_btn = gr.Button("🔄 Revert File from Backup (.bak)", variant="stop", scale=1)
                    direct_apply_status = gr.Markdown("")

                with gr.Accordion("🚀 1-Click Full Project Hardener (Batch Mode from Tab 1 Scan)", open=False):
                    gr.Markdown("""
Automatically remediates all detected OWASP security vulnerabilities, runtime crash risks (broken buttons, null checks, unhandled rejections), and clean code violations across **all affected files in one go**.
""")
                    with gr.Row():
                        batch_patch_btn = gr.Button("🚀 Batch Remediate & Harden All Affected Files (Auto-Backup All)", variant="primary", scale=2)
                        revert_all_btn = gr.Button("🔄 Revert All Files from .bak Backups", variant="stop", scale=1)
                    batch_patch_result = gr.Markdown("")

                with gr.Accordion("🔍 Single File Diff Review & Targeted Patching (from Tab 1 Scan)", open=False):
                    with gr.Row():
                        file_dropdown = gr.Dropdown(choices=[], label="Select File to Remediate", scale=3)
                        gen_patch_btn = gr.Button("🔍 Preview Patch Diff", variant="secondary", scale=1)

                    patch_status = gr.Markdown("")
                    diff_viewer = gr.Markdown("No diff staged yet.")

                    with gr.Row():
                        apply_btn = gr.Button("✅ Apply Fix to File (Auto-Backup Created)", variant="primary")
                        revert_btn = gr.Button("🔄 Revert Selected File from Backup (.bak)", variant="stop")

                    apply_result = gr.Markdown("")

            # Tab 3: Feature Builder & Security Architect
            with gr.Tab("🎨 3. Security Architect & Feature Designer"):
                gr.Markdown("""
### 🏛️ Principal Engineer & Architecture Studio
Instruct the assistant to design new modern features, implement advanced security protocols (Rate Limiting, Argon2, JWT rotation), or create modern UI dashboards (Tailwind CSS, React, HTML).
""")
                feature_prompt = gr.Textbox(
                    label="What feature, modern security architecture, or UI design do you want to build?",
                    placeholder="e.g. Design a secure user login with rate-limiting and Argon2 password hashing for this app, or Build a dark-mode sales dashboard in Tailwind CSS.",
                    lines=3
                )
                design_btn = gr.Button("🏗️ Architect & Generate Code", variant="primary")
                feature_output = gr.Markdown("")

            # Tab 4: RAG Knowledge Base Explorer
            with gr.Tab("📚 4. RAG Standards Explorer (OWASP & SOLID)"):
                gr.Markdown("""
### 🧠 HuggingFace Embeddings Knowledge Base
Search the internal enterprise knowledge base for OWASP Top 10 web security standards, SOLID clean-code patterns, and crash prevention heuristics.
""")
                rag_query_input = gr.Textbox(
                    label="Search Security or OOP Standard",
                    placeholder="e.g. SQL Injection, Broken Access Control, Repository Pattern, Null Dereferencing...",
                    lines=1
                )
                rag_search_btn = gr.Button("🔎 Search Knowledge Base", variant="secondary")
                rag_results = gr.Markdown("")

            # Tab 5: Live Interactive CMD Terminal Console
            with gr.Tab("💻 5. Interactive CMD Console (Team Shared)"):
                gr.Markdown("""
### 💻 Interactive Team Terminal Console
This live terminal console allows team members to run J-GLOBE CLI commands directly over the shared session.
Type a command below (or use the shortcut buttons) to execute audits, scans, and knowledge base searches.
""")
                with gr.Row():
                    cli_input = gr.Textbox(
                        label="Command Prompt ($)",
                        placeholder="e.g. audit D:\\Programing\\AIENGINEER\\Hotels\\src  or  scan D:\\Programing  or  rag SQL injection  or  help",
                        scale=4,
                        lines=1
                    )
                    cli_run_btn = gr.Button("▶️ Run Command", variant="primary", scale=1)

                with gr.Row():
                    btn_help = gr.Button("📋 help", size="sm")
                    btn_health = gr.Button("📊 health", size="sm")
                    btn_scan = gr.Button("📁 scan Hotels", size="sm")
                    btn_rag = gr.Button("🔍 rag SQL Injection", size="sm")
                    btn_clear = gr.Button("🧹 clear", size="sm")

                cli_output_box = gr.Textbox(
                    value="$ J-GLOBE Sentinel Interactive Terminal ready.\n$ Type 'help' or click a shortcut button to begin.",
                    label="CMD Terminal Output (Console View)",
                    lines=16,
                    max_lines=30,
                    interactive=False
                )

            # Tab 6: Video-to-Web UI Architect (Next.js & Node.js)
            with gr.Tab("🎥 6. Video-to-Web UI Architect (Next.js & Node.js)"):
                gr.Markdown("""
### 🎥 Video-to-Web UI Reverse Engineering Studio
Paste any video link from **YouTube, TikTok, Instagram, or Facebook** (or upload a local screen recording), specify your customizations, and J-GLOBE will extract sequential UI frames and generate a production-ready **Next.js 14 App Router + Tailwind CSS + Node.js Express API** project!
""")
                with gr.Row():
                    video_url_box = gr.Textbox(
                        label="Video URL (YouTube, TikTok, Instagram, Facebook)",
                        placeholder="e.g. https://www.youtube.com/watch?v=... or https://www.tiktok.com/@... or Instagram / FB link",
                        scale=3
                    )
                    video_upload_box = gr.File(
                        label="OR Upload Local Video File (.mp4, .webm, .mov)",
                        file_types=[".mp4", ".webm", ".mov", ".mkv"],
                        scale=2
                    )

                with gr.Row():
                    custom_prompt_box = gr.Textbox(
                        label="Customization Instructions & Brand Details",
                        placeholder="e.g. Change branding to 'J-GLOBE POS', use emerald dark theme with glowing borders, add real-time shopping cart with slide-out drawer, and add a Node.js Express invoice backend route.",
                        lines=3,
                        scale=3
                    )
                    with gr.Column(scale=1):
                        stack_selector = gr.Dropdown(
                            choices=[
                                "Next.js 14/15 App Router + Tailwind CSS + Lucide Icons + Node.js API",
                                "Next.js App Router (Full Stack) + Prisma ORM",
                                "React + Vite + Tailwind CSS + Express Backend"
                            ],
                            value="Next.js 14/15 App Router + Tailwind CSS + Lucide Icons + Node.js API",
                            label="Target Tech Stack"
                        )
                        run_video_btn = gr.Button("🚀 Reverse Engineer Video to Next.js", variant="primary")

                video_status_bar = gr.Markdown("")
                
                with gr.Accordion("🖼️ Extracted Video UI Keyframes (Vision Analysis)", open=True):
                    frames_gallery = gr.Gallery(
                        label="Captured Sequential Frames",
                        columns=3,
                        height=220,
                        preview=True
                    )
                    video_analysis_md = gr.Markdown("No video analyzed yet.")

                with gr.Accordion("💻 Generated Next.js & Node.js Code", open=True):
                    with gr.Tabs():
                        with gr.Tab("📄 app/page.tsx"):
                            code_page = gr.Code(language="typescript", label="Main Page Component", lines=15)
                        with gr.Tab("🧭 components/Navbar.tsx"):
                            code_navbar = gr.Code(language="typescript", label="Navbar Component", lines=15)
                        with gr.Tab("🌟 components/Hero.tsx"):
                            code_hero = gr.Code(language="typescript", label="Hero Component", lines=15)
                        with gr.Tab("⚡ server/server.js (Node.js API)"):
                            code_server = gr.Code(language="javascript", label="Express Node.js Backend API", lines=15)
                        with gr.Tab("📦 package.json"):
                            code_pkg = gr.Code(language="json", label="Dependencies & Scripts", lines=10)

                with gr.Row():
                    export_dir_box = gr.Textbox(
                        label="Export Project Directory",
                        value="D:\\Programing\\GeneratedWeb\\MyNextApp",
                        scale=3
                    )
                    export_btn = gr.Button("💾 Export Full Project to Folder", variant="secondary", scale=1)

                export_status_md = gr.Markdown("")

            # Tab 7: Professional UI/UX Modernizer & Re-Skinner
            with gr.Tab("✨ 7. Professional UI/UX Modernizer (Eye-Catching Tech Designer)"):
                gr.Markdown("""
### ✨ Professional UI/UX Modernizer & Technological Re-Skinner
Elevate existing code components into **jaw-dropping, customer-converting, high-tech designs**.
Select a contemporary aesthetic theme, describe your customer expectations, and J-GLOBE will re-skin your code with modern **Tailwind CSS, glowing glassmorphism, Framer Motion animations, and Lucide icons**.
""")
                with gr.Row():
                    ui_code_input = gr.Code(
                        label="Paste Existing Component Code (React / Next.js / HTML)",
                        language="typescript",
                        lines=12,
                        scale=3
                    )
                    with gr.Column(scale=2):
                        ui_file_path = gr.Textbox(
                            label="OR Component File Path",
                            placeholder="e.g. D:\\Programing\\POS\\src\\components\\CheckoutCard.jsx",
                            lines=1
                        )
                        load_code_btn = gr.Button("📂 Load Code from File", size="sm")

                        ui_style_preset = gr.Dropdown(
                            choices=[
                                "🌟 Modern High-Tech SaaS (Glassmorphism & Subtle Glow)",
                                "💎 Futuristic Fintech / POS (Glowing Emerald & Violet Accents)",
                                "💼 Minimalist Enterprise Executive (Apple & Vercel Ultra-Clean)",
                                "⚡ Cyberpunk / Bold Neo-Modern (High Energy & Contrast)",
                                "🛍️ High-Conversion E-Commerce & Retail (Animated Badges & CTAs)"
                            ],
                            value="🌟 Modern High-Tech SaaS (Glassmorphism & Subtle Glow)",
                            label="Aesthetic Theme & Visual Vibe"
                        )
                        ui_custom_notes = gr.Textbox(
                            label="Customer Psychology & Specific Feature Wishes",
                            placeholder="e.g. Make it look like a $10M SaaS app. Add glowing borders, real-time live metric badge, smooth hover effects on buttons, and high-contrast typography.",
                            lines=3
                        )
                        modernize_btn = gr.Button("✨ Modernize UI to Professional Design", variant="primary")

                ui_status_bar = gr.Markdown("")
                ui_analysis_summary = gr.Markdown("")

                with gr.Accordion("💻 Modernized Component Code (Ready-to-Use)", open=True):
                    modernized_code_view = gr.Code(
                        label="Modernized High-Tech Code",
                        language="typescript",
                        lines=16
                    )

                with gr.Row():
                    apply_modern_btn = gr.Button("✅ Apply Modernized Code to File (Auto-Backup Created)", variant="primary", scale=2)
                    revert_modern_btn = gr.Button("🔄 Revert File from Backup (.bak)", variant="stop", scale=1)

                modern_apply_status = gr.Markdown("")

        # Event Wireups
        scan_btn.click(
            fn=run_project_audit,
            inputs=[project_path_input, model_selector],
            outputs=[health_header, audit_report, static_status, file_dropdown, patch_status]
        )

        gen_patch_btn.click(
            fn=prepare_file_patch,
            inputs=[file_dropdown, model_selector],
            outputs=[patch_status, diff_viewer]
        )

        apply_btn.click(
            fn=apply_selected_patch,
            inputs=[],
            outputs=[apply_result]
        )

        revert_btn.click(
            fn=revert_selected_file,
            inputs=[],
            outputs=[apply_result]
        )

        batch_patch_btn.click(
            fn=batch_remediate_all,
            inputs=[model_selector],
            outputs=[batch_patch_result]
        )

        revert_all_btn.click(
            fn=revert_all_project_backups,
            inputs=[],
            outputs=[batch_patch_result]
        )

        direct_load_btn.click(
            fn=load_component_file,
            inputs=[direct_file_path],
            outputs=[direct_code_input]
        )

        direct_file_upload.change(
            fn=on_upload_code_file,
            inputs=[direct_file_upload],
            outputs=[direct_code_input, direct_file_path]
        )

        direct_fix_btn.click(
            fn=run_direct_think_and_fix,
            inputs=[direct_code_input, direct_file_path, direct_custom_notes, model_selector],
            outputs=[direct_blueprint_view, direct_diff_view, direct_status_bar]
        )

        direct_apply_btn.click(
            fn=apply_direct_fix_to_file,
            inputs=[direct_file_path],
            outputs=[direct_apply_status]
        )

        direct_revert_btn.click(
            fn=revert_direct_fix_file,
            inputs=[direct_file_path],
            outputs=[direct_apply_status]
        )

        design_btn.click(
            fn=design_new_feature,
            inputs=[feature_prompt, model_selector],
            outputs=[feature_output]
        )

        rag_search_btn.click(
            fn=query_rag_knowledge,
            inputs=[rag_query_input],
            outputs=[rag_results]
        )

        cli_run_btn.click(
            fn=run_web_terminal_command,
            inputs=[cli_input],
            outputs=[cli_output_box]
        )

        cli_input.submit(
            fn=run_web_terminal_command,
            inputs=[cli_input],
            outputs=[cli_output_box]
        )

        btn_help.click(
            fn=lambda: run_web_terminal_command("help"),
            inputs=[],
            outputs=[cli_output_box]
        )

        btn_health.click(
            fn=lambda: run_web_terminal_command("health"),
            inputs=[],
            outputs=[cli_output_box]
        )

        btn_scan.click(
            fn=lambda: run_web_terminal_command("scan D:\\Programing\\AIENGINEER\\Hotels"),
            inputs=[],
            outputs=[cli_output_box]
        )

        btn_rag.click(
            fn=lambda: run_web_terminal_command("rag SQL injection"),
            inputs=[],
            outputs=[cli_output_box]
        )

        btn_clear.click(
            fn=lambda: run_web_terminal_command("clear"),
            inputs=[],
            outputs=[cli_output_box]
        )

        run_video_btn.click(
            fn=run_video_to_web,
            inputs=[video_url_box, video_upload_box, custom_prompt_box, stack_selector, model_selector],
            outputs=[
                frames_gallery,
                video_analysis_md,
                code_page,
                code_navbar,
                code_hero,
                code_server,
                code_pkg,
                video_status_bar
            ]
        )

        export_btn.click(
            fn=run_export_generated_project,
            inputs=[export_dir_box],
            outputs=[export_status_md]
        )

        load_code_btn.click(
            fn=load_component_file,
            inputs=[ui_file_path],
            outputs=[ui_code_input]
        )

        modernize_btn.click(
            fn=run_modernize_ui,
            inputs=[ui_code_input, ui_file_path, ui_style_preset, ui_custom_notes, model_selector],
            outputs=[ui_analysis_summary, modernized_code_view, ui_status_bar]
        )

        apply_modern_btn.click(
            fn=apply_modernized_code_to_file,
            inputs=[ui_file_path],
            outputs=[modern_apply_status]
        )

        revert_modern_btn.click(
            fn=revert_modernized_file,
            inputs=[ui_file_path],
            outputs=[modern_apply_status]
        )

    return demo
