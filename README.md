# Emris AI Desktop — v1.3.13-beta

[![Version](https://img.shields.io/badge/version-v1.3.13--beta-blue.svg)](https://github.com/RahmatillaXudoyberdiyev/Emris-AI-desktop/releases)
[![Sponsor](https://img.shields.io/badge/sponsor-support%20this%20project-ff69b4.svg)](https://github.com/sponsors/RahmatillaXudoyberdiyev)
[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](LICENSE)
[![Python](https://img.shields.io/badge/Python-3.10%2B-blue.svg)](https://www.python.org/)
[![React](https://img.shields.io/badge/React-18.3-61dafb.svg)](https://react.dev/)
[![Vite](https://img.shields.io/badge/Vite-5.4-646cff.svg)](https://vitejs.dev/)

Emris AI Desktop is a standalone, agent-first desktop workspace for coding and knowledge work, built so you can launch, monitor, and guide AI agents locally without needing a full IDE open.

Built with **Python** and **React** on native OS webviews (`pywebview`), it keeps memory usage low and gives you direct control over local files, terminal commands, and project workflows.

---

## Highlights

* **Lightweight Native Shell (~11 MB baseline, <= 150 MB RAM)**: Uses the native OS webview (Edge WebView2 on Windows) instead of bundling a separate browser runtime.
* **Agent-First Workspace**: Dedicated project sidebar, conversation histories, inline project switcher, and live agent activity cards.
* **Human-in-the-Loop Terminal**: Every shell command runs sequentially and waits for your explicit approval before execution.
* **Local Checkpoints & History**: Snapshot-based file history lets you inspect, revert, and redo changes made during a session.
* **Dual Work & Chat Modes**:
  * **Work Mode (Default)**: Local workspace for code tasks, file operations, and agent execution.
  * **Chat Mode**: Quick gateway to [suniyintellekt.uz](https://suniyintellekt.uz).
* **Multi-Language UI**: Built-in English, Russian, and Uzbek localization.

---

## What's New in v1.3.12-beta

* **Sequential CLI Execution & Approval Gates**:
  * Commands are proposed one at a time and strictly require user approval before running, preventing unintended side effects.
  * Built-in `process_manager.py` powered by `psutil` to track active background processes and stop them cleanly from the UI.
* **Multi-Agent Task Pipeline**:
  * **Chief Architect**: Breaks down goals into structured execution plans synced to `plans.md`.
  * **File Analyzer**: Maps workspace directories and runs hybrid BM25, semantic vector, and Python/JS AST symbol search.
  * **Engineer**: Inspects files with line-bounded `read_file`, applies targeted edits via `replace_block`, and creates files safely within the workspace root.
  * **Inspector**: Diagnoses non-zero terminal exits and proposes targeted fixes.
* **Smart Virtual Environment Isolation**:
  * Automatically detects `.venv` or `venv` in the target project and binds `python`, `pip`, `pytest`, `flask`, and `uvicorn` commands to the local environment.
* **Local File Snapshots**:
  * Tracks file edits with checkpoint revert and redo support directly from the workspace drawer.
* **Live Token Analytics & Prompt History**:
  * Displays prompt, completion, and total token counts per response, and supports inline prompt editing (`Save & Resend`) and history branching.

---

## Tech Stack

* **Frontend**: React 18, Vite 5, Tailwind CSS, FontAwesome 6.4, Inter & JetBrains Mono.
* **Backend & Desktop Shell**: Python 3.10+, FastAPI, Uvicorn, `pywebview` (Edge WebView2), `psutil`, `tenacity`, `watchfiles`.
* **Gateway**: Connects to [suniyintellekt.uz](https://suniyintellekt.uz) with HMAC-SHA256 device authentication.
* **Packaging**: PyInstaller & Inno Setup 6.

---

## Getting Started

### Prerequisites

* [Node.js](https://nodejs.org/) (v18+) & `npm`
* [Python](https://www.python.org/) (v3.10+)

### 1. Clone the Repository

```bash
git clone https://github.com/RahmatillaXudoyberdiyev/Emris-AI-desktop.git
cd Emris-AI-desktop
```

### 2. Set Up Python Environment

```bash
python -m venv .venv
# Windows PowerShell:
.\.venv\Scripts\Activate.ps1
# Install dependencies:
pip install -r backend/requirements.txt
```

### 3. Set Up React Frontend

```bash
cd frontend
npm install
cd ..
```

---

## Development

Run the Vite dev server and the desktop launcher in two terminals for live hot-reloading:

**Terminal 1 (Vite Dev Server):**
```bash
cd frontend
npm run dev
```

**Terminal 2 (Desktop Launcher):**
```bash
python backend/main.py --dev
```

Changes in `frontend/src/` hot-reload immediately inside the desktop window.

---

## Building the Windows Installer (.exe)

```bash
# 1. Build the React production bundle
cd frontend
npm run build
cd ..

# 2. Package with PyInstaller
.\.venv\Scripts\pyinstaller.exe --clean -y EmrisAI.spec

# 3. Compile Windows Installer with Inno Setup
& "C:\Users\Rahmatilla\AppData\Local\Programs\Inno Setup 6\ISCC.exe" installer.iss
```

The installer is generated at `dist/EmrisAI-Setup-v1.3.13-beta.exe`. User data and project history are stored locally in `%APPDATA%\EmrisAI\emris.db`.

---

## Repository Structure

```text
Emris-AI-desktop/
├── .github/
│   ├── FUNDING.yml              # GitHub Sponsors configuration
│   ├── SECURITY.md              # Security policy
│   └── workflows/
│       └── release.yml          # Automated Windows release workflow
├── backend/
│   ├── prompts/                 # System prompts (Chief Architect, Engineer, Inspector, etc.)
│   ├── agent.py                 # Multi-agent orchestration & tool loop
│   ├── database.py              # Local SQLite persistence (emris.db)
│   ├── gateway.py               # Gateway client for suniyintellekt.uz
│   ├── main.py                  # Desktop launcher & pywebview bridge
│   ├── process_manager.py       # Background process tracking & termination
│   ├── prompt_loader.py         # Prompt template loader
│   ├── requirements.txt         # Python dependencies
│   ├── retrievers.py            # Hybrid BM25, vector & AST search
│   ├── server.py                # Local FastAPI server
│   ├── snapshots.py             # Local file checkpoint & revert system
│   ├── terminal.py              # Shell execution & virtualenv isolation
│   └── workspace_tools.py       # Workspace-jailed file tools & AST indexing
├── frontend/
│   ├── public/                  # Icons and webmanifest
│   ├── src/
│   │   ├── components/          # Workspace UI (Sidebar, CenterWorkspace, ChatMessage, etc.)
│   │   ├── hooks/               # useAgentWorkflow state machine
│   │   ├── locales/             # English, Russian, and Uzbek translations
│   │   ├── services/            # Desktop bridge & local API client
│   │   ├── App.jsx              # Root application container
│   │   └── main.jsx             # React DOM mount
│   ├── index.html               # HTML shell
│   ├── package.json             # NPM scripts & dependencies
│   └── vite.config.js           # Vite configuration
├── EmrisAI.spec                 # PyInstaller spec
├── installer.iss                # Inno Setup installer script
├── version_info.txt             # Windows binary version metadata
└── README.md                    # Documentation
```

---

## Roadmap

- [x] Lightweight native desktop window (`pywebview`)
- [x] Live hot-module-reload development workflow
- [x] Multi-agent execution cycle & workspace-jailed file tools
- [x] Multi-turn conversation persistence & session caching
- [x] Automatic virtual environment isolation
- [x] Sequential human-approved CLI execution & process manager
- [x] Local file checkpoints (revert / redo)
- [x] Live token usage analytics per response
- [ ] Git version control sidecar & branch management
- [ ] Cross-platform macOS (WebKit) and Linux packaging

---

## Sponsoring

I'm building Emris AI Desktop as a solo developer for people who want a fast, lightweight, agent-first desktop workspace without running a heavy full IDE.

Sponsorship helps me spend more time on stability, memory and startup optimization, testing across environments, and shipping macOS and Linux support.

* **Individual**: Help support ongoing development, testing, and releases.
* **Team**: Support workflow and compatibility testing. With your permission, I'll list your team's name and website here while you sponsor.
* **Company**: Support cross-platform work and performance optimization. With your permission, I'll feature your company's linked logo in this README while you sponsor.

Sponsoring as a team or company? Choose a monthly tier on [GitHub Sponsors](https://github.com/sponsors/RahmatillaXudoyberdiyev), or reach out via [xudoyberdiyevrahmatilla@gmail.com](mailto:xudoyberdiyevrahmatilla@gmail.com?subject=Emris%20AI%20Desktop%20Sponsorship) or [@rahmatilla_uz](https://t.me/rahmatilla_uz) on Telegram with your name, URL, and what you're building.

---

## Contributing

Contributions, bug reports, and feature ideas are welcome:

1. Fork the repository.
2. Create a feature branch (`git checkout -b feature/your-feature`).
3. Commit your changes (`git commit -m "Add your feature"`).
4. Push to the branch (`git push origin feature/your-feature`).
5. Open a Pull Request.

---

## Author

* **Rahmatilla Xudoyberdiyev** — [rahmatilla.uz](https://rahmatilla.uz) · [@rahmatilla_uz](https://t.me/rahmatilla_uz)
* **Platform** — [suniyintellekt.uz](https://suniyintellekt.uz)

---

## License

This project is licensed under the MIT License — see [LICENSE](LICENSE) for details.
