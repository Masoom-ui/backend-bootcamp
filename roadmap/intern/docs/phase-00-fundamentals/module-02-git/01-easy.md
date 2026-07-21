# 🟢 Easy — Git Basics

> **Module 02 | Phase 0: Software Engineering Fundamentals**

---

## Table of Contents

1. [What is Version Control and Why It Matters](#1-what-is-version-control-and-why-it-matters)
2. [What is a Repository — Local vs Remote](#2-what-is-a-repository--local-vs-remote)
3. [Installing Git and Configuring Your Identity](#3-installing-git-and-configuring-your-identity)
4. [git init — Starting a Repository](#4-git-init--starting-a-repository)
5. [git clone — Copying an Existing Repository](#5-git-clone--copying-an-existing-repository)
6. [git status — Seeing What Changed](#6-git-status--seeing-what-changed)
7. [git add — Staging Changes](#7-git-add--staging-changes)
8. [git commit — Saving a Snapshot](#8-git-commit--saving-a-snapshot)
9. [git push — Uploading to Remote](#9-git-push--uploading-to-remote)
10. [git pull — Downloading from Remote](#10-git-pull--downloading-from-remote)
11. [git log — Viewing History](#11-git-log--viewing-history)
12. [What is GitHub / GitLab?](#12-what-is-github--gitlab)
13. [Try It Yourself — Exercises](#try-it-yourself--exercises)

---

## 1. What is Version Control and Why It Matters

### The Problem: A Story Without Git

Imagine you are building a web application alone. It's Wednesday afternoon and everything works. You decide to refactor the authentication system.

```
Wednesday 3pm:  Everything works. app.py is 500 lines.
Wednesday 5pm:  Refactoring in progress. You delete old code.
Wednesday 7pm:  You realize the new approach won't work.
Wednesday 7pm:  The old code is GONE. You try to remember what it was.
Wednesday 11pm: You partially reconstruct it from memory.
                There are new bugs you didn't have before.
```

Without version control, you rely entirely on your memory to undo changes.

### The Problem Gets Worse With Teams

Imagine two developers working on the same file:

```
Developer A (9am):  Downloads login.py, starts working
Developer B (9am):  Downloads login.py, starts working
Developer A (11am): Finishes changes, uploads login.py (overwrites server copy)
Developer B (2pm):  Finishes changes, uploads login.py (OVERWRITES A's work!)
                    Developer A's changes are completely lost.
```

### Version Control Solves All of This

**Git** tracks every change to every file, forever. Key capabilities:

- **Undo anything** — revert any file to any previous state
- **History** — see exactly what changed, when, and who changed it
- **Branching** — work on new features without breaking working code
- **Collaboration** — merge changes from multiple developers intelligently
- **Backup** — code is stored locally AND on remote servers (GitHub)

### Real-World Analogy

Git is like **Google Docs track changes + version history**, but for code:
- Google Docs remembers every edit ever made
- You can see who made each change
- You can restore any previous version
- Multiple people can work simultaneously and merge changes

But Git is much more powerful — it handles complex merging scenarios, branching workflows, and works entirely from your terminal.

---

## 2. What is a Repository — Local vs Remote

### What is a Repository?

A **repository** (repo) is a folder tracked by Git. It contains:
- Your project files (code, configs, documentation)
- The entire history of every change ever made to those files
- Information about branches, tags, and remotes

The history is stored in a hidden `.git` folder inside your project directory.

```
my-project/
├── .git/               ← Git's internal storage (don't touch this)
│   ├── config
│   ├── HEAD
│   ├── objects/        ← All commits, files, trees stored here
│   └── refs/
├── src/
│   ├── main.py
│   └── utils.py
├── tests/
└── README.md
```

### Local vs Remote Repository

**Local repository** — lives on your computer. You work here.

**Remote repository** — lives on a server (GitHub, GitLab, Bitbucket). This is the shared copy that your whole team pushes to and pulls from.

```
  Your Laptop                     GitHub
┌──────────────┐                ┌──────────────┐
│  LOCAL REPO  │                │  REMOTE REPO │
│              │  git push ───► │  (origin)    │
│  Your files  │                │              │
│  + history   │ ◄─── git pull  │  Team's copy │
│              │                │              │
└──────────────┘                └──────────────┘

  You edit here                  Everyone syncs here
```

**Multiple developers with one remote:**

```
  Developer A          GitHub (origin)       Developer B
  ┌──────────┐         ┌──────────┐         ┌──────────┐
  │ local    │ push ──►│          │◄─── pull │ local    │
  │ repo A   │         │  REMOTE  │          │ repo B   │
  │          │◄── pull │          │ push ───►│          │
  └──────────┘         └──────────┘         └──────────┘
```

---

## 3. Installing Git and Configuring Your Identity

### Install Git

**Windows:**
```bash
# Option 1: Download from https://git-scm.com/download/win
# Option 2: Using winget
winget install --id Git.Git -e --source winget

# Option 3: Using chocolatey
choco install git
```

**macOS:**
```bash
# Git is usually pre-installed. To check:
git --version

# If not installed, macOS will prompt you to install Command Line Tools
# Or install via Homebrew:
brew install git
```

**Linux (Ubuntu/Debian):**
```bash
sudo apt update
sudo apt install git
```

### Verify Installation

```bash
git --version
# Expected output: git version 2.44.0  (or similar)
```

### Configure Your Identity

Before making any commits, you must tell Git who you are. This information is recorded in every commit you make.

```bash
# Set your name (use your real name — it appears in commit history)
git config --global user.name "Alice Johnson"

# Set your email (use the same email as your GitHub/GitLab account)
git config --global user.email "alice@example.com"

# Set your preferred code editor for commit messages (optional)
git config --global core.editor "code --wait"    # VS Code
git config --global core.editor "nano"           # nano (simpler)
git config --global core.editor "vim"            # vim

# Set default branch name to "main" (modern standard, was "master")
git config --global init.defaultBranch main

# Verify your settings
git config --global --list
```

**Expected output:**
```
user.name=Alice Johnson
user.email=alice@example.com
core.editor=code --wait
init.defaultBranch=main
```

> **Where is this stored?** In a file called `~/.gitconfig` (your home directory). You can open it to see all settings.

---

## 4. git init — Starting a Repository

Use `git init` to start tracking an existing folder with Git, or to create a brand new project.

### Starting from Scratch

```bash
# Create a new project folder and initialize Git
mkdir my-project
cd my-project
git init
```

**Expected output:**
```
Initialized empty Git repository in /home/alice/my-project/.git/
```

### What Just Happened?

```bash
ls -la
# You'll see the hidden .git directory was created
# drwxr-xr-x  .git
```

Git created a `.git` directory containing its internal database. Your project is now tracked.

### Starting in an Existing Folder

```bash
# If you already have a project
cd existing-project/
git init
```

This creates the `.git` folder but does not commit any existing files — you still need to add and commit them.

### Full Workflow After git init

```bash
mkdir my-python-project
cd my-python-project
git init

# Create your first file
echo "# My Python Project" > README.md
echo "print('Hello, World!')" > main.py

# Check status
git status
# Shows: Untracked files: README.md, main.py

# Stage all files
git add .

# Commit
git commit -m "Initial commit"
# Shows: [main (root-commit) a3f9b12] Initial commit
#         2 files changed, 2 insertions(+)

# Check log
git log --oneline
# Shows: a3f9b12 (HEAD -> main) Initial commit
```

---

## 5. git clone — Copying an Existing Repository

Use `git clone` to download a copy of a repository from a remote server (like GitHub) to your local machine.

### Basic Clone

```bash
# Clone a repository (creates a new folder with the repo name)
git clone https://github.com/username/repository-name.git

# Expected output:
# Cloning into 'repository-name'...
# remote: Enumerating objects: 156, done.
# remote: Counting objects: 100% (156/156), done.
# remote: Compressing objects: 100% (89/89), done.
# Receiving objects: 100% (156/156), 45.23 KiB | 2.31 MiB/s, done.
# Resolving deltas: 100% (42/42), done.
```

### Clone Into a Specific Folder

```bash
# Clone into a folder named "backend" instead of the repo name
git clone https://github.com/username/my-api.git backend

# Clone the current directory (. means "here")
git clone https://github.com/username/my-api.git .
```

### After Cloning

```bash
cd repository-name

# See all branches
git branch -a

# See commit history
git log --oneline

# See remote connection
git remote -v
# origin  https://github.com/username/repository-name.git (fetch)
# origin  https://github.com/username/repository-name.git (push)
```

The name **`origin`** is the default alias Git uses for the remote URL you cloned from.

---

## 6. git status — Seeing What Changed

`git status` is the command you will run most often. It shows you exactly what state your working directory is in.

### File States in Git

```
                  ┌─────────────────────────────────────────────────┐
UNTRACKED         │              TRACKED                             │
(git doesn't      │                                                   │
know about it)    │  UNMODIFIED  ──changes──►  MODIFIED             │
       │          │  (committed)               (edited but           │
       │          │                             not staged)          │
       │          │       ▲                          │               │
       │          │       │ commit                   │ git add       │
       │          │       │                          ▼               │
       └──git add─┼───────────────────────►  STAGED                  │
                  │                         (ready to commit)        │
                  └─────────────────────────────────────────────────┘
```

### Reading git status Output

```bash
git status
```

**Output when everything is clean:**
```
On branch main
Your branch is up to date with 'origin/main'.

nothing to commit, working tree clean
```

**Output with various states:**
```
On branch main
Your branch is ahead of 'origin/main' by 1 commit.
  (use "git push" to publish your local commits)

Changes to be committed:
  (use "git restore --staged <file>..." to unstage)
        modified:   src/auth.py          ← STAGED (green)
        new file:   src/utils.py         ← STAGED, new file

Changes not staged for commit:
  (use "git add <file>..." to update what will be committed)
  (use "git restore <file>..." to discard changes in working directory)
        modified:   README.md            ← MODIFIED but not staged (red)

Untracked files:
  (use "git add <file>..." to include in what will be committed)
        .env                             ← Git doesn't know about this
        tests/test_auth.py
```

### Short Status

```bash
git status -s
# Output:
# M  src/auth.py      (M in green = staged modified)
#  M README.md        (M in red = unstaged modified)
# A  src/utils.py     (A = staged new file)
# ?? .env             (?? = untracked)
```

---

## 7. git add — Staging Changes

Staging (also called "the index") is a preparation area. Before you commit, you explicitly choose which changes to include.

**Why stage?** Because you often make many changes, but want to commit them in logical groups. Maybe you fixed a bug AND added a feature — you'd commit them separately with different messages.

### Staging Commands

```bash
# Stage a specific file
git add README.md

# Stage a specific directory
git add src/

# Stage everything in the current directory (and subdirectories)
git add .

# Stage all modified and deleted tracked files (but not new untracked files)
git add -u

# Interactively choose which changes to stage (patch mode)
git add -p
```

### git add -p (Interactive Patch Mode)

This is incredibly useful. It shows you each change and asks if you want to stage it:

```bash
git add -p README.md

# Output shows each change chunk:
# diff --git a/README.md b/README.md
# -Old text here
# +New text here
# Stage this hunk [y,n,q,a,d,?]?
#   y = yes, stage this
#   n = no, skip this
#   q = quit
#   s = split into smaller chunks
```

### Unstaging

```bash
# Unstage a file (keeps the changes in your working directory)
git restore --staged README.md

# Or (older syntax)
git reset HEAD README.md
```

### Discarding Changes

```bash
# Discard all unstaged changes to a file (IRREVERSIBLE - changes are gone)
git restore README.md

# Discard all unstaged changes everywhere
git restore .
```

---

## 8. git commit — Saving a Snapshot

A **commit** is a permanent snapshot of your staged changes. It records:
- The changes to files
- Who made them (from your git config)
- When they were made
- A message describing what was done

### Basic Commit

```bash
git commit -m "Your commit message here"
```

**Expected output:**
```
[main a3f9b12] Your commit message here
 2 files changed, 47 insertions(+), 3 deletions(-)
 create mode 100644 src/utils.py
```

### Commit Message Quality

Commit messages are permanent and are seen by your entire team. They are also used to understand project history months later.

**Bad commit messages (don't do this):**

```bash
git commit -m "fix"
git commit -m "changes"
git commit -m "asdfgh"
git commit -m "wip"
git commit -m "stuff"
git commit -m "fixed the thing john mentioned"
```

**Good commit messages (do this):**

```bash
git commit -m "Fix null pointer in user registration validation"
git commit -m "Add email verification step to signup flow"
git commit -m "Update README with local setup instructions"
git commit -m "Refactor authentication to use JWT tokens"
git commit -m "Remove deprecated API v1 endpoints"
```

**Rules for good commit messages:**
1. Use the imperative mood: "Add feature" not "Added feature" or "Adding feature"
2. Keep the first line under 72 characters
3. Describe WHAT changed and WHY, not HOW (the code shows how)
4. Reference issue numbers when applicable: "Fix login error (#123)"

### Multi-line Commit Messages

```bash
# Open editor for a longer message (omit -m flag)
git commit

# In the editor:
# Line 1: Short summary (72 chars max)
#
# Line 3+: Detailed explanation
# - What problem does this commit solve?
# - Why was this approach chosen?
# - Any side effects or limitations?
```

### Shortcut: Add + Commit in One Step

```bash
# Stages all modified tracked files AND commits (skips "git add")
# Note: This does NOT include new untracked files
git commit -am "Your message here"
```

### Amend Last Commit

If you forgot to add a file or need to fix the commit message (before pushing):

```bash
# Fix the commit message
git commit --amend -m "Corrected commit message"

# Add a forgotten file to the last commit
git add forgotten-file.py
git commit --amend --no-edit  # keeps the same message
```

> **Warning:** Only amend commits that have NOT been pushed yet. Amending a pushed commit rewrites history and will cause problems for anyone who pulled it.

---

## 9. git push — Uploading to Remote

`git push` sends your local commits to the remote repository (GitHub/GitLab).

### First Push (Setting Upstream)

The first time you push a branch, you need to tell Git which remote branch to connect to:

```bash
# Push and set the upstream tracking branch
git push -u origin main

# Expected output:
# Enumerating objects: 5, done.
# Counting objects: 100% (5/5), done.
# Writing objects: 100% (5/5), 1.23 KiB | 1.23 MiB/s, done.
# Total 5 (delta 0), reused 0 (delta 0), pack-reused 0
# To https://github.com/alice/my-project.git
#  * [new branch]      main -> main
# Branch 'main' set up to track remote branch 'main' from 'origin'.
```

After setting `-u` once, subsequent pushes are just `git push`.

### Subsequent Pushes

```bash
# Push current branch to its tracked remote
git push

# Expected output:
# To https://github.com/alice/my-project.git
#    a3f9b12..7e2c108  main -> main
```

### Pushing a Feature Branch

```bash
# Create and push a feature branch
git switch -c feature/user-login
# ... make changes, commit ...
git push -u origin feature/user-login
```

### What Happens If You Can't Push?

If someone else pushed to the remote since your last pull:

```
! [rejected]        main -> main (fetch first)
error: failed to push some refs to 'https://github.com/alice/my-project.git'
hint: Updates were rejected because the remote contains work that you do not
hint: have locally. Integrate the remote changes (e.g.
hint: 'git pull ...') before pushing again.
```

**Solution:** Pull first, then push:

```bash
git pull           # download and merge remote changes
# resolve any merge conflicts if needed
git push           # now push
```

---

## 10. git pull — Downloading from Remote

`git pull` downloads the latest commits from the remote and merges them into your current branch.

```bash
# Pull latest changes from remote
git pull

# Expected output (if there were changes):
# remote: Enumerating objects: 7, done.
# remote: Counting objects: 100% (7/7), done.
# Unpacking objects: 100% (7/7), done.
# From https://github.com/alice/my-project
#    a3f9b12..7e2c108  main       -> origin/main
# Updating a3f9b12..7e2c108
# Fast-forward
#  README.md          | 12 ++++++++++++++++
#  src/auth.py        |  5 +++++
#  2 files changed, 17 insertions(+)

# Expected output (if already up to date):
# Already up to date.
```

### git pull vs git fetch

```
git fetch  = Download changes from remote but DON'T merge them
             Your local branch is unchanged.
             Changes sit in origin/main, not main.

git pull   = git fetch + git merge
             Downloads AND merges into your current branch.
```

When to use `fetch` instead of `pull`: when you want to inspect what changed before merging.

```bash
# Fetch first, inspect, then decide
git fetch
git log HEAD..origin/main --oneline  # see what's new on remote
git diff HEAD origin/main            # see the actual changes
git merge origin/main                # merge when ready
```

### Pull Rebase

Instead of creating a merge commit, rebase your local commits on top of remote changes:

```bash
git pull --rebase

# This produces a linear history instead of a merge commit.
# Recommended for most workflows.
```

---

## 11. git log — Viewing History

`git log` shows the commit history. By default it's verbose — learn these useful flags.

### Basic Log

```bash
git log

# Output:
# commit 7e2c108f3a4b5c6d7e8f9a0b1c2d3e4f5a6b7c8d
# Author: Alice Johnson <alice@example.com>
# Date:   Sun Jul 20 10:30:00 2026 +0000
#
#     Add email verification to signup flow
#
# commit a3f9b128e7f6c5d4e3f2a1b0c9d8e7f6a5b4c3d2
# Author: Alice Johnson <alice@example.com>
# Date:   Sat Jul 19 14:00:00 2026 +0000
#
#     Initial commit
```

### Useful Log Flags

```bash
# One line per commit (most useful for overview)
git log --oneline
# a3f9b12 (HEAD -> main, origin/main) Add email verification to signup flow
# 7e2c108 Fix null pointer in registration
# d8a5091 Initial commit

# Show branch graph
git log --oneline --graph --all
# * a3f9b12 (HEAD -> main) Add email verification
# * 7e2c108 Fix null pointer
# | * 2f8e3c1 (feature/dashboard) Add dashboard page
# |/
# * d8a5091 Initial commit

# Show last 5 commits
git log --oneline -5

# Show commits by a specific author
git log --oneline --author="Alice"

# Show commits affecting a specific file
git log --oneline -- src/auth.py

# Show commits from a date
git log --oneline --since="2026-07-01"

# Show full diff for each commit
git log -p

# Show stats (how many lines changed)
git log --stat --oneline
```

### Viewing a Specific Commit

```bash
# Show the changes introduced by a specific commit
git show a3f9b12

# Show just the commit message and metadata
git show a3f9b12 --stat
```

---

## 12. What is GitHub / GitLab?

### GitHub

**GitHub** (owned by Microsoft) is the world's largest platform for hosting Git repositories. It adds:

- **Web interface** — browse code, history, branches in your browser
- **Pull Requests** — code review workflow
- **Issues** — bug tracking and feature requests
- **Actions** — CI/CD pipeline automation
- **GitHub Pages** — free static website hosting
- **Security scanning** — Dependabot alerts for vulnerable dependencies

GitHub is where most open-source projects live. When you `git clone` from a public repo, you're usually using GitHub.

### GitLab

**GitLab** is a full DevOps platform that includes everything GitHub has, plus:

- **Built-in CI/CD** — more powerful pipelines than GitHub Actions
- **Container Registry** — host Docker images
- **Self-hosted option** — run your own GitLab instance on your own servers (huge for companies with data privacy requirements)

Many companies use self-hosted GitLab for internal code while contributing to open source on GitHub.

### The Relationship Between Git and GitHub

```
Git     = The tool (the version control system)
GitHub  = A website that hosts Git repositories

Git was invented before GitHub existed.
You can use Git with no GitHub at all (local repos only).
GitHub is just one of many places to store remote Git repos.
```

### Creating Your First GitHub Repository

1. Go to [github.com](https://github.com) and sign in
2. Click the **+** button in the top right → "New repository"
3. Fill in:
   - Repository name: `my-first-project`
   - Description: optional
   - Public vs Private: your choice
   - Do NOT initialize with README if you already have a local repo
4. Click "Create repository"
5. GitHub will show you commands to connect your local repo:

```bash
# For an existing local repo:
git remote add origin https://github.com/yourusername/my-first-project.git
git branch -M main
git push -u origin main
```

### SSH vs HTTPS for GitHub

When cloning/pushing to GitHub, you can use two protocols:

**HTTPS** (simpler to set up):
```bash
git clone https://github.com/username/repo.git
# Requires username + password (or personal access token)
```

**SSH** (more convenient long-term):
```bash
git clone git@github.com:username/repo.git
# Requires an SSH key pair set up in your GitHub settings
# Once set up, no password needed on every push/pull
```

**Setting up SSH keys:**
```bash
# Generate an SSH key pair
ssh-keygen -t ed25519 -C "alice@example.com"
# Press Enter to accept default location (~/.ssh/id_ed25519)
# Enter a passphrase (recommended) or leave empty

# Show your public key
cat ~/.ssh/id_ed25519.pub

# Copy the output and add it to GitHub:
# GitHub → Settings → SSH and GPG Keys → New SSH Key → Paste
```

---

## Try It Yourself — Exercises

### Exercise 1: Your First Repository

```bash
# 1. Create a new directory
mkdir git-practice
cd git-practice

# 2. Initialize Git
git init

# 3. Create a README file
echo "# Git Practice" > README.md
echo "" >> README.md
echo "This is my first Git repository." >> README.md

# 4. Check status
git status

# 5. Stage the file
git add README.md

# 6. Check status again (notice the difference)
git status

# 7. Make your first commit
git commit -m "Add README with project description"

# 8. View the log
git log --oneline
```

---

### Exercise 2: Make Multiple Commits

```bash
# Continue in git-practice/

# Create a Python file
cat > hello.py << 'EOF'
def greet(name):
    return f"Hello, {name}!"

print(greet("World"))
EOF

# Stage and commit
git add hello.py
git commit -m "Add hello.py with greet function"

# Modify the file
cat >> hello.py << 'EOF'

def farewell(name):
    return f"Goodbye, {name}!"

print(farewell("World"))
EOF

# Stage and commit
git add hello.py
git commit -m "Add farewell function to hello.py"

# View the history
git log --oneline

# View what changed in each commit
git log --oneline --stat
```

---

### Exercise 3: Create a GitHub Repository and Push

1. Create a new **public** repository called `git-practice` on GitHub (without initializing it)
2. Connect your local repo to GitHub:

```bash
# Inside your git-practice folder:
git remote add origin https://github.com/YOURUSERNAME/git-practice.git

# Verify the remote was added
git remote -v

# Push your commits
git push -u origin main

# Verify on GitHub — you should see your files and commit history
```

---

### Exercise 4: Simulate Collaboration (Solo)

```bash
# In a NEW, separate terminal/directory:
mkdir git-practice-copy
cd git-practice-copy

# Clone your repo
git clone https://github.com/YOURUSERNAME/git-practice.git .

# Make a change
echo "## About" >> README.md
echo "" >> README.md
echo "This file was edited from the cloned copy." >> README.md

# Commit and push
git add README.md
git commit -m "Add About section to README"
git push

# Go back to original directory
cd ../git-practice

# Pull the change you just pushed from the other directory
git pull

# Confirm the README now has the About section
cat README.md
```

---

### Exercise 5: Practice Undoing

```bash
cd git-practice

# Create a temporary file
echo "This file will be staged then unstaged" > temp.txt
git add temp.txt

# Check status (should show as staged)
git status

# Unstage it
git restore --staged temp.txt

# Check status (should show as untracked)
git status

# Now stage it and commit it
git add temp.txt
git commit -m "Add temp.txt"

# Undo the commit (keep the file, keep the changes staged)
git reset --soft HEAD~1

# Check status (commit is undone, changes still staged)
git status

# Unstage and discard
git restore --staged temp.txt
git restore temp.txt

# Clean up
rm temp.txt
```

---

## Summary

| Command | What You Learned |
|---------|-----------------|
| `git config` | Set your identity for all commits |
| `git init` | Start tracking a folder with Git |
| `git clone <url>` | Download a remote repository |
| `git status` | See file states: untracked, modified, staged |
| `git add` | Move changes to the staging area |
| `git commit -m` | Save a permanent snapshot with a message |
| `git push` | Upload local commits to remote |
| `git pull` | Download and merge remote changes |
| `git log --oneline` | View compact commit history |
| GitHub | Web platform for hosting and collaborating on Git repos |

**Next:** [02-intermediate.md — Branching & Collaboration](./02-intermediate.md) →
