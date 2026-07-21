# 🟡 Intermediate — Branching & Collaboration

> **Module 02 | Phase 0: Software Engineering Fundamentals**

---

## Table of Contents

1. [What is a Branch?](#1-what-is-a-branch)
2. [git branch — List, Create, Delete](#2-git-branch--list-create-delete)
3. [git switch / git checkout — Switching Branches](#3-git-switch--git-checkout--switching-branches)
4. [git merge — Merging Branches](#4-git-merge--merging-branches)
5. [What is a Pull Request?](#5-what-is-a-pull-request)
6. [Git Flow Workflow](#6-git-flow-workflow)
7. [Merge vs Rebase](#7-merge-vs-rebase)
8. [git cherry-pick](#8-git-cherry-pick)
9. [.gitignore — Excluding Files](#9-gitignore--excluding-files)
10. [Exercises: Feature Branching in Practice](#10-exercises-feature-branching-in-practice)

---

## 1. What is a Branch?

### The Problem Branches Solve

Imagine you are working on a feature — a new user profile page. It takes 3 days. Meanwhile:
- A critical security bug is discovered that needs to be fixed TODAY
- Your teammate needs to work on the dashboard at the same time
- The main codebase must stay stable and deployable

Without branches, you would be stuck. With branches, each piece of work gets its own isolated copy of the codebase.

### What is a Branch? (The Concept)

A **branch** is a lightweight, moveable pointer to a specific commit. When you create a branch and make commits on it, those commits do not affect any other branch.

Think of it as **parallel universes for your code**:

```
Universe A (main branch):  Stable production code. Always works.
Universe B (feature/login): New login system in development.
Universe C (feature/search): Search feature being built.
Universe D (hotfix/crash):  Emergency bug fix.
```

Each universe starts from a common point and evolves independently. When a feature is ready, you **merge** its universe back into the main one.

### Visual Representation

```
                          ┌── commit E (feature/login)
                          │
main: A ── B ── C ── D ──┤── commit F (feature/search)
                          │
                          └── commit G ── H (hotfix/crash)

After merging hotfix:
main: A ── B ── C ── D ── G ── H (hotfix merged) ── I ── J ...
```

### Why Branches are "Lightweight"

A branch in Git is just a file containing a commit hash — 40 characters. Creating a branch is instant and free, unlike other VCS tools that would copy the entire codebase.

---

## 2. git branch — List, Create, Delete

### List Branches

```bash
# List local branches (* indicates current branch)
git branch

# Expected output:
# * main
#   feature/user-login
#   feature/dashboard

# List remote branches
git branch -r

# Expected output:
#   origin/main
#   origin/feature/user-login

# List ALL branches (local + remote)
git branch -a

# Expected output:
# * main
#   feature/user-login
#   remotes/origin/main
#   remotes/origin/feature/user-login
```

### Create a Branch

```bash
# Create a branch (stays on current branch)
git branch feature/user-login

# Create a branch starting from a specific commit
git branch hotfix/login-crash a3f9b12

# Create a branch starting from another branch
git branch feature/payment develop
```

> After `git branch <name>`, you are still on the same branch you were on. You need to switch to work on it.

### Delete a Branch

```bash
# Safe delete — fails if branch has unmerged changes
git branch -d feature/user-login

# Force delete — deletes even if not merged (careful!)
git branch -D feature/user-login

# Delete a remote branch
git push origin --delete feature/user-login
```

### Rename a Branch

```bash
# Rename current branch
git branch -m new-name

# Rename any branch
git branch -m old-name new-name
```

---

## 3. git switch / git checkout — Switching Branches

### Modern Way: git switch (recommended)

`git switch` was introduced in Git 2.23 as a clearer alternative to `git checkout` for branch operations.

```bash
# Switch to an existing branch
git switch main
# Output: Switched to branch 'main'

# Create a new branch and switch to it (most common workflow)
git switch -c feature/user-login
# Output: Switched to a new branch 'feature/user-login'

# Switch to a remote branch (creates a local tracking branch)
git switch feature/user-login
# If it exists on remote but not locally, Git will automatically
# set it up as a tracking branch
```

### Old Way: git checkout (still works)

```bash
# Switch branch (old syntax)
git checkout main

# Create and switch (old syntax)
git checkout -b feature/user-login
```

### Practical Daily Workflow

```bash
# Start working on a new feature
git switch main             # make sure you start from main
git pull                    # get latest changes
git switch -c feature/my-new-feature   # create feature branch

# ... make changes, commit, commit, commit ...

git push -u origin feature/my-new-feature  # push to remote

# Create a Pull Request on GitHub
# After PR is merged...

git switch main             # go back to main
git pull                    # get the merged changes
git branch -d feature/my-new-feature  # delete local branch
```

---

## 4. git merge — Merging Branches

### What is a Merge?

Merging takes the commits from one branch and integrates them into another branch. The most common case: you've finished work on a feature branch and want to bring it into `main`.

### Fast-Forward Merge

When `main` hasn't moved since you branched off, Git can simply move the pointer forward — no merge commit needed:

```
Before merge:
main:            A ── B
                      \
feature/login:         C ── D ── E

After merge (fast-forward):
main:            A ── B ── C ── D ── E
                                    ^ main moves here
```

```bash
git switch main
git merge feature/login

# Output:
# Updating a3f9b12..7e2c108
# Fast-forward
#  src/auth.py  | 45 ++++++++++++++++++++++++++++++++++++++
#  src/login.py | 23 +++++++++++++++++++++++++
#  2 files changed, 68 insertions(+)
```

### Three-Way Merge (Merge Commit)

When both branches have moved since they diverged, Git creates a **merge commit** that has two parents:

```
Before merge:
main:            A ── B ── F
                      \
feature/login:         C ── D ── E

After merge (merge commit M):
main:            A ── B ── F ── M
                      \       /
feature/login:         C ── D ── E

M = merge commit with two parents (F and E)
```

```bash
git switch main
git merge feature/login

# Output:
# Merge made by the 'ort' strategy.
#  src/auth.py  | 45 +++++++++
#  1 file changed, 45 insertions(+)
```

Git opens your editor to write a merge commit message (default: "Merge branch 'feature/login' into main").

### Merge With a Custom Message

```bash
git merge feature/login -m "Merge user login feature (#42)"
```

### Aborting a Merge

If you started a merge and want to cancel (especially if there are conflicts you don't want to resolve now):

```bash
git merge --abort
```

---

## 5. What is a Pull Request?

### The Concept

A **Pull Request (PR)** is a GitHub/GitLab feature — it is NOT a Git command. A PR is a request to merge your branch into another branch, with a built-in code review workflow.

When you open a PR you are saying: "I've finished this work. Here are the changes. Can someone review them before we merge into main?"

### Full Pull Request Walkthrough

**Step 1: Create a feature branch and push it**
```bash
git switch main
git pull
git switch -c feature/add-user-avatar

# Make your changes
echo "def update_avatar(user_id, image): pass" >> src/users.py

git add src/users.py
git commit -m "Add update_avatar endpoint"

git push -u origin feature/add-user-avatar
```

**Step 2: Open a Pull Request on GitHub**

1. Go to your GitHub repository
2. GitHub shows a banner: "feature/add-user-avatar recently pushed — Compare & Pull Request"
3. Click "Compare & Pull Request"
4. Fill in:
   - **Title**: Clear, concise (e.g., "Add user avatar upload feature")
   - **Description**: What does this PR do? Why? Any gotchas?
   - **Reviewers**: Tag teammates who should review it
   - **Labels**: `feature`, `bug`, `docs`, etc.
   - **Linked Issues**: "Closes #42" — automatically closes issue 42 when merged

**Step 3: Code Review**

Reviewers can:
- **Comment** on specific lines of code
- **Request changes** — block the merge until issues are fixed
- **Approve** — give a thumbs up

You respond to comments by making new commits to the branch (they automatically appear in the PR).

**Step 4: Merge**

Once approved:
- Click "Merge pull request"
- Choose merge strategy (Merge commit, Squash and merge, Rebase and merge)
- Click "Confirm merge"

**Step 5: Clean Up**

```bash
git switch main
git pull                                  # get the merged changes
git branch -d feature/add-user-avatar    # delete local branch
git push origin --delete feature/add-user-avatar  # delete remote branch
```

### What to Write in a PR Description

A good PR description:

```markdown
## What
Adds the ability for users to upload and update their profile avatar.

## Why
Users requested this in issue #42. Currently there is no way to personalize a profile.

## Changes
- Added `POST /api/users/{id}/avatar` endpoint
- Added image validation (type: JPEG/PNG, max: 5MB)
- Added image resizing to 256x256px using Pillow
- Added `avatar_url` field to user profile response

## Testing
- Run `pytest tests/test_avatar.py`
- Manually test by uploading JPEG, PNG, and GIF files

## Screenshots
[before/after screenshots if UI change]

Closes #42
```

---

## 6. Git Flow Workflow

### What is Git Flow?

**Git Flow** is a branching model — a set of rules for how teams use branches. It defines specific branch purposes and how they interact.

### Git Flow Branch Structure

```
                   ┌─── hotfix/login-crash ──────────────────────┐
                   │         (emergency fix)                      │
  ┌────────────────┴──────────────────────────────────────────────┴────►
  │ main (production releases only — NEVER commit directly here)
  └────────────────┬──────────────────────────────────────────────┬────►
                   │                                              │
                   │  (merged into both main AND develop)         │
                   │                                              │
  ┌────────────────┴──────────────────────────────────────────────┴────►
  │ develop (integration branch — all features merge here first)
  └──┬──────────────────────┬───────────────────────┬────────────────►
     │                      │                       │
     ▼                      ▼                       ▼
feature/login         feature/search         feature/payment
(developers work       (developers work       (developers work
 here)                  here)                  here)
```

### Branch Purposes in Git Flow

| Branch | Purpose | Merges into | Branched from |
|--------|---------|-------------|---------------|
| `main` | Production-ready code. Every commit is a release. | — | — |
| `develop` | Integration branch. Next release lives here. | `main` (via release) | `main` |
| `feature/*` | One feature per branch. | `develop` | `develop` |
| `release/*` | Release preparation (version bump, bug fixes). | `main` + `develop` | `develop` |
| `hotfix/*` | Emergency production fixes. | `main` + `develop` | `main` |

### Git Flow in Practice

**Starting a new feature:**
```bash
git switch develop
git pull
git switch -c feature/user-search

# ... work, commit, commit, commit ...

git switch develop
git merge feature/user-search
git branch -d feature/user-search
```

**Preparing a release:**
```bash
git switch develop
git pull
git switch -c release/1.2.0

# Update version numbers, write release notes
echo "1.2.0" > VERSION
git commit -am "Bump version to 1.2.0"

# Test the release

# Merge into main
git switch main
git merge release/1.2.0
git tag -a v1.2.0 -m "Release version 1.2.0"

# Also merge back into develop (so develop has the version bump)
git switch develop
git merge release/1.2.0

git branch -d release/1.2.0
git push --tags
```

**Emergency hotfix:**
```bash
git switch main
git pull
git switch -c hotfix/login-crash

# Fix the bug
git commit -am "Fix null pointer in login validator"

# Merge into main immediately
git switch main
git merge hotfix/login-crash
git tag -a v1.1.1 -m "Hotfix 1.1.1"

# Also merge into develop so develop has the fix
git switch develop
git merge hotfix/login-crash

git branch -d hotfix/login-crash
```

### Simpler Alternative: GitHub Flow

Many teams use a simpler workflow called **GitHub Flow**:

1. `main` is always deployable
2. Create a branch for every change
3. Open a PR when ready for review
4. Merge to `main` after approval
5. Deploy immediately after merge

This is simpler and works well for continuous deployment.

---

## 7. Merge vs Rebase

### The Problem

You created a feature branch from `main`. While you worked on it, teammates pushed 3 commits to `main`. Now your branch is "behind" main. Before merging your feature, you want to integrate those changes.

You have two options: **merge** or **rebase**.

### Merge

```
Before:
main:     A ── B ── C ── D ── E
                        \
feature:                 F ── G ── H

After merge (creates merge commit M):
main:     A ── B ── C ── D ── E ─────────── M
                        \                  /
feature:                 F ── G ── H ─────
```

```bash
git switch feature
git merge main
# Creates a merge commit: "Merge branch 'main' into feature"
```

**Pros of merge:**
- Preserves exact history — you can see when and where branches diverged and merged
- Safe — never rewrites existing commits
- Easy for beginners

**Cons of merge:**
- Clutters history with merge commits
- Hard to read linear history

### Rebase

Rebase **replays** your feature commits on top of the latest main. It's as if you branched off *after* the new commits.

```
Before:
main:     A ── B ── C ── D ── E
                        \
feature:                 F ── G ── H

After rebase:
main:     A ── B ── C ── D ── E
                                \
feature:                         F' ── G' ── H'

F', G', H' are NEW commits (different hashes) with the same changes as F, G, H
but with D+E as parents instead of C.
```

```bash
git switch feature
git rebase main
# Output:
# Successfully rebased and updated refs/heads/feature.
```

**Pros of rebase:**
- Clean, linear history — reads like code was always written sequentially
- Easier to understand at a glance

**Cons of rebase:**
- Rewrites commit hashes — dangerous if anyone else has the branch
- Can be confusing when there are conflicts

### The Golden Rule of Rebase

> **Never rebase a branch that others are working on.**

If you rebase a branch that someone else has cloned, their Git history will diverge from yours and merging becomes a nightmare. Only rebase your **own private feature branches** that no one else is using.

### Diagram Comparison

```
Merge history:                    Rebase history:
                                  
E ─────────────── M              E ── F' ── G' ── H'
│                 │              (linear, clean)
└── F ── G ── H ─┘
(shows parallel work but messy)
```

---

## 8. git cherry-pick

### What is cherry-pick?

`git cherry-pick` lets you apply a specific commit from any branch to your current branch. You are "picking a cherry" — taking just one commit without merging the whole branch.

### When to Use It

- You accidentally committed a fix to the wrong branch
- A critical bug fix on `develop` needs to go to `main` NOW (before the full feature is ready)
- You want to take a small utility function from a colleague's experimental branch

### How It Works

```
Before:
develop:  A ── B ── C ── D ── E
                        ↑
                  This is the commit we want

main:     A ── B

After cherry-pick:
develop:  A ── B ── C ── D ── E (unchanged)

main:     A ── B ── D' (copy of D's changes, new hash)
```

```bash
# Find the commit hash you want to copy
git log --oneline develop
# 7e2c108 Add email validator
# a3f9b12 (←this one!) Fix critical XSS vulnerability
# d8a5091 Add user search

# Apply just that commit to current branch (main)
git switch main
git cherry-pick a3f9b12

# Output:
# [main 3c8f912] Fix critical XSS vulnerability
#  1 file changed, 5 insertions(+), 2 deletions(-)
```

### Cherry-pick Multiple Commits

```bash
# Cherry-pick a range of commits
git cherry-pick a3f9b12..7e2c108

# Cherry-pick but don't auto-commit (stage changes only)
git cherry-pick a3f9b12 --no-commit

# Cherry-pick with custom message
git cherry-pick a3f9b12 -m 1  # when cherry-picking merge commits
```

### Cherry-pick Conflict

If the cherry-picked commit conflicts with your current code:

```bash
# Conflict occurs:
# CONFLICT (content): Merge conflict in src/validator.py
# error: could not apply a3f9b12...

# Fix conflicts in the files, then:
git add src/validator.py
git cherry-pick --continue

# Or abort the cherry-pick:
git cherry-pick --abort
```

---

## 9. .gitignore — Excluding Files

### What is .gitignore?

The `.gitignore` file tells Git which files and folders to **never track**. Files matching the patterns are invisible to Git — they won't show up in `git status`, and `git add .` won't add them.

### Why You Need It

Many files should never go into version control:

- **Secrets** — `.env` files with passwords, API keys, database credentials
- **Generated code** — compiled binaries, bytecode (`__pycache__/`, `*.pyc`)
- **Dependencies** — `node_modules/`, `venv/` (these are huge and should be installed from `requirements.txt`)
- **IDE settings** — `.vscode/`, `.idea/` (personal settings shouldn't be shared)
- **OS files** — `.DS_Store` (macOS), `Thumbs.db` (Windows)

### .gitignore Syntax

```gitignore
# This is a comment

# Ignore specific file
.env

# Ignore all files with this extension
*.pyc
*.log
*.tmp

# Ignore a directory
__pycache__/
node_modules/
venv/
.venv/

# Ignore a directory at any level
**/logs/

# Ignore all .txt files in a specific directory
docs/*.txt

# Negate (don't ignore this even if pattern above would)
!important.txt

# Ignore files only in root (not subdirectories)
/secret.key

# Ignore any file/dir called "build" (anywhere)
build/
```

### Python .gitignore Template

```gitignore
# Python
__pycache__/
*.py[cod]
*$py.class
*.so

# Virtual environments
.env
.venv
env/
venv/
ENV/
env.bak/
venv.bak/

# Distribution / packaging
.eggs/
dist/
build/
*.egg-info/
*.egg
MANIFEST

# PyInstaller
*.manifest
*.spec

# Unit test / coverage reports
htmlcov/
.tox/
.nox/
.coverage
.coverage.*
.cache
coverage.xml
*.cover
.hypothesis/
.pytest_cache/

# Jupyter Notebook
.ipynb_checkpoints/

# Environment variables (NEVER commit these)
.env
.env.local
.env.*.local

# IDEs
.vscode/
.idea/
*.swp
*.swo

# OS
.DS_Store
.DS_Store?
._*
.Spotlight-V100
.Trashes
ehthumbs.db
Thumbs.db

# Logs
*.log
logs/
```

### FastAPI/Python Project .gitignore

```gitignore
# Dependencies
.venv/
venv/
env/
__pycache__/
*.pyc

# Environment variables (CRITICAL - never commit this)
.env
.env.local

# Database files
*.db
*.sqlite
*.sqlite3

# Uploads / user files
uploads/
static/uploads/

# Generated
dist/
build/

# Testing
.pytest_cache/
htmlcov/
.coverage

# IDE
.vscode/
.idea/

# OS
.DS_Store
Thumbs.db
```

### Creating and Using .gitignore

```bash
# Create in your project root
touch .gitignore

# Open in VS Code and add your patterns
code .gitignore

# Add the .gitignore itself to git (it SHOULD be committed)
git add .gitignore
git commit -m "Add .gitignore"
```

### If You Already Committed a File That Should Be Ignored

```bash
# Stop tracking a file (remove from Git, keep local copy)
git rm --cached .env
git rm --cached -r __pycache__/

git commit -m "Remove accidentally committed .env and pycache"

# Add to .gitignore
echo ".env" >> .gitignore
git add .gitignore
git commit -m "Add .env to gitignore"
```

> **Important:** `git rm --cached` removes the file from Git tracking but leaves it on your disk. Without `--cached`, it would delete the file entirely.

### GitHub's gitignore Templates

GitHub provides ready-made `.gitignore` files for every language at [github.com/github/gitignore](https://github.com/github/gitignore). When creating a new repo on GitHub, you can select a template to auto-generate a `.gitignore`.

---

## 10. Exercises: Feature Branching in Practice

### Exercise 1: Feature Branch + Merge

```bash
# Setup
mkdir branching-practice
cd branching-practice
git init
git commit --allow-empty -m "Initial commit"

# Create main app file
cat > app.py << 'EOF'
# Main application

def home():
    return "Welcome to the app"
EOF

git add app.py
git commit -m "Add home function"

# Start working on login feature
git switch -c feature/login

# Add login function
cat >> app.py << 'EOF'

def login(username, password):
    # TODO: Implement authentication
    return f"Login attempt for {username}"
EOF

git add app.py
git commit -m "Add login function scaffold"

# Add more to the feature
cat >> app.py << 'EOF'

def logout():
    return "Logged out successfully"
EOF

git add app.py
git commit -m "Add logout function"

# View the branch history
git log --oneline --graph --all

# Merge back to main
git switch main
git merge feature/login
git branch -d feature/login

# View final history
git log --oneline --graph
```

---

### Exercise 2: Simulate Parallel Work + Merge

```bash
cd branching-practice

# Create feature/dashboard from main
git switch -c feature/dashboard

cat >> app.py << 'EOF'

def dashboard(user_id):
    return f"Dashboard for user {user_id}"
EOF

git add app.py
git commit -m "Add dashboard function"

# Meanwhile, "someone else" commits to main
git switch main
cat >> app.py << 'EOF'

def health_check():
    return {"status": "ok"}
EOF

git add app.py
git commit -m "Add health check endpoint"

# View diverged history
git log --oneline --graph --all

# Merge dashboard into main (will create a merge commit)
git merge feature/dashboard -m "Merge feature/dashboard into main"

# View the merge
git log --oneline --graph
git branch -d feature/dashboard
```

---

### Exercise 3: Practice the PR Workflow on GitHub

1. Create a repository on GitHub called `pr-practice`
2. Clone it locally
3. Create a branch `feature/add-calculator`
4. Add a `calculator.py` file with add/subtract/multiply/divide functions
5. Push the branch to GitHub
6. Create a Pull Request:
   - Write a good PR title and description
   - Review your own changes in the "Files changed" tab
7. Merge the PR
8. Pull the merged changes locally

---

### Exercise 4: Create a .gitignore for a Real Project

```bash
mkdir my-python-api
cd my-python-api
git init

# Create project structure
mkdir src tests
touch src/__init__.py
touch src/main.py
touch tests/test_main.py

# Create a .env file (simulating secrets)
echo "DATABASE_URL=postgresql://localhost/mydb" > .env
echo "SECRET_KEY=supersecret123" >> .env
echo "DEBUG=True" >> .env

# Create .gitignore
cat > .gitignore << 'EOF'
# Never commit these
.env
.env.*

# Python generated files
__pycache__/
*.pyc
.pytest_cache/
.venv/
venv/

# IDE
.vscode/
.idea/

# OS
.DS_Store
Thumbs.db
EOF

# Verify .env is ignored
git status
# .env should NOT appear in untracked files

git add .
git commit -m "Initial project structure"

# Confirm .env was not committed
git ls-files .env
# Should output nothing (empty = not tracked)
```

---

## Summary

| Concept | Key Takeaway |
|---------|-------------|
| Branch | Independent timeline of commits; lightweight and free to create |
| `git branch` | List, create, or delete branches |
| `git switch -c` | Create and switch to a new branch |
| `git merge` | Integrate commits from one branch into another |
| Fast-forward merge | Possible when target branch hasn't diverged |
| Merge commit | Created when both branches have diverged |
| Pull Request | GitHub/GitLab code review + merge workflow |
| Git Flow | `main` + `develop` + `feature/*` + `release/*` + `hotfix/*` |
| Rebase | Replays commits on top of another branch for cleaner history |
| cherry-pick | Apply a specific commit to a different branch |
| .gitignore | Exclude files from tracking (secrets, dependencies, generated files) |

**Next:** [03-advanced.md — Git Mastery](./03-advanced.md) →
