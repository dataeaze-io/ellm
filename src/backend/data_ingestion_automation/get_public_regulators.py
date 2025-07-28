# get_public_regulators.py
import argparse
import toml

def parse_arguments():
    """Parse command-line arguments."""
    parser = argparse.ArgumentParser(
        description="Script to print public regulators from a TOML config file."
    )
    parser.add_argument(
        "--config",
        required=True,
        help="Path to the TOML configuration file"
    )
    return parser.parse_args()

def main():
    args = parse_arguments()
    config = toml.load(args.config)
    regulators = config.get("PUBLIC_REGULATORS", [])
    for reg in regulators:
        print(reg.upper())  # Ensure uppercase standardization

if __name__ == "__main__":
    main()
