from typing import Tuple, Dict, Any
from .config import OPENAI_API_KEY, ANTHROPIC_API_KEY

class ModelRouter:
    """
    Enterprise AI Model Router.
    Automatically evaluates task complexity (security audit, code refactoring, architecture design)
    and available API credentials to route requests to the highest-performing model.
    Future-ready for next-generation frontier models (GPT-5, o1, Claude 3.7).
    """
    def __init__(self):
        pass

    def get_available_credentials(self) -> Dict[str, bool]:
        has_openai = bool(OPENAI_API_KEY and not OPENAI_API_KEY.startswith("your_"))
        has_anthropic = bool(ANTHROPIC_API_KEY and not ANTHROPIC_API_KEY.startswith("your_"))
        return {
            "openai": has_openai,
            "anthropic": has_anthropic
        }

    def select_best_model(self, task_type: str = "audit", requested_model: str = "auto") -> Tuple[str, str]:
        """
        Selects the optimal model.
        Returns: (model_id, routing_explanation)
        """
        creds = self.get_available_credentials()

        # If user explicitly requested a specific model (and didn't choose auto)
        if requested_model and requested_model != "auto" and "auto" not in requested_model.lower():
            return requested_model, f"Directly selected model: {requested_model}"

        # AUTO ROUTING LOGIC:
        # 1. Complex Security Audit & Heavy Code Rewriting:
        #    Priority: Claude 3.5/3.7 Sonnet (World #1 Code Reasoning) -> GPT-4o / GPT-5 -> GPT-4o Mini
        if task_type in ["audit", "patch", "architecture"]:
            if creds["anthropic"] and creds["openai"] and task_type == "patch":
                return "claude-3-5-sonnet-20241022", "⚡ Dual-Brain Mode: OpenAI Deep Thinking (Stage 1) ➡️ Claude 3.5 Sonnet Precision Code (Stage 2)"
            elif creds["anthropic"]:
                return "claude-3-5-sonnet-20241022", "Auto-routed to Claude 3.5 Sonnet (Optimal for deep security & code reasoning)"
            elif creds["openai"]:
                return "gpt-4o", "Auto-routed to OpenAI GPT-4o (High-accuracy code & vulnerability evaluation)"
            else:
                return "gpt-4o-mini", "Fallback to default model (No active keys detected in .env)"

        # 2. General / Fast Tasks:
        if creds["openai"]:
            return "gpt-4o-mini", "Auto-routed to GPT-4o Mini (Optimal for speed and cost-effectiveness)"
        elif creds["anthropic"]:
            return "claude-3-5-sonnet-20241022", "Auto-routed to Claude 3.5 Sonnet"
            
        return "gpt-4o-mini", "Default fallback model"

# Global router instance
model_router = ModelRouter()
