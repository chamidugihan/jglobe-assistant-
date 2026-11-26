# 🛡️ J-GLOBE AI Engineering & Security Sentinel

An enterprise-grade autonomous code auditor, OWASP cyber-security inspector, and safe auto-patcher powered by **Anthropic Claude 3.5 Sonnet**, **OpenAI GPT-4o**, **HuggingFace Embeddings (RAG)**, and **AST Code Heuristics**.

Designed for uncompromising, production-ready code evaluation, runtime crash prevention, and architectural refactoring.

---

## 🏛️ System Architecture

```mermaid
flowchart TD
    User["Developer / Enterprise Auditor"] --> InputPath["Local Project Path Input (e.g. D:\\Projects\\POS)"]
    InputPath --> Scanner["1. AST & Static Code Scanner"]
    
    Scanner --> Files["Extracted Source Files (.py, .js, .ts, .php, .sql, etc.)"]
    Scanner --> StaticAlerts["Pre-Scan Alerts (Hardcoded Secrets, eval(), raw SQL)"]
    
    Files --> RAG["2. HuggingFace RAG Engine (sentence-transformers)"]
    RAG --> Standards["OWASP Top 10 + SOLID Principles + Crash Prevention Rules"]
    
    Files & Standards --> AI["3. Dual-Engine LLM Auditor (Claude 3.5 Sonnet / GPT-4o)"]
    AI --> AuditReport["4. Structured Executive Audit Report & Health Score (0-100)"]
    
    AuditReport --> Decision{"Remediation Choice"}
    Decision -->|"One-Click Fix"| AutoPatcher["5. Safe Auto-Patcher & Diff Engine"]
    AutoPatcher --> Backup[".bak Auto-Backup Creation"]
    Backup --> Applied["Patch Applied Safely to Disk"]
    
    Decision -->|"New Feature / UI"| Architect["6. Principal Architect & UI Studio"]
```

---

## 🌟 Core Pillars & Capabilities

### 1. 🛡️ Deep Web & Cyber Security Audit (OWASP Top 10)
* **SQL Injection (SQLi):** Detects dynamic f-strings and raw string concatenations in database executions.
* **Secret Leakage:** Pinpoints hardcoded API keys, JWT secrets, passwords, and private tokens.
* **Broken Authentication & Access Control:** Identifies IDOR vulnerabilities, missing role checks, and exposed admin routes.
* **Remote Code Execution:** Flags dangerous functions (`eval()`, `exec()`, `os.system()`, `shell=True`).

### 2. 🚨 Crash Prevention & Resilience Engine
* **Null / None Pointer Dereferencing:** Identifies direct dictionary index lookups (`data['user']['key']`) and unvalidated object calls that crash servers under edge cases.
* **Unhandled I/O & Network Exceptions:** Enforces targeted `try-except` blocks around file I/O, database transactions, and third-party API calls.
* **Resource Leaks:** Flags unclosed database connection pools and dangling file handles.

### 3. 🏛️ Clean Code & OOP Refactoring (SOLID Principles)
* **Single Responsibility (SRP):** Recommends breaking 200+ line monolithic functions into clean, single-purpose modules.
* **Design Pattern Injection:** Suggests **Repository Pattern** for database isolation, **Factory Pattern** for payment/notification handling, and **Strategy Pattern** for dynamic calculations.
* **DRY Principles:** Identifies duplicated validation and business logic to centralize into reusable services.

### 4. ⚡ Safe One-Click Auto-Patcher with Automated Backups
* Generates standard **Git-style unified diffs** for side-by-side review before touching any code.
* Automatically creates a `.bak` backup copy of the original file prior to saving modifications.
* Provides a 1-click **Revert** feature to safely undo any patch.

### 5. 🧠 HuggingFace Embeddings RAG Knowledge Base
* Powered by `sentence-transformers/all-MiniLM-L6-v2`.
* Real-time semantic retrieval over indexed enterprise standards:
  - `owasp_top_10.json`
  - `clean_code_solid.json`
  - `crash_prevention.json`

---

## 📁 Project Structure

```text
JGLOBEASSISTANT/
├── src/
│   └── jglobe/
│       ├── __init__.py          # Package initialization
│       ├── config.py            # Multi-model config & API key loaders
│       ├── rag_engine.py        # HuggingFace sentence-transformers RAG
│       ├── scanner.py           # AST & static regex heuristic pre-scanner
│       ├── auditor.py           # Senior auditor agent (Claude 3.5 Sonnet / GPT-4o)
│       ├── patcher.py           # Safe diff generator & .bak backup patcher
│       └── app.py               # Enterprise Gradio multi-tab dashboard
├── knowledge_base/
│   ├── owasp_top_10.json        # OWASP Top 10 standards & remediations
│   ├── clean_code_solid.json    # SOLID & OOP design patterns
│   └── crash_prevention.json    # Crash heuristics & exception handling
├── main.py                      # Main entrypoint (CLI & Web UI launcher)
├── pyproject.toml               # UV package dependencies
├── .env.example                 # Environment variables template
├── .gitignore                   # Security exclusion rules
└── README.md                    # Project documentation
```

---

## 🚀 Quick Start Guide

### 1. Configure API Keys
Edit your `.env` file in the root folder:
```env
OPENAI_API_KEY=your_openai_api_key_here
ANTHROPIC_API_KEY=your_anthropic_api_key_here
```
*(At least one valid API key is required to perform AI reasoning).*

### 2. Launch the Web Dashboard
```bash
uv run python main.py
```
Open your browser at: **`http://127.0.0.1:7860`**

### 3. Run via Direct CLI (Alternative)
You can also run audits directly from the command line:
```bash
uv run python main.py --audit "D:\Projects\MyPOS" --model "gpt-4o-mini"
```

---

## 💻 Dashboard Tabs

1. **🔍 1. Codebase Auditor & Health Report:** Enter any local directory path on your PC to scan all files, view the overall Health Score (0-100), and inspect detailed severity cards with line numbers and remediations.
2. **⚡ 2. One-Click Auto-Patcher & Diff Review:** Select any affected file, preview the unified diff, and apply the patch with automated `.bak` backup protection.
3. **🎨 3. Security Architect & Feature Designer:** Instruct the assistant to design new secure features (e.g. rate-limiting, Argon2 auth, dark mode Tailwind dashboard).
4. **📚 4. RAG Standards Explorer:** Semantically search the internal HuggingFace knowledge base for security standards and clean code heuristics.

---

## 📄 License
This project is licensed under the [MIT License](LICENSE).
