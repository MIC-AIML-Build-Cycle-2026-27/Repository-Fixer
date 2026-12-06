import yaml


def load_config(text: str):
    return yaml.safe_load(text)
