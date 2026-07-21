# Module 02 — Git

> **Phase 0: Software Engineering Fundamentals**

---

## What Git Is

**Git** is a **distributed version control system** created by Linus Torvalds in 2005 (the same person who created Linux). It tracks every change made to your code, allows you to collaborate with other developers without overwriting each other's work, and lets you travel back in time to any previous state of your codebase.

Git is the single most important tool in a software engineer's daily workflow. You will use it every single day.

---

## Why Every Developer Must Know Git

Without version control, software development is chaos:

```
Without Git:                        With Git:
──────────────────────────────      ──────────────────────────────────────
project_v1.py                       git log --oneline
project_v2.py                       a3f9b12 Fix login validation bug
project_v2_FINAL.py                 7e2c108 Add password reset feature
project_v2_FINAL_2.py               d8a5091 Update user profile page
project_v2_FINAL_USE_THIS.py        3b91f40 Initial commit
project_REALLY_FINAL.py
project_REALLY_FINAL_johns.py
```

Git solves:
- **Accidental deletion** — restore any file from any point in history
- **Collaboration** — multiple developers work simultaneously without conflict
- **Experimentation** — try risky changes in a branch; throw it away if it breaks things
- **Code review** — Pull Requests let teammates review changes before merging
- **Deployment** — tag specific commits as releases; deploy with confidence
- **Blame** — find out who changed what line and why (git blame)
- **Debugging** — find the commit that introduced a bug (git bisect)

---

## Learning Path

```
🟢 EASY          → Core commands. Every developer needs these.
🟡 INTERMEDIATE  → Branching and team collaboration.
🔴 ADVANCED      → Conflict resolution, history rewriting, mastery.
```

| Level | File | Topics |
|-------|------|---------|
| 🟢 Easy | [01-easy.md](./01-easy.md) | init, clone, add, commit, push, pull, status, log |
| 🟡 Intermediate | [02-intermediate.md](./02-intermediate.md) | Branches, PRs, merge, rebase, gitignore, Git Flow |
| 🔴 Advanced | [03-advanced.md](./03-advanced.md) | Conflicts, rebase -i, reset vs revert, stash, bisect, tags |

---

## Quick Reference — Git Command Cheat Sheet

### Getting Started

| Command | What It Does |
|---------|-------------|
| `git config --global user.name "Your Name"` | Set your name for commits |
| `git config --global user.email "you@email.com"` | Set your email for commits |
| `git init` | Initialize a new local repository |
| `git clone <url>` | Download a repository from a remote |

### Daily Workflow

| Command | What It Does |
|---------|-------------|
| `git status` | See which files changed/staged/untracked |
| `git diff` | See unstaged changes line-by-line |
| `git diff --staged` | See staged (added) changes |
| `git add <file>` | Stage a specific file |
| `git add .` | Stage all changes in current directory |
| `git commit -m "message"` | Commit staged changes with a message |
| `git push` | Upload commits to the remote |
| `git pull` | Download + merge changes from remote |
| `git fetch` | Download changes without merging |
| `git log --oneline` | View compact commit history |
| `git log --oneline --graph --all` | Visual branch graph |

### Branching

| Command | What It Does |
|---------|-------------|
| `git branch` | List all local branches |
| `git branch <name>` | Create a new branch |
| `git switch <name>` | Switch to a branch |
| `git switch -c <name>` | Create and switch to a new branch |
| `git merge <branch>` | Merge a branch into current branch |
| `git branch -d <name>` | Delete a branch (safe — won't delete unmerged) |
| `git branch -D <name>` | Force delete a branch |

### Undoing Things

| Command | What It Does |
|---------|-------------|
| `git restore <file>` | Discard unstaged changes to a file |
| `git restore --staged <file>` | Unstage a file (keep changes) |
| `git revert <hash>` | Create new commit that undoes a commit |
| `git reset --soft HEAD~1` | Undo last commit, keep changes staged |
| `git reset --mixed HEAD~1` | Undo last commit, keep changes unstaged |
| `git reset --hard HEAD~1` | Undo last commit, discard changes ⚠️ |

### Stashing

| Command | What It Does |
|---------|-------------|
| `git stash` | Temporarily save uncommitted changes |
| `git stash pop` | Restore stashed changes |
| `git stash list` | List all stashes |
| `git stash drop` | Delete the top stash |

### Remote Operations

| Command | What It Does |
|---------|-------------|
| `git remote -v` | List remote URLs |
| `git remote add origin <url>` | Connect local repo to remote |
| `git push -u origin main` | Push and set upstream tracking |
| `git push origin --delete <branch>` | Delete a remote branch |

### Advanced

| Command | What It Does |
|---------|-------------|
| `git rebase <branch>` | Rebase current branch onto another |
| `git rebase -i HEAD~3` | Interactive rebase of last 3 commits |
| `git cherry-pick <hash>` | Apply a specific commit to current branch |
| `git tag -a v1.0.0 -m "Release 1.0"` | Create an annotated tag |
| `git bisect start` | Start a binary search for a bug |
| `git blame <file>` | Show who last changed each line |

---

## Tools and Platforms

| Tool | What It Is |
|------|-----------|
| **Git** | The version control system itself (runs locally) |
| **GitHub** | Web platform that hosts Git repositories. Owned by Microsoft. |
| **GitLab** | GitHub alternative with built-in CI/CD. Can be self-hosted. |
| **Bitbucket** | GitHub alternative by Atlassian (Jira/Confluence company). |
| **VS Code** | Has excellent built-in Git UI via Source Control panel |
| **GitHub Desktop** | GUI app for Git (good for beginners) |
| **SourceTree** | Free Git GUI by Atlassian |

---

## Estimated Time

| Level | Time |
|-------|------|
| 🟢 Easy | 2–3 hours + practice |
| 🟡 Intermediate | 3–4 hours + practice |
| 🔴 Advanced | 4–5 hours + practice |

Start with [01-easy.md](./01-easy.md) →
