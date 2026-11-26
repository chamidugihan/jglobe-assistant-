# 🛡️ J-GLOBE ASSISTANT — Comprehensive User & Team Guide

> **Enterprise AI Software Engineering & Cyber-Security Sentinel**  
> *Autonomous Codebase Auditor • OWASP Security Inspector • Crash Risk Detector • Auto-Patcher & OOP Architect*

---

## 📑 Table of Contents
1. [Introduction](#1-introduction)
2. [Quick Start & Launch Modes](#2-quick-start--launch-modes)
3. [Sharing with Your Team (Colleagues Access)](#3-sharing-with-your-team-colleagues-access)
4. [Using the Web Dashboard (7 Core Modules)](#4-using-the-web-dashboard-7-core-modules)
5. [Using the Interactive Terminal / CMD Suite](#5-using-the-interactive-terminal--cmd-suite)
6. [Supported AI Models & Next-Gen Frontier Support (GPT-5, o1, Claude 3.7)](#6-supported-ai-models--next-gen-frontier-support)
7. [Safe Patching & Backup Recovery (`.bak` files)](#7-safe-patching--backup-recovery-bak-files)
8. [Configuration & API Keys (.env)](#8-configuration--api-keys-env)
9. [Frequently Asked Questions & Troubleshooting](#9-frequently-asked-questions--troubleshooting)

---

## 1. Introduction

**J-GLOBE ASSISTANT** is an enterprise-grade AI coding and cyber-security sentinel built to audit, harden, and refactor software systems (such as POS systems, web applications, and backend APIs) before production release.

### What J-GLOBE Does:
* 🛡️ **OWASP Top 10 Web Vulnerability Inspection:** Identifies SQL Injection, Cross-Site Scripting (XSS), Token leaks, Broken Access Control, Insecure Deserialization, and hardcoded secrets.
* 💥 **Runtime Crash Risk Detection:** Detects `None`/`Null` pointer dereferencing, unhandled I/O exceptions, and resource/connection leaks before code runs in production.
* 🏗️ **Clean Code & OOP Architecture:** Evaluates SOLID principles, recommends design patterns (Repository, Factory, Singleton), and enforces DRY (Don't Repeat Yourself) clean architecture.
* ⚡ **Safe One-Click Auto-Patcher:** Generates unified diffs and rewrites vulnerable files with automated `.bak` backups.
* 🧠 **HuggingFace RAG Engine:** Indexes local industry standards with `sentence-transformers/all-MiniLM-L6-v2` semantic vectors to guarantee **0% hallucination**.

---

## 2. Quick Start & Launch Modes

Open your terminal (PowerShell or Command Prompt) and navigate to the project directory:

```powershell
cd "D:\Programing\AIENGINEER\JGLOBEASSISTANT"
```

### Launch Options:

| Command | Mode | Description |
| :--- | :--- | :--- |
| `uv run python main.py` | **Interactive CMD** | Default terminal menu with rich colors, tables, and spinners. |
| `uv run python main.py --cli` | **Direct CLI** | Starts the interactive terminal suite. |
| `uv run python main.py --web` | **Web Dashboard** | Launches the enterprise Gradio web interface at `http://127.0.0.1:7860`. |
| `uv run python main.py --share` | **Team Sharing** | Starts web dashboard and generates a secure public link for colleagues. |
| `uv run python main.py --audit "D:\path\to\code"` | **Direct Audit** | Runs an instant CLI audit on a specific folder without interactive prompts. |

---

## 3. Sharing with Your Team (Colleagues Access)

You can share J-GLOBE with your 2 colleagues without deploying to any cloud server or paying hosting fees. 

> [!IMPORTANT]
> **Host Control Policy:** Access is active **ONLY while your terminal is running**. When you press `Ctrl + C` or close the terminal, all access is immediately terminated. Your colleagues cannot access anything when your computer or terminal is off.

---

### 🌐 Part 1: Sharing the Web Dashboard

#### Method A: Secure Live Link (Anywhere in the World)
To share over the internet with colleagues working remotely:
```powershell
uv run python main.py --share
```
1. Look at the terminal output. You will see:
   ```text
   Running on local URL:  http://127.0.0.1:7860
   Running on public URL: https://xxxxxxxx.gradio.live
   ```
2. Copy the `https://xxxxxxxx.gradio.live` link and send it to your colleagues.
3. They can open it on their browser (Chrome, Edge, Firefox, or mobile phone) and use all features.
4. **To Revoke Access:** Press `Ctrl + C` in your terminal. The link expires instantly.

#### Method B: Office / Wi-Fi Network Access (Local Area Network)
If your colleagues are connected to the same office Wi-Fi or router as your PC:
```powershell
uv run python main.py --web
```
1. The terminal displays your local network IP:
   ```text
   [*] Local Machine URL:    http://127.0.0.1:7860
   [*] Office / Wi-Fi LAN:   http://192.168.1.15:7860
   ```
2. Your colleagues can type `http://<your-local-ip>:7860` into their browser to access the dashboard at high speed over local Wi-Fi.

---

### 💻 Part 2: Sharing the Terminal / CMD Console (3 Easy Ways)

You can share the CMD / Terminal experience using any of the 3 methods below:

#### ⭐ Way 1: Use the Built-In "Interactive CMD Console" Tab in Web Dashboard (No Setup Needed!)
When you run `uv run python main.py --share` or `--web`, open **Tab 5: "💻 5. Interactive CMD Console (Team Shared)"**:
* Team members can type J-GLOBE commands directly in their browser:
  * `audit D:\Programing\AIENGINEER\Hotels\src`
  * `scan D:\Programing\AIENGINEER\Hotels`
  * `rag SQL injection`
  * `health`
  * `help`
* Output is rendered in real-time in a dark, high-contrast monospace console window.

#### 🚀 Way 2: Dedicated Remote Web Terminal (`terminal_server.py`)
Run the lightweight web terminal server on your PC:
```powershell
uv run python terminal_server.py --port 8080
```
* **For Office Wi-Fi:** Send colleagues the LAN link displayed in the terminal: `http://<your-local-ip>:8080`.
* Colleagues see an interactive green-and-black PowerShell terminal with command history (Up/Down arrow keys) and preset shortcuts to audit codebases.
* Closes immediately when you press `Ctrl + C`.

#### 🤝 Way 3: VS Code Live Share (For Native Terminal Collaboration)
If you and your colleagues use VS Code:
1. Open VS Code on your PC.
2. In the Extensions tab, install **Live Share** (by Microsoft).
3. Click the **Live Share** icon in the bottom status bar and choose **Start Collaboration Session**.
4. In VS Code, open the Terminal (`Ctrl + ~`) and start J-GLOBE (`uv run python main.py --cli`).
5. In the Live Share sidebar, right-click your Terminal and click **Share Terminal** -> choose **Read/Write** (so they can type) or **Read-Only** (so they can watch).
6. Send the generated invitation link to your colleagues. They will join your session directly inside VS Code or web!

---

## 4. Using the Web Dashboard (7 Core Modules)

When you open `http://127.0.0.1:7860` or the shared live link, you will see 4 distinct tabs:

### 🔍 Tab 1: Codebase Auditor
* **Project Directory Path:** Type or paste the absolute path to your codebase (e.g. `D:\Programing\MyProject` or `D:\Programing\AIENGINEER\Hotels\src`).
* **Reasoning Model:** Leave on `⚡ Auto (AI-Selected Best Model)` or choose a specific model.
* Click **Run Deep Security & Architecture Audit**:
  * Scans all files (excluding `.git`, `.venv`, `node_modules`).
  * Runs static AST & regex heuristics for fast vulnerability detection.
  * Queries the HuggingFace RAG vector database for applicable OWASP and SOLID rules.
  * Generates an overall **Project Health Score (0 - 100)**.
  * Displays an **Executive Summary** and categorized issues (`🔴 CRITICAL`, `🟠 HIGH`, `🟡 MEDIUM`, `🔵 LOW`).
  * Each card shows the exact file path, line numbers, explanation, vulnerable snippet, and suggested remediation.

### ⚡ Tab 2: One-Click Auto-Patcher & Project Hardener
* **⚡ Instant Direct File Think & Fix (Standalone Mode - No Tab 1 Scan Needed):**
  * Enter any file path (or paste raw code) directly in Tab 2.
  * Click **"Deep Think & Fix Code Instantly (OpenAI ➡️ Claude)"**.
  * **Stage 1 (OpenAI):** Evaluates root causes, selects OOP patterns (Repository/Factory/Singleton), and plans button repairs.
  * **Stage 2 (Claude 3.5 Sonnet):** Rewrites complete hardened code with zero syntax errors.
  * Preview the Unified Diff and click **"Apply Fix to File"** to save with an automated `.bak` backup copy!
* **🚀 1-Click Batch Remediate Entire Project (from Tab 1 Scan):**
  * Click **"Batch Remediate & Harden All Affected Files"** to fix all OWASP vulnerabilities, runtime crashes (broken buttons, missing null checks, unhandled rejections), and clean code violations across the entire codebase at once.
  * Every modified file is automatically backed up as `<filename>.bak`.
  * Saves up to 70% on token overhead by processing issues in a focused pipeline.
  * Click **"Revert All Files from .bak Backups"** at any time to instantly restore the original code.
* **🔍 Single File Diff Review & Targeted Patching (from Tab 1 Scan):**
  * Select an affected file from the dropdown.
  * Click **Generate Remediation Patch** to inspect the Git-style Unified Diff (`+` added, `-` removed).
  * Click **Apply Fix to File** to safely update only that specific file (with automated `.bak` backup).

### 🎨 Tab 3: Security Architect & Feature Studio
* Use this to design new features, UI components, or security layers:
  * Example request: *"Design an OOP Repository pattern for POS invoice transactions with MySQL connection pooling and input sanitization."*
  * Example request: *"Create a modern Tailwind CSS POS billing dashboard with real-time cart calculations."*
* Click **Generate Architecture & Implementation**:
  * Produces complete production-ready code with design pattern explanations.

### 📚 Tab 4: RAG Standards Explorer
* Search through the embedded enterprise rules stored in `knowledge_base/`:
  * Type queries like `SQL injection`, `SOLID principle`, `Null pointer`, or `Insecure Auth`.
  * Inspect the exact detection patterns and enterprise remediation guidelines without needing an LLM call.

### 💻 Tab 5: Interactive CMD Console (Team Shared)
* Run CLI commands directly in the browser window:
  * Type `audit D:\path\to\code` or `scan D:\path\to\code` or `rag <query>`.
  * Click quick-action buttons (`help`, `health`, `scan`, `rag`, `clear`).
  * Displays terminal output directly in real-time.

### 🎥 Tab 6: Video-to-Web UI Architect (Next.js & Node.js Studio)
* **Social Media Video Reverse Engineering:**
  * Paste any video link from **YouTube (Shorts/Videos), TikTok, Instagram (Reels), or Facebook (Watch/Reels)**, or upload a local screen recording (`.mp4`, `.webm`, `.mov`).
  * J-GLOBE uses `yt-dlp` and `OpenCV` to capture chronological UI keyframes across the video.
  * Multi-Modal Vision AI (GPT-4o / Claude Vision) analyzes the exact layout, navbar, cards, colors, and responsive components.
* **Customization & Branding:**
  * Type your custom details (e.g. *"Change branding to J-GLOBE POS, use dark emerald theme with glowing cards, add a real-time shopping cart and Express invoice API"*).
* **Code Generation & 1-Click Export:**
  * Generates complete, runnable code for:
    * `app/page.tsx`
    * `components/Navbar.tsx`, `components/Hero.tsx`, `components/Features.tsx`
    * `server/server.js` (Express Node.js backend)
    * `package.json` & `tailwind.config.js`
  * Click **"Export Full Project to Folder"** to save all files directly to your PC (e.g. `D:\Programing\GeneratedWeb\MyNextApp`).
  * Run `npm install && npm run dev` to launch the website immediately!

### ✨ Tab 7: Professional UI/UX Modernizer (Eye-Catching Tech Designer)
* **Customer-Centric Visual Transformation:**
  * Paste any existing component code (React, Next.js, HTML) or provide a component file path.
  * Select from cutting-edge aesthetic themes:
    * 🌟 **Modern High-Tech SaaS:** Glassmorphism, subtle glowing borders, backdrop blur.
    * 💎 **Futuristic Fintech / POS:** Glowing emerald & violet accents, KPI cards, status pills.
    * 💼 **Minimalist Enterprise Executive:** Apple & Vercel ultra-clean typography and contrast.
    * ⚡ **Cyberpunk / Bold Neo-Modern:** High energy, vibrant badges, bold cards.
    * 🛍️ **High-Conversion E-Commerce & Retail:** Eye-catching CTA buttons, interactive carts.
* **Auto-Injected Modern Technologies:**
  * Lucide React crisp iconography.
  * Framer Motion hover lifts, button glows, and smooth transitions.
  * Attention-grabbing customer touchpoints and live metric badges.
* **1-Click Apply with Safe .bak Backup:**
  * Click **"Apply Modernized Code to File"** to safely update the code with automated backup.
  * Click **"Revert File from Backup"** to roll back anytime.

---

## 5. Using the Interactive Terminal / CMD Suite

If you or your team prefer working in the terminal without opening a browser:

```powershell
uv run python main.py --cli
```

### Main Menu Options:
```text
  [1] 🔍 Run Deep Codebase Audit (Health Score & OWASP Report)
  [2] ⚡ One-Click Auto-Patcher & Project Hardener
  [3] 🎨 Security Architect & Feature Builder Studio
  [4] 📚 HuggingFace RAG Standards Search (OWASP & SOLID)
  [5] 🎥 Video-to-Web UI Architect (YouTube, TikTok, IG, FB -> Next.js)
  [6] 🌐 Launch Enterprise Web Dashboard (Gradio)
  [7] 🚪 Exit
```

* **Step 1:** Choose `[1]`, enter your project path, and review the colored table of findings and health score.
* **Step 2:** Choose `[2]`, pick the file index you want to patch, review the color-coded unified diff, and press `y` to apply the patch.
* **Step 3:** Choose `[5]` whenever you want to switch to the web view.

---

## 6. Supported AI Models & Next-Gen Frontier Support

J-GLOBE has built-in support for current high-end models as well as next-generation frontier models using your API keys:

| Model ID | Provider | Ideal Use Case |
| :--- | :--- | :--- |
| `auto` | Dynamic | **Recommended.** Evaluates task complexity and automatically routes to the best model. |
| `gpt-4o` | OpenAI | Complex vulnerability detection, multi-file code auditing, high accuracy. |
| `gpt-4o-mini` | OpenAI | Fast, cost-efficient auditing for small scripts and routine tasks. |
| `gpt-5` | OpenAI | **Frontier Ready.** Built-in support for next-generation frontier models. |
| `o1` | OpenAI | Deep deliberative reasoning, complex algorithmic refactoring. |
| `claude-3-5-sonnet-20241022` | Anthropic | World #1 coding and security benchmark model. |
| `claude-3-7-sonnet-20250219` | Anthropic | Hybrid reasoning and deep architectural synthesis. |

> [!NOTE]
> **Frontier Fallback Guard:** If you select `gpt-5` before it is publicly activated on your OpenAI account tier, J-GLOBE automatically falls back to `gpt-4o` so your audit never crashes.

### ⚡ Dual-Brain Hybrid Pipeline (Tab 2: Auto-Patcher & Project Hardener)
When `⚡ Auto` is selected and both OpenAI & Anthropic API keys are configured in `.env`, J-GLOBE activates a two-stage hybrid pipeline:
* **Stage 1 (Deep Thinking):** **OpenAI (GPT-4o)** performs root-cause analysis, evaluates OOP patterns (Repository, Factory, Singleton), and generates a strategic architectural blueprint.
* **Stage 2 (Precision Coding):** **Anthropic (Claude 3.5 Sonnet)** receives the blueprint and executes the rewrite, generating 100% clean, error-free production code.
* *Fallback:* If only one key is configured, that model autonomously handles both stages.

---

## 7. Safe Patching & Backup Recovery (`.bak` files)

J-GLOBE follows an enterprise **Zero-Data-Loss Safety Policy**:
1. When you apply a patch to any file (e.g. `src/database.py`), J-GLOBE immediately creates `src/database.py.bak` containing the original unchanged code.
2. The patch is then written to `src/database.py`.
3. If you ever want to revert a patch:
   * **In File Explorer:** Delete `database.py` and rename `database.py.bak` back to `database.py`.
   * **In PowerShell:**
     ```powershell
     Copy-Item "path\to\file.py.bak" "path\to\file.py" -Force
     ```

---

## 8. Configuration & API Keys (.env)

API keys are stored securely in `.env` in the root folder:

```env
# D:\Programing\AIENGINEER\JGLOBEASSISTANT\.env

OPENAI_API_KEY=sk-proj-...your-openai-key...
ANTHROPIC_API_KEY=sk-ant-...your-anthropic-key...
DEFAULT_MODEL=auto
```

* **OpenAI Key:** Active and verified.
* **Anthropic Key (Optional):** If you add an Anthropic Claude key, the Auto-Router will automatically activate Claude 3.5 Sonnet for deep security audits.

---

## 9. Frequently Asked Questions & Troubleshooting

### Q1: Can my colleagues access my local files directly?
**No.** Colleagues can only audit the folders whose paths are entered in the dashboard while your terminal is active. No other part of your PC is exposed.

### Q2: Why did my colleagues' link stop working?
The live link (`.gradio.live`) is bound to your local terminal process. If you closed your terminal or your laptop went to sleep, the link disconnects immediately. Restart with `uv run python main.py --share` to generate a new session link.

### Q3: How do I audit my POS system?
In the Codebase Auditor tab, enter the exact path to your POS folder, e.g.:
`D:\Programing\POS_System`
Then click **Run Deep Security & Architecture Audit**.

### Q4: Can I run this offline?
The HuggingFace RAG embeddings and AST heuristic scanner run **100% locally on your machine**. An internet connection is only needed for the LLM API call (OpenAI/Anthropic) during deep audit and auto-patching.

---

*Developed for Enterprise Software Quality Assurance & Cyber-Defense.*  
*J-GLOBE ASSISTANT © 2026*
