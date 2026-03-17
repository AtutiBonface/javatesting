import sys
import subprocess
import argparse
import os
import shutil

# Colors
GREEN = '\033[92m'      # Success messages
YELLOW = '\033[93m'     # Warnings
RED = '\033[91m'        # Errors
BLUE = '\033[94m'       # Pull operations
MAGENTA = '\033[95m'    # Push operations
CYAN = '\033[96m'       # Reset operations
ORANGE = '\033[38;5;214m'  # Setup operations
RESET = '\033[0m'

# Banner
print("\n## Git Automation Script - Done by AtutiBonface Sozini Xengine ##\n")
print(f"[TIP] Run {CYAN}python github.py --help{RESET} for detailed commands and examples\n")

parser = argparse.ArgumentParser(
    description='Git helper - Automates push, pull, reset, setup, and GitHub repository creation',
    formatter_class=argparse.RawDescriptionHelpFormatter,
    epilog=f'''
COMMANDS:
  --create-repo          Create a new GitHub repository and initialize local project
  --set-token            Save GitHub token (PAT) for future use in global git config
  --setup                Interactive setup: configure git identity, init repo, set remote
  --push                 Stage, commit, and push changes to remote branch
  --pull                 Fetch and merge latest changes from remote
  --reset                Reset current branch to remote state (hard/soft/mixed)

EXAMPLES:

  {ORANGE}Repository Creation:{RESET}
    {ORANGE}python github.py --set-token{RESET}
      → Save your GitHub Personal Access Token for future --create-repo runs
      
    {ORANGE}python github.py --create-repo{RESET}
      → Create a new GitHub repo, init local git, set origin, optionally push
      → Asks: Do you want to install gh? → GitHub auth → repo name → public/private

  {YELLOW}Setup (Manual Remote URL):{RESET}
    {YELLOW}python github.py --setup{RESET}
      → Configure git identity (user.name, user.email)
      → Initialize local repo (git init)
      → Enter full remote URL (owner/repo format auto-built)
      → Optional: embed token in remote URL for auth
      → Optional: initial commit and push

  {MAGENTA}Push Changes:{RESET}
    {MAGENTA}python github.py --push{RESET}
      → Add all files + commit with "Auto commit" + push to main
      
    {MAGENTA}python github.py --push -b develop{RESET}
      → Push to develop branch instead of main
      
    {MAGENTA}python github.py --push -m "fix: authentication bug"{RESET}
      → Push with custom commit message

  {BLUE}Pull Changes:{RESET}
    {BLUE}python github.py --pull{RESET}
      → Fetch and merge latest from main
      
    {BLUE}python github.py --pull -b production{RESET}
      → Pull from production branch

  {CYAN}Reset Branch:{RESET}
    {CYAN}python github.py --reset hard{RESET}
      → Discard all local changes, reset to remote main (⚠ warning required)
      
    {CYAN}python github.py --reset soft -b develop{RESET}
      → Soft reset to remote develop (keeps staged changes)

GLOBAL GIT CONFIG:
  This script uses these global config keys (set via --set-token):
    • github.token    = Your GitHub Personal Access Token (PAT)
    • github.username = Your GitHub username (optional, for auth URLs)
    • user.name       = Git commit author name (set via --setup or git config)
    • user.email      = Git commit author email (set via --setup or git config)

NOTES:
  • --create-repo auto-installs GitHub CLI (gh) if missing
  • Private repos can use token-embedded URLs for seamless auth
  • Token in remote URL is unencrypted in .git/config; use with care
  • All commands require an existing git repository (except --create-repo and --setup)

REQUIREMENTS:
  • git (auto-install via --setup)
  • gh (GitHub CLI; auto-install via --create-repo)
  • GitHub Personal Access Token (PAT) for private repos and --create-repo
'''
)

