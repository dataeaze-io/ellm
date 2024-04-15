import toml


def check_type(value, expected_type):
    if expected_type == "str":
        return isinstance(value, str)
    elif expected_type == "int":
        return isinstance(value, int)
    else:
        return False

def parse_config(filename):
    try:
        config = toml.load(filename)
        print("All sections present in the config file.")
    except FileNotFoundError:
        print("Config file not found.")
        return

    # Check types and print results
    for key, value in config.items():
        if key == "PLATFORM" or key == "REGULATOR" or key == "GRAPH_DB":
            if not check_type(value, "str"):
                print(f"Invalid type for '{key}': Expected 'str'")
        elif key == "AGENT" or key == "GENERATOR" or key == "EMBEDDING" or key == "VECTOR":
            if not check_type(value["ENABLED"], "str"):
                print(f"Invalid type for '{key}.ENABLED': Expected 'str'")
        elif key == "URL":
            if not check_type(value["DOCUMENTS_URL"], "str"):
                print("Invalid type for 'URL.DOCUMENTS_URL': Expected 'str'")
        elif key == "RDBMS":
            for db_type in value.values():
                for sub_key, sub_value in db_type.items():
                    if not check_type(sub_value, "str"):
                        print(f"Invalid type for 'RDBMS.{db_type}.{sub_key}': Expected 'str'")
        elif key == "TEMPLATES":
            for template_name, template_content in value.items():
                if not check_type(template_content, "str"):
                    print(f"Invalid type for 'TEMPLATES.{template_name}': Expected 'str'")
        elif key == "NEPTUNE_GRAPH" or key == "NEO4J_GRAPH":
            for sub_key, sub_value in value.items():
                if not check_type(sub_value, "str"):
                    print(f"Invalid type for '{key}.{sub_key}': Expected 'str'")
        elif key == "AUTHENTICATION":
            for sub_key, sub_value in value.items():
                if not check_type(sub_value, "str"):
                    print(f"Invalid type for 'AUTHENTICATION.{sub_key}': Expected 'str'")
        elif key == "DATA":
            for sub_key, sub_value in value.items():
                if not check_type(sub_value, "str"):
                    print(f"Invalid type for 'DATA.{sub_key}': Expected 'str'")
        else:
            print(f"No specific type checks for section '{key}'.")

parse_config("your_config_file.toml")
