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

def get_headers():
    if not GITHUB_TOKEN:
        console.print("[bold red]GITHUB_TOKEN is not set in the environment variables.[/bold red]", style="bold red")
        raise typer.Exit(code=1)

    return {
        "Authorization": f"Bearer {GITHUB_TOKEN}",
        "Accept": "application/vnd.github.v3+json"
    }

@app.command()
def analyze(url: str):
    clean_url = url.strip().rstrip("/").replace(".git", "")

    parts = clean_url.split("/")
    if len(parts) < 2 or "github.com" not in clean_url:
        console.print("[bold red]Please provide a valid GitHub URL![/bold red]")
        raise typer.Exit(code=1)
        
    owner = parts[-2]
    repo = parts[-1]

    repo_url = f"https://api.github.com/repos/{owner}/{repo}"
    repo_response = requests.get(repo_url, headers=get_headers())

    if repo_response.status_code != 200:
        console.print(f"[bold red]Failed to fetch repository data: {repo_response.status_code}[/bold red]", style="bold red")
        raise typer.Exit(code=1)
    
    default_branch = repo_response.json().get("default_branch")
    tree_url = f"https://api.github.com/repos/{owner}/{repo}/git/trees/{default_branch}?recursive=1"
    tree_response = requests.get(tree_url, headers=get_headers())

    if tree_response.status_code != 200:
        console.print(f"[bold red]Failed to fetch repository tree: {tree_response.status_code}[/bold red]", style="bold red")
        raise typer.Exit(code=1)

    tree_data = tree_response.json()
    file_count = 0
    for item in tree_data.get("tree", []):
        if item["type"] == "blob":
            file_path = Path(item["path"])
            console.print(file_path)
            file_count += 1

    console.print(f"[bold green]Total files found in repository '{owner}/{repo}': {file_count}[/bold green]", style="bold green")

if __name__ == "__main__":
    app()