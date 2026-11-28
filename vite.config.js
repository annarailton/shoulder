import { readFile } from "node:fs/promises";
import { join } from "node:path";
import { defineConfig, loadEnv } from "vite";
import { audioFormat, gradeRecording, MAX_AUDIO_BYTES } from "./functions/quiz.js";

const loopback = new Set(["127.0.0.1", "::1", "::ffff:127.0.0.1"]);

export default defineConfig(({ command }) => ({
  publicDir: command === "build" ? false : "public",
  plugins: [{
    name: "local-spoken-quiz",
    configureServer(server) {
      const root = server.config.root;
      server.middlewares.use("/api/quiz/grade", async (req, res) => {
        function reply(status, body) {
          res.writeHead(status, { "Content-Type": "application/json", "Cache-Control": "no-store" });
          res.end(JSON.stringify(body));
        }
        if (req.method !== "POST") return reply(405, { error: "Use POST." });
        const host = req.headers.host || "";
        const localHost = /^(localhost|127\.0\.0\.1|\[::1\])(:\d+)?$/.test(host);
        if (!loopback.has(req.socket.remoteAddress) || !localHost || req.headers.origin !== `http://${host}`) {
          return reply(403, { error: "Open the atlas on localhost to grade an answer." });
        }
        const format = audioFormat(req.headers["content-type"]);
        if (!format) return reply(415, { error: "Unsupported recording format." });

        try {
          const id = new URL(req.url, "http://localhost").searchParams.get("id");
          const catalog = JSON.parse(await readFile(join(root, "public/atlas/catalog.json"), "utf8"));
          const entry = catalog.entries.find(item => item.id === id && item.layer !== "metal-work");
          if (!entry) return reply(400, { error: "Select an anatomical structure." });
          const chunks = [];
          let size = 0;
          for await (const chunk of req.iterator({ destroyOnReturn: false })) {
            size += chunk.length;
            if (size > MAX_AUDIO_BYTES) return reply(413, { error: "Try a shorter recording." });
            chunks.push(chunk);
          }
          if (!size) return reply(400, { error: "The recording was empty. Try again." });

          const { OPENROUTER_API_KEY: key } = loadEnv(server.config.mode, root, "OPENROUTER_");
          reply(200, await gradeRecording({ audio: Buffer.concat(chunks), format, entry, key }));
        } catch (error) {
          reply(502, { error: error.message || "Grading failed. Try again." });
        }
      });
    },
  }],
}));
