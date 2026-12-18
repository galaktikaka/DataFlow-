import { readdir, readFile } from "node:fs/promises";
import { fileURLToPath } from "node:url";
import { join } from "node:path";

const root = fileURLToPath(new URL("../", import.meta.url));
const files = ["server.mjs", "package.json"];
for (const directory of ["public", "scripts", "test"]) {
  for (const entry of await readdir(join(root, directory), { withFileTypes: true })) {
    if (entry.isFile()) files.push(join(directory, entry.name));
  }
}

let failed = false;
for (const file of files) {
  const content = await readFile(join(root, file), "utf8");
  if (!content.endsWith("\n") || /[\t ]+$/m.test(content) || content.includes("\r")) {
    process.stderr.write(`Invalid whitespace in ${file}\n`);
    failed = true;
  }
}
if (failed) process.exitCode = 1;
