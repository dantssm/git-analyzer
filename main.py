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
    for root, dirs, files in path.walk(top_down=True):
        dirs_to_keep = []
        for d in dirs:
            if d == ".git":
                continue

            rel_dir = (root / d).relative_to(path).as_posix()
            if ignore_spec and (
                ignore_spec.match_file(rel_dir) or ignore_spec.match_file(f"{rel_dir}/")
            ):
                continue
    
            dirs_to_keep.append(d)
        dirs[:] = dirs_to_keep
        
        for filename in files:
            rel_file = (root / filename).relative_to(path)
            
            if ignore_spec and ignore_spec.match_file(rel_file.as_posix()):
                continue
                
            display_path = (root / filename).relative_to(path)
            console.print(f"    {display_path}")
            file_count += 1
            
    console.print(f"[bold green]Total files found: {file_count}[/bold green]")

if __name__ == "__main__":
    app()