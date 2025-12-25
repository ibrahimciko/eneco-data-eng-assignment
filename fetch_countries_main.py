#!/usr/bin/env python3
"""
Main orchestration script for fetching country data.

Usage:
    python fetch_countries_main.py --input unique_countries.csv --output-dir ./output
    python fetch_countries_main.py --codes US,NL,DE,FR --output-dir ./output
"""

import csv
import logging
import os
from pathlib import Path

import click
from dotenv import load_dotenv

from country_fetcher import CountryFetcher, FetchResults

load_dotenv()

logging.basicConfig(
    level=logging.INFO,
    format="%(asctime)s - %(levelname)s - %(message)s",
)
logger = logging.getLogger(__name__)


def load_iso_codes_from_csv(filepath: Path, column: str = "country") -> list[str]:
    codes = []
    with filepath.open(newline="", encoding="utf-8") as f:
        reader = csv.DictReader(f)
        if column not in reader.fieldnames:
            raise ValueError(f"Column '{column}' not found in {filepath}")
        for row in reader:
            code = row[column].strip()
            if code:
                codes.append(code)
    return codes


def write_successful_csv(results: FetchResults, output_path: Path) -> None:
    if not results.successful:
        logger.warning("No successful results to write")
        return

    # Get all unique keys from the data
    all_keys: set[str] = set()
    for item in results.successful:
        if item.data:
            all_keys.update(item.data.keys())

    # Sort keys for consistent column order, with iso_code first
    fieldnames = ["iso_code"] + sorted(all_keys)

    with output_path.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        for item in results.successful:
            row = {"iso_code": item.iso_code, **item.data}
            writer.writerow(row)

    logger.info(f"Wrote {len(results.successful)} countries to {output_path}")


def write_failed_csv(results: FetchResults, output_path: Path) -> None:
    if not results.failed:
        logger.info("No failures to write")
        return

    fieldnames = ["iso_code", "error", "status_code"]

    with output_path.open("w", newline="", encoding="utf-8") as f:
        writer = csv.DictWriter(f, fieldnames=fieldnames)
        writer.writeheader()
        for item in results.failed:
            writer.writerow(
                {
                    "iso_code": item.iso_code,
                    "error": item.error,
                    "status_code": item.status_code or "",
                }
            )

    logger.info(f"Wrote {len(results.failed)} errors to {output_path}")


@click.command()
@click.option(
    "--input",
    "-i",
    "input_file",
    type=click.Path(exists=True, path_type=Path),
    help="Path to CSV file containing ISO country codes",
)
@click.option(
    "--codes",
    "-c",
    type=str,
    help="Comma-separated list of ISO country codes (e.g., US,NL,DE)",
)
@click.option(
    "--output-dir",
    "-o",
    type=click.Path(path_type=Path),
    default=".",
    help="Output directory for CSV files",
)
@click.option(
    "--success-file",
    type=str,
    default="countries_fetched.csv",
    help="Filename for successful fetches",
)
@click.option(
    "--error-file",
    type=str,
    default="countries_errors.csv",
    help="Filename for failed fetches",
)
@click.option(
    "--column",
    type=str,
    default="country",
    help="Column name containing ISO codes in input CSV",
)
@click.option(
    "--base-url", type=str, default="https://code001.ecsbdp.com", help="API base URL"
)
@click.option(
    "--token",
    type=str,
    default=None,
    help="API bearer token (default: reads from API_TOKEN env var)",
)
@click.option("--rate-limit", type=float, default=10, help="Requests per second")
@click.option("--timeout", type=float, default=30, help="Request timeout in seconds")
def main(
    input_file: Path | None,
    codes: str | None,
    output_dir: Path,
    success_file: str,
    error_file: str,
    column: str,
    base_url: str,
    token: str | None,
    rate_limit: float,
    timeout: float,
) -> None:
    """Fetch country data from API and output to CSV files."""
    # Validate input - must have either input_file or codes
    if not input_file and not codes:
        raise click.UsageError("Must provide either --input or --codes")

    # Get token from env if not provided
    token = token or os.getenv("API_TOKEN") or ""

    # Load ISO codes
    if input_file:
        try:
            iso_codes = load_iso_codes_from_csv(input_file, column)
        except ValueError as e:
            raise click.ClickException(str(e))
    else:
        iso_codes = [code.strip() for code in codes.split(",") if code.strip()]

    if not iso_codes:
        raise click.ClickException("No ISO codes to process")

    click.echo(f"Loaded {len(iso_codes)} ISO codes to fetch")

    # Ensure output directory exists
    output_dir.mkdir(parents=True, exist_ok=True)

    # Initialize fetcher
    fetcher = CountryFetcher(
        base_url=base_url,
        api_token=token,
        requests_per_second=rate_limit,
        timeout_seconds=timeout,
    )

    # Fetch all countries
    results = fetcher.run(iso_codes)

    # Write output files
    success_path = output_dir / success_file
    error_path = output_dir / error_file

    write_successful_csv(results, success_path)
    write_failed_csv(results, error_path)

    # Summary
    click.echo("\n" + "=" * 50)
    click.echo("FETCH COMPLETE")
    click.echo("=" * 50)
    click.echo(results.summary())
    click.echo("\nOutput files:")
    click.echo(f" Successful: {success_path}")
    click.echo(f" Errors:     {error_path}")


if __name__ == "__main__":
    main()
