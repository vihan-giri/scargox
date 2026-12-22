from flask import Flask, jsonify
app = Flask(__name__)

@app.route("/")
def home():
    return "<h1>Hello</h1><p>Welcome</p>"

@app.route("/about")
def about():
    return "<h1>About</h1><p>Me</p>"

@app.route("/api")
def api():
    return jsonify(ok=True)

app.run(port=8080)
