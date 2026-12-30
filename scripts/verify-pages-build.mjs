import { existsSync, statSync } from "node:fs";
import { resolve } from "node:path";

const root = resolve(import.meta.dirname, "..");
const output = resolve(root, "web");
const entry = resolve(output, "index.html");

if (!existsSync(output) || !statSync(output).isDirectory()) {
  throw new Error("Cloudflare Pages output directory ./web is missing.");
}
if (!existsSync(entry) || !statSync(entry).isFile()) {
  throw new Error("Cloudflare Pages entrypoint web/index.html is missing.");
}

console.log("Blockus static Pages build check: OK");
