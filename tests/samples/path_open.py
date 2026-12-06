import os

from flask import Flask, request

app = Flask(__name__)
BASE = "/srv/files"


@app.route("/read")
def read_file():
    filename = request.args.get("file")
    with open(os.path.join(BASE, filename)) as fh:
        return fh.read()
