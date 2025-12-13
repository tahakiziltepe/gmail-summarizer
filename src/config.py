import yaml

FILTERS_FILE = 'filters.yaml'
CATEGORIES_FILE = 'categories.yaml'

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


def load_categories():
    """
    Reads the optional categories.yaml file and returns a mapping of
    category keys to Gmail label names.
    
    NOTE: This function is temporarily disabled. Content-based classification
    is not active in the current version. This may be re-enabled in the future.

    Expected YAML structure:
    
    categories:
      reklam:
        label: "Reklam"

    Returns:
        dict[str, str]: Currently returns empty dict (feature disabled).

    Raises:
        yaml.YAMLError: If there is a format error in the YAML file.
    """
    # TODO: Re-enable content-based classification in the future
    return {}
    
    # Original implementation (commented out for future use):
    # try:
    #     with open(CATEGORIES_FILE, 'r', encoding='utf-8') as f:
    #         data = yaml.safe_load(f) or {}
    #         cats = data.get('categories', {}) or {}
    #         result = {}
    #         # Support both mapping and list forms for flexibility
    #         # Mapping form: { key: { label: "..." } }
    #         if isinstance(cats, dict):
    #             for key, val in cats.items():
    #                 if isinstance(val, dict) and 'label' in val:
    #                     result[str(key).strip()] = str(val['label']).strip()
    #         elif isinstance(cats, list):
    #             # List form: [ { key: "reklam", label: "Reklam" }, ... ]
    #             for item in cats:
    #                 if isinstance(item, dict) and 'key' in item and 'label' in item:
    #                     result[str(item['key']).strip()] = str(item['label']).strip()
    #         return result
    # except FileNotFoundError:
    #     # Optional file; return empty mapping if missing
    #     return {}
    # except yaml.YAMLError as e:
    #     print(f"ERROR: Format error in '{CATEGORIES_FILE}': {e}")
    #     raise
