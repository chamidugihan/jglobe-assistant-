import json
from typing import List, Dict, Any, Optional
from .config import get_openai_client, get_anthropic_client
from .rag_engine import rag_engine
from .model_router import model_router

SYSTEM_PROMPT = """
You are the J-GLOBE Principal Software Architect & Lead Cyber-Security Auditor.
Your standards are rigorous, uncompromising, and strictly aligned with enterprise-grade industry engineering practices.

CORE MISSION:
You analyze production software codebases to identify:
1. Web & Application Security Vulnerabilities (OWASP Top 10: SQLi, XSS, CSRF, IDOR, Token leaks, Insecure Auth, SSRF, Deserialization).
2. Runtime Crash Risks & Fatal Bugs (Null/None pointer dereferencing, unhandled exceptions in I/O, resource/connection leaks, race conditions).
3. Clean Code & OOP Architectural Flaws (Spaghetti procedural code, violation of SOLID principles, missing design patterns like Repository/Factory/Singleton, code duplication - DRY).

STRICT OPERATIONAL RULES:
- ZERO HALLUCINATIONS: Every vulnerability, bug, or design flaw you report MUST be based on actual code present in the provided files.
- EXACT LOCATION: Always provide the EXACT Relative File Path and exact Line Number(s).
- SEVERITY RATING: Use CRITICAL, HIGH, MEDIUM, or LOW strictly based on impact.
- ACTIONABLE REMEDIATION: For every issue, provide the exact, production-ready fixed code snippet (no placeholders, no ellipses like '...rest of code...', no pseudo-code).
- CITATIONS: Reference relevant industry standards (e.g. OWASP-A01, SOLID-SRP, PEP8) retrieved from the knowledge base.
"""

