"""
DockMind AI - Build Error Analyzer
Dual-engine error analyzer combining AST pattern matching and local Ollama Qwen2.5-Coder intelligence.
"""

import json
import re
from backend.app.ai.ollama_client import check_ollama_status, query_ollama
from backend.app.ai.prompt_templates import BUILD_ERROR_ANALYSIS_PROMPT


def extract_last_error_lines(log_lines: list[str], max_lines: int = 25) -> str:
    """Extracts the most relevant error lines from build output."""
    relevant = []
    for line in log_lines:
        line_lower = line.lower()
        if any(keyword in line_lower for keyword in ["error:", "failed", "err!", "fatal:", "exception", "cannot find", "command not found", "returned a non-zero code"]):
            relevant.append(line)
        elif len(relevant) > 0 and len(relevant) < max_lines:
            relevant.append(line)

    if not relevant:
        relevant = log_lines[-max_lines:]

    return "\n".join(relevant)


async def analyze_build_error(dockerfile: str, log_lines: list[str], session_id: str) -> dict:
    """
    Analyzes build error using local Ollama if available, with deterministic fallback.
    """
    error_snippet = extract_last_error_lines(log_lines, max_lines=20)
    ollama_info = await check_ollama_status()

    if ollama_info.get("running") and ollama_info.get("target_model_installed"):
        prompt = BUILD_ERROR_ANALYSIS_PROMPT.format(
            dockerfile=dockerfile,
            error_logs=error_snippet,
        )
        success, response_text = await query_ollama(prompt)
        if success:
            try:
                # Parse JSON from response
                json_match = re.search(r"\{.*\}", response_text, re.DOTALL)
                if json_match:
                    parsed = json.loads(json_match.group(0))
                    return {
                        "error_summary": parsed.get("error_summary", "Build step failed."),
                        "root_cause": parsed.get("root_cause", "Step exited with non-zero code."),
                        "suggested_fix": parsed.get("explanation", "Update Dockerfile instructions."),
                        "affected_file": parsed.get("affected_file", "Dockerfile"),
                        "original_snippet": parsed.get("original_snippet", ""),
                        "replacement_snippet": parsed.get("replacement_snippet", ""),
                        "engine": "Ollama (Qwen2.5-Coder 1.5B)",
                    }
            except Exception:
                pass

    # Heuristic Rule-Based Fallback Engine
    error_lower = error_snippet.lower()

    if "gcc" in error_lower or "c++" in error_lower or "build-essential" in error_lower or "wheel" in error_lower:
        return {
            "error_summary": "C/C++ compiler or native build dependencies missing.",
            "root_cause": "A Python or Node dependency requires compiling native C extensions, but 'build-essential' is not installed in the base image.",
            "suggested_fix": "Add 'RUN apt-get update && apt-get install -y --no-install-recommends build-essential gcc && rm -rf /var/lib/apt/lists/*' before installing packages.",
            "affected_file": "Dockerfile",
            "original_snippet": "RUN pip install --no-cache-dir -r requirements.txt",
            "replacement_snippet": "RUN apt-get update && apt-get install -y --no-install-recommends build-essential gcc && \\\n    rm -rf /var/lib/apt/lists/* && \\\n    pip install --no-cache-dir -r requirements.txt",
            "engine": "DockMind Static Diagnostic Rules",
        }

    if "poetry: command not found" in error_lower or "poetry" in error_lower and "not found" in error_lower:
        return {
            "error_summary": "Poetry package manager is not installed in the container.",
            "root_cause": "The project uses Poetry, but the base container image does not have Poetry installed.",
            "suggested_fix": "Add 'RUN pip install poetry' before invoking poetry commands.",
            "affected_file": "Dockerfile",
            "original_snippet": "RUN poetry install",
            "replacement_snippet": "RUN pip install --no-cache-dir poetry && poetry install --no-root",
            "engine": "DockMind Static Diagnostic Rules",
        }

    if "copy failed" in error_lower or "file not found" in error_lower or "no such file or directory" in error_lower:
        return {
            "error_summary": "COPY source file path mismatch in build context.",
            "root_cause": "The Dockerfile specifies a source file or directory in COPY that does not exist in the root context or is excluded by .dockerignore.",
            "suggested_fix": "Verify that file exists in the repo and is not excluded in .dockerignore.",
            "affected_file": "Dockerfile",
            "original_snippet": "COPY ...",
            "replacement_snippet": "COPY . .",
            "engine": "DockMind Static Diagnostic Rules",
        }

    if "permission denied" in error_lower or "eacces" in error_lower:
        return {
            "error_summary": "Filesystem permission denied during execution.",
            "root_cause": "Non-root user does not have write permissions to the working directory.",
            "suggested_fix": "Ensure directory ownership is granted with 'chown -R appuser:appgroup /app'.",
            "affected_file": "Dockerfile",
            "original_snippet": "USER appuser",
            "replacement_snippet": "RUN chown -R appuser:appuser /app\nUSER appuser",
            "engine": "DockMind Static Diagnostic Rules",
        }

    return {
        "error_summary": "Container build instruction failed with non-zero exit code.",
        "root_cause": "A RUN or COPY instruction encountered an error during image construction.",
        "suggested_fix": "Review Dockerfile dependencies, layer order, and ensure startup command paths match repository structure.",
        "affected_file": "Dockerfile",
        "original_snippet": "",
        "replacement_snippet": "",
        "engine": "DockMind Static Diagnostic Rules",
    }
