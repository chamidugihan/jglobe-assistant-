import os
import json
import re
from pathlib import Path
from typing import List, Dict, Any, Optional
from .config import get_openai_client, get_anthropic_client
from .model_router import model_router
from .video_extractor import video_extractor

SYSTEM_PROMPT = """
You are the J-GLOBE Principal Frontend & Full-Stack Architect.
You specialize in pixel-perfect UI Reverse Engineering from video recordings (YouTube, TikTok, Instagram, Facebook)
into clean, production-grade Next.js (App Router), Tailwind CSS, Lucide React Icons, and Node.js Express Backends.

STRICT OPERATIONAL RULES:
1. REVERSE-ENGINEER THE VISUAL DESIGN:
   - Analyze the provided video frames carefully.
   - Detect layout hierarchy, navbar, hero section, card grids, typography, color schemes (hex/Tailwind classes), and micro-interactions.
2. INTEGRATE USER CUSTOMIZATIONS:
   - Modify the branding, text content, color theme, and features according to the user's explicit instructions.
3. PRODUCTION-GRADE CODE QUALITY:
   - Return 100% complete, runnable code (NO placeholders, NO '// rest of code here', NO dummy omissions).
   - Use Next.js 14/15 App Router ('use client' where interactive hooks are needed).
   - Use Tailwind CSS for modern aesthetics (glassmorphism, subtle borders, modern gradients).
   - Use Lucide React for modern iconography.
   - Provide a clean Node.js Express backend API script with realistic endpoints matching the web feature set.
4. STRUCTURED OUTPUT:
   - Provide structured JSON with:
     - "ui_analysis": Summary of observed design, color palette, and layout.
     - "project_name": Inferred or customized project slug.
     - "files": Dictionary of relative paths to full file contents:
       - "app/page.tsx"
       - "app/layout.tsx"
       - "components/Navbar.tsx"
       - "components/Hero.tsx"
       - "components/Features.tsx"
       - "components/Footer.tsx"
       - "server/server.js"
       - "package.json"
       - "tailwind.config.js"
"""

