import { readFile } from "node:fs/promises";
import { createRequire } from "node:module";
import { dirname, join } from "node:path";

const require = createRequire(join(process.cwd(), "package.json"));
const types: Record<string, string> = {
  mjs: "text/javascript", bcmap: "application/octet-stream",
  pfb: "application/octet-stream", ttf: "font/ttf", wasm: "application/wasm",
  icc: "application/octet-stream",
};

export async function GET(
  _: Request, { params }: { params: Promise<{ asset: string[] }> },
) {
  const { asset } = await params;
  const [group, file] = asset;
  if (
    asset.length !== 2 || !/^[A-Za-z0-9_.-]+$/.test(file) ||
    !(
      (group === "build" && file === "pdf.worker.min.mjs") ||
      (group === "cmaps" && file.endsWith(".bcmap")) ||
      (group === "standard_fonts" && /\.(pfb|ttf)$/.test(file)) ||
      (group === "iccs" && file.endsWith(".icc")) ||
      (group === "wasm" && file.endsWith(".wasm"))
    )
  ) return new Response(null, { status: 404 });
  try {
    const root = dirname(require.resolve("pdfjs-dist/package.json"));
    const content = await readFile(join(root, group, file));
    return new Response(new Uint8Array(content), {
      headers: {
        "Content-Type": types[file.split(".").at(-1)!],
        "Cache-Control": "public, max-age=3600",
        "X-Content-Type-Options": "nosniff",
      },
    });
  } catch {
    return new Response(null, { status: 404 });
  }
}
