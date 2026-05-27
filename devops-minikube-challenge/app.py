from flask import Flask, jsonify
import os

app = Flask(__name__)


@app.route("/")
def hello():
    pod_name = os.getenv("HOSTNAME", "Unknown-Pod")

    return jsonify(
        {
            "message": "DevOps Challenge Successful!",
            "status": "Running",
            "container_id": pod_name,
            "environment": os.getenv("APP_ENV", "production"),
        }
    )


@app.route("/health")
def health():
    return jsonify({"status": "UP"}), 200


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=8080)
