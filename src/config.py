import yaml

FILTERS_FILE = 'filters.yaml'

def load_rules():
    """
    Reads the filters.yaml file and returns the rules as a list.

    Returns:
        list: A list containing the filter rules.
    
    Raises:
        FileNotFoundError: If the filters.yaml file cannot be found.
        yaml.YAMLError: If there is a format error in the YAML file.
    """
    try:
        with open(FILTERS_FILE, 'r', encoding='utf-8') as f:
            config = yaml.safe_load(f)
            return config.get('rules', [])
    except FileNotFoundError:
        print(f"ERROR: Configuration file '{FILTERS_FILE}' not found.")
        raise
    except yaml.YAMLError as e:
        print(f"ERROR: Format error in '{FILTERS_FILE}': {e}")
        raise
