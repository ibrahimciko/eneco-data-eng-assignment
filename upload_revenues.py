#!/usr/bin/env python3
"""
Upload revenues.txt to the vendor API.

Usage:
    python upload_revenues.py
    python upload_revenues.py --base-url https://code001.ecsbdp.com --client-id abc123
"""

import os

import click
import requests
from dotenv import load_dotenv

load_dotenv()


@click.command()
@click.option(
    "--base-url", type=str, default="https://code001.ecsbdp.com", help="API base URL"
)
@click.option("--client-id", type=str, default="abc123", help="Client ID")
@click.option(
    "--token",
    type=str,
    default=None,
    help="API bearer token (default: reads from API_TOKEN env var)",
)
@click.option("--timeout", type=float, default=30, help="Request timeout in seconds")
def main(base_url: str, client_id: str, token: str | None, timeout: float) -> None:
    """Upload empty revenues.txt file to the vendor API."""
    token = token or os.getenv("API_TOKEN") or ""
    url = f"{base_url.rstrip('/')}/revenues?client={client_id}"
    headers = {"Authorization": f"Bearer {token}"} if token else {}

    click.echo(f"Uploading revenues.txt to {url}")

    try:
        response = requests.post(
            url,
            headers=headers,
            files={"file": ("revenues.txt", b"", "text/plain")},
            timeout=timeout,
        )
        response.raise_for_status()
        click.echo(f"✅ Upload successful (HTTP {response.status_code})")

    except requests.exceptions.HTTPError as e:
        click.echo(
            f"❌ HTTP error: {e.response.status_code} - {e.response.text}", err=True
        )
        raise SystemExit(1)
    except requests.exceptions.RequestException as e:
        click.echo(f"❌ Request failed: {e}", err=True)
        raise SystemExit(1)


if __name__ == "__main__":
    main()
