const { readFile, stat } = require("node:fs/promises");
const { join, resolve } = require("node:path");
const { createWorker, OEM } = require("tesseract.js");

async function main() {
  const [directory, languageList, ...entries] = process.argv.slice(2);
  const languages = languageList?.split("+") ?? [];
  if (!directory || !languages.length || languages.length > 4 ||
      languages.some((language) => !/^[a-z]{3}$/.test(language)) || entries.length % 2) {
    throw new Error("Invalid OCR arguments");
  }
  const languagePath = resolve(directory);
  for (const language of languages) {
    if (!(await stat(join(languagePath, `${language}.traineddata`))).isFile()) {
      throw new Error("Missing local language data");
    }
  }
  if (!entries.length) return;
  const worker = await createWorker(languages, OEM.LSTM_ONLY, {
    langPath: languagePath, gzip: false, cacheMethod: "none",
    errorHandler: () => process.exit(1),
  });
  try {
    const results = [];
    for (let index = 0; index < entries.length; index += 2) {
      const [file, mode] = entries.slice(index, index + 2);
      if (mode !== "3" && mode !== "6") throw new Error("Invalid OCR page segmentation");
      await worker.setParameters({ tessedit_pageseg_mode: mode });
      const { data } = await worker.recognize(await readFile(file), {}, { tsv: true, text: false });
      results.push(data.tsv ?? "");
    }
    process.stdout.write(JSON.stringify(results));
  } finally {
    await worker.terminate();
  }
}

main().catch(() => { process.exitCode = 1; });
