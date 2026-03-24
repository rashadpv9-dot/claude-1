#!/usr/bin/env python3
"""CLI tool for GCC competitor ad intelligence.

Usage:
    python cli.py fetch --terms "banking" "insurance" --countries BH AE SA
    python cli.py export --format csv --output ads_export.csv
    python cli.py report --country BH
    python cli.py competitors list
    python cli.py competitors add --page-id 123456 --name "CompanyX"
"""

import asyncio
import csv
import json
import sys
from datetime import datetime

import click
from rich.console import Console
from rich.table import Table

sys.path.insert(0, ".")
from app.config import settings
from app.database import SessionLocal, init_db
from app.models import Ad, Competitor
from app.services.ad_fetcher import fetch_and_store_ads
from app.services.analytics import get_advertiser_breakdown, get_dashboard_summary

console = Console()

GCC_CODES = list(settings.gcc_countries.keys())


@click.group()
def cli():
    """GCC Ad Intelligence - Competitor ad analysis for Bahrain & GCC markets."""
    init_db()


@cli.command()
@click.option("--terms", "-t", multiple=True, required=True, help="Search terms")
@click.option("--countries", "-c", multiple=True, default=None, help="Country codes (default: all GCC)")
@click.option("--limit", "-l", default=100, help="Max ads per term per country")
def fetch(terms, countries, limit):
    """Fetch ads from Meta Ad Library."""
    country_codes = list(countries) if countries else GCC_CODES

    if not settings.meta_access_token:
        console.print("[bold red]Error:[/] META_ACCESS_TOKEN not set in .env file.")
        console.print("See .env.example for setup instructions.")
        raise SystemExit(1)

    console.print(f"[bold blue]Fetching ads for:[/] {', '.join(terms)}")
    console.print(f"[bold blue]Countries:[/] {', '.join(country_codes)}")

    db = SessionLocal()
    try:
        result = asyncio.run(fetch_and_store_ads(db, list(terms), country_codes, limit))
        console.print(f"\n[bold green]Done![/] Fetched {result['total_fetched']} ads, stored {result['total_stored']} new.")
        if result["errors"]:
            console.print(f"[yellow]Warnings:[/] {len(result['errors'])} errors occurred.")
            for err in result["errors"]:
                console.print(f"  - {err}")
    finally:
        db.close()


@cli.command()
@click.option("--format", "-f", "fmt", type=click.Choice(["csv", "json"]), default="csv")
@click.option("--output", "-o", default=None, help="Output file path")
@click.option("--country", "-c", default=None, help="Filter by country code")
@click.option("--status", "-s", default=None, help="Filter by ACTIVE/INACTIVE")
def export(fmt, output, country, status):
    """Export stored ads to CSV or JSON."""
    db = SessionLocal()
    try:
        query = db.query(Ad)
        if country:
            query = query.filter(Ad.country_code == country)
        if status:
            query = query.filter(Ad.status == status.upper())

        ads = query.all()

        if not ads:
            console.print("[yellow]No ads found matching filters.[/]")
            return

        timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        if not output:
            output = f"ads_export_{timestamp}.{fmt}"

        fields = [
            "ad_id", "page_id", "page_name", "ad_creative_body",
            "ad_creative_link_title", "country_code", "status",
            "ad_delivery_start_time", "ad_delivery_stop_time",
            "spend_lower", "spend_upper", "impressions_lower",
            "impressions_upper", "currency", "ad_snapshot_url",
            "search_term",
        ]

        if fmt == "csv":
            with open(output, "w", newline="", encoding="utf-8") as f:
                writer = csv.DictWriter(f, fieldnames=fields)
                writer.writeheader()
                for ad in ads:
                    writer.writerow({k: getattr(ad, k, "") for k in fields})
        else:
            data = [{k: str(getattr(ad, k, "")) for k in fields} for ad in ads]
            with open(output, "w", encoding="utf-8") as f:
                json.dump(data, f, indent=2, ensure_ascii=False)

        console.print(f"[bold green]Exported {len(ads)} ads to {output}[/]")
    finally:
        db.close()


@cli.command()
@click.option("--country", "-c", default=None, help="Filter by country code")
def report(country):
    """Show a summary report of collected ad intelligence."""
    db = SessionLocal()
    try:
        summary = get_dashboard_summary(db, country)

        console.print("\n[bold cyan]═══ GCC Ad Intelligence Report ═══[/]\n")

        # Summary stats
        table = Table(title="Overview")
        table.add_column("Metric", style="bold")
        table.add_column("Value", justify="right")
        table.add_row("Total Ads", str(summary.total_ads))
        table.add_row("Active Ads", str(summary.active_ads))
        table.add_row("Unique Advertisers", str(summary.total_advertisers))
        table.add_row("Countries", str(summary.total_countries))
        table.add_row("Est. Spend (Low)", f"${summary.total_spend_lower:,.0f}")
        table.add_row("Est. Spend (High)", f"${summary.total_spend_upper:,.0f}")
        console.print(table)

        # By country
        if summary.ads_by_country:
            console.print()
            ctable = Table(title="Ads by Country")
            ctable.add_column("Country")
            ctable.add_column("Ads", justify="right")
            ctable.add_column("Spend (Low)", justify="right")
            ctable.add_column("Spend (High)", justify="right")
            for c in summary.ads_by_country:
                ctable.add_row(
                    c.country_name, str(c.ad_count),
                    f"${c.total_spend_lower:,.0f}", f"${c.total_spend_upper:,.0f}",
                )
            console.print(ctable)

        # Top advertisers
        if summary.top_advertisers:
            console.print()
            atable = Table(title="Top 10 Advertisers")
            atable.add_column("Advertiser")
            atable.add_column("Ads", justify="right")
            atable.add_column("Spend (Low)", justify="right")
            atable.add_column("Spend (High)", justify="right")
            for a in summary.top_advertisers:
                atable.add_row(
                    a.page_name, str(a.ad_count),
                    f"${a.total_spend_lower:,.0f}", f"${a.total_spend_upper:,.0f}",
                )
            console.print(atable)

        console.print()
    finally:
        db.close()


@cli.group()
def competitors():
    """Manage tracked competitors."""
    pass


@competitors.command("list")
def list_competitors():
    """List all tracked competitors."""
    db = SessionLocal()
    try:
        comps = db.query(Competitor).all()
        if not comps:
            console.print("[yellow]No competitors tracked yet. Use 'competitors add' to start.[/]")
            return

        table = Table(title="Tracked Competitors")
        table.add_column("Page ID")
        table.add_column("Name")
        table.add_column("Industry")
        table.add_column("Countries")
        for c in comps:
            table.add_row(c.page_id, c.page_name, c.industry or "-", c.countries or "All GCC")
        console.print(table)
    finally:
        db.close()


@competitors.command("add")
@click.option("--page-id", required=True, help="Meta page ID")
@click.option("--name", required=True, help="Competitor name")
@click.option("--industry", default=None, help="Industry/sector")
@click.option("--countries", default=None, help="Comma-separated country codes")
def add_competitor(page_id, name, industry, countries):
    """Add a competitor to track."""
    db = SessionLocal()
    try:
        comp = Competitor(
            page_id=page_id,
            page_name=name,
            industry=industry,
            countries=countries,
        )
        db.add(comp)
        db.commit()
        console.print(f"[bold green]Added competitor:[/] {name} ({page_id})")
    finally:
        db.close()


if __name__ == "__main__":
    cli()
