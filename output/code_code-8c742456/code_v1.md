**requirements.txt**
```text
Flask==3.0.3
```

**main.py**
```python
from flask import Flask, jsonify, request

app = Flask(__name__)


@app.route("/", methods=["GET"])
def root():
    return jsonify({"message": "Service is running"}), 200


@app.route("/health", methods=["GET"])
def health():
    return jsonify({"status": "ok"}), 200


@app.route("/echo", methods=["POST"])
def echo():
    try:
        data = request.get_json(force=True, silent=False)
        if data is None:
            return jsonify({"error": "Invalid JSON"}), 400
        return jsonify({"received": data}), 200
    except Exception as exc:
        return jsonify({"error": "Request failed", "details": str(exc)}), 400


if __name__ == "__main__":
    app.run(host="0.0.0.0", port=8080)
```