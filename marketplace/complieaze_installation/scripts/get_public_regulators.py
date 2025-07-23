# get_public_regulators.py
import toml

CONFIG_PATH = "/home/azureuser/config/azure_config.toml"

def main():
    config = toml.load(CONFIG_PATH)
    regulators = config.get("PUBLIC_REGULATORS", [])
    for reg in regulators:
        print(reg.upper())  # Ensure uppercase standardization

if __name__ == "__main__":
    main()
