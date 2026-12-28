const { createServer } = require("node:http")

createServer((request, response) => {
  response.writeHead(404)
  response.end()
}).listen(3000)
