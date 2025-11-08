"""Command-line interface for SAM.gov Opportunity Scanner."""

import sys
import json
from pathlib import Path
from typing import Optional, List
import csv

import click
from rich.console import Console
from rich.table import Table
from rich.progress import Progress

from .models import CompanyProfile, Opportunity
from .scoring import OpportunityScorer
from .analysis import OpportunityAnalyzer, ReportGenerator
from .rag import RAGEngine


console = Console()


def load_opportunities_from_csv(filepath: str) -> List[Opportunity]:
    """Load opportunities from CSV file.

    Args:
        filepath: Path to CSV file

    Returns:
        List of Opportunity objects
    """
    opportunities = []

    with open(filepath, 'r', encoding='utf-8') as f:
        reader = csv.DictReader(f)
        for row in reader:
            try:
                # Handle date fields
                from datetime import datetime

                if 'posted_date' in row and row['posted_date']:
                    try:
                        row['posted_date'] = datetime.strptime(
                            row['posted_date'], '%Y-%m-%d'
                        ).date()
                    except ValueError:
                        row['posted_date'] = None

                if 'response_deadline' in row and row['response_deadline']:
                    try:
                        row['response_deadline'] = datetime.strptime(
                            row['response_deadline'], '%Y-%m-%d'
                        ).date()
                    except ValueError:
                        row['response_deadline'] = None

                # Handle numeric fields
                if 'contract_value' in row and row['contract_value']:
                    try:
                        row['contract_value'] = float(row['contract_value'])
                    except ValueError:
                        row['contract_value'] = None

                opp = Opportunity.from_dict(row)
                opportunities.append(opp)
            except Exception as e:
                console.print(f"[yellow]Warning: Failed to parse row: {e}[/yellow]")
                continue

    return opportunities


def load_opportunities_from_json(filepath: str) -> List[Opportunity]:
    """Load opportunities from JSON file.

    Args:
        filepath: Path to JSON file

    Returns:
        List of Opportunity objects
    """
    with open(filepath, 'r', encoding='utf-8') as f:
        data = json.load(f)

    # Handle both array and single object
    if isinstance(data, dict):
        data = [data]

    opportunities = []
    for item in data:
        try:
            opp = Opportunity.from_dict(item)
            opportunities.append(opp)
        except Exception as e:
            console.print(f"[yellow]Warning: Failed to parse opportunity: {e}[/yellow]")
            continue

    return opportunities


@click.group()
@click.version_option(version="0.1.0")
def cli():
    """SAM.gov Opportunity Scanner - Local RAG Agent.

    Analyze SAM.gov contract opportunities and match them against your
    company's capabilities to identify high-probability opportunities.
    """
    pass


