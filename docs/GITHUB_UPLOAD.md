# Upload to the existing private GitHub repository

Do not run these commands until the release checklist has been reviewed and the project owner has explicitly approved the private upload.

## 1. Open Terminal and enter the release candidate

```bash
cd ~/Desktop/GBP-Monitor-GitHub
```

## 2. Recheck the candidate

```bash
find . -type f \( -name '.env' -o -name '*.db' -o -name '*.sqlite*' -o -name '*.pem' -o -name '*.key' -o -name '*.bak' \)
python -m unittest -v test_regression_v30.py
python test_regression_v26.py --offline
GBP_MONITOR_ENV_FILE=.env.example docker compose config -q
```

The first command should print nothing. Stop if it prints any path.

## 3. Create the local Git history

```bash
git init
git branch -M main
git add .
git status
git diff --cached --stat
```

Review the staged file list carefully. Do not continue if `.env`, a database, cache, backup, certificate, captured HTML, screenshot, or personal file appears.

```bash
git commit -m "Prepare GBP Monitor V3.0 private release"
```

## 4. Connect the private repository

Copy the repository URL from GitHub, then use the HTTPS or SSH URL shown by GitHub:

```bash
git remote add origin https://github.com/YOUR_GITHUB_USERNAME/GBP-Monitor.git
git remote -v
```

Confirm in the GitHub website that the repository visibility says **Private**.

## 5. Upload

```bash
git push -u origin main
```

After upload, inspect the GitHub file list and Settings → General → Danger Zone. Keep the repository private. A future public release requires a separate licensing and data-authorisation review.
