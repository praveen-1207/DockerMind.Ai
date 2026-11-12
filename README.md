# DockMind AI

> **Dockerize Your Project. Instantly.**  
> Zero-Cost, Local AI-Powered Docker Configuration & Build Diagnostic Platform.

---

## 📖 Overview

**DockMind AI** is an intelligent developer tool that analyzes GitHub repositories or uploaded ZIP projects, detects their technology stack, generates production-grade Docker configurations, validates Dockerfiles, executes container builds, and automatically diagnoses build errors using local AI.

### Zero-Cost Architecture Guarantee
DockMind AI operates **100% free of paid APIs or subscriptions**:
- **No Paid Gemini API**
- **No Paid OpenAI / Anthropic / Groq APIs**
- **No Cloud Database Services**
- **No Paid Docker Management Platforms**
- **All AI processing runs locally on your CPU** via [Ollama](https://ollama.ai) using `qwen2.5-coder:1.5b`.

---

## ⚙️ Hardware Profile & Optimization

DockMind AI is tuned for everyday developer machines (e.g., **ASUS VivoBook 15 / Intel Core i5 / 8GB RAM / Integrated Graphics**):
- **CPU-Based Inference**: Optimized for multi-threaded Intel CPU inference without requiring an NVIDIA CUDA GPU.
- **Lightweight LLM**: Standardized on `qwen2.5-coder:1.5b` (fits comfortably in <2GB RAM).
- **Sequential Execution**: Processes AI diagnostics sequentially with bounded context (4096 tokens) to prevent system memory pressure.
- **Single Build Execution**: Limits concurrent container builds to 1 to preserve CPU cycles.

---

## 🐍 Critical Python Version Standard: Python 3.12

> **IMPORTANT REQUIREMENT:** DockMind AI strictly requires **Python 3.12**.  
> **Do NOT use Python 3.13 or Python 3.14**, as key machine learning and server runtime dependencies exhibit compatibility and C-extension issues on newer, unpinned releases.

### Checking and Installing Python 3.12

#### On Windows (PowerShell):
```powershell
# 1. Inspect installed Python versions
py -0p

# 2. Check if Python 3.12 is available
py -3.12 --version

# 3. If unavailable, download and install Python 3.12 from python.org:
# Ensure you check "Add python.exe to PATH" during installation.
winget install Python.Python.3.12

# 4. Create an isolated virtual environment using Python 3.12
py -3.12 -m venv .venv

# 5. Activate the virtual environment
.venv\Scripts\activate

# 6. Verify active Python version
python --version
# Expected output: Python 3.12.x
```

#### On Linux / macOS (Bash):
```bash
# 1. Check Python version
python3.12 --version

# 2. If unavailable on Ubuntu/Debian:
sudo apt-get install python3.12 python3.12-venv python3.12-dev

# 3. Create virtual environment
python3.12 -m venv .venv
source .venv/bin/activate
```

---

## 🚀 Quick Start Guide

### 1. Prerequisites
- **Python 3.12**
- **Node.js (v18+)**
- **Docker Engine / Docker Desktop** (optional for static validation, required for container image builds)
- **Ollama** (optional for local AI synthesis; static AST rules engine serves as fallback)

### 2. Install & Start Ollama (Zero-Cost Local AI)
```bash
# Install Ollama from https://ollama.ai
# Pull lightweight coder model (approx 980MB)
ollama pull qwen2.5-coder:1.5b

# Start local Ollama daemon
ollama serve
```

### 3. Setup Virtual Environment & Install Dependencies
```powershell
# Windows
py -3.12 -m venv .venv
.venv\Scripts\activate
pip install -r backend/requirements.txt
npm install
```

```bash
# Linux / macOS
python3.12 -m venv .venv
source .venv/bin/activate
pip install -r backend/requirements.txt
npm install
```

### 4. Run the Full-Stack Application
```bash
npm run dev
```
The server will start at `http://localhost:3000`.  
- Frontend React SPA: Served via Vite middleware on port `3000`.
- Backend FastAPI: Spawns automatically using Python 3.12 on port `8001`, proxied seamlessly via `/api/*`.

---

## 🛠️ Project Structure

```text
dockmind-ai/
├── backend/
│   ├── app/
│   │   ├── ai/
│   │   │   ├── error_analyzer.py      # Dual-engine error analysis (Ollama + static rules)
│   │   │   ├── fix_generator.py       # Surgical diff generation and .bak backups
│   │   │   ├── ollama_client.py       # Local Ollama HTTP API client
│   │   │   └── prompt_templates.py    # Structured prompts for Qwen2.5-Coder
│   │   ├── analyzers/
│   │   │   ├── dependency_detector.py # Manifest parsing (pip, npm, poetry, yarn, pnpm)
│   │   │   ├── framework_detector.py  # Framework identification (FastAPI, Flask, Next, Vite)
│   │   │   ├── node_analyzer.py       # Node script, port, and multi-stage analysis
│   │   │   └── python_analyzer.py     # AST parsing, entry point & port sniffer
│   │   ├── api/
│   │   │   └── routes/                # FastAPI endpoint handlers
│   │   ├── services/
│   │   │   ├── docker_build_service.py # Live streaming build executor
│   │   │   ├── dockerfile_service.py   # Multi-stage Dockerfile generator
│   │   │   ├── github_service.py       # Public shallow git clone
│   │   │   ├── project_service.py      # Session workspace manager
│   │   │   ├── report_service.py       # Markdown and zip bundle builder
│   │   │   ├── security_service.py     # Static credential & CIS benchmark auditor
│   │   │   └── verification_service.py # SSRF protection and Zip Slip defense
│   │   ├── config.py                  # Hardware profiles and timeouts
│   │   ├── main.py                    # FastAPI application
│   │   └── schemas/                   # Pydantic schemas
│   └── requirements.txt               # Pinned Python 3.12 dependencies
├── src/
│   ├── components/
│   │   ├── AnalysisSection.tsx        # Phase 4: Stack & file tree breakdown
│   │   ├── AutoFixSection.tsx         # Phase 8: AI auto-fix with 3-attempt limit
│   │   ├── BuildSection.tsx           # Phase 7: Build trigger & LiveTerminal
│   │   ├── CodeViewer.tsx             # Tabbed syntax code viewer
│   │   ├── ConfigurationSection.tsx   # Phase 5: Dockerfile, .dockerignore, compose
│   │   ├── EngineStatusModal.tsx      # System diagnostics (Python 3.12 / Ollama)
│   │   ├── FinalReportSection.tsx     # Phase 9: Report & quick shell commands
│   │   ├── HeroSection.tsx            # Phase 2: Input & sample projects
│   │   ├── HowItWorksSection.tsx      # Architecture & setup guide
│   │   ├── LiveTerminal.tsx           # ANSI color live terminal log streaming
│   │   ├── Navbar.tsx                 # Header navigation & engine status
│   │   ├── ProgressTracker.tsx        # 7-stage workflow stepper
│   │   └── VerificationSection.tsx    # Phase 3: Checks and security
│   ├── services/                      # Frontend API client
│   ├── types/                         # TypeScript interfaces
│   ├── App.tsx                        # Single-page coordinator
│   ├── index.css                      # Tailwind v4 dark theme styles
│   └── main.tsx
├── server.ts                          # Express full-stack proxy & Vite dev server
└── package.json
```

---

## 🔒 Security Specifications

DockMind AI treats all user repositories as untrusted:
1. **SSRF Prevention**: URL validation blocks localhost (`127.0.0.1`), loopback, link-local metadata (`169.254.169.254`), and RFC 1918 private subnets.
2. **Zip Slip Protection**: Canonical path resolution blocks directory traversal entries containing `../`.
3. **Archive Limits**: Hard ceiling of 50MB uncompressed size and 500 files per project.
4. **Credential Masking**: Secrets detected during security audits are strictly masked in the UI (`AKIA************`).
5. **CIS Benchmarks**: Generated Dockerfiles enforce unprivileged non-root users (`USER appuser`), layer caching, and eliminate insecure commands.

---

## 📄 License

Apache License 2.0. Built with Google AI Studio.
