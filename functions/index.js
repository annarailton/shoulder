import { readFile } from "node:fs/promises";
import { initializeApp } from "firebase-admin/app";
import { getAuth } from "firebase-admin/auth";
import { defineSecret } from "firebase-functions/params";
import { onRequest } from "firebase-functions/v2/https";
import { audioFormat, gradeRecording, MAX_AUDIO_BYTES } from "./quiz.js";
import { isOwner } from "./owner.js";
import catalog from "./atlas/catalog.json" with { type: "json" };

initializeApp();

const openRouterKey = defineSecret("OPENROUTER_API_KEY");
const gradePath = "/api/quiz/grade";
const assets = new Set([
  "catalog.json",
  ...catalog.layers.map(layer => layer.file),
  ...catalog.entries.map(entry => entry.file).filter(Boolean),
]);

export const shoulderApi = onRequest({
  region: "europe-west1",
  minInstances: 0,
  maxInstances: 2,
  timeoutSeconds: 50,
  secrets: [openRouterKey],
}, async (req, res) => {
  res.set("Cache-Control", "private, no-store");
  const asset = req.path.startsWith("/atlas/") && req.path.slice("/atlas/".length);
  const isGrade = req.path === gradePath;
  if (!isGrade && !assets.has(asset)) return res.status(404).json({ error: "Page unavailable." });
  if (req.method !== (isGrade ? "POST" : "GET")) {
    return res.status(405).json({ error: "Unsupported request." });
  }

  let claims;
  const authorization = req.get("Authorization");
  if (!authorization?.startsWith("Bearer ")) {
    return res.status(401).json({ error: "Sign in to continue." });
  }
  try {
    claims = await getAuth().verifyIdToken(authorization.slice(7));
  } catch {
    return res.status(401).json({ error: "Your sign-in could not be verified. Sign in again." });
  }
  if (!isOwner(claims)) return res.status(403).json({ error: "Access is restricted to the owner." });

  if (!isGrade) {
    const content = await readFile(new URL("./atlas/" + asset, import.meta.url));
    res.type(asset === "catalog.json" ? "application/json" : "model/gltf-binary");
    return res.send(content);
  }

  const entry = catalog.entries.find(item => item.id === req.query.id && item.layer !== "metal-work");
  if (!entry) return res.status(400).json({ error: "Select an anatomical structure." });
  const format = audioFormat(req.get("Content-Type"));
  if (!format) return res.status(415).json({ error: "Unsupported recording format." });
  const audio = req.rawBody;
  if (!audio?.length) return res.status(400).json({ error: "The recording was empty. Try again." });
  if (audio.length > MAX_AUDIO_BYTES) return res.status(413).json({ error: "Try a shorter recording." });
  try {
    return res.json(await gradeRecording({ audio, format, entry, key: openRouterKey.value() }));
  } catch (error) {
    return res.status(502).json({ error: error.message || "Grading failed. Try again." });
  }
});
