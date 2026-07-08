import os
import typer
import requests
from pathlib import Path
from dotenv import load_dotenv
from rich.console import Console

load_dotenv()
GITHUB_TOKEN = os.getenv("GITHUB_TOKEN")

app = typer.Typer()
console = Console()

# ----- helpers -----

def get_headers(raw: bool = False):
    if not GITHUB_TOKEN:
        console.print("[bold red]GITHUB_TOKEN is not set in the environment variables.[/bold red]", style="bold red")
        raise typer.Exit(code=1)
    
    accept_media = "application/vnd.github.v3.raw" if raw else "application/vnd.github.v3.json"

    return {
        "Authorization": f"Bearer {GITHUB_TOKEN}",
        "Accept": accept_media
    }

def parse_github_url(url: str) -> tuple[str, str, str | None]:
    """
    Parses a GitHub URL and returns the owner, repository, and branch.
    Args:
        url (str): The GitHub URL to parse.
    Returns:
        tuple[str, str, str | None]: A tuple containing the owner, repository, and branch (if specified).
    Raises:
        typer.Exit: If the provided URL is not a valid GitHub URL.
    """
    clean_url = url.strip().rstrip("/").replace(".git", "")
    parts = clean_url.split("/")
    if len(parts) < 3 or "github.com" not in clean_url:
        console.print("[bold red]Please provide a valid GitHub URL![/bold red]")
        raise typer.Exit(code=1)
    if "tree" in parts:
        tree_index = parts.index("tree")
        owner = parts[tree_index - 2]
        repo = parts[tree_index - 1]
        branch = "/".join(parts[tree_index + 1:])
    else:
        owner = parts[-2]
        repo = parts[-1]
        branch = None
    return owner, repo, branch

# ----- tools -----

def fetch_repo_tree(url: str):
    owner, repo, branch = parse_github_url(url)
    if not branch:
        repo_response = requests.get(f"https://api.github.com/repos/{owner}/{repo}", headers=get_headers())
        if repo_response.status_code != 200:
            return [f"Cannot access repo. {repo_response.json().get('message')}"]
        branch = repo_response.json().get("default_branch")

    tree_url = f"https://api.github.com/repos/{owner}/{repo}/git/trees/{branch}?recursive=1"
    tree_response = requests.get(tree_url, headers=get_headers())
    if tree_response.status_code != 200:
        return ["Error: Cannot fetch repository tree."]
        
    tree_data = tree_response.json().get("tree", [])
    files = [item["path"] for item in tree_data if item["type"] == "blob"]
            
    return files

def fetch_file_content(url: str, file_path: str) -> str:
    owner, repo, branch = parse_github_url(url)
    file_url = f"https://api.github.com/repos/{owner}/{repo}/contents/{file_path}"
    params = {}
    if branch:
        params["ref"] = branch
    response = requests.get(file_url, headers=get_headers(raw=True), params=params)
    if response.status_code == 200:
        return response.text
    error_msg = f"Error: Cannot read file {file_path}. Status code: {response.status_code}"
    try:
        error_msg += f". Details: {response.json().get('message')}"
    except Exception:
        pass
        
    return error_msg

@app.command()
def analyze():
    console.print("[bold magenta]Github reader[/bold magenta]")
    console.print("Avaible commands:")
    console.print("  [cyan]read_repo <url>[/cyan] -> Get a list of all files in the repository")
    console.print("  [cyan]read_file <url> <file_path>[/cyan] -> Get the content of a specific file")
    
    while True:
        try:
            user_input = input(">>> ").strip()

            if not user_input or "exit" in user_input.lower():
                console.print("[bold]Exiting...[/bold]")
                break
            
            parts = user_input.split(" ", 2)
            command = parts[0].lower()
            if command == "read_repo":
                if len(parts) != 2:
                    console.print("[bold red]Invalid input[/bold red]")
                    continue
                url = parts[1]
                files = fetch_repo_tree(url)
                for f in files:
                    console.print(f)
                console.print(f"[bold green]Total files found: {len(files)}[/bold green]", style="bold green")
            elif command == "read_file":
                if len(parts) != 3:
                    console.print("[bold red]Invalid input[/bold red]")
                    continue
                url = parts[1]
                file_path = parts[2]
                content = fetch_file_content(url, file_path)
                console.print(f"[dim] --- {file_path} --- [/dim]")
                console.print(content)
                console.print(f"[dim]---[/dim]\n")
            else:
                console.print("[bold red]Invalid command[/bold red]")
        except KeyboardInterrupt:
            console.print("\n[bold green]Exiting...[/bold]")
            break
        except Exception as e:
            console.print(f"[bold red]Error: {e}[/bold red]")

if __name__ == "__main__":
    app()