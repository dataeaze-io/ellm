# get_public_regulators.py
import argparse
import toml

def parse_arguments():
    parser = argparse.ArgumentParser(
        description="Script to print public regulators from a TOML config file."
    )
    parser.add_argument(
        "--config",
        required=True,
        help="Path to the TOML configuration file"
    )
    return parser.parse_args()

def get_public_regulators(config_path):
    config = toml.load(config_path)
    regulators = config.get("PUBLIC_REGULATORS", [])
    for reg in regulators:
        print(reg.upper())  # Ensure uppercase standardization

if __name__ == "__main__":
    args = parse_arguments()
    get_public_regulators(args.config)
