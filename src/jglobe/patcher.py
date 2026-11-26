import os
import shutil
import difflib
from pathlib import Path
from typing import Dict, Any

class CodePatcher:
    """
    Enterprise-grade safe code patcher.
    Creates automated backups (.bak) before modifying any files,
    generates git-style unified diff previews, and safely writes patches.
    """
    def __init__(self):
        pass

    def preview_patch(self, file_path: str, new_content: str) -> Dict[str, Any]:
        """Generates a git-style unified diff without modifying the file."""
        target = Path(file_path).resolve()
        if not target.exists():
            return {"error": f"File '{file_path}' does not exist."}

        with open(target, "r", encoding="utf-8", errors="ignore") as f:
            old_content = f.read()

        old_lines = old_content.splitlines(keepends=True)
        new_lines = new_content.splitlines(keepends=True)

        diff = difflib.unified_diff(
            old_lines,
            new_lines,
            fromfile=f"a/{target.name} (Current)",
            tofile=f"b/{target.name} (Patched)",
            n=3
        )
        diff_text = "".join(diff)

        return {
            "file_path": str(target),
            "has_changes": old_content != new_content,
            "diff": diff_text if diff_text else "No changes detected.",
            "old_content": old_content,
            "new_content": new_content
        }

    def apply_patch(self, file_path: str, new_content: str) -> Dict[str, Any]:
        """
        Safely applies the patch to the target file.
        Automatically creates a timestamped or .bak backup file first.
        """
        target = Path(file_path).resolve()
        if not target.exists():
            return {"error": f"File '{file_path}' does not exist."}

        backup_path = target.with_suffix(target.suffix + ".bak")
        try:
            # 1. Create safe backup copy
            shutil.copy2(target, backup_path)

            # 2. Write new patched content
            with open(target, "w", encoding="utf-8") as f:
                f.write(new_content)

            return {
                "success": True,
                "file_path": str(target),
                "backup_path": str(backup_path),
                "message": f"Successfully patched '{target.name}'. Original backed up at '{backup_path.name}'."
            }
        except Exception as e:
            return {
                "success": False,
                "error": f"Failed to apply patch to '{file_path}': {str(e)}"
            }

    def revert_patch(self, file_path: str) -> Dict[str, Any]:
        """Restores the original file from the .bak backup."""
        target = Path(file_path).resolve()
        backup_path = target.with_suffix(target.suffix + ".bak")

        if not backup_path.exists():
            return {"error": f"No backup file found at '{backup_path}'."}

        try:
            shutil.copy2(backup_path, target)
            return {
                "success": True,
                "message": f"Successfully restored '{target.name}' from backup."
            }
        except Exception as e:
            return {
                "success": False,
                "error": f"Failed to restore: {str(e)}"
            }

    def revert_all_backups(self, root_dir: str) -> Dict[str, Any]:
        """
        Scans root_dir for all .bak files and restores them to their original files.
        """
        root = Path(root_dir).resolve()
        if not root.exists():
            return {"error": f"Directory '{root_dir}' does not exist."}

        restored_files = []
        errors = []

        for bak_path in root.rglob("*.bak"):
            # Original file is bak_path without the .bak suffix
            orig_name = bak_path.name[:-4]
            orig_path = bak_path.parent / orig_name
            try:
                shutil.copy2(bak_path, orig_path)
                restored_files.append(str(orig_path.relative_to(root)))
            except Exception as e:
                errors.append(f"{bak_path.name}: {str(e)}")

        return {
            "success": len(errors) == 0,
            "total_restored": len(restored_files),
            "restored_files": restored_files,
            "errors": errors,
            "message": f"Restored {len(restored_files)} files from .bak backups." if restored_files else "No .bak files found to restore."
        }

    def get_all_backups(self, root_dir: str) -> list:
        """Returns all .bak files in the directory."""
        root = Path(root_dir).resolve()
        if not root.exists():
            return []
        return [str(p.relative_to(root)) for p in root.rglob("*.bak")]

# Global patcher instance
code_patcher = CodePatcher()
