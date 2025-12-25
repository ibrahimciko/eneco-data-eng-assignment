import click
import pandas as pd


@click.command()
@click.option("--airport-data-path", type=str, required=True, help="Path to airport data CSV")
@click.option("--output-path", type=str, required=True, help="Path to output CSV")
def main(airport_data_path: str, output_path: str):
    """Get unique countries from airport data and save to output CSV."""
    adf = pd.read_csv(airport_data_path)
    unique_countries = adf["iso_country"].unique().tolist()
    print(f"Number of unique countries: {len(unique_countries)}")
    # save to a new csv file
    pd.DataFrame(unique_countries, columns=["country"]).to_csv(output_path, index=False)


if __name__ == "__main__":
    main()
