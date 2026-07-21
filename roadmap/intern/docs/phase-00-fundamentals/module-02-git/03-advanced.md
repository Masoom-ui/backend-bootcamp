# 🔴 Advanced — Git Mastery

> **Module 02 | Phase 0: Software Engineering Fundamentals**

---

## Table of Contents

1. [Merge Conflicts — How They Happen and How to Resolve Them](#1-merge-conflicts)
2. [Interactive Rebase — git rebase -i](#2-interactive-rebase--git-rebase--i)
3. [git reset vs git revert](#3-git-reset-vs-git-revert)
4. [Squash Commits — Keeping History Clean](#4-squash-commits--keeping-history-clean)
5. [Git Tags — Versioning Releases](#5-git-tags--versioning-releases)
6. [git stash — Save Work in Progress](#6-git-stash--save-work-in-progress)
7. [git bisect — Finding the Bug-Introducing Commit](#7-git-bisect--finding-the-bug-introducing-commit)
8. [Conventional Commits](#8-conventional-commits)
9. [Protected Branches and Branch Policies](#9-protected-branches-and-branch-policies)
10. [Signing Commits with GPG](#10-signing-commits-with-gpg)
11. [Try It Yourself — Exercises](#try-it-yourself--exercises)

---

## 1. Merge Conflicts

### How Conflicts Happen

A merge conflict occurs when **two branches modify the same lines of the same file**, and Git cannot automatically determine which version is correct. Git stops and asks you to resolve it manually.

**Scenario:**

```
Both developers start with this content in auth.py line 5:
    timeout = 30

Developer A changes it to:
    timeout = 60    (needs longer timeout for slow networks)

Developer B changes it to:
    timeout = 15    (wants faster failures for snappy UX)

When A and B both merge their branches → CONFLICT
Git cannot know which timeout value is correct.
Only a human can decide.
```

### Conflict Markers

When a conflict occurs, Git adds **conflict markers** to the file:

```python
def authenticate(username, password):
    """Authenticate a user against the database."""
    
<<<<<<< HEAD
    # Current branch's version (what you have)
    timeout = 60
    max_retries = 3
=======
    # Incoming branch's version (what you're merging in)
    timeout = 15
    max_retries = 5
>>>>>>> feature/fast-auth
    
    return db.check_credentials(username, password, timeout=timeout)
```

| Marker | Meaning |
|--------|---------|
| `<<<<<<< HEAD` | Start of your current branch's content |
| `=======` | Separator between the two versions |
| `>>>>>>> branch-name` | End of the incoming branch's content |

Everything between `<<<<<<< HEAD` and `=======` is what YOUR branch has.
Everything between `=======` and `>>>>>>> branch-name` is what the OTHER branch has.

### Resolving a Conflict

You must decide: keep your version, keep theirs, or combine both. Then remove all conflict markers.

**Option A — Keep your version:**
```python
def authenticate(username, password):
    timeout = 60
    max_retries = 3
    return db.check_credentials(username, password, timeout=timeout)
```

**Option B — Keep their version:**
```python
def authenticate(username, password):
    timeout = 15
    max_retries = 5
    return db.check_credentials(username, password, timeout=timeout)
```

**Option C — Combine both (often the right answer):**
```python
def authenticate(username, password):
    timeout = 30    # compromise value
    max_retries = 5  # take their higher retry count
    return db.check_credentials(username, password, timeout=timeout)
```

### Full Conflict Resolution Workflow

```bash
# Trigger a merge
git merge feature/fast-auth

# Git reports:
# Auto-merging src/auth.py
# CONFLICT (content): Merge conflict in src/auth.py
# Automatic merge failed; fix conflicts and then commit the result.

# See which files have conflicts
git status
# both modified:   src/auth.py

# Option 1: Open in VS Code (shows nice conflict UI)
code src/auth.py

# Option 2: Edit in terminal
nano src/auth.py

# After editing, remove ALL conflict markers, save the file

# Mark as resolved
git add src/auth.py

# If there were multiple conflicted files, add them all
# git add .

# Complete the merge
git commit
# Git opens editor with a pre-filled merge commit message

# Or abort the merge entirely if you're not ready
git merge --abort
```

### VS Code Conflict Resolution

VS Code shows conflict markers as colored regions with clickable buttons:

```
┌─────────────────────────────────────────────────┐
│ Accept Current Change | Accept Incoming Change   │
│ Accept Both Changes | Compare Changes             │
├─────────────────────────────────────────────────┤
│ <<<<<<< HEAD                                    │
│     timeout = 60     ← Click "Accept Current"  │
│ =======                                         │
│     timeout = 15     ← Click "Accept Incoming" │
│ >>>>>>> feature/fast-auth                       │
└─────────────────────────────────────────────────┘
```

Click the action that makes sense, or manually edit the file.

### Preventing Conflicts

- Pull frequently (`git pull` before starting work each day)
- Keep branches short-lived (merge within 1–3 days)
- Communicate with teammates about who is touching what files
- Use feature flags to merge incomplete work safely

---

## 2. Interactive Rebase — git rebase -i

### What is Interactive Rebase?

Interactive rebase (`git rebase -i`) lets you **rewrite your commit history** before sharing it. You can:

- **Squash** multiple commits into one
- **Reword** commit messages
- **Reorder** commits
- **Edit** a commit (split it into multiple, or amend changes)
- **Drop** commits entirely

> **Rule:** Only use interactive rebase on commits that have NOT been pushed to a shared remote branch. Rewriting shared history causes problems for your teammates.

### Opening Interactive Rebase

```bash
# Rebase the last N commits
git rebase -i HEAD~3   # last 3 commits
git rebase -i HEAD~5   # last 5 commits

# Rebase everything since branching off main
git rebase -i main

# Rebase since a specific commit (not including it)
git rebase -i a3f9b12
```

### The Interactive Rebase Editor

Git opens your text editor with a list of commits in **oldest-first order**:

```
pick 7a1b2c3 Add user model
pick 4d5e6f7 Add user controller (WIP)
pick 8g9h0i1 fix typo
pick 2j3k4l5 Add user routes
pick 6m7n8o9 more fixes
pick 0p1q2r3 actually final fix

# Rebase a3f9b12..0p1q2r3 onto a3f9b12 (6 commands)
#
# Commands:
# p, pick   = use commit
# r, reword = use commit, but edit the commit message
# e, edit   = use commit, but stop for amending
# s, squash = use commit, but meld into previous commit
# f, fixup  = like squash, but discard this commit's log message
# d, drop   = remove commit
```

### Squashing: Combining Commits

Change `pick` to `squash` (or `s`) on commits you want to merge into the previous one:

```
pick 7a1b2c3 Add user model
squash 4d5e6f7 Add user controller (WIP)
squash 8g9h0i1 fix typo
squash 2j3k4l5 Add user routes
squash 6m7n8o9 more fixes
squash 0p1q2r3 actually final fix
```

Git will open a second editor to write the combined commit message:

```
# This is a combination of 6 commits.
# The first commit's message is:
Add user model

# This is the 2nd commit message:
Add user controller (WIP)

# This is the 3rd commit message:
fix typo
...
```

Delete all the messy messages and write a clean one:

```
Add full user management (model, controller, routes)

- User model with name, email, role fields
- CRUD controller with validation
- REST routes: GET/POST /users, GET/PUT/DELETE /users/:id
```

### Rewording: Fix a Commit Message

```
pick 7a1b2c3 Add user model
reword 4d5e6f7 Add user controller (WIP)   ← change to reword
pick 8g9h0i1 Add user routes
```

Git will stop at that commit and open an editor for you to fix the message.

### Dropping: Remove a Commit

```
pick 7a1b2c3 Add user model
drop 4d5e6f7 Accidentally committed .env file  ← remove this commit
pick 8g9h0i1 Add user routes
```

> **Warning:** Dropping a commit removes those changes. Make sure they are either captured in another commit or you truly don't need them.

### Reordering Commits

Simply change the order of lines in the editor:

```
# Before:
pick 7a1b2c3 Add user model
pick 4d5e6f7 Add product model
pick 8g9h0i1 Add user routes

# After (moved product model last):
pick 7a1b2c3 Add user model
pick 8g9h0i1 Add user routes
pick 4d5e6f7 Add product model
```

### Editing a Commit (to Split It)

If a single commit contains too many unrelated changes:

```
edit 7a1b2c3 Add user auth and fix unrelated billing bug
```

Git pauses after applying that commit. Now you can:

```bash
# Undo the commit (keep changes staged)
git reset HEAD~

# Now the changes are unstaged. Split them into separate commits:
git add src/auth.py
git commit -m "Add user authentication"

git add src/billing.py
git commit -m "Fix billing calculation rounding error"

# Continue the rebase
git rebase --continue
```

---

## 3. git reset vs git revert

Both undo changes, but in fundamentally different ways. Choosing the wrong one can cause serious problems.

### The Core Difference

```
git revert:  Creates a NEW commit that undoes a previous commit.
             History is preserved. Safe for shared branches.

git reset:   Moves the branch pointer backward to an earlier commit.
             Changes are removed from history. NEVER use on shared branches.
```

```
git revert:
Before:  A ── B ── C ── D
After:   A ── B ── C ── D ── D' (D' undoes what D did)

git reset:
Before:  A ── B ── C ── D
After:   A ── B ── C         (D is gone from history)
```

### git revert — The Safe Undo

```bash
# Undo a specific commit (creates a new commit)
git revert a3f9b12

# Undo the last commit
git revert HEAD

# Undo a merge commit (specify which parent to revert to)
git revert -m 1 HEAD

# Revert without immediately committing
git revert a3f9b12 --no-commit
```

**When to use:** When the commit is already on a shared branch (main, develop). You need to preserve history.

**Example:**
```bash
# Someone merged broken code to main
# Find the bad commit
git log --oneline main
# 7e2c108 Deploy new payment system  ← this broke everything
# a3f9b12 Add product catalog
# d8a5091 ...

# Revert it safely
git revert 7e2c108
# Opens editor for revert commit message
# "Revert 'Deploy new payment system'"

git push
# Now main has the revert commit, history intact
```

### git reset — The Powerful (and Dangerous) Undo

`git reset` has three modes that differ in what happens to the changes:

#### --soft: Undo commit, keep changes staged

```bash
git reset --soft HEAD~1

# Before: Commit exists in history, changes committed
# After:  Commit removed from history, changes still STAGED
#         You can immediately re-commit with a different message
```

```
Before: ... ── A ── B  (HEAD points to B)
After:  ... ── A       (HEAD points to A, B's changes are staged)
```

**Use case:** You made a commit but realize the message is wrong, or you want to combine it with the next commit.

#### --mixed: Undo commit, keep changes unstaged (DEFAULT)

```bash
git reset HEAD~1         # --mixed is default
git reset --mixed HEAD~1

# Before: Commit exists in history, changes committed
# After:  Commit removed from history, changes in working directory but NOT staged
#         You need to re-add files before recommitting
```

**Use case:** You committed prematurely and want to re-stage changes differently.

#### --hard: Undo commit, DISCARD all changes

```bash
git reset --hard HEAD~1

# Before: Commit exists in history, changes committed
# After:  Commit removed from history, changes GONE COMPLETELY
#         ⚠️ IRREVERSIBLE
```

**Use case:** You want to completely throw away the last commit and all its changes. Be absolutely sure you don't need them.

```bash
# Useful with hard reset:

# Discard all uncommitted changes (go back to last commit state)
git reset --hard HEAD

# Go back 3 commits, discarding everything
git reset --hard HEAD~3

# Go back to a specific commit
git reset --hard a3f9b12
```

### Decision Guide

```
"I want to undo a commit that's on main/develop/shared branch"
→ git revert

"I want to undo a local commit before pushing (keep changes staged)"
→ git reset --soft HEAD~1

"I want to undo a local commit before pushing (unstage changes)"
→ git reset --mixed HEAD~1

"I want to throw away my last commit AND all those changes forever"
→ git reset --hard HEAD~1  ⚠️ make sure!

"I want to throw away ALL uncommitted changes to a file"
→ git restore filename.py

"I want to throw away ALL uncommitted changes everywhere"
→ git restore .
```

---

## 4. Squash Commits — Keeping History Clean

### Why Squash?

During development you make many small commits:

```
git log --oneline feature/payment
# 9k2l3m4 fix
# 8j1k2l3 also fix this
# 7i0j1k2 one more fix
# 6h9i0j1 WIP payment integration
# 5g8h9i0 Add Stripe webhook handler
# 4f7g8h9 Add payment model
```

This "noisy" history makes it hard to understand what the feature actually did. Squashing combines all these into meaningful commits before merging:

```
After squash:
# 2c3d4e5 Add Stripe payment integration with webhook support
```

### Method 1: Squash During Merge (GitHub)

On GitHub, when merging a PR, choose **"Squash and merge"**. GitHub automatically combines all commits into one and lets you write a clean message.

### Method 2: Interactive Rebase

```bash
# Squash last 6 commits
git rebase -i HEAD~6

# In editor, change all but the first to 'squash':
# pick 4f7g8h9 Add payment model
# squash 5g8h9i0 Add Stripe webhook handler
# squash 6h9i0j1 WIP payment integration
# squash 7i0j1k2 one more fix
# squash 8j1k2l3 also fix this
# squash 9k2l3m4 fix

# Write the combined message:
# Add Stripe payment integration
#
# - Payment model with amount, currency, status fields
# - Stripe webhook handler for payment events
# - Support for capture, refund, and dispute events
# - Unit tests for all payment flows
```

### Method 3: Soft Reset + Recommit

A quick squash technique for all commits on a feature branch:

```bash
# Find where feature branch diverged from main
git merge-base HEAD main

# Output: a3f9b12

# Soft reset to that point (all changes are now staged)
git reset --soft a3f9b12

# Recommit everything as one commit
git commit -m "Add Stripe payment integration"
```

---

## 5. Git Tags — Versioning Releases

### What Are Tags?

Tags are **permanent markers** on specific commits. Unlike branches (which move as you add commits), tags never change. They're used to mark release points: `v1.0.0`, `v2.3.1`, etc.

### Semantic Versioning (SemVer)

The standard versioning scheme: `MAJOR.MINOR.PATCH`

```
v2.4.1
│ │ └── PATCH: Bug fixes. Backward compatible.
│ └──── MINOR: New features. Backward compatible.
└────── MAJOR: Breaking changes. Not backward compatible.

Examples:
v1.0.0  → First stable release
v1.0.1  → Bug fix
v1.1.0  → New feature added
v2.0.0  → Breaking API changes
v2.0.0-alpha.1  → Pre-release
v2.0.0-beta.2   → Beta pre-release
v2.0.0-rc.1     → Release candidate
```

### Lightweight vs Annotated Tags

**Lightweight tag** — just a pointer to a commit (like a branch that doesn't move):
```bash
git tag v1.0.0
```

**Annotated tag** — contains metadata: tagger name, email, date, and a message. Use this for releases:
```bash
git tag -a v1.0.0 -m "Release version 1.0.0 - First stable release"
```

### Tag Commands

```bash
# Create an annotated tag on current commit
git tag -a v1.2.0 -m "Release 1.2.0 - Add user authentication"

# Tag a specific past commit
git tag -a v1.0.0 a3f9b12 -m "Retroactive v1.0.0 tag"

# List all tags
git tag

# List tags with their messages
git tag -n

# Show tag details
git show v1.2.0

# Push a specific tag to remote
git push origin v1.2.0

# Push ALL tags
git push origin --tags

# Delete a local tag
git tag -d v1.0.0

# Delete a remote tag
git push origin --delete v1.0.0

# Checkout a tag (enter "detached HEAD" state)
git checkout v1.0.0
```

### GitHub Releases

Tags on GitHub create a **Releases** page. When you push a tag, go to GitHub → Releases → "Create Release from tag". You can add:
- Release notes (changelog)
- Binary attachments (compiled executables, etc.)
- Mark as pre-release

### Tagging in a CI/CD Pipeline

```bash
# In a deployment script:
VERSION="v$(cat VERSION)"  # read version from file
git tag -a "$VERSION" -m "Automated release $VERSION"
git push origin "$VERSION"
```

---

## 6. git stash — Save Work in Progress

### What is git stash?

`git stash` temporarily shelves (stashes) changes you've made so you can work on something else and come back to them later.

### When to Use It

- You're in the middle of a feature and a critical bug needs attention **right now**
- You accidentally started work on the wrong branch
- You want to pull the latest changes but have uncommitted work in progress

### Basic Stash Usage

```bash
# You're in the middle of editing files...
git status
# modified: src/auth.py
# modified: src/models.py
# Untracked: tests/test_auth.py

# Stash everything (tracked modified files only)
git stash

# Expected output:
# Saved working directory and index state WIP on main: a3f9b12 Last commit

# Your working directory is now clean
git status
# nothing to commit, working tree clean

# Do your other work (switch branches, pull, fix bug, etc.)
git switch hotfix/critical-bug
# ... fix bug, commit, push ...
git switch main
git pull

# Restore your stashed work
git stash pop

# Your files are back as they were
git status
# modified: src/auth.py
# modified: src/models.py
```

### Including Untracked Files

```bash
# Stash includes untracked files too
git stash -u
# or
git stash --include-untracked

# Stash EVERYTHING including ignored files
git stash -a
# or
git stash --all
```

### Named Stashes

```bash
# Create a stash with a descriptive message
git stash push -m "WIP: implement OAuth flow"
git stash push -m "WIP: add rate limiting middleware"

# List all stashes
git stash list
# stash@{0}: WIP on main: a3f9b12 WIP: add rate limiting middleware
# stash@{1}: WIP on main: a3f9b12 WIP: implement OAuth flow

# Apply a specific stash (by index)
git stash apply stash@{1}   # apply OAuth flow stash

# Apply and delete (pop) a specific stash
git stash pop stash@{1}
```

### Other Stash Commands

```bash
# See what's in a stash
git stash show
git stash show -p    # show full diff

# Apply stash without removing it from stash list
git stash apply

# Remove a specific stash without applying it
git stash drop stash@{0}

# Remove ALL stashes
git stash clear
```

### Stash Only Specific Files

```bash
# Stash only specific files
git stash push -m "stash auth only" src/auth.py

# Stash with interactive patch selection
git stash push -p
```

---

## 7. git bisect — Finding the Bug-Introducing Commit

### What is git bisect?

`git bisect` performs a **binary search** through your commit history to find the exact commit that introduced a bug. Instead of manually checking hundreds of commits, bisect narrows it down in `log2(N)` steps.

**Example:** 1000 commits between last known good version and now = only 10 bisect steps needed!

### The Process

```
1. Tell Git: "I know this commit was GOOD (no bug)"
2. Tell Git: "I know this commit is BAD (has bug)"
3. Git checks out the middle commit
4. You test it: is the bug present?
5. Tell Git "bad" or "good"
6. Git narrows to the next middle point
7. Repeat until the culprit is found
```

### Step-by-Step Usage

```bash
# Start bisect
git bisect start

# Tell Git: current state has the bug
git bisect bad

# Tell Git: the state 3 months ago was good
# (use a tag, branch name, or commit hash)
git bisect good v1.0.0
# or
git bisect good a3f9b12

# Git will say:
# Bisecting: 256 revisions left to test after this (roughly 8 steps)
# [middle-commit-hash] Some commit message from 2 months ago

# Test if the bug exists at this commit
# (run your tests, or manually test the behavior)
python tests/test_critical_feature.py
# or start the app and check manually

# If bug is present:
git bisect bad

# If bug is NOT present:
git bisect good

# Git narrows down again:
# Bisecting: 128 revisions left (roughly 7 steps)

# Repeat test → good/bad until...
# Result:
# a3f9b12 is the first bad commit
# commit a3f9b12
# Author: Bob <bob@example.com>
# Date: ...
#     "Optimize database queries"

# End bisect (returns you to original branch)
git bisect reset
```

### Automated Bisect

If you can write a test script that returns exit code 0 for "good" and non-zero for "bad":

```bash
git bisect start
git bisect bad HEAD
git bisect good v1.0.0

# Run automated bisect
git bisect run python test_bug.py

# Git will run test_bug.py at each step automatically
# When done, it reports the first bad commit
```

**test_bug.py:**
```python
#!/usr/bin/env python3
import sys
from src.calculator import divide

# Returns 0 (success) if behavior is correct
# Returns 1 (failure) if bug is present
try:
    result = divide(10, 0)
    # If we get here without exception, that's the bug
    sys.exit(1)  # BAD
except ZeroDivisionError:
    sys.exit(0)  # GOOD
```

---

## 8. Conventional Commits

### What Are Conventional Commits?

**Conventional Commits** is a specification for commit messages that provides a consistent structure. It enables automated changelogs, semantic versioning, and better tooling.

Specification: [conventionalcommits.org](https://www.conventionalcommits.org)

### Format

```
<type>[optional scope]: <description>

[optional body]

[optional footer(s)]
```

### Types Reference

| Type | When to Use | SemVer Impact |
|------|-------------|---------------|
| `feat` | A new feature | MINOR version bump |
| `fix` | A bug fix | PATCH version bump |
| `docs` | Documentation changes only | None |
| `style` | Formatting (no logic changes) | None |
| `refactor` | Code restructuring (no feature/fix) | None |
| `test` | Adding or fixing tests | None |
| `chore` | Build process, dependency updates | None |
| `perf` | Performance improvements | PATCH |
| `ci` | CI/CD configuration | None |
| `build` | Build system changes | None |
| `revert` | Reverting a previous commit | Depends |

**Breaking change:** Add `!` after type or `BREAKING CHANGE:` in footer → MAJOR version bump.

### Examples

```bash
# Simple feature
git commit -m "feat: add user profile avatar upload"

# Bug fix
git commit -m "fix: resolve null pointer in login validator"

# Breaking change
git commit -m "feat!: rename user_id field to id in all responses"

# With scope (what area of the codebase)
git commit -m "feat(auth): add OAuth2 social login support"
git commit -m "fix(api): correct pagination offset calculation"
git commit -m "docs(readme): add docker setup instructions"
git commit -m "test(auth): add tests for JWT expiration handling"
git commit -m "chore(deps): update FastAPI to 0.110.0"
git commit -m "refactor(models): extract base model class"
git commit -m "perf(db): add index on users.email column"
```

### With Body and Footer

```
feat(auth): add OAuth2 Google login

Integrates Google OAuth2 as an alternative login method.
Users can now sign in with their Google account without
creating a separate password.

- Add /auth/google/login endpoint
- Add /auth/google/callback endpoint
- Store provider and provider_id in users table
- Add GOOGLE_CLIENT_ID and GOOGLE_CLIENT_SECRET to env vars

Closes #78
Reviewed-by: Alice <alice@example.com>
```

### Breaking Change

```
feat(api)!: rename all snake_case fields to camelCase

BREAKING CHANGE: All JSON response fields have been renamed from
snake_case to camelCase to align with JavaScript conventions.

Before: { "user_id": 42, "first_name": "Alice" }
After:  { "userId": 42, "firstName": "Alice" }

Clients must update field name references.
Migration guide: docs/migrations/v3-field-names.md
```

### Tools That Use Conventional Commits

- **commitlint** — validates commit messages follow the spec
- **standard-version** — auto-bumps version and generates CHANGELOG.md
- **semantic-release** — fully automated releases based on commit history
- **GitHub Actions** — can trigger releases based on commit types

---

## 9. Protected Branches and Branch Policies

### What Are Protected Branches?

**Protected branches** are branches where direct pushes are restricted. Changes can only enter through reviewed and approved Pull Requests.

### Why Protect main?

Without branch protection:
- Anyone can `git push` directly to `main`
- One careless push can break production
- No code review happens
- History can be rewritten

With protection:
- All changes go through PRs
- PRs require at least 1 (or 2) approvals
- CI tests must pass before merging
- History cannot be force-pushed

### Configuring on GitHub

**GitHub → Repository → Settings → Branches → Add rule**

Key settings:

| Setting | What It Does |
|---------|-------------|
| **Require a pull request before merging** | No direct pushes to this branch |
| **Require approvals** | N reviewers must approve the PR |
| **Dismiss stale pull request approvals** | Re-approval required if new commits pushed |
| **Require status checks to pass** | CI tests, linting, etc. must be green |
| **Require branches to be up to date** | Branch must be current with base before merge |
| **Require conversation resolution** | All PR comments must be resolved |
| **Require linear history** | Only squash or rebase merges allowed (no merge commits) |
| **Include administrators** | Even admins must follow these rules |
| **Allow force pushes** | ⚠️ Off by default — keep it off for main |

### Enforcing Conventional Commits in CI

Add a GitHub Actions workflow:

```yaml
# .github/workflows/commitlint.yml
name: Lint Commits

on:
  pull_request:
    branches: [main, develop]

jobs:
  commitlint:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
        with:
          fetch-depth: 0
      
      - name: Lint commit messages
        uses: wagoid/commitlint-github-action@v5
        with:
          configFile: '.commitlintrc.json'
```

```json
// .commitlintrc.json
{
  "extends": ["@commitlint/config-conventional"]
}
```

---

## 10. Signing Commits with GPG

### What Is Commit Signing?

By default, anyone can set any name and email in their `git config` and make commits that appear to be from you. **GPG signing** cryptographically proves that a commit was made by the person who holds the private key.

GitHub shows signed commits with a **Verified** badge.

### Why Sign Commits?

- **Security** — prove commits genuinely came from you
- **Trust** — organizations can require signed commits for sensitive repos
- **Compliance** — some security frameworks require it

### Setting Up GPG Signing

**Step 1: Install GPG**

```bash
# macOS
brew install gnupg

# Ubuntu
sudo apt install gnupg2

# Windows: Download Gpg4win from https://www.gpg4win.org
```

**Step 2: Generate a GPG Key**

```bash
gpg --full-generate-key

# Choose:
# Key type: RSA and RSA (default)
# Key size: 4096
# Expiration: 0 (does not expire) or 1y
# Real name: Your Name (must match git config user.name)
# Email: you@example.com (must match git config user.email)
# Comment: (optional)
# Passphrase: (set a strong one)
```

**Step 3: Get Your Key ID**

```bash
gpg --list-secret-keys --keyid-format=long

# Output:
# /home/alice/.gnupg/secring.gpg
# ----------------------------------
# sec   4096R/3AA5C34371567BD2 2026-07-20 [expires: 2027-07-20]
#       Key fingerprint = ...
# uid                          Alice Johnson <alice@example.com>
# ssb   4096R/42B317FD4BA89E7A 2026-07-20

# Your key ID is: 3AA5C34371567BD2
```

**Step 4: Export Public Key to GitHub**

```bash
# Export your public key
gpg --armor --export 3AA5C34371567BD2

# Copy the output (starts with -----BEGIN PGP PUBLIC KEY BLOCK-----)
# GitHub → Settings → SSH and GPG Keys → New GPG Key → Paste
```

**Step 5: Configure Git to Use Your Key**

```bash
# Tell Git which key to use
git config --global user.signingkey 3AA5C34371567BD2

# Automatically sign all commits
git config --global commit.gpgsign true

# Automatically sign all tags
git config --global tag.gpgsign true

# On macOS, you may need:
git config --global gpg.program $(which gpg)
```

**Step 6: Make a Signed Commit**

```bash
# If auto-signing is enabled, just commit normally:
git commit -m "feat: add payment integration"

# Or sign manually:
git commit -S -m "feat: add payment integration"

# Verify a commit's signature
git verify-commit HEAD

# Output:
# gpg: Signature made Sun Jul 20 10:30:00 2026 UTC
# gpg:                using RSA key 3AA5C34371567BD2
# gpg: Good signature from "Alice Johnson <alice@example.com>"
```

---

## Try It Yourself — Exercises

### Exercise 1: Create and Resolve a Conflict

```bash
mkdir conflict-practice
cd conflict-practice
git init
echo "timeout = 30" > config.py
git add config.py
git commit -m "Initial config"

# Create two branches that modify the same line
git switch -c branch-a
sed -i 's/timeout = 30/timeout = 60/' config.py
git commit -am "Set timeout to 60"

git switch main
git switch -c branch-b
sed -i 's/timeout = 30/timeout = 15/' config.py
git commit -am "Set timeout to 15"

git switch main
git merge branch-a
git merge branch-b
# CONFLICT! Resolve it, commit, done.
```

---

### Exercise 2: Clean Up Messy History with Interactive Rebase

```bash
mkdir rebase-practice
cd rebase-practice
git init
echo "def app(): pass" > app.py
git add app.py
git commit -m "Initial"

# Create messy history
echo "def feature(): pass" >> app.py; git add -A; git commit -m "wip feature"
echo "  # TODO" >> app.py; git add -A; git commit -m "more wip"
echo "  return True" >> app.py; git add -A; git commit -m "fix"
echo "" >> app.py; git add -A; git commit -m "formatting"
echo "# done" >> app.py; git add -A; git commit -m "FINAL"

# View messy history
git log --oneline

# Clean it up into one good commit
git rebase -i HEAD~5
# squash all into the first, write a clean message:
# "Add new feature function with return value"

git log --oneline
```

---

### Exercise 3: Use git stash in a Real Scenario

```bash
# Simulate having work in progress
echo "def new_thing(): pass" >> app.py
echo "# unfinished code" >> app.py

git status  # shows modified file

# "Urgent bug!" - need to switch branches without committing
git stash push -m "WIP: new feature"

git switch -c hotfix/urgent
echo "# Fixed!" >> app.py
git add app.py
git commit -m "fix: urgent bug fix"
git switch main
git merge hotfix/urgent

# Back to your work
git stash list
git stash pop

git status  # your original changes are back
```

---

### Exercise 4: Find a Bug With git bisect

```bash
mkdir bisect-practice
cd bisect-practice
git init

# Create 10 commits, one of which "introduces a bug"
for i in {1..10}; do
  echo "commit $i content" > file.txt
  git add file.txt
  git commit -m "Commit $i"
done

# "Introduce the bug" in commit 5 retroactively (for practice)
# The "bug" is: the word "BUG" appears in commit 5-10
# Pretend you're looking for when "BUG" first appeared

# Start bisect
git bisect start
git bisect bad HEAD  # current state is bad
git bisect good HEAD~9  # commit 1 was good

# Git checks out the middle commit. Check for the "bug":
# If file.txt contains commit 6-10, "BUG" is present = bad
# If file.txt contains commit 1-5, no bug = good
# Type accordingly: git bisect good OR git bisect bad

# Continue until bisect identifies the culprit
git bisect reset
```

---

### Exercise 5: Write Conventional Commits

Practice writing conventional commits for these scenarios:

```bash
# 1. You added a new endpoint GET /api/health
git commit -m "____________"

# 2. You fixed a bug where login returned 500 instead of 401
git commit -m "____________"

# 3. You updated the README installation instructions
git commit -m "____________"

# 4. You renamed user.userId to user.id (breaking change)
git commit -m "____________"

# 5. You added pytest tests for the auth module
git commit -m "____________"

# 6. You updated the Pydantic dependency from v1 to v2
git commit -m "____________"

# Answers:
# 1. feat(api): add health check endpoint
# 2. fix(auth): return 401 instead of 500 for invalid credentials
# 3. docs: update README with pip installation steps
# 4. feat(api)!: rename userId to id in user response objects
# 5. test(auth): add unit tests for JWT generation and validation
# 6. chore(deps): upgrade Pydantic from v1 to v2
```

---

## Summary

| Concept | Key Takeaway |
|---------|-------------|
| Merge conflicts | Happen when two branches edit the same lines; resolve by editing conflict markers and `git add` |
| Interactive rebase | `git rebase -i HEAD~N` — squash, reword, reorder, drop commits |
| git revert | Creates NEW undo commit — safe for shared branches |
| git reset --soft | Undo commit, keep staged |
| git reset --mixed | Undo commit, keep unstaged |
| git reset --hard | Undo commit, DISCARD changes ⚠️ |
| Squash commits | Combine many messy commits into one clean commit |
| git tag -a | Create annotated release tag; use semantic versioning |
| git stash | Temporarily save work in progress; restore with `git stash pop` |
| git bisect | Binary search through history to find bug-introducing commit |
| Conventional Commits | `type(scope): description` — enables automation |
| Protected branches | Require PRs, approvals, and CI checks before merging to main |
| GPG signing | Cryptographically proves commit authorship |

**You have completed Module 02 — Git!**

Next: Phase 01 → Python Fundamentals
