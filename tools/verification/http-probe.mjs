import { setTimeout as delay } from "node:timers/promises"

async function observe(request, first) {
  const [method, path] = request.split(" ")
  const deadline = Date.now() + 3000
  while (true) {
    try {
      const response = await fetch("http://127.0.0.1:3000" + path, {
        method, redirect: "manual", signal: AbortSignal.timeout(1500),
      })
      let body = ""
      for await (const chunk of response.body ?? []) {
        body += Buffer.from(chunk).toString()
        if (body.length > 4096) return { request, status: response.status, oversized: true }
      }
      return { request, status: response.status, body }
    } catch (error) {
      const code = error.cause?.code ?? error.name
      if (!first || code !== "ECONNREFUSED" || Date.now() >= deadline) {
        return { request, error: code }
      }
      await delay(50)
    }
  }
}

const results = []
for (const request of JSON.parse(process.argv[1])) {
  results.push(await observe(request, results.length === 0))
}
console.log(JSON.stringify(results))
