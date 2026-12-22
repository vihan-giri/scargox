from flask import Flask, request, jsonify

app = Flask(__name__)
name = "Vihan"


@app.route("/")
def home():
    return ("<h1>Hello from Cargox</h1>"
            f"<p>Welcome to {name}'s website.</p>"
            "<p><a href='/about'>About</a> | "
            "<a href='/hello?name=Vihan'>Say hello</a></p>")


@app.route("/about")
def about():
    return ("<h1>About</h1>"
            "<p>This website is made in Cargox, Vihan's own language.</p>")


@app.route("/hello")
def hello():
    who = request.args.get("name", "friend")
    return (f"<h1>Hello, {who}!</h1>"
            "<p>Change the name in the address: /hello?name=YourName</p>")


@app.route("/api")
def api():
    return jsonify(ok=True, language="Cargox")


@app.errorhandler(404)
def not_found(error):
    return "<h1>404 - Page not found</h1><p><a href='/'>Go home</a></p>", 404


if __name__ == "__main__":
    app.run(port=8080)
