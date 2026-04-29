"""
Deployer — Phase 4 of the Content Monetization Pipeline
Pushes the static site to GitHub Pages.

For now: builds locally. GitHub Actions integration is queued.
"""

import subprocess
import sys
from pathlib import Path

BUILD_DIR = Path(__file__).resolve().parent.parent / "build"
GIT_DIR = Path(__file__).resolve().parent.parent / "site_repo"
GITHUB_REPO = "git@github.com:stevenp1015/techstack-review.git"


def init_gh_pages_repo():
    """Initialize or update the GitHub Pages repository."""
    if GIT_DIR.exists():
        print("[DEPLOY] Repo exists, pulling latest...")
        subprocess.run(["git", "-C", str(GIT_DIR), "pull"], check=False)
    else:
        print("[DEPLOY] Cloning repo...")
        result = subprocess.run(
            ["git", "clone", GITHUB_REPO, str(GIT_DIR)],
            capture_output=True, text=True
        )
        if result.returncode != 0:
            print(f"[DEPLOY] Clone failed: {result.stderr}")
            print("[DEPLOY] Create the repo first: gh repo create techstack-review --public")
            # Make a local repo instead
            GIT_DIR.mkdir(parents=True, exist_ok=True)
            subprocess.run(["git", "-C", str(GIT_DIR), "init"], check=True)
            subprocess.run(["git", "-C", str(GIT_DIR), "checkout", "-b", "gh-pages"], check=True)


def deploy():
    """Copy build output to git repo and push."""
    init_gh_pages_repo()

    # Clean and copy
    git_build = GIT_DIR
    for item in git_build.iterdir():
        if item.name != ".git":
            if item.is_dir():
                subprocess.run(["rm", "-rf", str(item)])
            else:
                item.unlink()

    for item in BUILD_DIR.iterdir():
        if item.is_dir():
            subprocess.run(["cp", "-r", str(item), str(git_build / item.name)])
        else:
            subprocess.run(["cp", str(item), str(git_build / item.name)])

    # Commit and push
    subprocess.run(["git", "-C", str(git_build), "add", "-A"], check=True)
    result = subprocess.run(
        ["git", "-C", str(git_build), "commit", "-m", "auto-deploy: site update"],
        capture_output=True, text=True
    )
    if "nothing to commit" in result.stdout:
        print("[DEPLOY] No changes to deploy")
        return

    push_result = subprocess.run(
        ["git", "-C", str(git_build), "push", "origin", "gh-pages"],
        capture_output=True, text=True
    )
    if push_result.returncode == 0:
        print("[DEPLOY] Deployed to GitHub Pages!")
    else:
        print(f"[DEPLOY] Push failed (repo may not exist): {push_result.stderr}")
        print("[DEPLOY] Site built locally — deploy manually when repo is ready.")


if __name__ == "__main__":
    deploy()
