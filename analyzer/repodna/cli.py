from pathlib import Path
import json
import typer
from rich.console import Console
from rich.table import Table
from .scanner import analyze_repository, write_report
app = typer.Typer(help="Build a technical identity profile for a source repository.")
console = Console()

@app.command()
def scan(repo: Path = typer.Argument(Path("."), exists=True, file_okay=False), output: Path = typer.Option(Path("repodna-report.json"), "--output", "-o"), history: bool = typer.Option(False, "--history", help="Include recent Git commits"), neo4j: bool = typer.Option(False, "--neo4j", help="Persist graph to Neo4j")):
    """Analyze source files and write a machine-readable report."""
    try: report = analyze_repository(repo, history=history)
    except ValueError as exc: raise typer.BadParameter(str(exc)) from exc
    write_report(report, output)
    table = Table(title=f"RepoDNA · {report['repository']['name']}")
    table.add_column("Metric"); table.add_column("Value", justify="right")
    for key, label in [("files","Source files"),("lines","Lines of code"),("modules","Modules"),("languages","Languages"),("todos","TODO markers"),("architecture_score","Architecture score")]: table.add_row(label, str(report["summary"][key]))
    console.print(table); console.print(f"[green]Report written:[/green] {output}")
    if neo4j:
        from .graph import persist_report
        console.print(f"[cyan]Neo4j:[/cyan] persisted {persist_report(report)} modules")

@app.command()
def compare(before: Path = typer.Argument(..., exists=True, dir_okay=False), after: Path = typer.Argument(..., exists=True, dir_okay=False)):
    """Compare two saved report snapshots."""
    a=json.loads(before.read_text()); b=json.loads(after.read_text())
    old={m["name"]:m for m in a.get("modules",[])}; new={m["name"]:m for m in b.get("modules",[])}
    table=Table(title="Architectural evolution"); table.add_column("Change"); table.add_column("Module"); table.add_column("Risk Δ",justify="right")
    for name in sorted(new.keys()-old.keys()): table.add_row("Added",name,"—")
    for name in sorted(old.keys()-new.keys()): table.add_row("Removed",name,"—")
    for name in sorted(old.keys()&new.keys()):
        delta=new[name]["risk"]-old[name]["risk"]
        if delta: table.add_row("Risk changed",name,f"{delta:+d}")
    console.print(table); console.print(f"Score: {a['summary']['architecture_score']} → {b['summary']['architecture_score']}")

if __name__ == "__main__": app()
