const http = require("http");
http.createServer((req, res) => {
  res.setHeader("Content-Type", "text/html");
  if (req.url === "/about") res.end("<h1>About</h1>");
  else res.end("<h1>Hello from Node</h1>");
}).listen(8080);