class CodeAuditor:
    """
    Multi-model audit agent orchestrating OpenAI (GPT-4o) and Anthropic (Claude 3.5 Sonnet)
    with intelligent automated routing.
    """
    def __init__(self):
        pass

    def run_audit(self, files: List[Dict[str, Any]], model_id: str = "auto") -> Dict[str, Any]:
        """
        Executes deep security and code quality audit over scanned files.
        """
        if not files:
            return {"error": "No files provided for audit."}

        # Select model via intelligent router
        effective_model, routing_note = model_router.select_best_model(task_type="audit", requested_model=model_id)
        is_anthropic = "claude" in effective_model.lower()
        
        # Prepare codebase context
        file_summaries = []
        code_payload = []
        for f in files[:15]:
            rel_path = f["relative_path"]
            content = f["content"]
            lines = content.splitlines()
            numbered_content = "\n".join([f"{i+1:4d} | {line}" for i, line in enumerate(lines[:300])])
            code_payload.append(f"=== FILE: {rel_path} ===\n{numbered_content}\n")
            file_summaries.append(f"- {rel_path} ({f['line_count']} lines)")

        code_text = "\n".join(code_payload)

        # Retrieve relevant RAG standards based on content keywords
        rag_query = f"SQL injection XSS password secret authentication error handling OOP refactoring in {', '.join(file_summaries)}"
        retrieved_standards = rag_engine.retrieve_standards(rag_query, top_k=4)
        rag_context = "\n".join([
            f"[{s['id']}] {s['name']} ({s['category']}): {s['description']}\nRemediation guideline: {s['remediation']}"
            for s in retrieved_standards
        ])

        user_prompt = f"""
AUDIT REQUEST:
Review the following source files from the project.
Identify:
1. Critical Web Security Vulnerabilities (OWASP Top 10).
2. Crash Risks & Unhandled Runtime Exceptions.
3. Clean Code & OOP Architectural Improvements.

=== RAG KNOWLEDGE BASE (APPLICABLE ENTERPRISE STANDARDS) ===
{rag_context}

=== SOURCE CODE FILES (WITH LINE NUMBERS) ===
{code_text}

OUTPUT FORMAT:
Respond with a JSON object strictly following this structure:
{{
  "project_health_score": <Integer between 0 and 100>,
  "executive_summary": "<Concise 2-3 sentence overview of project quality and critical risks>",
  "issues": [
    {{
      "file": "<relative file path>",
      "line": "<line number or line range, e.g. 45 or 45-52>",
      "severity": "<CRITICAL | HIGH | MEDIUM | LOW>",
      "category": "<Security (OWASP) | Crash Risk | OOP / Clean Code Architecture>",
      "title": "<Short descriptive title>",
      "description": "<Detailed explanation of the risk and why it fails industry standards>",
      "vulnerable_code": "<The exact lines from the code>",
      "remediation_code": "<The exact corrected, safe production code>"
    }}
  ]
}}
IMPORTANT: Return ONLY the JSON object. Do not include markdown code block backticks like ```json or any prefix text.
"""

        try:
            if is_anthropic:
                client = get_anthropic_client()
                if not client:
                    return {"error": "Anthropic API Key is not configured. Please set ANTHROPIC_API_KEY in your .env file or choose an OpenAI model."}
                
                response = client.messages.create(
                    model=effective_model,
                    max_tokens=4000,
                    system=SYSTEM_PROMPT,
                    messages=[{"role": "user", "content": user_prompt}]
                )
                raw_text = response.content[0].text.strip()
            else:
                client = get_openai_client()
                if not client:
                    return {"error": "OpenAI API Key is not configured. Please set OPENAI_API_KEY in your .env file."}
                
                # Check for reasoning models (o1/o3) which do not support temperature
                openai_kwargs = {
                    "model": effective_model,
                    "messages": [
                        {"role": "system", "content": SYSTEM_PROMPT},
                        {"role": "user", "content": user_prompt}
                    ]
                }
                if not ("o1" in effective_model.lower() or "o3" in effective_model.lower()):
                    openai_kwargs["temperature"] = 0.2

                try:
                    response = client.chat.completions.create(**openai_kwargs)
                except Exception as api_err:
                    # If frontier model like gpt-5 is requested but not yet available on key tier, fallback gracefully
                    if "model_not_found" in str(api_err).lower() or "does not exist" in str(api_err).lower():
                        effective_model = "gpt-4o"
                        routing_note = f"Fallback to GPT-4o (Frontier model not yet active on API tier: {str(api_err)[:60]}...)"
                        openai_kwargs["model"] = effective_model
                        openai_kwargs["temperature"] = 0.2
                        response = client.chat.completions.create(**openai_kwargs)
                    else:
                        raise api_err

                raw_text = response.choices[0].message.content.strip()

            if raw_text.startswith("```json"):
                raw_text = raw_text[7:]
            if raw_text.startswith("```"):
                raw_text = raw_text[3:]
            if raw_text.endswith("```"):
                raw_text = raw_text[:-3]

            data = json.loads(raw_text.strip())
            data["model_used"] = effective_model
            data["routing_note"] = routing_note
            return data
        except Exception as e:
            return {"error": f"Audit execution failed on model '{effective_model}': {str(e)}"}

    def _generate_deep_thinking_blueprint(self, file_path: str, file_content: str, issues_summary: str) -> Optional[str]:
        """
        STAGE 1: Uses OpenAI Deep Reasoning (GPT-4o) to architect a comprehensive
        remediation plan, OOP patterns, and security strategy before code is written.
        """
        openai_client = get_openai_client()
        if not openai_client:
            return None

        deep_think_prompt = f"""
ROLE: Lead Software Architect & Cyber-Security Strategist.
Perform DEEP ARCHITECTURAL THINKING for remediating this file.

Target File: {file_path}

Identified Vulnerabilities & Crash Bugs:
{issues_summary}

Source Code:
```
{file_content}
```

DELIBERATIVE THINKING INSTRUCTIONS:
1. Root Cause Analysis: Identify why these crashes, promise rejections, or security risks occur.
2. OOP & Design Pattern Strategy: Determine the best OOP architecture (e.g., Repository Pattern, Strategy, Factory, Singleton, SRP) to organize the code cleanly.
3. Feature & Button Preservation Plan: How to repair broken buttons, handlers, or PDF/API interactions without removing or omitting any feature.
4. Step-by-Step Remediation Blueprint: Provide a concise, highly specific architectural blueprint that the code generator will implement.
"""
        try:
            openai_kwargs = {
                "model": "gpt-4o",
                "messages": [
                    {"role": "system", "content": "You are a master software architect. Produce precise, high-level remediation blueprints."},
                    {"role": "user", "content": deep_think_prompt}
                ],
                "temperature": 0.2
            }
            res = openai_client.chat.completions.create(**openai_kwargs)
            return res.choices[0].message.content.strip()
        except Exception:
            return None

    def generate_full_file_patch(self, file_path: str, file_content: str, issues: List[Dict[str, Any]], model_id: str = "auto") -> Dict[str, Any]:
        """
        Generates a complete rewritten, secure, and clean version of the target file resolving the selected issues.
        Supports Dual-Brain Hybrid Pipeline: OpenAI Deep Thinking (Stage 1) -> Claude Precision Code (Stage 2).
        """
        effective_model, routing_note = model_router.select_best_model(task_type="patch", requested_model=model_id)
        is_anthropic = "claude" in effective_model.lower()
        creds = model_router.get_available_credentials()

        issues_summary = "\n".join([
            f"- Line {iss.get('line')}: [{iss.get('severity')}] {iss.get('title')} -> {iss.get('description')}"
            for iss in issues
        ])

        # Dual-Brain Pipeline: Stage 1 (OpenAI Deep Thinking Blueprint)
        blueprint = ""
        if creds.get("openai") and (is_anthropic or model_id == "auto"):
            blueprint = self._generate_deep_thinking_blueprint(file_path, file_content, issues_summary)
            if blueprint and is_anthropic:
                routing_note = "⚡ Dual-Brain Pipeline: OpenAI Deep Thinking (Stage 1) ➡️ Claude 3.5 Sonnet Precision Code (Stage 2)"

        if blueprint:
            prompt = f"""
TASK: REMEDIATE AND REFACTOR CODE FILE (TWO-STAGE DUAL-BRAIN EXECUTION)
Target File: {file_path}

=== STAGE 1: OPENAI STRATEGIC ARCHITECTURAL BLUEPRINT ===
{blueprint}

=== IDENTIFIED ISSUES TO FIX ===
{issues_summary}

=== ORIGINAL FILE CONTENT ===
```
{file_content}
```

INSTRUCTIONS:
1. Implement the Strategic Architectural Blueprint with 100% precision using clean OOP principles and modern design patterns.
2. PRESERVE AND REPAIR USER INTENT & FUNCTIONALITY: Never delete or remove any buttons, handlers, or business features (such as PDF preview/generation/download buttons, checkout actions, or API integrations). If a button or function fails or causes a crash (e.g. unhandled Promise rejections, null/undefined properties, missing Blob/URL handling, DOM nulls), REPAIR the underlying implementation completely so it works 100% safely and reliably.
3. Eliminate all vulnerabilities (SQL injection, XSS, hardcoded secrets, unhandled I/O exceptions, resource leaks).
4. Do NOT leave placeholders or omissions. Return the 100% complete file ready to be saved.
5. Return ONLY the code inside a ```code fence or bare text.
"""
        else:
            prompt = f"""
TASK: REMEDIATE AND REFACTOR CODE FILE
Target File: {file_path}

Identified Issues to Fix:
{issues_summary}

Original File Content:
```
{file_content}
```

INSTRUCTIONS:
1. Rewrite the entire file incorporating all necessary security fixes, exception handling, and clean code principles.
2. PRESERVE AND REPAIR USER INTENT & FUNCTIONALITY: Never delete or remove any buttons, handlers, or business features (such as PDF preview/generation/download buttons, checkout actions, or API integrations). If a button or function fails or causes a crash (e.g. unhandled Promise rejections, null/undefined properties, missing Blob/URL handling, DOM nulls), REPAIR the underlying implementation completely so it works 100% safely and reliably.
3. Eliminate all vulnerabilities (SQL injection, XSS, hardcoded secrets, unhandled I/O exceptions, resource leaks).
4. Do NOT leave placeholders or omissions. Return the 100% complete file ready to be saved.
5. Return ONLY the code inside a ```code fence or bare text.
"""

        try:
            if is_anthropic:
                client = get_anthropic_client()
                if not client:
                    return {"error": "Anthropic API Key not configured."}
                res = client.messages.create(
                    model=effective_model,
                    max_tokens=4000,
                    system="You are an expert code remediator. You rewrite code files cleanly and securely.",
                    messages=[{"role": "user", "content": prompt}]
                )
                content = res.content[0].text.strip()
            else:
                client = get_openai_client()
                if not client:
                    return {"error": "OpenAI API Key not configured."}
                
                openai_kwargs = {
                    "model": effective_model,
                    "messages": [
                        {"role": "system", "content": "You are an expert code remediator. You rewrite code files cleanly and securely."},
                        {"role": "user", "content": prompt}
                    ]
                }
                if not ("o1" in effective_model.lower() or "o3" in effective_model.lower()):
                    openai_kwargs["temperature"] = 0.1

                try:
                    res = client.chat.completions.create(**openai_kwargs)
                except Exception as api_err:
                    if "model_not_found" in str(api_err).lower() or "does not exist" in str(api_err).lower():
                        effective_model = "gpt-4o"
                        routing_note = f"Fallback to GPT-4o ({str(api_err)[:60]}...)"
                        openai_kwargs["model"] = effective_model
                        openai_kwargs["temperature"] = 0.1
                        res = client.chat.completions.create(**openai_kwargs)
                    else:
                        raise api_err

                content = res.choices[0].message.content.strip()

            if content.startswith("```"):
                parts = content.split("\n", 1)
                if len(parts) > 1:
                    content = parts[1]
                if content.endswith("```"):
                    content = content[:-3]

            return {
                "success": True, 
                "patched_content": content.strip(),
                "model_used": effective_model,
                "routing_note": routing_note
            }
        except Exception as e:
            return {"error": f"Failed to generate patch: {str(e)}"}

    def direct_think_and_fix(
        self,
        file_path_or_name: str,
        file_content: str,
        custom_instructions: str = "",
        model_id: str = "auto"
    ) -> Dict[str, Any]:
        """
        Standalone Direct Think & Fix Pipeline.
        Takes any file or raw code directly, executes OpenAI Deep Thinking (Stage 1) to identify
        vulnerabilities, crash risks, and OOP architecture improvements, then uses Claude 3.5 Sonnet
        (Stage 2) to rewrite the complete, hardened production code.
        """
        effective_model, routing_note = model_router.select_best_model(task_type="patch", requested_model=model_id)
        is_anthropic = "claude" in effective_model.lower()
        creds = model_router.get_available_credentials()

        # Step 1: Query RAG for enterprise standards based on keywords in code
        rag_query = f"SQL injection XSS password secret authentication error handling null pointer OOP refactoring in {file_path_or_name}"
        retrieved_standards = rag_engine.retrieve_standards(rag_query, top_k=3)
        rag_context = "\n".join([
            f"[{s['id']}] {s['name']} ({s['category']}): {s['description']}\nRemediation guideline: {s['remediation']}"
            for s in retrieved_standards
        ])

        # Step 2: Stage 1 Deep Thinking (OpenAI)
        issues_summary = custom_instructions if custom_instructions.strip() else "Comprehensive audit: eliminate crash risks (null pointer/unhandled rejections), harden OWASP security, and apply clean OOP architecture."
        blueprint = self._generate_deep_thinking_blueprint(file_path_or_name, file_content, f"{issues_summary}\n\nApplicable RAG Standards:\n{rag_context}")

        # Step 3: Stage 2 Precision Code Generation (Claude 3.5 Sonnet or OpenAI fallback)
        if blueprint:
            prompt = f"""
TASK: COMPLETE DIRECT REFACTORING & CODE HARDENING (TWO-STAGE DUAL-BRAIN PIPELINE)
Target File: {file_path_or_name}

=== STAGE 1: OPENAI STRATEGIC ARCHITECTURAL & SECURITY BLUEPRINT ===
{blueprint}

=== APPLICABLE ENTERPRISE RAG STANDARDS ===
{rag_context}

=== ORIGINAL SOURCE CODE ===
```
{file_content}
```

INSTRUCTIONS:
1. Implement the Strategic Blueprint with 100% precision.
2. PRESERVE AND REPAIR ALL USER INTENT & FEATURES: Never delete or strip out buttons, handlers, or business features (such as PDF preview/generation/download buttons, checkout actions, or API integrations). If a button or function fails or causes a crash, REPAIR the underlying implementation completely so it works 100% safely and reliably.
3. Apply clean OOP Design Patterns (e.g., Repository Pattern, Factory, Singleton, SRP) where appropriate.
4. Eliminate all vulnerabilities (SQL injection, XSS, hardcoded secrets, unhandled I/O exceptions, resource leaks).
5. Do NOT leave placeholders or omissions. Return the 100% complete, runnable file ready to be saved.
6. Return ONLY the code inside a ```code fence or bare text.
"""
        else:
            prompt = f"""
TASK: DIRECT REFACTORING & CODE HARDENING
Target File: {file_path_or_name}

=== ORIGINAL SOURCE CODE ===
```
{file_content}
```

INSTRUCTIONS:
1. Audit, clean, and harden this code. Fix all crash risks (null checks, unhandled promises) and OWASP security vulnerabilities.
2. PRESERVE AND REPAIR ALL BUTTONS & FEATURES (PDF generation, checkout, etc.) without removing any feature.
3. Apply clean OOP architecture and error handling.
4. Return the 100% complete file ready to be saved.
5. Return ONLY the code inside a ```code fence or bare text.
"""

        try:
            if is_anthropic:
                client = get_anthropic_client()
                if not client:
                    return {"error": "Anthropic API Key not configured."}
                res = client.messages.create(
                    model=effective_model,
                    max_tokens=4000,
                    system="You are an expert code remediator. You rewrite code files cleanly and securely.",
                    messages=[{"role": "user", "content": prompt}]
                )
                content = res.content[0].text.strip()
            else:
                client = get_openai_client()
                if not client:
                    return {"error": "OpenAI API Key not configured."}
                openai_kwargs = {
                    "model": effective_model,
                    "messages": [
                        {"role": "system", "content": "You are an expert code remediator. You rewrite code files cleanly and securely."},
                        {"role": "user", "content": prompt}
                    ]
                }
                if not ("o1" in effective_model.lower() or "o3" in effective_model.lower()):
                    openai_kwargs["temperature"] = 0.1
                res = client.chat.completions.create(**openai_kwargs)
                content = res.choices[0].message.content.strip()

            if content.startswith("```"):
                parts = content.split("\n", 1)
                if len(parts) > 1:
                    content = parts[1]
                if content.endswith("```"):
                    content = content[:-3]

            routing_final = "⚡ Dual-Brain Pipeline: OpenAI Deep Thinking (Stage 1) ➡️ Claude 3.5 Sonnet Precision Code (Stage 2)" if (blueprint and is_anthropic) else routing_note

            return {
                "success": True,
                "blueprint": blueprint or "Direct reasoning applied.",
                "patched_content": content.strip(),
                "model_used": effective_model,
                "routing_note": routing_final
            }
        except Exception as e:
            return {"error": f"Direct Think & Fix failed: {str(e)}"}

    def batch_remediate_project(self, files: List[Dict[str, Any]], issues: List[Dict[str, Any]], model_id: str = "auto") -> Dict[str, Any]:
        """
        Remediates and hardens all affected files in a single automated batch process.
        Creates .bak backups for every affected file and safely writes clean, hardened code.
        """
        if not issues or not files:
            return {"error": "No issues or files provided for batch remediation."}

        # Find distinct affected files
        affected_file_paths = sorted(list(set(iss.get("file") for iss in issues if iss.get("file"))))
        if not affected_file_paths:
            return {"error": "No affected files identified in issues list."}

        remediated_results = []
        failed_results = []

        for rel_path in affected_file_paths:
            file_obj = next((f for f in files if f.get("relative_path") == rel_path), None)
            if not file_obj:
                failed_results.append({"file": rel_path, "error": "File not found in scan data."})
                continue

            file_issues = [iss for iss in issues if iss.get("file") == rel_path]
            abs_path = file_obj.get("absolute_path")
            content = file_obj.get("content", "")

            # Generate patch
            patch_res = self.generate_full_file_patch(rel_path, content, file_issues, model_id=model_id)
            if "error" in patch_res or not patch_res.get("success"):
                failed_results.append({"file": rel_path, "error": patch_res.get("error", "Patch generation failed")})
                continue

            patched_content = patch_res["patched_content"]

            # Safely apply patch with .bak backup
            from .patcher import code_patcher
            apply_res = code_patcher.apply_patch(abs_path, patched_content)
            if apply_res.get("success"):
                remediated_results.append({
                    "file": rel_path,
                    "absolute_path": abs_path,
                    "backup_path": apply_res.get("backup_path"),
                    "issues_fixed": len(file_issues),
                    "model_used": patch_res.get("model_used")
                })
            else:
                failed_results.append({"file": rel_path, "error": apply_res.get("error")})

        return {
            "success": len(remediated_results) > 0,
            "total_affected": len(affected_file_paths),
            "total_remediated": len(remediated_results),
            "total_failed": len(failed_results),
            "remediated": remediated_results,
            "failed": failed_results,
            "message": f"Successfully hardened and patched {len(remediated_results)} of {len(affected_file_paths)} affected files (all backed up with .bak)."
        }

    def design_architecture_or_feature(self, user_request: str, project_context: str, model_id: str = "auto") -> Dict[str, Any]:
        """
        Architects modern features, clean OOP classes, or secure UI designs based on user request.
        """
        effective_model, routing_note = model_router.select_best_model(task_type="architecture", requested_model=model_id)
        is_anthropic = "claude" in effective_model.lower()

        prompt = f"""
PROJECT ARCHITECTURE & FEATURE DESIGN REQUEST:
User Request: {user_request}

Existing Project Context:
{project_context}

Provide a complete, production-grade architectural specification and implementation code:
1. Clean OOP Design Patterns (e.g. Repository, Factory, Singleton) where applicable.
2. Defensive Cyber Security Controls (Sanitization, Auth, Rate Limiting).
3. Complete Implementation Code (HTML/Tailwind/React UI or Python/Node Backend).
"""
        try:
            if is_anthropic:
                client = get_anthropic_client()
                if not client:
                    return {"error": "Anthropic API Key not configured."}
                res = client.messages.create(
                    model=effective_model,
                    max_tokens=4000,
                    system=SYSTEM_PROMPT,
                    messages=[{"role": "user", "content": prompt}]
                )
                return {
                    "result": res.content[0].text.strip(),
                    "model_used": effective_model,
                    "routing_note": routing_note
                }
            else:
                client = get_openai_client()
                if not client:
                    return {"error": "OpenAI API Key not configured."}
                
                openai_kwargs = {
                    "model": effective_model,
                    "messages": [
                        {"role": "system", "content": SYSTEM_PROMPT},
                        {"role": "user", "content": prompt}
                    ]
                }
                if not ("o1" in effective_model.lower() or "o3" in effective_model.lower()):
                    openai_kwargs["temperature"] = 0.3

                try:
                    res = client.chat.completions.create(**openai_kwargs)
                except Exception as api_err:
                    if "model_not_found" in str(api_err).lower() or "does not exist" in str(api_err).lower():
                        effective_model = "gpt-4o"
                        routing_note = f"Fallback to GPT-4o ({str(api_err)[:60]}...)"
                        openai_kwargs["model"] = effective_model
                        openai_kwargs["temperature"] = 0.3
                        res = client.chat.completions.create(**openai_kwargs)
                    else:
                        raise api_err

                return {
                    "result": res.choices[0].message.content.strip(),
                    "model_used": effective_model,
                    "routing_note": routing_note
                }
        except Exception as e:
            return {"error": f"Feature generation failed: {str(e)}"}

    def modernize_ui_component(
        self,
        component_code: str,
        style_preset: str = "Modern High-Tech SaaS (Glassmorphism & Subtle Glow)",
        custom_instructions: str = "",
        model_id: str = "auto"
    ) -> Dict[str, Any]:
        """
        Re-skins and modernizes UI components into eye-catching, customer-converting,
        technological designs using modern Tailwind CSS, Lucide icons, and Framer Motion.
        """
        effective_model, routing_note = model_router.select_best_model(task_type="patch", requested_model=model_id)
        is_anthropic = "claude" in effective_model.lower()

        prompt = f"""
ROLE: World-Class Principal UI/UX Designer & Creative Technologist.
MISSION: Take the provided component/web code and elevate it into a jaw-dropping, eye-catching, modern, technological masterpiece tailored for maximum customer engagement and conversion.

SELECTED AESTHETIC THEME: {style_preset}
ADDITIONAL CUSTOMER REQUIREMENTS:
{custom_instructions if custom_instructions.strip() else "Apply ultra-modern aesthetic, glowing glassmorphism, crisp badges, micro-animations, and high-converting visual hierarchy."}

ORIGINAL COMPONENT CODE:
```
{component_code}
```

DESIGN UPGRADE DIRECTIVES:
1. EYE-CATCHING & TECHNOLOGICAL: Use contemporary styling techniques:
   - Modern Tailwind CSS (glass cards with backdrop-blur-md bg-white/5 border border-white/10 dark:bg-slate-900/40, subtle gradient halos, animated shimmer effects).
   - Crisp modern iconography (Lucide React icons: Sparkles, ShieldCheck, ArrowRight, Zap, TrendingUp, CheckCircle, etc.).
   - Interactive feedback (Framer Motion hover lifts, button glow effects, smooth state changes).
2. HIGH-CONVERTING CUSTOMER TOUCHPOINTS:
   - Clear visual hierarchy with bold, readable typography.
   - Attention-grabbing CTA buttons (Call-To-Action) with glowing borders and hover transitions.
   - Trust indicators (live metric badges, status pills, user counters).
3. 100% RUNNABLE CODE:
   - Preserve all existing state, handlers, props, and business logic. Do NOT break functionality.
   - Return complete, drop-in replacement code with NO omissions or placeholders.

OUTPUT FORMAT:
Respond with a JSON object strictly matching this format:
{{
  "design_philosophy": "<2-3 sentences explaining the visual strategy, color psychology, and customer conversion enhancements>",
  "key_enhancements": [
    "<Bullet point of major visual or UX improvement 1>",
    "<Bullet point of major visual or UX improvement 2>",
    "<Bullet point of major visual or UX improvement 3>"
  ],
  "modernized_code": "<Complete runnable modernized component code>"
}}
IMPORTANT: Output pure JSON only. Do not wrap in markdown backticks like ```json.
"""
        try:
            if is_anthropic:
                client = get_anthropic_client()
                if not client:
                    return {"error": "Anthropic API Key not configured."}
                res = client.messages.create(
                    model=effective_model,
                    max_tokens=4000,
                    system="You are an elite UI/UX designer. You output pure structured JSON.",
                    messages=[{"role": "user", "content": prompt}]
                )
                raw_json = res.content[0].text.strip()
            else:
                client = get_openai_client()
                if not client:
                    return {"error": "OpenAI API Key not configured."}
                openai_kwargs = {
                    "model": effective_model,
                    "messages": [
                        {"role": "system", "content": "You are an elite UI/UX designer. You output pure structured JSON."},
                        {"role": "user", "content": prompt}
                    ]
                }
                if not ("o1" in effective_model.lower() or "o3" in effective_model.lower()):
                    openai_kwargs["temperature"] = 0.3
                res = client.chat.completions.create(**openai_kwargs)
                raw_json = res.choices[0].message.content.strip()

            if raw_json.startswith("```json"):
                raw_json = raw_json[7:]
            if raw_json.startswith("```"):
                raw_json = raw_json[3:]
            if raw_json.endswith("```"):
                raw_json = raw_json[:-3]

            data = json.loads(raw_json.strip())
            data["model_used"] = effective_model
            data["routing_note"] = routing_note
            return data
        except Exception as e:
            return {"error": f"UI modernization failed: {str(e)}"}

# Global auditor instance
code_auditor = CodeAuditor()
