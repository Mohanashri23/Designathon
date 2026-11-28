"""
ShopEasy Demo App — the UX test TARGET for PersonaX.

Routes:
  GET /        → redirect to /v1
  GET /v1      → v1 checkout (poor UX — what PersonaX finds issues with)
  GET /v2      → v2 checkout (good UX — the improved baseline)
  GET /health  → JSON health check
"""
from flask import Flask, render_template, redirect, url_for, jsonify

app = Flask(__name__, template_folder="templates")


@app.route("/")
def index():
    return redirect(url_for("v1"))


@app.route("/v1")
def v1():
    return render_template("v1/index.html")


@app.route("/v2")
def v2():
    return render_template("v2/index.html")


@app.route("/health")
def health():
    return jsonify({
        "status": "ok",
        "app": "ShopEasy Demo",
        "versions": {
            "v1": "http://localhost:5001/v1",
            "v2": "http://localhost:5001/v2",
        },
    })


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=5001, debug=True)
