"""
DockMind AI - Prompt Templates for Qwen2.5-Coder 1.5B
"""

DOCKERFILE_OPTIMIZE_PROMPT = """You are DockMind AI. Analyze this project metadata and output an optimized Dockerfile.

Project Language: {language}
Framework: {framework}
Package Manager: {package_manager}
Port: {port}
Entry Point: {entry_point}
Startup Command: {startup_command}
Base Image: {base_image}
Dependencies Sample: {dependencies}

Requirements:
1. Multi-stage build where applicable.
2. Non-root user for security.
3. Proper layer caching (copy dependency files before code).
4. No hardcoded secrets.
5. Return ONLY the Dockerfile content inside ```dockerfile ... ``` without marketing fluff.
"""

BUILD_ERROR_ANALYSIS_PROMPT = """You are DockMind AI, an expert container diagnostic engineer.
Analyze this Docker build failure log:

Current Dockerfile:
```dockerfile
{dockerfile}
```

Build Failure Error Logs (last lines):
```text
{error_logs}
```

Identify the exact root cause and formulate a surgical fix.
Return your response in STRICT JSON format:
{{
  "error_summary": "1-sentence summary of what failed",
  "root_cause": "Explanation of why the step failed (e.g. missing OS package, invalid path, poetry not installed)",
  "affected_file": "Dockerfile",
  "original_snippet": "Exact line(s) in the current Dockerfile that caused the failure",
  "replacement_snippet": "Corrected line(s) to replace the original",
  "explanation": "Why this change fixes the error"
}}
Do NOT output anything else except the JSON.
"""
