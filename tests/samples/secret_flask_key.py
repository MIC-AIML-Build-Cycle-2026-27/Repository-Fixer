from flask import Flask

app = Flask(__name__)
app.config["SECRET_KEY"] = "hard-coded-flask-secret-9f8e7d"
