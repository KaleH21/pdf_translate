"use client";

import { useEffect, useRef, useState } from "react";
import type { PDFDocumentProxy, RenderTask } from "pdfjs-dist";

export function PdfViewer({ url, pageNumber }: { url: string; pageNumber: number }) {
  const canvas = useRef<HTMLCanvasElement>(null);
  const [pdf, setPdf] = useState<PDFDocumentProxy | null>(null);
  const [revision, setRevision] = useState(0);
  const [loadedPage, setLoadedPage] = useState(0);
  const [loadFailed, setLoadFailed] = useState(false);
  const [failedPage, setFailedPage] = useState(0);
  const error = loadFailed ? "Không thể mở bản xem trước PDF."
    : failedPage === pageNumber ? "Không thể hiển thị trang PDF này." : "";

  useEffect(() => {
    let current = true;
    let destroy: (() => Promise<void>) | undefined;

    async function load() {
      const pdfjs = await import("pdfjs-dist");
      if (!current) return;
      pdfjs.GlobalWorkerOptions.workerSrc = "/pdf-assets/build/pdf.worker.min.mjs";
      const task = pdfjs.getDocument({
        url,
        cMapUrl: "/pdf-assets/cmaps/",
        cMapPacked: true,
        standardFontDataUrl: "/pdf-assets/standard_fonts/",
        iccUrl: "/pdf-assets/iccs/",
        wasmUrl: "/pdf-assets/wasm/",
        enableXfa: false,
        disableAutoFetch: true,
        disableStream: true,
        maxImageSize: 12_000_000,
        canvasMaxAreaInBytes: 32_000_000,
      });
      destroy = () => task.destroy();
      const document = await task.promise;
      if (current) setPdf(document);
    }
    void load().catch(() => { if (current) setLoadFailed(true); });
    return () => {
      current = false;
      void destroy?.().catch(() => undefined);
    };
  }, [url, revision]);

  useEffect(() => {
    if (!pdf) return;
    let current = true;
    let task: RenderTask | undefined;
    const offscreen = document.createElement("canvas");

    async function draw(pdf: PDFDocumentProxy) {
      const page = await pdf.getPage(pageNumber);
      if (!current || !canvas.current) return;
      const base = page.getViewport({ scale: 1 });
      const scale = Math.min(1.65, 1200 / base.width, 1600 / base.height);
      const viewport = page.getViewport({ scale });
      offscreen.width = Math.max(1, Math.floor(viewport.width));
      offscreen.height = Math.max(1, Math.floor(viewport.height));
      task = page.render({ canvas: offscreen, viewport, annotationMode: 0 });
      await task.promise;
      if (!current || !canvas.current) return;
      canvas.current.width = offscreen.width;
      canvas.current.height = offscreen.height;
      canvas.current.getContext("2d")?.drawImage(offscreen, 0, 0);
      setLoadedPage(pageNumber);
      setFailedPage(0);
      page.cleanup();
    }
    void draw(pdf).catch(() => { if (current) setFailedPage(pageNumber); });
    return () => { current = false; task?.cancel(); };
  }, [pdf, pageNumber]);

  return (
    <>
      {error ? (
        <div className="pane-message">
          <p className="error-text" role="alert">{error}</p>
          <button className="button" onClick={() => {
            setLoadedPage(0);
            setFailedPage(0);
            setLoadFailed(false);
            setPdf(null);
            setRevision((value) => value + 1);
          }}>Tải lại</button>
        </div>
      ) : loadedPage !== pageNumber ? <p className="pane-message" role="status">Đang tải trang…</p> : null}
      <canvas hidden={!!error || loadedPage !== pageNumber} ref={canvas}
        role="img" aria-label={`PDF gốc, trang ${pageNumber}`} />
    </>
  );
}
