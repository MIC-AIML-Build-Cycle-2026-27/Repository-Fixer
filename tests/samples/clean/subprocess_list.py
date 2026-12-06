import subprocess


def archive(name: str, path: str) -> None:
    subprocess.run(["tar", "czf", f"{name}.tgz", path], check=True)