@cli.command()
@click.option(
    '--opportunities',
    '-o',
    required=True,
    type=click.Path(exists=True),
    help='Path to opportunities file (CSV or JSON)',
)
@click.option(
    '--profile',
    '-p',
    required=True,
    type=click.Path(exists=True),
    help='Path to company profile JSON',
)
@click.option(
    '--output',
    '-out',
    type=click.Path(),
    help='Output path for analysis report (markdown)',
)
@click.option(
    '--json-output',
    '-j',
    type=click.Path(),
    help='Output path for JSON export',
)
@click.option(
    '--top-n',
    '-n',
    default=10,
    type=int,
    help='Number of top opportunities to display (default: 10)',
)
@click.option(
    '--use-rag/--no-rag',
    default=False,
    help='Use RAG engine for semantic search (default: False)',
)
def analyze(
    opportunities: str,
    profile: str,
    output: Optional[str],
    json_output: Optional[str],
    top_n: int,
    use_rag: bool,
):
    """Analyze opportunities against company profile.

    Example:
        sam-gov-agent analyze -o data/opportunities.csv -p data/profile.json -out report.md
    """
    console.print("[bold blue]SAM.gov Opportunity Scanner[/bold blue]\n")

    # Load company profile
    console.print(f"📋 Loading company profile from {profile}...")
    try:
        company_profile = CompanyProfile.from_json_file(profile)
        console.print(f"[green]✓[/green] Loaded profile for {company_profile.company_name}\n")
    except Exception as e:
        console.print(f"[red]Error loading company profile: {e}[/red]")
        sys.exit(1)

    # Load opportunities
    console.print(f"📥 Loading opportunities from {opportunities}...")
    try:
        if opportunities.endswith('.csv'):
            opps = load_opportunities_from_csv(opportunities)
        elif opportunities.endswith('.json'):
            opps = load_opportunities_from_json(opportunities)
        else:
            console.print("[red]Error: Opportunities file must be CSV or JSON[/red]")
            sys.exit(1)

        console.print(f"[green]✓[/green] Loaded {len(opps)} opportunities\n")
    except Exception as e:
        console.print(f"[red]Error loading opportunities: {e}[/red]")
        sys.exit(1)

    if not opps:
        console.print("[yellow]No opportunities found. Exiting.[/yellow]")
        sys.exit(0)

    # Initialize components
    scorer = OpportunityScorer()
    analyzer = OpportunityAnalyzer(scorer)
    report_generator = ReportGenerator()

    # Analyze opportunities
    console.print(f"🔍 Analyzing {len(opps)} opportunities...\n")

    with Progress() as progress:
        task = progress.add_task("[cyan]Analyzing...", total=len(opps))

        scored_opps = []
        for opp in opps:
            scored_opp = analyzer.analyze_opportunity(opp, company_profile)
            scored_opps.append(scored_opp)
            progress.update(task, advance=1)

    # Sort by score
    scored_opps.sort(reverse=True)

    console.print(f"[green]✓[/green] Analysis complete!\n")

    # Display results
    console.print(f"[bold]Top {min(top_n, len(scored_opps))} Opportunities:[/bold]\n")

    table = Table(show_header=True, header_style="bold magenta")
    table.add_column("#", style="dim", width=3)
    table.add_column("Score", justify="right", width=6)
    table.add_column("Category", width=20)
    table.add_column("Solicitation", width=15)
    table.add_column("Title", width=40)
    table.add_column("Agency", width=15)
    table.add_column("Deadline", width=12)

    for i, scored_opp in enumerate(scored_opps[:top_n], 1):
        opp = scored_opp.opportunity
        score = scored_opp.score

        # Color code by category
        category_colors = {
            "PRIME TARGET": "green",
            "STRONG CANDIDATE": "cyan",
            "TEAMING OPPORTUNITY": "yellow",
            "WATCH": "dim",
            "PASS": "red dim",
        }
        color = category_colors.get(score.category.value, "white")

        deadline_str = (
            opp.response_deadline.strftime("%Y-%m-%d")
            if opp.response_deadline
            else "TBD"
        )

        title = opp.title[:37] + "..." if len(opp.title) > 40 else opp.title
        agency = (opp.agency[:12] + "...") if opp.agency and len(opp.agency) > 15 else (opp.agency or "N/A")

        table.add_row(
            str(i),
            f"{score.overall_score:.1f}",
            f"[{color}]{score.category.value}[/{color}]",
            opp.solicitation_number,
            title,
            agency,
            deadline_str,
        )

    console.print(table)
    console.print()

    # Generate and save report
    if output:
        console.print(f"📝 Generating report...")
        try:
            report = report_generator.generate_markdown_report(
                scored_opps,
                company_profile.company_name,
                top_n=top_n,
                detail_n=5,
            )

            output_path = Path(output)
            output_path.parent.mkdir(parents=True, exist_ok=True)
            output_path.write_text(report, encoding='utf-8')

            console.print(f"[green]✓[/green] Report saved to {output}\n")
        except Exception as e:
            console.print(f"[red]Error saving report: {e}[/red]\n")

    # Save JSON export
    if json_output:
        console.print(f"💾 Exporting JSON...")
        try:
            json_data = report_generator.generate_json_export(scored_opps)

            json_path = Path(json_output)
            json_path.parent.mkdir(parents=True, exist_ok=True)
            json_path.write_text(json.dumps(json_data, indent=2, default=str), encoding='utf-8')

            console.print(f"[green]✓[/green] JSON exported to {json_output}\n")
        except Exception as e:
            console.print(f"[red]Error saving JSON: {e}[/red]\n")

    # Summary stats
    from collections import Counter
    category_counts = Counter(opp.score.category.value for opp in scored_opps)

    console.print("[bold]Summary:[/bold]")
    console.print(f"  Prime Targets: {category_counts.get('PRIME TARGET', 0)}")
    console.print(f"  Strong Candidates: {category_counts.get('STRONG CANDIDATE', 0)}")
    console.print(f"  Teaming Opportunities: {category_counts.get('TEAMING OPPORTUNITY', 0)}")
    console.print(f"  Watch: {category_counts.get('WATCH', 0)}")
    console.print(f"  Pass: {category_counts.get('PASS', 0)}")


@cli.command()
@click.option(
    '--output',
    '-o',
    type=click.Path(),
    default='data/company_profile.json',
    help='Output path for company profile',
)
def create_profile(output: str):
    """Create a company profile interactively.

    Example:
        sam-gov-agent create-profile -o my_company.json
    """
    console.print("[bold blue]Create Company Profile[/bold blue]\n")

    company_name = click.prompt("Company name")

    # NAICS codes
    console.print("\nEnter NAICS codes (comma-separated, 6 digits each):")
    naics_input = click.prompt("NAICS codes", default="")
    naics_codes = [code.strip() for code in naics_input.split(",") if code.strip()]

    # Keywords
    console.print("\nEnter capability keywords (comma-separated):")
    keywords_input = click.prompt("Keywords", default="")
    keywords = [kw.strip() for kw in keywords_input.split(",") if kw.strip()]

    # Set-asides
    console.print("\nEnter set-aside eligibilities (comma-separated):")
    console.print("Examples: 8(a), SDVOSB, WOSB, HUBZone, etc.")
    setasides_input = click.prompt("Set-asides", default="")
    set_asides = [sa.strip() for sa in setasides_input.split(",") if sa.strip()]

    # Preferred agencies
    console.print("\nEnter preferred agencies (comma-separated):")
    console.print("Examples: DOD, DHS, VA, NASA, etc.")
    agencies_input = click.prompt("Agencies", default="")
    preferred_agencies = [ag.strip() for ag in agencies_input.split(",") if ag.strip()]

    # Contract value range
    console.print("\nContract value range:")
    min_value = click.prompt("Minimum contract value ($)", type=int, default=0)
    max_value = click.prompt("Maximum contract value ($)", type=int, default=100000000)

    # Create profile
    profile = CompanyProfile(
        company_name=company_name,
        naics_codes=naics_codes,
        keywords=keywords,
        set_asides=set_asides,
        preferred_agencies=preferred_agencies,
        contract_value_range=(min_value, max_value),
    )

    # Save
    try:
        output_path = Path(output)
        output_path.parent.mkdir(parents=True, exist_ok=True)
        profile.to_json_file(output)
        console.print(f"\n[green]✓[/green] Profile saved to {output}")
    except Exception as e:
        console.print(f"\n[red]Error saving profile: {e}[/red]")
        sys.exit(1)


def main():
    """Main entry point."""
    cli()


if __name__ == "__main__":
    main()
