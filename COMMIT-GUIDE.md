# Manual commit guide for Seerat

Run these commands only on your laptop, signed in with your own account. No Git actions are automated. Start PowerShell in your repository root. Put typing-tutor-seerat-frontend-updated.zip in Downloads. Review FRONTEND-INTEGRATION.md inside the archive first. These commands assume origin and main. Check the URLs and confirm your own identity and GitHub sign-in. Stop for unexpected files, branch divergence or errors. Start with a clean tree.

~~~powershell
git status --short --branch
git remote -v
git config --get user.name
git config --get user.email
git fetch origin
git switch main
git pull --ff-only origin main
git branch -a
~~~

Choose exactly one branch option.

* New branch if absent locally and remotely — `git switch -c feature/frontend`
* Existing local branch — `git switch feature/frontend`. If the remote branch exists too, run `git pull --ff-only origin feature/frontend`.
* Remote only — `git switch --track origin/feature/frontend`

Confirm your branch has the required team dependencies. If the shared changes have yet to land, coordinate with Omar and Kashif. Review the archive listing for collisions, including ignored files. Extraction replaces listed paths. Keep a separate backup of any unique work. Do not extract into a nested folder.

~~~powershell
git status --short --branch
$zip = Join-Path $HOME 'Downloads\typing-tutor-seerat-frontend-updated.zip'
tar -tf $zip
Expand-Archive -LiteralPath $zip -DestinationPath (Get-Location).Path -Force
git status --short
git diff --stat
git diff
~~~

Review new files in your editor too. Remove the two obsolete files in group 1 after confirming they are the old UI. If either is untracked, move it outside the checkout manually. Leave static/images/keyboard.svg (brand icon) and the core key guide intact. Run setup and tests in FRONTEND-INTEGRATION.md and FRONTEND-TESTS.md before committing.

The groups cover one integrated overlay. Review them in order. Intermediate commits may depend on later modules. For each block, inspect staged changes before committing. If all paths are unchanged, skip the empty commit. Use the upstream-setting push on the first actual commit. Subsequent pushes use git push. Never stage instance data, environments or teammate files.

## 1. Refresh Graphite Amber pages and replace the interactive keyboard with a static hand guide

~~~powershell
git rm --ignore-unmatch -- static/css/keyboard.css static/js/ui/keyboard.js
# Run the setup and tests now before proceeding.
git add -- frontend.py templates/base.html templates/landing.html templates/login.html templates/register.html templates/dashboard.html templates/learning.html static/css/site.css static/css/learning.css static/images/home-position.svg static/images/keyboard.svg static/js/ui/account.js static/js/ui/dashboard.js static/js/ui/learning.js static/js/ui/site.js
git diff --cached --check
git diff --cached
git commit -m "Refresh Graphite Amber pages and replace the interactive keyboard with a static hand guide"
git push -u origin feature/frontend
~~~

## 2. Add shared practice modes, difficulty and offline catalog controls

~~~powershell
git add -- templates/settings.html templates/practice.html static/js/ui/catalog.js static/js/ui/practice.js
git diff --cached --check
git diff --cached
git commit -m "Add shared practice modes, difficulty and offline catalog controls"
git push
~~~

## 3. Connect fixed passages, restart and next test to live engine feedback

~~~powershell
git add -- templates/exercise.html static/css/exercise.css static/js/ui/session.js static/js/ui/exercise.js
git diff --cached --check
git diff --cached
git commit -m "Connect fixed passages, restart and next test to live engine feedback"
git push
~~~

## 4. Show complete practice results and personal best status

~~~powershell
git add -- static/js/ui/results.js
git diff --cached --check
git diff --cached
git commit -m "Show complete practice results and personal best status"
git push
~~~

## 5. Filter history and local rankings by exact practice category

~~~powershell
git add -- templates/progress.html templates/leaderboard.html static/css/reports.css static/js/ui/reports.js
git diff --cached --check
git diff --cached
git commit -m "Filter history and local rankings by exact practice category"
git push
~~~

## 6. Verify browser journeys and document setup and engine dependencies

~~~powershell
git add -- tests/frontend/run.py tests/frontend/journey.mjs COMMIT-GUIDE.md FRONTEND-INTEGRATION.md FRONTEND-TESTS.md MANIFEST.md
git diff --cached --check
git diff --cached
git commit -m "Verify browser journeys and document setup and engine dependencies"
git push
~~~

## Pull request

~~~powershell
git status --short --branch
git log --oneline origin/main..HEAD
git diff --stat origin/main...HEAD
~~~

On GitHub open Pull requests → New pull request. Select main as base and feature/frontend as compare. Review Files changed. Use “Update practice, learning and reports for the offline library” as the title. Include the actual test results from your laptop and flag the finite-text adapter, timed preview limitation and backend prerequisites. Request review from Omar and Kashif. Leave merging to the team.
