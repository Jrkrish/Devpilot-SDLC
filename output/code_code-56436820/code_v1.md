**requirements.txt**
```text
flask==2.3.3
```

**main.py**
```python
from flask import Flask, jsonify, request

app = Flask(__name__)

@app.errorhandler(Exception)
def handle_exception(err):
    response = {
        "error": "Internal Server Error",
        "message": str(err)
    }
    return jsonify(response), 500

@app.route("/", methods=["GET"])
def root():
    return jsonify({"status": "ok"}), 200

@app.route("/echo", methods=["POST"])
def echo():
    if not request.is_json:
        return jsonify({"error": "Invalid JSON"}), 400
    data = request.get_json(silent=True)
    if data is None:
        return jsonify({"error": "Invalid JSON"}), 400
    return jsonify({"received": data}), 200

if __name__ == "__main__":
    app.run(host="0.0.0.0", port=8080)
```