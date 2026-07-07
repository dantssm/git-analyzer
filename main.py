import typer
from pathlib import Path
import pathspec
from rich.console import Console

app = typer.Typer()
console = Console()

@app.command()
def analyze(repo_path: str):
    path = Path(repo_path)
    
    if not path.exists() or not path.is_dir():
        console.print(f"[bold red]The path '{repo_path}' does not exist or is not a directory.[/bold red]", style="bold red")
        raise typer.Exit(code=1)
    
    gitignore_path = path / ".gitignore"
    ignore_spec = None
    
    if gitignore_path.exists():
        with open(gitignore_path, "r", encoding="utf-8") as f:
            ignore_spec = pathspec.PathSpec.from_lines(
                pathspec.patterns.GitWildMatchPattern, f
            )
    
    file_count = 0
    for file_path in path.rglob("*"):
        if ".git" in file_path.parts:
            continue
            
        relative_path = file_path.relative_to(path)
        
        if ignore_spec and ignore_spec.match_file(str(relative_path)):
            continue
            
        if file_path.is_file():
            console.print(f"{file_path}")
            file_count += 1
            
    console.print(f"\n[bold green]Total files found: {file_count}[/bold green]")

if __name__ == "__main__":
    app()