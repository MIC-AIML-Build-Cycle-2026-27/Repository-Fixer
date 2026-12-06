import subprocess


def archive(name, path):
    subprocess.run(f"tar czf {name}.tgz {path}", shell=True, check=True)