parser.add_argument('--push', action='store_true', help='Stage all changes, create commit, and push to remote branch')
parser.add_argument('--pull', action='store_true', help='Fetch and merge latest changes from remote branch')
parser.add_argument('--reset', choices=['hard', 'soft', 'mixed'], help='Reset branch to remote state: hard (discard changes), soft (keep staged), mixed (default)')
parser.add_argument('-b', '--branch', default='main', help='Target branch for push/pull/reset operations (default: main)')
parser.add_argument('-m', '--message', default='Auto commit', help='Custom commit message for push (default: "Auto commit")')
parser.add_argument('--setup', action='store_true', help='Interactive wizard: configure git identity, init repo, set remote URL, commit and push')
parser.add_argument('--create-repo', action='store_true', help='Create GitHub repo via gh CLI, initialize local repo, set origin, optionally commit and push')
parser.add_argument('--set-token', action='store_true', help='Save GitHub Personal Access Token (PAT) to global git config for future use')

args = parser.parse_args()

def run(command):
    """ Helper to run shell commands and handle errors """
    process = subprocess.run(command, shell=True, capture_output=True, text=True)
    if process.returncode == 0:
        print(f"{GREEN}⌗ {command} done!{RESET}")
        return process.stdout
    else:
        print(f"{RED}⊗ Error in: {command}{RESET}")
        print(f"{RED}{process.stderr}{RESET}")
        sys.exit(1)

def run_optional(command):
    """ Run a command without exiting; return process for manual handling """
    return subprocess.run(command, shell=True, capture_output=True, text=True)

def run_with_input(command, input_value):
    """ Run a shell command with stdin input and exit on error """
    process = subprocess.run(command, shell=True, input=input_value, capture_output=True, text=True)
    if process.returncode == 0:
        print(f"{GREEN}⌗ {command} done!{RESET}")
        return process.stdout
    print(f"{RED}⊗ Error in: {command}{RESET}")
    print(f"{RED}{process.stderr}{RESET}")
    sys.exit(1)

def get_git_global_value(key):
    """ Read a global git config value without exiting if not set """
    process = subprocess.run(
        f"git config --global --get {key}",
        shell=True,
        capture_output=True,
        text=True
    )
    if process.returncode == 0:
        return process.stdout.strip()
    return ""

def set_git_global_value(key, value):
    run(f'git config --global {key} "{value}"')

def set_origin_url(remote_url):
    """ Add origin if missing, otherwise update origin URL """
    check = run_optional("git remote get-url origin")
    if check.returncode == 0:
        run(f"git remote set-url origin {remote_url}")
    else:
        run(f"git remote add origin {remote_url}")

def command_exists(command_name):
    return shutil.which(command_name) is not None

def ensure_gh_cli():
    if command_exists("gh"):
        return

    print(f"{YELLOW}⚠ GitHub CLI (gh) is not installed.{RESET}")
    install_choice = input("Install GitHub CLI now using apt? (y/n): ").strip().lower()
    if install_choice != "y":
        print(f"{RED}⊗ gh is required for --create-repo flow. Aborting.{RESET}")
        sys.exit(1)

    run("sudo apt update")
    run("sudo apt install -y gh")

def is_gh_authenticated():
    status = run_optional("gh auth status -h github.com")
    return status.returncode == 0

def gh_auth_with_token(token):
    run_with_input("gh auth login --hostname github.com --with-token", f"{token}\n")

def get_gh_username():
    result = run_optional("gh api user -q .login")
    if result.returncode == 0:
        return result.stdout.strip()
    return ""

def create_repo_with_gh(full_repo_name, is_private, description=""):
    visibility_flag = "--private" if is_private else "--public"
    command = f"gh repo create {full_repo_name} {visibility_flag}"
    if description:
        command += f' --description "{description}"'
    run(command)

if args.set_token:
    print(f"{ORANGE}⇘ Saving GitHub credentials...{RESET}")
    github_token = input("Enter your GitHub Personal Access Token: ").strip()
    while not github_token:
        github_token = input("Token is required. Enter your GitHub Personal Access Token: ").strip()

    github_username = input("Enter your GitHub username (optional, used for auth URL): ").strip()
    set_git_global_value("github.token", github_token)
    if github_username:
        set_git_global_value("github.username", github_username)

    print(f"{GREEN}⌗ GitHub token saved in global git config as github.token{RESET}")
    if github_username:
        print(f"{GREEN}⌗ GitHub username saved as github.username{RESET}")
    sys.exit(0)

