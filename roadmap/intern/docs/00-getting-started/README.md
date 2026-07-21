# Getting Started — Complete Windows Developer Setup

Welcome to the bootcamp! This guide walks you through setting up your complete development environment on Windows, from a brand-new machine to having everything running and verified. Take your time with each step — every command is shown with its expected output so you always know if something went right or wrong.

**You've got this. Let's build something.**

---

## Table of Contents

- [Part 1 — Installing the Tools](#part-1--installing-the-tools)
  - [1.1 Install Git](#11--install-git-windows)
  - [1.2 Install VS Code](#12--install-vs-code-windows)
  - [1.3 Install Python 3.11](#13--install-python-311-windows)
  - [1.4 Install PostgreSQL 16](#14--install-postgresql-16-windows)
  - [1.5 Install Redis (via Docker)](#15--install-redis-windows-via-docker)
  - [1.6 Install Docker Desktop](#16--install-docker-desktop-windows)
  - [1.7 Install Node.js](#17--install-nodejs-for-frontend-phases)
- [Part 2 — Setting Up Your First Python Project](#part-2--setting-up-your-first-python-project)
  - [2.1 Understanding Virtual Environments](#21--understanding-virtual-environments)
  - [2.2 Project Directory for This Bootcamp](#22--project-directory-for-this-bootcamp)
  - [2.3 Environment Variables and .env Files](#23--environment-variables-and-env-files)
- [Part 3 — Verifying Your Setup](#part-3--verifying-your-setup)
- [Part 4 — GitHub Setup](#part-4--github-setup)
- [Part 5 — VS Code Workflow Tips](#part-5--vs-code-workflow-tips)
- [Part 6 — Quick Reference](#part-6--quick-reference)

---

## Part 1 — Installing the Tools

You will install these tools in order. Each one builds on the previous. Don't skip ahead.

---

### 1.1 — Install Git (Windows)

Git is the version control tool every professional developer uses. It tracks every change you make to your code so you can go back in time, collaborate with teammates, and contribute to open-source projects.

#### Download and Install

1. Open your browser and go to **https://git-scm.com/download/win**
2. The download should start automatically. If not, click "Click here to download manually".
3. Run the installer (`Git-2.x.x-64-bit.exe`).

#### Installer Options — Choose Carefully

When the installer runs, most defaults are fine. Pay attention to these specific screens:

**"Select Components" screen:**
- Leave defaults checked
- You can optionally check "Add a Git Bash Profile to Windows Terminal"

**"Choosing the default editor used by Git" screen:**
- Select: `Use Visual Studio Code as Git's default editor`
- (If VS Code is not yet installed, select Nano for now — you can change it later)

**"Adjusting the name of the initial branch in new repositories" screen:**
- Select: `Override the default branch name for new repositories`
- Type: `main`

**"Adjusting your PATH environment" screen:**
- Select: `Git from the command line and also from 3rd-party software`
- This is the "Add to PATH" option — it lets you use `git` from PowerShell and Command Prompt

**"Configuring the line ending conversions" screen:**
- Select: `Checkout Windows-style, commit Unix-style line endings`
- This is the standard for teams that mix Windows and Mac/Linux developers

**"Configuring the terminal emulator" screen:**
- Select: `Use Windows' default console window`

Click **Install** and let it finish.

#### Verify Git is Installed

Open a new PowerShell window (press `Win + R`, type `powershell`, press Enter) and run:

```powershell
git --version
```

Expected output:
```
git version 2.45.2.windows.1
```

(Your version number may differ — anything 2.x is fine.)

#### Configure Git for the First Time

Run these commands in PowerShell, replacing the name and email with yours:

```bash
git config --global user.name "Your Name"
git config --global user.email "your@email.com"
git config --global init.defaultBranch main
```

Verify your config was saved:

```bash
git config --list
```

Expected output (your name and email should appear):
```
user.name=Your Name
user.email=your@email.com
init.defaultbranch=main
core.autocrlf=true
...
```

#### Troubleshooting Git

**Problem:** `'git' is not recognized as an internal or external command`
**Fix:** Git wasn't added to PATH. Open the installer again and make sure you selected "Git from the command line and also from 3rd-party software". Alternatively, add `C:\Program Files\Git\cmd` to your PATH manually (see the PATH section in 1.4 for how to do this).

**Problem:** PowerShell shows an error about execution policy when running git
**Fix:** This is a separate issue — see Section 2.1 for the fix.

---

### 1.2 — Install VS Code (Windows)

Visual Studio Code is the code editor you'll use for everything in this bootcamp. It's free, fast, and has excellent Python and web development support.

#### Download and Install

1. Go to **https://code.visualstudio.com/**
2. Click the big blue "Download for Windows" button
3. Run the installer (`VSCodeUserSetup-x64-x.x.x.exe`)

#### Installer Options — Important Ones

On the **"Select Additional Tasks"** screen, make sure to check ALL of these:
- ✅ Add "Open with Code" action to Windows Explorer file context menu
- ✅ Add "Open with Code" action to Windows Explorer directory context menu
- ✅ Register Code as an editor for supported file types
- ✅ **Add to PATH (requires shell restart)** ← this one is critical

Click **Install**.

#### Verify VS Code is Installed

Open a new PowerShell window and run:

```powershell
code --version
```

Expected output:
```
1.90.0
abcdef1234567890abcdef1234567890abcdef12
x64
```

(Your version will be different — any recent version is fine.)

#### Install Essential Extensions

VS Code extensions add language support, linting, database tools, and more. Install all of these:

Open PowerShell and run each command:

```powershell
code --install-extension ms-python.python
code --install-extension ms-python.vscode-pylance
code --install-extension humao.rest-client
code --install-extension mtxr.sqltools
code --install-extension mtxr.sqltools-driver-pg
code --install-extension eamodio.gitlens
code --install-extension ms-azuretools.vscode-docker
code --install-extension charliermarsh.ruff
code --install-extension tamasfe.even-better-toml
code --install-extension yzhang.markdown-all-in-one
```

Each command will print something like:
```
Installing extension 'ms-python.python'...
Extension 'ms-python.python' v2024.x.x was successfully installed.
```

You can also install extensions inside VS Code by pressing `Ctrl+Shift+X` to open the Extensions panel and searching by name.

**What each extension does:**
| Extension | What it does |
|---|---|
| Python | Core Python support: run files, IntelliSense |
| Pylance | Fast type checking and autocomplete for Python |
| REST Client | Send HTTP requests directly from `.http` files |
| SQLTools | Run SQL queries inside VS Code |
| SQLTools PostgreSQL | PostgreSQL driver for SQLTools |
| GitLens | See git history inline in your code |
| Docker | Manage Docker containers and images |
| Ruff | Ultra-fast Python linter and formatter |
| Even Better TOML | Syntax highlighting for `.toml` config files |
| Markdown All in One | Preview and edit Markdown files |

#### Configure VS Code Settings

Open VS Code and press `Ctrl+Shift+P` to open the Command Palette. Type "Open User Settings JSON" and select it.

Add or merge these settings into your `settings.json`:

```json
{
  "[python]": {
    "editor.defaultFormatter": "charliermarsh.ruff",
    "editor.formatOnSave": true
  },
  "editor.rulers": [88],
  "editor.formatOnSave": true,
  "files.autoSave": "afterDelay",
  "files.autoSaveDelay": 1000,
  "editor.tabSize": 4,
  "editor.insertSpaces": true,
  "python.analysis.typeCheckingMode": "basic",
  "terminal.integrated.defaultProfile.windows": "PowerShell"
}
```

**What these settings do:**
- `editor.defaultFormatter`: Uses Ruff to format Python code (faster than Black)
- `editor.formatOnSave`: Automatically formats your code every time you save — no manual cleanup needed
- `editor.rulers`: Shows a vertical line at column 88 — this is the line length Ruff enforces
- `files.autoSave`: Saves your files automatically after 1 second of no typing

#### Troubleshooting VS Code

**Problem:** `'code' is not recognized` in PowerShell
**Fix:** The installer didn't add VS Code to PATH, or you haven't restarted PowerShell yet. Close PowerShell completely (don't just close the tab) and open a new window.

**Problem:** Extensions install but Python extension shows "No Python interpreter selected"
**Fix:** This is expected until you set up a virtual environment in Part 2. We'll fix this then.

---

### 1.3 — Install Python 3.11 (Windows)

#### Why Python 3.11 Specifically?

- **Not 3.12+**: Some major packages (especially older database drivers) haven't fully caught up with the latest Python version yet. 3.11 is the sweet spot.
- **Not 3.9 or 3.10**: These versions miss out on performance improvements and some syntax features we use in this bootcamp.
- **3.11**: Great performance, full ecosystem support, modern type hint syntax.

#### Download and Install

1. Go to **https://www.python.org/downloads/**
2. Look for a "Python 3.11.x" release (not 3.12 or 3.13 — scroll down if needed)
3. Click it, then scroll to the "Files" section at the bottom
4. Download **Windows installer (64-bit)**

#### CRITICAL: Installer Options

When the installer opens, on the very first screen you will see two checkboxes at the bottom. **Check both of them before clicking anything else:**

- ✅ **Install launcher for all users** (optional but recommended)
- ✅ **Add Python 3.11 to PATH** ← **DO NOT SKIP THIS**

Then click **"Install Now"** (not Customize Installation).

> **Why is PATH so important?** PATH is a list of folders that Windows searches when you type a command. If Python isn't in PATH, Windows can't find it when you type `python` in the terminal. You'd have to type the full path like `C:\Users\YourName\AppData\Local\Programs\Python\Python311\python.exe` every time — nobody wants that.

#### Verify Python is Installed

Open a new PowerShell window and run:

```powershell
python --version
```

Expected output:
```
Python 3.11.9
```

Also verify pip (Python's package manager) is installed:

```powershell
pip --version
```

Expected output:
```
pip 24.0 from C:\Users\YourName\AppData\Local\Programs\Python\Python311\Lib\site-packages\pip (python 3.11)
```

#### Fix: The Microsoft Store Python Problem

On some Windows machines, when you type `python`, Windows opens the **Microsoft Store** instead of running Python. This happens because Windows has built-in "App Execution Aliases" that intercept the command.

**How to fix it:**

1. Press `Win` and search for **"Manage app execution aliases"** — click it
2. You'll see a list of apps. Find entries called **"App Installer"** that have `python.exe` and `python3.exe` icons
3. **Toggle both of them OFF**

Now close and reopen PowerShell and try `python --version` again.

#### Install pipx

`pipx` is a tool that installs Python command-line applications in isolated environments. We'll use it for tools like `poetry` later.

```powershell
pip install pipx
pipx ensurepath
```

Expected output from `pipx ensurepath`:
```
Success! Added C:\Users\YourName\.local\bin to the PATH environment variable.
Consider adding shell completions for pipx. Run 'pipx completions' for instructions.

You will need to open a new terminal or re-login for the PATH changes to take effect.
```

Open a new PowerShell window and verify:

```powershell
pipx --version
```

Expected output:
```
1.5.0
```

#### Troubleshooting Python

**Problem:** `python --version` shows 3.9 or 3.10 even after installing 3.11
**Fix:** You may have multiple Python versions installed. Run `where python` to see which one is being used. You may need to update PATH order in System Environment Variables.

**Problem:** `pip` is not recognized
**Fix:** Run `python -m pip --version` instead. If that works, run `python -m pip install --upgrade pip` and try again.

**Problem:** pip install shows "WARNING: The script X is installed in ... which is not on PATH"
**Fix:** This is the pipx PATH warning. Open a new PowerShell window after running `pipx ensurepath`.

---

### 1.4 — Install PostgreSQL 16 (Windows)

PostgreSQL is the professional-grade relational database we'll use throughout this bootcamp. It's what most serious web applications use in production.

#### Download and Install

1. Go to **https://www.postgresql.org/download/windows/**
2. Click **"Download the installer"** — this takes you to the EDB (EnterpriseDB) download page
3. Find **PostgreSQL 16.x** for **Windows x86-64** and click the download icon

Run the installer.

#### Installer Options

**Installation Directory:** Leave as default (`C:\Program Files\PostgreSQL\16`)

**Select Components:**
- ✅ PostgreSQL Server
- ✅ pgAdmin 4
- ✅ Stack Builder (you can uncheck this — we don't need it)
- ✅ Command Line Tools

**Data Directory:** Leave as default

**Password screen — VERY IMPORTANT:**
- Set a password for the `postgres` superuser
- **Write this password down somewhere safe.** This is the master password for your local database. If you forget it, you'll have to uninstall and reinstall PostgreSQL.
- For development, something simple is fine (e.g., `postgres` or `admin123`) but don't use this in production

**Port:** Leave as `5432` (the standard PostgreSQL port)

**Locale:** Leave as default

Click **Install** and let it finish. At the end, **uncheck "Launch Stack Builder"** — you don't need it.

#### Add PostgreSQL to PATH

The PostgreSQL command-line tools (like `psql`) may not be in your PATH after installation. Let's fix that:

1. Press `Win + S` and search for **"Environment Variables"**
2. Click **"Edit the system environment variables"**
3. In the System Properties window, click **"Environment Variables..."**
4. Under **"System variables"**, find and select **"Path"**, then click **"Edit"**
5. Click **"New"** and add: `C:\Program Files\PostgreSQL\16\bin`
6. Click **OK** on all dialogs to save

> **Screenshot tip:** The Environment Variables window shows two sections: "User variables" (top) and "System variables" (bottom). You want to edit the "Path" in System variables — it's in the bottom section.

Open a new PowerShell window and verify:

```powershell
psql --version
```

Expected output:
```
psql (PostgreSQL) 16.3
```

#### First Login and Database Setup

Connect to PostgreSQL as the superuser:

```powershell
psql -U postgres
```

It will prompt for the password you set during installation. Type it and press Enter. You'll see the PostgreSQL prompt:

```
psql (16.3)
Type "help" for help.

postgres=#
```

Now create the development database and user for this bootcamp:

```sql
CREATE DATABASE hrms_dev;
CREATE USER hrms_user WITH PASSWORD 'hrms_dev_password';
GRANT ALL PRIVILEGES ON DATABASE hrms_dev TO hrms_user;
\q
```

Expected output:
```
CREATE DATABASE
CREATE ROLE
GRANT
```

The `\q` command exits psql.

#### What is pgAdmin 4?

pgAdmin 4 is a graphical interface for PostgreSQL — think of it as a visual dashboard for your database. You can browse tables, run queries, and manage users without typing SQL commands in the terminal.

To open it, look for **pgAdmin 4** in your Start menu. The first time it opens, it will ask you to set a master password for pgAdmin itself (different from your PostgreSQL password).

Once open, you'll see a "Servers" section in the left panel. Expand it, click on "PostgreSQL 16", and enter your postgres password when prompted. You'll then see your databases including `hrms_dev`.

#### Troubleshooting PostgreSQL

**Problem:** `psql: error: connection to server on socket failed: No such file or directory`
**Fix:** The PostgreSQL service might not be running. Press `Win + R`, type `services.msc`, press Enter. Find "postgresql-x64-16" in the list and click "Start".

**Problem:** `psql: error: FATAL: password authentication failed for user "postgres"`
**Fix:** You're typing the wrong password. If you can't remember it, you may need to reset it — search for "PostgreSQL reset postgres password" for the official steps.

**Problem:** `'psql' is not recognized`
**Fix:** The `bin` folder isn't in PATH. Follow the "Add PostgreSQL to PATH" steps above, then open a new PowerShell window.

---

### 1.5 — Install Redis (Windows via Docker)

Redis is an in-memory data store used for caching, session storage, and message queuing. We'll use it in Phase 13 (Advanced Backend) for caching API responses and running background tasks.

**The situation with Redis on Windows:**

Redis no longer officially supports Windows natively. The last official Windows build was from years ago. The two good options are:

- **Option A (Recommended):** Run Redis inside Docker — clean, isolated, always up to date
- **Option B:** Run Redis inside WSL2 (Windows Subsystem for Linux) — more complex setup

We'll use Option A. This means we need to install Docker Desktop first.

---

### 1.6 — Install Docker Desktop (Windows)

Docker lets you run applications in "containers" — isolated environments that work the same on any machine. Think of a container as a lightweight virtual machine that includes only what your app needs to run.

#### Why Docker?

- Run Redis without installing it natively on Windows
- Later in Phase 12, you'll use Docker to package your entire application
- "It works on my machine" becomes "it works everywhere"

#### Prerequisites: WSL2

Docker Desktop on Windows requires WSL2 (Windows Subsystem for Linux). The Docker installer will guide you through this if it's not set up.

**Enable WSL2 (if not already done):**

Open PowerShell as Administrator (right-click the Start button → Windows PowerShell (Admin)) and run:

```powershell
wsl --install
```

Expected output:
```
Installing: Windows Subsystem for Linux
Windows Subsystem for Linux has been installed.
Installing: Ubuntu
Ubuntu has been installed.
The requested operation is successful.
```

Restart your computer after this runs.

After restart, open PowerShell and verify WSL2 is set as default:

```powershell
wsl --list --verbose
```

Expected output (Ubuntu should show version 2):
```
  NAME      STATE           VERSION
* Ubuntu    Running         2
```

#### Download and Install Docker Desktop

1. Go to **https://www.docker.com/products/docker-desktop/**
2. Click **"Download Docker Desktop for Windows"**
3. Run the installer (`Docker Desktop Installer.exe`)
4. During install: leave defaults — make sure "Use WSL 2 instead of Hyper-V" is checked

After installation, Docker Desktop will start automatically. You'll see a whale icon in the system tray (bottom-right of your taskbar).

> **Screenshot tip:** Look for a small whale icon in the system tray. When Docker is starting, the icon animates. When it's solid (not animated), Docker is ready.

Wait for Docker to say "Docker Desktop is running" before continuing.

#### Verify Docker is Installed

```powershell
docker --version
```

Expected output:
```
Docker version 26.1.3, build b72abbb
```

```powershell
docker compose version
```

Expected output:
```
Docker Compose version v2.27.1-desktop.1
```

#### Start Redis with Docker

Now start a Redis container for development:

```powershell
docker run -d --name redis-dev -p 6379:6379 redis:7-alpine
```

Breaking down this command:
- `docker run` — create and start a container
- `-d` — run in the background (detached mode)
- `--name redis-dev` — give it a memorable name
- `-p 6379:6379` — map port 6379 on your machine to port 6379 inside the container
- `redis:7-alpine` — use the Redis 7 image based on Alpine Linux (small and fast)

Expected output (a long container ID):
```
a1b2c3d4e5f6a1b2c3d4e5f6a1b2c3d4e5f6a1b2c3d4e5f6a1b2c3d4e5f6a1b2
```

Verify Redis is running and responding:

```powershell
docker exec -it redis-dev redis-cli ping
```

Expected output:
```
PONG
```

If you see `PONG`, Redis is running and ready to accept connections.

#### Making Redis Start Automatically

The container above will stop when you restart your computer. To make it start automatically:

```powershell
docker update --restart unless-stopped redis-dev
```

Or you can simply re-run the `docker run` command next time (Docker will refuse to create a duplicate name, so you'd need `docker start redis-dev` after the first time).

To check if the container is running anytime:

```powershell
docker ps
```

Expected output when Redis is running:
```
CONTAINER ID   IMAGE          COMMAND                  CREATED        STATUS        PORTS                    NAMES
a1b2c3d4e5f6   redis:7-alpine "docker-entrypoint.s…"  2 hours ago    Up 2 hours    0.0.0.0:6379->6379/tcp   redis-dev
```

#### Troubleshooting Docker

**Problem:** "WSL 2 installation is incomplete"
**Fix:** Open PowerShell as Administrator and run `wsl --update`, then restart.

**Problem:** Docker Desktop fails to start with "Hardware assisted virtualization and data execution protection must be enabled in the BIOS"
**Fix:** You need to enable virtualization in your computer's BIOS. Restart and enter BIOS (usually F2 or Del during startup), look for "Intel Virtualization Technology" or "AMD-V" and enable it.

**Problem:** `docker: Error response from daemon: Conflict. The container name "redis-dev" is already in use`
**Fix:** A container with that name already exists (maybe from a previous run). Either remove it with `docker rm redis-dev` or start the existing one with `docker start redis-dev`.

---

### 1.7 — Install Node.js (for Frontend Phases)

Node.js is a JavaScript runtime. You'll need it for Phase 1 (Frontend) when we work with React.

#### Download and Install

1. Go to **https://nodejs.org/**
2. Download the **LTS** version (Long Term Support — it's the stable one)
3. Run the installer with all defaults — it adds Node.js and npm to PATH automatically

#### Verify Node.js is Installed

Open a new PowerShell window and run:

```powershell
node --version
```

Expected output:
```
v20.14.0
```

```powershell
npm --version
```

Expected output:
```
10.7.0
```

#### Troubleshooting Node.js

**Problem:** `'node' is not recognized`
**Fix:** Close and reopen PowerShell. If still not working, the installer may not have added Node to PATH. Reinstall and check the PATH option.

---

## Part 2 — Setting Up Your First Python Project

### 2.1 — Understanding Virtual Environments

#### The Problem They Solve

Imagine you're working on two projects:
- **Project A** uses `requests` version 2.26 (an older version with a specific API)
- **Project B** uses `requests` version 2.32 (the latest, with a slightly different API)

If you install packages globally (without a virtual environment), you can only have one version of `requests` installed at a time. Installing the new version for Project B would break Project A.

**Virtual environments solve this** by giving each project its own isolated Python installation with its own packages. Project A and Project B each have their own `requests` — they never interfere.

Think of it like different rooms in a house. Each room has its own furniture. Moving furniture in one room doesn't affect the others.

#### Create a Virtual Environment

Navigate to your project directory in PowerShell, then run:

```powershell
python -m venv .venv
```

This creates a `.venv` folder in your current directory containing a complete Python installation.

Expected: No output (silence means success)

Verify it was created:

```powershell
Get-ChildItem .venv
```

Expected output:
```
    Directory: C:\Users\YourName\projects\myproject\.venv

Mode                 LastWriteTime         Length Name
----                 -------------         ------ ----
d----          7/20/2024   9:00 AM                Include
d----          7/20/2024   9:00 AM                Lib
d----          7/20/2024   9:00 AM                Scripts
-a---          7/20/2024   9:00 AM            117 pyvenv.cfg
```

#### Activate the Virtual Environment

On Windows PowerShell:

```powershell
.\.venv\Scripts\Activate.ps1
```

Your prompt will change to show `(.venv)` at the beginning:

```
(.venv) PS C:\Users\YourName\projects\myproject>
```

That `(.venv)` prefix is how you know you're inside the virtual environment. **Always look for this before installing packages.**

#### Fix: PowerShell Execution Policy Error

On some Windows machines, running `.ps1` scripts is disabled by default for security. You might see:

```
.\.venv\Scripts\Activate.ps1 cannot be loaded because running scripts is disabled on this system.
```

Fix it by running this command once:

```powershell
Set-ExecutionPolicy -ExecutionPolicy RemoteSigned -Scope CurrentUser
```

Expected output:
```
(no output — silence means it worked)
```

This allows scripts that you've downloaded from the internet to run, as long as they're signed by the publisher. It only affects your user account, not the whole system.

Now try activating again:

```powershell
.\.venv\Scripts\Activate.ps1
```

#### Install Packages Inside the Virtual Environment

With the venv activated, `pip` installs into the venv, not globally:

```powershell
pip install fastapi uvicorn
```

Expected output:
```
Collecting fastapi
  Downloading fastapi-0.111.0-py3-none-any.whl (92 kB)
Collecting uvicorn
  Downloading uvicorn-0.30.1-py3-none-any.whl (62 kB)
...
Successfully installed fastapi-0.111.0 uvicorn-0.30.1 ...
```

Verify they're installed:

```powershell
pip list
```

Expected output (a table of installed packages):
```
Package    Version
---------- -------
annotated-types 0.7.0
anyio      4.4.0
fastapi    0.111.0
...
uvicorn    0.30.1
...
```

#### Deactivate the Virtual Environment

When you're done working:

```powershell
deactivate
```

Your prompt goes back to normal (no `(.venv)` prefix).

#### The Golden Rule

> **Always activate your virtual environment before doing any Python work in a project.**

It takes 3 seconds and saves hours of debugging mysterious `ModuleNotFoundError` issues.

Make it a habit:
1. Open terminal
2. Navigate to project folder
3. Activate venv: `.\.venv\Scripts\Activate.ps1`
4. Now start working

---

### 2.2 — Project Directory for This Bootcamp

#### Clone the Repository

If you're starting fresh and need to clone this repository:

```powershell
# Navigate to where you want to store your projects
cd C:\Users\YourName\
mkdir projects
cd projects

# Clone the repository (replace with actual repo URL)
git clone https://github.com/your-org/intern-bootcamp.git

# Enter the project directory
cd intern-bootcamp
```

Expected output from `git clone`:
```
Cloning into 'intern-bootcamp'...
remote: Enumerating objects: 150, done.
remote: Counting objects: 100% (150/150), done.
remote: Compressing objects: 100% (120/120), done.
Receiving objects: 100% (150/150), 45.23 KiB | 2.30 MiB/s, done.
```

#### Set Up the Virtual Environment

```powershell
# Make sure you're in the project root
# Create the virtual environment
python -m venv .venv

# Activate it
.\.venv\Scripts\Activate.ps1

# Verify you're in the venv (look for (.venv) prompt)
# Install all project dependencies
pip install -r requirements.txt
```

If there's no `requirements.txt` yet, install the core packages:

```powershell
pip install fastapi uvicorn[standard] sqlalchemy asyncpg alembic pydantic pydantic-settings python-dotenv redis pytest httpx
```

#### Verify the Project Structure

```powershell
Get-ChildItem -Recurse -Depth 2
```

You should see all the `docs/` and `code-refs/` folders as shown in the README.

#### Tell VS Code About Your Virtual Environment

1. Open the project in VS Code: run `code .` from the project folder
2. Press `Ctrl+Shift+P` to open the Command Palette
3. Type `Python: Select Interpreter` and press Enter
4. VS Code will scan for Python environments and show a list
5. Select the one that shows `.venv` in its path, like:
   `Python 3.11.9 ('.venv': venv) .\. venv\Scripts\python.exe`

> **Screenshot tip:** The interpreter picker shows a dropdown list. Each entry shows the Python version, the type (venv, conda, global), and the path to the executable. You want the `.venv` one.

VS Code will now use this Python for running files, IntelliSense, and the integrated terminal.

---

### 2.3 — Environment Variables and `.env` Files

#### What is an Environment Variable?

An environment variable is a named value stored in your operating system that programs can read. Think of them as settings that exist outside your code.

Examples you might have seen without knowing it:
- `PATH` — the list of directories where Windows looks for executable programs
- `USERPROFILE` — your home directory (`C:\Users\YourName`)

In web development, we use environment variables to store:
- Database connection strings (including passwords)
- API keys and secrets
- Configuration flags (like `DEBUG=true`)

#### Why NOT Hardcode Secrets in Code

Consider this Python code:

```python
# NEVER DO THIS ❌
connection = psycopg2.connect(
    host="localhost",
    database="hrms_dev",
    user="hrms_user",
    password="hrms_dev_password"   # ← this will end up on GitHub
)
```

If you commit this to a public GitHub repository, everyone on the internet can see your database password. Even in a private repository, your password is now in the git history forever — even if you delete it later.

In 2022, thousands of developers accidentally pushed AWS secret keys to GitHub and received $10,000+ bills within minutes because bots scan GitHub in real time looking for leaked credentials.

**The correct approach:** store secrets in environment variables, read them in your code.

#### The `.env` File

A `.env` file stores environment variables for your project. Create it in the project root:

```
# .env — never commit this file to git!
DATABASE_URL=postgresql+asyncpg://hrms_user:hrms_dev_password@localhost:5432/hrms_dev
REDIS_URL=redis://localhost:6379/0
SECRET_KEY=your-very-long-random-secret-key-change-this-before-production
DEBUG=true
ENVIRONMENT=development
```

This file lives on your machine only. Everyone on your team has their own `.env` with their own values.

#### How Python Reads `.env` Files

**Simple approach using `python-dotenv`:**

```python
from dotenv import load_dotenv
import os

load_dotenv()  # reads .env file and sets environment variables

db_url = os.environ.get("DATABASE_URL")
print(db_url)  # postgresql+asyncpg://hrms_user:...
```

**The proper approach used in this project — pydantic-settings:**

```python
from pydantic_settings import BaseSettings, SettingsConfigDict

class Settings(BaseSettings):
    model_config = SettingsConfigDict(env_file=".env", env_file_encoding="utf-8")

    database_url: str
    redis_url: str
    secret_key: str
    debug: bool = False
    environment: str = "development"

# Create a single instance — import this wherever you need settings
settings = Settings()

# Now use it anywhere
print(settings.database_url)
print(settings.debug)  # automatically converts "true" string to True boolean
```

This is better because:
- Pydantic validates the types (e.g., `debug` is a `bool`, not the string `"true"`)
- If a required variable is missing, you get a clear error at startup, not a cryptic `None` later
- IDE autocomplete works — you can type `settings.` and see all available settings

#### Always Add `.env` to `.gitignore`

Create a `.gitignore` file in your project root. A good Python `.gitignore` looks like this:

```gitignore
# Environment variables — NEVER COMMIT
.env
.env.local
.env.*.local

# Python
__pycache__/
*.py[cod]
*$py.class
*.so
.Python

# Virtual environments
.venv/
venv/
ENV/
env/

# Distribution / packaging
dist/
build/
*.egg-info/
*.egg

# Unit test / coverage
.pytest_cache/
.coverage
htmlcov/
.tox/

# IDE
.vscode/settings.json
.idea/

# OS files
.DS_Store
Thumbs.db

# Logs
*.log
logs/

# Database
*.sqlite3
*.db
```

#### Create a `.env.example` File

Since `.env` is gitignored, new developers cloning your repository won't know what variables they need. Create a `.env.example` file that shows all the variable names with example (non-secret) values:

```
# .env.example — commit this! It's a template.
# Copy this file to .env and fill in your values.

DATABASE_URL=postgresql+asyncpg://hrms_user:YOUR_DB_PASSWORD@localhost:5432/hrms_dev
REDIS_URL=redis://localhost:6379/0
SECRET_KEY=generate-a-long-random-string-here
DEBUG=true
ENVIRONMENT=development
```

This file goes in git. The `.env` file does not.

---

## Part 3 — Verifying Your Setup

Create a file called `check_setup.py` in the project root with this content:

```python
# check_setup.py
# Run this script to verify your development environment is correctly configured.
# Usage: python check_setup.py

import sys
import subprocess


def check(name: str, fn) -> bool:
    try:
        result = fn()
        print(f"  \u2705 {name}: {result}")
        return True
    except Exception as e:
        print(f"  \u274c {name}: {e}")
        return False


print("=" * 50)
print("  Environment Check")
print("=" * 50)
print()

results = []

# --- Python version ---
print("[1] Python")
results.append(
    check(
        "Python version",
        lambda: (
            f"{sys.version_info.major}.{sys.version_info.minor}.{sys.version_info.micro} "
            f"{'(OK \u22653.11)' if sys.version_info >= (3, 11) else '(UPGRADE NEEDED - must be 3.11+)'}"
        ),
    )
)
print()

# --- Core packages ---
print("[2] Core packages")


def import_check(package: str, import_name: str | None = None):
    mod = import_name or package
    module = __import__(mod)
    version = getattr(module, "__version__", "installed")
    return version


results.append(check("fastapi", lambda: import_check("fastapi")))
results.append(check("uvicorn", lambda: import_check("uvicorn")))
results.append(check("sqlalchemy", lambda: import_check("sqlalchemy")))
results.append(check("pydantic", lambda: import_check("pydantic")))
results.append(check("pydantic-settings", lambda: import_check("pydantic_settings")))
results.append(check("alembic", lambda: import_check("alembic")))
results.append(check("python-dotenv", lambda: import_check("dotenv")))
results.append(check("httpx", lambda: import_check("httpx")))
results.append(check("pytest", lambda: import_check("pytest")))
print()

# --- PostgreSQL connection ---
print("[3] PostgreSQL")


def check_postgres():
    import os
    from dotenv import load_dotenv

    load_dotenv()
    db_url = os.environ.get("DATABASE_URL", "")
    if not db_url:
        raise ValueError(
            "DATABASE_URL not set in .env — did you create your .env file?"
        )

    import asyncpg
    import asyncio

    async def _connect():
        url = db_url.replace("postgresql+asyncpg://", "postgresql://")
        conn = await asyncpg.connect(url, timeout=5)
        version = await conn.fetchval("SELECT version()")
        await conn.close()
        return version.split(",")[0]

    return asyncio.run(_connect())


results.append(check("PostgreSQL connection", check_postgres))
print()

# --- Redis connection ---
print("[4] Redis")


def check_redis():
    import os
    from dotenv import load_dotenv

    load_dotenv()
    redis_url = os.environ.get("REDIS_URL", "redis://localhost:6379/0")

    import redis as redis_lib

    client = redis_lib.from_url(redis_url, socket_timeout=3)
    response = client.ping()
    client.close()
    if response:
        return f"PONG received from {redis_url}"
    raise ConnectionError("Redis did not respond to PING")


results.append(check("Redis connection", check_redis))
print()

# --- Git ---
print("[5] Git")


def check_git():
    result = subprocess.run(
        ["git", "--version"], capture_output=True, text=True, timeout=5
    )
    return result.stdout.strip()


results.append(check("git", check_git))
print()

# --- Docker ---
print("[6] Docker")


def check_docker():
    result = subprocess.run(
        ["docker", "--version"], capture_output=True, text=True, timeout=5
    )
    return result.stdout.strip()


results.append(check("docker", check_docker))
print()

# --- Summary ---
passed = sum(results)
total = len(results)
print("=" * 50)
if passed == total:
    print(f"  \u2705 All {total} checks passed! You're ready to start.")
else:
    print(f"  {passed}/{total} checks passed.")
    print(f"  \u274c {total - passed} check(s) failed. See the errors above.")
    print("  Check docs/00-getting-started/README.md for troubleshooting.")
print("=" * 50)
```

Run it:

```powershell
python check_setup.py
```

Expected output when everything is working:

```
==================================================
  Environment Check
==================================================

[1] Python
  ✅ Python version: 3.11.9 (OK ≥3.11)

[2] Core packages
  ✅ fastapi: 0.111.0
  ✅ uvicorn: 0.30.1
  ✅ sqlalchemy: 2.0.31
  ✅ pydantic: 2.7.4
  ✅ pydantic-settings: 2.3.2
  ✅ alembic: 1.13.2
  ✅ python-dotenv: 1.0.1
  ✅ httpx: 0.27.0
  ✅ pytest: 8.2.2

[3] PostgreSQL
  ✅ PostgreSQL connection: PostgreSQL 16.3

[4] Redis
  ✅ Redis connection: PONG received from redis://localhost:6379/0

[5] Git
  ✅ git: git version 2.45.2.windows.1

[6] Docker
  ✅ docker: Docker version 26.1.3, build b72abbb

==================================================
  ✅ All 15 checks passed! You're ready to start.
==================================================
```

If you see any ❌ failures, the error message will tell you what went wrong. Refer back to the relevant section in this guide.

To install the packages needed for the checker:

```powershell
pip install asyncpg redis python-dotenv
```

---

## Part 4 — GitHub Setup

GitHub is the platform where code lives, teams collaborate, and projects are shared. You'll use it constantly throughout the bootcamp.

### Create a GitHub Account

1. Go to **https://github.com/**
2. Click "Sign up" and create a free account
3. Choose a professional username — you'll share this with potential employers

### Generate an SSH Key

SSH keys let you authenticate with GitHub without typing your password every time. It's like a digital ID card for your computer.

Open PowerShell and run:

```powershell
ssh-keygen -t ed25519 -C "your@email.com"
```

It will ask three questions. Press Enter for all three to use the defaults:

```
Generating public/private ed25519 key pair.
Enter file in which to save the key (C:\Users\YourName/.ssh/id_ed25519):
Enter passphrase (empty for no passphrase):
Enter same passphrase again:
```

Expected output:
```
Your identification has been saved in C:\Users\YourName/.ssh/id_ed25519
Your public key has been saved in C:\Users\YourName/.ssh/id_ed25519.pub
The key fingerprint is:
SHA256:AbCdEfGhIjKlMnOpQrStUvWxYz1234567890 your@email.com
The key's randomart image is:
+--[ED25519 256]--+
|        .o+B+=   |
...
```

Two files were created:
- `id_ed25519` — your **private key** (never share this with anyone)
- `id_ed25519.pub` — your **public key** (safe to share — GitHub needs this)

Print your public key to the terminal:

```powershell
cat ~/.ssh/id_ed25519.pub
```

Expected output (a long string starting with `ssh-ed25519`):
```
ssh-ed25519 AAAAC3NzaC1lZDI1NTE5AAAAI... your@email.com
```

Copy this entire line (from `ssh-ed25519` to the end).

### Add the SSH Key to GitHub

1. Go to **https://github.com/settings/keys**
2. Click **"New SSH key"**
3. Give it a title like "Windows laptop"
4. In the "Key" field, paste the output from the previous command
5. Click **"Add SSH key"**

> **Screenshot tip:** The SSH key page shows two tabs: "Authentication Keys" and "Signing Keys". Make sure you're on "Authentication Keys" when adding your key.

### Test the SSH Connection

```powershell
ssh -T git@github.com
```

The first time, you'll see a message about host authenticity. Type `yes` and press Enter:

```
The authenticity of host 'github.com (140.82.121.4)' can't be established.
ED25519 key fingerprint is SHA256:+DiY3wvvV6TuJJhbpZisF/zLDA0zPMSvHdkr4UvCOqU.
Are you sure you want to continue connecting (yes/no/[fingerprint])? yes
```

After typing yes:
```
Warning: Permanently added 'github.com' (ED25519) to the list of known hosts.
Hi yourusername! You've successfully authenticated, but GitHub does not provide shell access.
```

The message "Hi yourusername!" confirms your SSH key is working.

### SSH vs HTTPS — When to Use Each

**SSH (recommended for daily use):**
```bash
git clone git@github.com:username/repository.git
```
- No password prompts after setup
- Faster for pushing and pulling
- Requires SSH key setup (which you just did)

**HTTPS (easier for one-off or public repos):**
```bash
git clone https://github.com/username/repository.git
```
- Works anywhere without setup
- GitHub will ask for your credentials (use a Personal Access Token, not your password)
- Good for cloning public repos you don't plan to push to

### Essential Git Commands

```bash
# Check the status of your repository
git status

# See what changed in your files
git diff

# Stage a file for commit
git add filename.py

# Stage all changed files
git add .

# Commit with a message
git commit -m "Add user authentication endpoint"

# Push to GitHub
git push origin main

# Pull latest changes
git pull origin main

# Create a new branch
git checkout -b feature/add-login

# Switch between branches
git checkout main

# See commit history
git log --oneline -10
```

---

## Part 5 — VS Code Workflow Tips

Once you have everything installed, VS Code has a lot of shortcuts and features that make you faster. Here are the most important ones.

### Opening a Project

From the terminal, navigate to your project folder and type:

```powershell
code .
```

The `.` means "current directory". VS Code opens with your entire project loaded in the file explorer.

### Essential Keyboard Shortcuts

| Shortcut | What it does |
|---|---|
| `Ctrl + \`` | Open/close the integrated terminal |
| `Ctrl + Shift + P` | Open Command Palette (access any VS Code feature) |
| `Ctrl + P` | Quick open — find any file by name |
| `Ctrl + Shift + F` | Search across all files in the project |
| `Ctrl + /` | Toggle comment on current line |
| `Ctrl + D` | Select next occurrence of current word |
| `Alt + Up/Down` | Move line up/down |
| `Shift + Alt + Down` | Duplicate line |
| `F2` | Rename a symbol (variable, function, class) everywhere |
| `F12` | Go to definition |
| `Alt + F12` | Peek definition (without leaving current file) |
| `Ctrl + Z` | Undo |
| `Ctrl + Shift + Z` | Redo |
| `Ctrl + S` | Save file |
| `Ctrl + Shift + S` | Save all files |

### Select the Python Interpreter

After activating your venv and opening VS Code:

1. Press `Ctrl+Shift+P`
2. Type `Python: Select Interpreter`
3. Choose the entry showing `.venv` in the path

VS Code will remember this for the project. The selected interpreter appears in the bottom-left status bar — you'll see the Python version there.

### Running a Python File

**Method 1 — Quick run:**
- Right-click any `.py` file in the explorer
- Select "Run Python File in Terminal"

**Method 2 — Run current file:**
- Open the file
- Press `Ctrl+F5` (run without debugger)

**Method 3 — From terminal:**
```powershell
python your_file.py
```

### Debugging Python

VS Code has a built-in debugger. You can set breakpoints (click to the left of a line number — a red dot appears), then run in debug mode to pause execution and inspect variables.

1. Click to the left of a line number to set a breakpoint (red dot appears)
2. Press `F5` to start debugging
3. Choose "Python Debugger" → "Python File"
4. Execution pauses at your breakpoint
5. Use the debug toolbar to step through code (F10 = step over, F11 = step into)

### Debug Configuration for FastAPI

For debugging a running FastAPI server (where you need `uvicorn` running), create a `.vscode/launch.json` file in your project:

```json
{
  "version": "0.2.0",
  "configurations": [
    {
      "name": "FastAPI",
      "type": "debugpy",
      "request": "launch",
      "module": "uvicorn",
      "args": [
        "app.main:app",
        "--reload",
        "--port",
        "8000"
      ],
      "jinja": true,
      "justMyCode": true
    }
  ]
}
```

Replace `app.main:app` with the path to your FastAPI app. For this bootcamp's Phase 4 project, it would be `code-refs.phase-04-fastapi.main:app` or however your module is structured.

With this config:
1. Press `F5` to start FastAPI in debug mode
2. Set breakpoints in any route handler
3. Make an HTTP request to that route — execution will pause at your breakpoint
4. Inspect request data, response variables, database queries in real time

### The Integrated Terminal

Press `Ctrl+\`` to toggle the integrated terminal. You can have multiple terminals open — click the `+` icon to add one, and use the dropdown to switch between them.

The integrated terminal always starts in your project root directory (the folder you opened with `code .`), which means you can activate your venv immediately:

```powershell
.\.venv\Scripts\Activate.ps1
```

### Git Integration

VS Code has excellent built-in Git support:

- **Source Control panel** (`Ctrl+Shift+G`): See all changed files, stage them, write commit messages
- **Inline blame** (via GitLens): See who wrote each line and when, directly in the editor
- **Timeline view**: Click a file in the explorer, then open the Timeline panel to see its full commit history

The status bar at the bottom of VS Code shows your current branch name. Click it to switch branches.

---

## Part 6 — Quick Reference

### Local Service Addresses

When you're running the full application stack, these are the URLs and ports you'll use:

| Service | Local Address | Default Port | Notes |
|---|---|---|---|
| FastAPI dev server | http://localhost:8000 | 8000 | Run with `uvicorn main:app --reload` |
| FastAPI Swagger UI | http://localhost:8000/docs | 8000 | Interactive API documentation |
| FastAPI ReDoc | http://localhost:8000/redoc | 8000 | Alternative API documentation |
| PostgreSQL | localhost | 5432 | Connect via psql or pgAdmin |
| Redis | localhost | 6379 | Docker container `redis-dev` |
| pgAdmin 4 | http://localhost:5050 | 5050 | Only when running via Docker Compose |
| Flower (Celery) | http://localhost:5555 | 5555 | Phase 13 — background tasks |

### Common PowerShell Commands

```powershell
# Navigate directories
cd C:\path\to\folder        # go to absolute path
cd projects\myproject       # go to relative path
cd ..                       # go up one level
cd ~                        # go to home directory

# List files
Get-ChildItem               # list files in current directory (like ls)
Get-ChildItem -Recurse      # list all files recursively

# Create files and folders
New-Item -ItemType Directory -Name "myfolder"   # create directory
New-Item -ItemType File -Name "myfile.txt"      # create file

# Check if something exists
Test-Path ".\.venv"         # returns True or False

# Environment variables
$env:PATH                   # print PATH
echo $env:DATABASE_URL      # print a specific env var
```

### Common Git Commands

```bash
git status                          # see what's changed
git add .                           # stage all changes
git commit -m "Your message here"   # commit staged changes
git push origin main                # push to GitHub
git pull origin main                # get latest from GitHub
git log --oneline -10               # last 10 commits
git diff                            # see unstaged changes
git diff --staged                   # see staged changes
git checkout -b feature/my-feature  # create and switch to new branch
git checkout main                   # switch to main branch
git merge feature/my-feature        # merge branch into current
git stash                           # temporarily save changes
git stash pop                       # restore stashed changes
```

### Python Package Management

```powershell
# With venv activated:
pip install package-name            # install a package
pip install package==1.2.3          # install specific version
pip uninstall package-name          # remove a package
pip list                            # see all installed packages
pip freeze > requirements.txt       # save dependencies to file
pip install -r requirements.txt     # install from requirements file
pip show package-name               # see package info and location
pip install --upgrade package-name  # upgrade a package
```

### Docker Commands

```powershell
docker ps                           # list running containers
docker ps -a                        # list all containers (including stopped)
docker start redis-dev              # start the Redis container
docker stop redis-dev               # stop the Redis container
docker rm redis-dev                 # delete the container
docker logs redis-dev               # see container logs
docker exec -it redis-dev redis-cli # connect to Redis CLI inside container
docker images                       # list downloaded images
```

---

## You're Ready!

You've set up your complete development environment. Here's a final checklist of everything you've verified:

### Installation Checklist

- [ ] **Git** — installed and configured with your name and email
- [ ] **VS Code** — installed with all 10 extensions
- [ ] **Python 3.11** — installed with PATH configured, Microsoft Store alias disabled
- [ ] **pipx** — installed and in PATH
- [ ] **PostgreSQL 16** — installed, `postgres` user has a password, `hrms_dev` database created
- [ ] **pgAdmin 4** — installed and can connect to your local PostgreSQL
- [ ] **Docker Desktop** — installed and running (whale in system tray)
- [ ] **Redis** — running in Docker container, responds to PING
- [ ] **Node.js LTS** — installed and in PATH

### Configuration Checklist

- [ ] **VS Code settings.json** — formatter, format-on-save, rulers configured
- [ ] **Git global config** — name, email, and default branch set
- [ ] **SSH key** — generated and added to GitHub
- [ ] **SSH test** — `ssh -T git@github.com` shows your username
- [ ] **Virtual environment** — created and activated for the project
- [ ] **`.env` file** — created with all required variables
- [ ] **`.gitignore`** — includes `.env`, `.venv/`, `__pycache__/`

### Final Verification

Run the setup checker one more time to confirm everything:

```powershell
# Make sure your venv is activated
.\.venv\Scripts\Activate.ps1

# Run the checker
python check_setup.py
```

You should see all ✅ and the message:

```
✅ All 15 checks passed! You're ready to start.
```

---

**Congratulations.** You've set up a professional Python development environment on Windows. The hard part is done. From here, every phase of the bootcamp builds on this foundation — you'll be writing FastAPI endpoints, querying databases, building authentication systems, and deploying real applications.

When something breaks (and occasionally things do break — that's software development), come back to this guide's troubleshooting sections. The errors you see are the same ones every developer has seen before, and now you have the tools to fix them.

Start with Phase 0 → Phase 1, work through each module at your own pace, and don't hesitate to ask questions.

**Good luck. You've got this.**
