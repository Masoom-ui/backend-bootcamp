# Git Cheat Sheet — Every Command You Need

> Print this. Put it on your desk. You will use it every day.

---

## Setup (Do Once)

```bash
git config --global user.name "Your Name"
git config --global user.email "you@example.com"
git config --global core.editor "code --wait"     # VS Code as editor
git config --global init.defaultBranch main
```

---

## Starting a Repository

| Command | What it does |
|---|---|
| `git init` | Create a new repository in current folder |
| `git clone <url>` | Copy a remote repository to your machine |
| `git clone <url> my-folder` | Clone into a specific folder name |

---

## Daily Workflow

```bash
git status                    # See what's changed
git diff                      # See exact line changes
git diff --staged             # See staged changes

git add <file>                # Stage a specific file
git add .                     # Stage ALL changed files
git add -p                    # Stage changes interactively (chunk by chunk)

git commit -m "feat: add login endpoint"   # Commit with message
git commit --amend            # Edit the last commit message (before push!)

git push                      # Upload to remote
git push -u origin main       # Push and set upstream (first time)
git pull                      # Download + merge remote changes
git fetch                     # Download without merging
```

---

## Branching

```bash
git branch                    # List local branches
git branch -a                 # List all branches (including remote)
git branch feature/login      # Create a branch
git switch feature/login      # Switch to a branch
git switch -c feature/login   # Create AND switch (shortcut)

git branch -d feature/login   # Delete branch (safe — won't delete if unmerged)
git branch -D feature/login   # Force delete branch
git push origin --delete feature/login   # Delete remote branch
```

---

## Merging & Rebasing

```bash
git merge feature/login       # Merge a branch INTO current branch
git merge --no-ff feature/login  # Merge with a merge commit (keeps history)
git merge --squash feature/login # Squash all commits into one before merging

git rebase main               # Replay current branch's commits on top of main
git rebase -i HEAD~3          # Interactive rebase — edit last 3 commits
```

**In interactive rebase, commands:**
- `pick` — keep commit as-is
- `reword` — keep commit, edit message
- `squash` (or `s`) — merge into previous commit
- `fixup` (or `f`) — merge into previous, discard this message
- `drop` (or `d`) — delete this commit

---

## Undoing Things

| Situation | Command |
|---|---|
| Undo unstaged changes to a file | `git restore <file>` |
| Unstage a file (keep changes) | `git restore --staged <file>` |
| Undo last commit, keep changes staged | `git reset --soft HEAD~1` |
| Undo last commit, keep changes unstaged | `git reset --mixed HEAD~1` |
| Undo last commit, **DISCARD** changes | `git reset --hard HEAD~1` ⚠️ |
| Create a new commit that undoes a commit | `git revert <commit-hash>` |
| Discard ALL unstaged changes | `git checkout -- .` ⚠️ |

> ⚠️ `--hard` and discarding are irreversible. Be careful.

---

## Stashing (Save Work Without Committing)

```bash
git stash                     # Save current changes
git stash push -m "wip: login form"  # Save with a name
git stash list                # See all stashes
git stash pop                 # Apply most recent stash and remove it
git stash apply stash@{0}    # Apply a specific stash, keep it in list
git stash drop stash@{0}     # Delete a specific stash
git stash clear               # Delete all stashes
```

---

## Viewing History

```bash
git log                       # Full history
git log --oneline             # One line per commit
git log --oneline --graph     # ASCII branch graph
git log --oneline -10         # Last 10 commits
git log --author="Alice"      # Commits by author
git log --since="1 week ago"  # Recent commits
git log <file>                # History of a specific file

git show <commit-hash>        # Show changes in a commit
git diff main..feature/login  # Compare branches
```

---

## Remote

```bash
git remote -v                 # List remote connections
git remote add origin <url>   # Add a remote
git remote set-url origin <url>  # Change remote URL
git push origin <branch>      # Push specific branch
git push --force-with-lease   # Force push (safer than --force)
```

---

## Tags (Releases)

```bash
git tag                       # List tags
git tag v1.0.0                # Lightweight tag
git tag -a v1.0.0 -m "Release 1.0.0"  # Annotated tag (preferred)
git push origin v1.0.0        # Push a specific tag
git push origin --tags        # Push all tags
```

---

## Useful Tricks

```bash
git cherry-pick <commit-hash>  # Apply a specific commit to current branch
git bisect start               # Binary search to find a bug-introducing commit
git blame <file>               # See who wrote each line
git log -S "function_name"     # Find commits that added/removed a string
git shortlog -sn               # Contributor stats

# Undo a git add (unstage everything)
git reset HEAD

# See what changed between two commits
git diff abc123..def456

# Find all commits that touched a file
git log --follow -- path/to/file.py
```

---

## Conventional Commit Messages

Format: `<type>(<scope>): <description>`

| Type | When to use |
|---|---|
| `feat` | New feature |
| `fix` | Bug fix |
| `docs` | Documentation only |
| `style` | Formatting (no logic change) |
| `refactor` | Code change that's neither fix nor feature |
| `test` | Adding or fixing tests |
| `chore` | Build process, dependencies |
| `perf` | Performance improvement |
| `ci` | CI/CD changes |

Examples:
```
feat(auth): add JWT refresh token rotation
fix(users): handle None email in registration
docs(readme): add setup instructions for Windows
test(auth): add tests for token expiry edge cases
chore(deps): upgrade fastapi to 0.115
```

---

## .gitignore Essentials

```gitignore
# Python
__pycache__/
*.py[cod]
*.pyo
.venv/
venv/
*.egg-info/
dist/
build/
.mypy_cache/
.ruff_cache/

# Environment
.env
.env.local
.env.*.local
*.env

# IDE
.vscode/settings.json
.idea/
*.swp

# OS
.DS_Store
Thumbs.db

# Testing
.coverage
htmlcov/
.pytest_cache/

# Docker
*.log
```

---

## Git Flow Quick Reference

```
main         ← production-ready, tagged releases
develop      ← integration branch, always working
feature/*    ← new features, branch from develop
release/*    ← prep for release, branch from develop  
hotfix/*     ← urgent fixes, branch from main
```

```bash
# Start a feature
git switch develop
git switch -c feature/login-page

# Finish a feature
git switch develop
git merge --no-ff feature/login-page
git branch -d feature/login-page
```