if args.create_repo:
    print(f"{ORANGE}⇘ Creating GitHub repository and configuring local project...{RESET}")

    ensure_gh_cli()

    saved_token = get_git_global_value("github.token")
    saved_username = get_git_global_value("github.username")
    git_identity_username = get_git_global_value("user.name")
    github_token = ""

    if not is_gh_authenticated():
        print(f"{YELLOW}⚠ gh is not authenticated yet. Sign-in is required.{RESET}")

        use_saved_token = "y"
        if saved_token:
            use_saved_token = input("Use saved GitHub token from git config for gh login? (y/n): ").strip().lower() or "y"

        if saved_token and use_saved_token == "y":
            github_token = saved_token
        else:
            github_token = input("Enter GitHub Personal Access Token (repo scope required): ").strip()
            while not github_token:
                github_token = input("Token is required. Enter GitHub Personal Access Token: ").strip()
            save_now = input("Save this token for future use (--set-token)? (y/n): ").strip().lower()
            if save_now == "y":
                set_git_global_value("github.token", github_token)

        gh_auth_with_token(github_token)

    gh_username = get_gh_username()

    default_username = gh_username or saved_username or git_identity_username
    username_prompt = "Enter GitHub username"
    if default_username:
        username_prompt += f" (default: {default_username})"
    username_prompt += ": "

    github_username = input(username_prompt).strip() or default_username
    while not github_username:
        github_username = input("GitHub username is required: ").strip()

    if not saved_username:
        save_username = input("Save this username for future use? (y/n): ").strip().lower()
        if save_username == "y":
            set_git_global_value("github.username", github_username)

    repo_name = input("Enter new repository name: ").strip()
    while not repo_name:
        repo_name = input("Repository name is required. Enter new repository name: ").strip()
    if repo_name.endswith(".git"):
        repo_name = repo_name[:-4]

    repo_description = input("Repository description (optional): ").strip()
    private_choice = input("Should the repository be private? (y/n): ").strip().lower()
    is_private = private_choice == "y"

    full_repo_name = f"{github_username}/{repo_name}"
    print(f"{ORANGE}⇘ Creating repository on GitHub using gh...{RESET}")
    create_repo_with_gh(full_repo_name, is_private, repo_description)
    repo_html_url = f"https://github.com/{full_repo_name}"
    clone_url = f"https://github.com/{full_repo_name}.git"

    print(f"{GREEN}⌗ Repository created: {repo_html_url}{RESET}")

    if not os.path.isdir(".git"):
        run("git init")
    else:
        print(f"{YELLOW}⚠ Existing local git repository detected. Skipping git init.{RESET}")

    set_origin_url(clone_url)
    run("git remote -v")

    if is_private:
        set_auth = input("Private repo detected. Set authenticated origin URL using token now? (y/n): ").strip().lower()
        if set_auth == "y":
            if not github_token:
                github_token = saved_token or input("Enter token to embed in remote URL: ").strip()
                while not github_token:
                    github_token = input("Token is required. Enter token to embed in remote URL: ").strip()
            auth_url = f"https://{github_username}:{github_token}@github.com/{github_username}/{repo_name}.git"
            run(f"git remote set-url origin {auth_url}")
            print(f"{YELLOW}⚠ Authenticated URL includes token in git remote config. Handle with care.{RESET}")

    branch = input("Enter branch name for first push (default: main): ").strip() or "main"
    run(f"git branch -M {branch}")

    initial_push = input("Do you want to add, commit and push current files now? (y/n): ").strip().lower()
    if initial_push == "y":
        commit_message = input("Enter commit message (default: 'Initial commit'): ").strip() or "Initial commit"
        run("git add .")

        status = run_optional("git status --porcelain")
        if status.stdout.strip():
            run(f'git commit -m "{commit_message}"')
        else:
            print(f"{YELLOW}⚠ Nothing to commit. Proceeding to push.{RESET}")

        run(f"git push -u origin {branch}")

    print(f"{GREEN}⌗ Repository setup complete!{RESET}")
    sys.exit(0)

