import requests


def get_status(url):
    return requests.get(url, verify=False, timeout=5).status_code