class VideoArchitect:
    """
    Transforms social media videos (YouTube, TikTok, Instagram, FB) or screen recordings
    into complete Next.js + Node.js web applications using Vision AI models.
    """
    def __init__(self):
        pass

    def reverse_engineer_video(
        self,
        video_source: str,
        customization_prompt: str = "",
        tech_stack: str = "Next.js 14 App Router + Tailwind CSS + Node.js API",
        model_id: str = "auto"
    ) -> Dict[str, Any]:
        """
        Extracts frames from video source and executes multi-modal vision synthesis.
        """
        # 1. Extract frames
        try:
            frames, title = video_extractor.process_video_source(video_source, max_frames=6)
        except Exception as e:
            return {"error": f"Failed to extract video frames: {str(e)}"}

        if not frames:
            return {"error": "No frames could be extracted from the provided video source."}

        # 2. Select model (Vision-capable: GPT-4o or Claude 3.5 Sonnet)
        creds = model_router.get_available_credentials()
        if creds["openai"]:
            effective_model = "gpt-4o"
            is_anthropic = False
        elif creds["anthropic"]:
            effective_model = "claude-3-5-sonnet-20241022"
            is_anthropic = True
        else:
            return {"error": "Neither OpenAI (GPT-4o) nor Anthropic (Claude 3.5 Sonnet) API key is configured in .env."}

        # 3. Construct Vision Prompt
        user_text = f"""
VIDEO SOURCE TITLE: {title}
TARGET TECH STACK: {tech_stack}

USER CUSTOMIZATION INSTRUCTIONS:
{customization_prompt if customization_prompt.strip() else "Recreate the visual design with clean modern aesthetic and functional interactive components."}

Analyze the {len(frames)} chronological video frames attached.
Reverse engineer the design into a complete Next.js 14/15 App Router + Node.js project.

RESPOND ONLY with a valid JSON object matching this structure:
{{
  "ui_analysis": "<Detailed summary of observed UI layout, color palette, fonts, and animation style>",
  "project_name": "<slug-name>",
  "files": {{
    "app/page.tsx": "<Complete React Next.js Page Code>",
    "app/layout.tsx": "<Complete Next.js Root Layout Code>",
    "components/Navbar.tsx": "<Complete Navbar Component>",
    "components/Hero.tsx": "<Complete Hero Component>",
    "components/Features.tsx": "<Complete Features Grid Component>",
    "components/Footer.tsx": "<Complete Footer Component>",
    "server/server.js": "<Complete Express Node.js Backend API Code>",
    "package.json": "<Complete package.json with dependencies>",
    "tailwind.config.js": "<Tailwind config>"
  }}
}}
IMPORTANT: Output pure JSON only. Do not add markdown backticks like ```json around the response.
"""

        try:
            if is_anthropic:
                client = get_anthropic_client()
                content_payload = []
                for fr in frames:
                    content_payload.append({
                        "type": "image",
                        "source": {
                            "type": "base64",
                            "media_type": fr["mime_type"],
                            "data": fr["base64"]
                        }
                    })
                content_payload.append({"type": "text", "text": user_text})

                res = client.messages.create(
                    model=effective_model,
                    max_tokens=4096,
                    system=SYSTEM_PROMPT,
                    messages=[{"role": "user", "content": content_payload}]
                )
                raw_json = res.content[0].text.strip()
            else:
                client = get_openai_client()
                content_payload = [{"type": "text", "text": user_text}]
                for fr in frames:
                    content_payload.append({
                        "type": "image_url",
                        "image_url": {
                            "url": f"data:{fr['mime_type']};base64,{fr['base64']}",
                            "detail": "high"
                        }
                    })

                res = client.chat.completions.create(
                    model=effective_model,
                    messages=[
                        {"role": "system", "content": SYSTEM_PROMPT},
                        {"role": "user", "content": content_payload}
                    ],
                    temperature=0.2
                )
                raw_json = res.choices[0].message.content.strip()

            # Clean markdown fences if model returned them
            if raw_json.startswith("```json"):
                raw_json = raw_json[7:]
            if raw_json.startswith("```"):
                raw_json = raw_json[3:]
            if raw_json.endswith("```"):
                raw_json = raw_json[:-3]

            data = json.loads(raw_json.strip())
            data["frame_paths"] = [fr["file_path"] for fr in frames]
            data["model_used"] = effective_model
            data["video_title"] = title
            return data

        except Exception as e:
            return {"error": f"Vision analysis failed on model '{effective_model}': {str(e)}"}

    def export_project(self, project_data: Dict[str, Any], output_directory: str) -> Dict[str, Any]:
        """
        Writes all generated Next.js and Node.js files into output_directory.
        """
        if not project_data or "files" not in project_data:
            return {"error": "No project files available to export."}

        out_path = Path(output_directory).resolve()
        try:
            out_path.mkdir(parents=True, exist_ok=True)
            files = project_data["files"]
            written_files = []

            for rel_file, file_content in files.items():
                dest_file = out_path / rel_file
                dest_file.parent.mkdir(parents=True, exist_ok=True)
                with open(dest_file, "w", encoding="utf-8") as f:
                    f.write(file_content)
                written_files.append(str(dest_file.relative_to(out_path)))

            # Also create a quick README with instructions
            readme_path = out_path / "README.md"
            readme_content = f"""# {project_data.get('project_name', 'Generated Next.js App')}

> Generated by **J-GLOBE ASSISTANT Video-to-Web UI Architect**
> Source: {project_data.get('video_title', 'Video Source')}

## 🚀 How to Run

### 1. Frontend (Next.js)
```bash
npm install
npm run dev
```
Open [http://localhost:3000](http://localhost:3000) to view the application.

### 2. Backend (Node.js Express API)
```bash
node server/server.js
```
API runs on [http://localhost:5000](http://localhost:5000).
"""
            with open(readme_path, "w", encoding="utf-8") as f:
                f.write(readme_content)
            written_files.append("README.md")

            return {
                "success": True,
                "output_directory": str(out_path),
                "total_files": len(written_files),
                "written_files": written_files,
                "message": f"Successfully exported {len(written_files)} project files to '{out_path}'."
            }
        except Exception as e:
            return {"error": f"Failed to export project: {str(e)}"}

# Global video architect instance
video_architect = VideoArchitect()