# Handle setup mode
if args.setup:
    print(f"{ORANGE}⇘ Setting up Git environment...{RESET}")
    install_choice = input("Do you want to install Git? (y/n): ").strip().lower()
    if install_choice == "y":
        run(f"sudo apt install git")

    existing_user_name = get_git_global_value("user.name")
    existing_user_email = get_git_global_value("user.email")

    config_identity = input("Do you want to set/update global Git username and email now? (y/n): ").strip().lower()
    if config_identity == "y":
        user_name = input("Enter your GitHub username: ").strip()
        user_email = input("Enter your GitHub email: ").strip()

        if user_name:
            run(f'git config --global user.name "{user_name}"')
        if user_email:
            run(f'git config --global user.email "{user_email}"')
    else:
        user_name = existing_user_name
        user_email = existing_user_email
        if user_name and user_email:
            print(f"{YELLOW}⚠ Using existing global Git identity: {user_name} <{user_email}>{RESET}")
        else:
            print(f"{YELLOW}⚠ No complete global Git identity found. You can set it later with git config --global.{RESET}")
    
    init_choice = input("Do you want to initialize a new Git repository here? (y/n): ").strip().lower()
    if init_choice == "y":
        run("git init")

    default_owner = user_name or existing_user_name
    owner_prompt = "Enter GitHub owner/username"
    if default_owner:
        owner_prompt += f" (default: {default_owner})"
    owner_prompt += ": "
    repo_owner = input(owner_prompt).strip() or default_owner
    while not repo_owner:
        repo_owner = input("GitHub owner/username is required. Enter GitHub owner/username: ").strip()

    repo_name = input("Enter repository name (e.g., my-project): ").strip()
    while not repo_name:
        repo_name = input("Repository name is required. Enter repository name: ").strip()
    if repo_name.endswith(".git"):
        repo_name = repo_name[:-4]

    repo_url = f"https://github.com/{repo_owner}/{repo_name}.git"
    print(f"{ORANGE}⇘ Remote URL: {repo_url}{RESET}")
    run(f"git remote add origin {repo_url}")
    run("git remote -v")
    
    auth_choice = input("Do you want to set the remote URL with authentication? (y/n): ").strip().lower()
    if auth_choice == "y":
        github_token = input("Enter your GitHub Personal Access Token: ").strip()
        auth_user = user_name or repo_owner
        auth_url = f"https://{auth_user}:{github_token}@github.com/{repo_owner}/{repo_name}.git"
        run(f"git remote set-url origin {auth_url}")
    
    commit_message = input("Enter commit message (default: 'Initial commit'): ").strip() or "Initial commit"
    run("git add .")
    run(f'git commit -m "{commit_message}"')
    
    branch = input("Enter branch name (default: main): ").strip() or "main"
    run(f"git push origin {branch}")
    print(f"{GREEN}⌗ Git setup and push completed successfully!{RESET}")
    sys.exit(0)

selected_actions = [
    args.push,
    args.pull,
    args.reset is not None,
    args.setup,
    args.create_repo,
    args.set_token
]
if sum(selected_actions) != 1:
    print(f"{RED}⊘ Error: You must choose exactly ONE action: --push, --pull, --reset, --setup, --create-repo, or --set-token.{RESET}")
    sys.exit(1)

# Handle push
if args.push:
    print(f"{MAGENTA}⇗ Pushing changes to {args.branch}...{RESET}")
    
    run("git add .")
    
    status = subprocess.run("git status --porcelain", shell=True, capture_output=True, text=True)
    if not status.stdout.strip():
        print(f"{YELLOW}⚠ Nothing to commit. Skipping push.{RESET}")
        sys.exit(0)
    
    run(f'git commit -m "{args.message}"')
    run(f"git push origin {args.branch}")

elif args.pull:
    print(f"{BLUE}⇘ Pulling latest changes from {args.branch}...{RESET}")
    run(f"git pull origin {args.branch}")

elif args.reset:
    if args.reset == 'hard':
        confirm = input(f"{CYAN}⚠ Warning: --hard reset will discard all local changes! Continue? (y/n): {RESET}")
        if confirm.lower() != 'y':
            print(f"{YELLOW}⊘ Cancelled.{RESET}")
            sys.exit(0)
    
    print(f"{CYAN}⟲ Resetting {args.branch} branch with --{args.reset}...{RESET}")
    run("git fetch origin")
    run(f"git reset --{args.reset} origin/{args.branch}")
