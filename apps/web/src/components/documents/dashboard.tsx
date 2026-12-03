"use client";

import { zodResolver } from "@hookform/resolvers/zod";
import * as Dialog from "@radix-ui/react-dialog";
import { useInfiniteQuery, useMutation, useQueryClient } from "@tanstack/react-query";
import { ArrowUpRight, FileText, Plus, UploadCloud } from "lucide-react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { useState } from "react";
import { useForm } from "react-hook-form";
import { z } from "zod";
import { api, cursorParam, errorLabel, isActive, type DocumentSummary, type Listing } from "./api";
import { Modal, StatusBadge } from "./controls";

const uploadForm = z.object({ file: z.instanceof(File, { error: "Hãy chọn một tệp PDF." }) });

function UploadDialog({ onUploaded }: { onUploaded: (id: string) => void }) {
  const [open, setOpen] = useState(false);
  const [dragOver, setDragOver] = useState(false);
  const [fileName, setFileName] = useState("");
  const form = useForm<z.infer<typeof uploadForm>>({ resolver: zodResolver(uploadForm) });
  const upload = useMutation({
    mutationFn: (file: File) => {
      const body = new FormData();
      body.set("file", file);
      return api<DocumentSummary>("/documents/upload", { method: "POST", body });
    },
    onSuccess: ({ id }) => {
      setOpen(false);
      onUploaded(id);
    },
  });

  function select(file: File | undefined) {
    setFileName(file?.name ?? "");
    upload.reset();
    if (file) form.setValue("file", file, { shouldValidate: true });
    else form.reset();
  }

  return (
    <Dialog.Root open={open} onOpenChange={(next) => {
      if (upload.isPending) return;
      setOpen(next);
      if (!next) select(undefined);
    }}>
      <Dialog.Trigger asChild>
        <button className="button primary"><Plus size={18} /> Tải PDF lên</button>
      </Dialog.Trigger>
      <Modal title="Tải PDF lên" description="Tiếng Anh → Tiếng Việt" pending={upload.isPending}>
        <form onSubmit={form.handleSubmit(({ file }) => upload.mutate(file))}>
          <label
            className={`dropzone ${dragOver ? "drag-over" : ""}`}
            onDragOver={(event) => { event.preventDefault(); setDragOver(true); }}
            onDragLeave={() => setDragOver(false)}
            onDrop={(event) => {
              event.preventDefault();
              setDragOver(false);
              if (!upload.isPending) select(event.dataTransfer.files[0]);
            }}
          >
            <input
              className="sr-only" type="file" accept=".pdf,application/pdf"
              onChange={(event) => select(event.currentTarget.files?.[0])}
              disabled={upload.isPending}
              aria-label="Chọn tệp PDF"
            />
            <UploadCloud size={24} aria-hidden />
            <strong>{fileName || "Chọn tệp PDF"}</strong>
            <span className="muted">hoặc thả tệp vào đây</span>
          </label>
          {(upload.error || form.formState.errors.file) && (
            <p role="alert" className="error-text">
              {upload.error ? errorLabel(upload.error) : form.formState.errors.file?.message}
            </p>
          )}
          <footer className="modal-actions">
            <Dialog.Close className="button" disabled={upload.isPending}>Hủy</Dialog.Close>
            <button className="button primary" disabled={!fileName || upload.isPending}>
              {upload.isPending ? "Đang tải lên…" : "Tải PDF lên"}
            </button>
          </footer>
        </form>
      </Modal>
    </Dialog.Root>
  );
}

const dateFormat = new Intl.DateTimeFormat("vi-VN", { dateStyle: "medium" });

export function Dashboard({ healthy }: { healthy: boolean }) {
  const router = useRouter();
  const client = useQueryClient();
  const documents = useInfiniteQuery({
    queryKey: ["documents"],
    queryFn: ({ pageParam, signal }) =>
      api<Listing<DocumentSummary>>(`/documents?limit=25${cursorParam(pageParam)}`, { signal }),
    initialPageParam: null as string | null,
    getNextPageParam: (entry) => entry.next_cursor,
    refetchInterval: (query) => query.state.data?.pages.some(({ items }) =>
      items.some((document) => isActive(document.job_status))) ? 4000 : false,
  });
  const rows = documents.data?.pages.flatMap((page) => page.items) ?? [];

  return (
    <main className="shell dashboard">
      <div className="page-heading">
        <div>
          <h1>Tài liệu</h1>
          <p className="muted">Dịch PDF từ tiếng Anh sang tiếng Việt trên máy tính của bạn.</p>
        </div>
        <UploadDialog onUploaded={(id) => {
          void client.invalidateQueries({ queryKey: ["documents"] });
          router.push(`/documents/${id}`);
        }} />
      </div>
      {!healthy && documents.isError && (
        <p className="alert" role="status">Chưa kết nối được với API cục bộ.</p>
      )}
      {documents.isPending ? <p role="status">Đang tải danh sách…</p> : null}
      {documents.isError && !rows.length ? (
        <div className="empty panel">
          <p role="alert">{errorLabel(documents.error)}</p>
          <button className="button" onClick={() => void documents.refetch()}>Tải lại</button>
        </div>
      ) : null}
      {!documents.isError && !documents.isPending && rows.length === 0 ? (
        <div className="empty panel">
          <span className="empty-icon"><FileText size={25} aria-hidden /></span>
          <h2>Chưa có tài liệu</h2>
          <p className="muted">Tải lên một PDF có văn bản để bắt đầu.</p>
        </div>
      ) : null}
      {rows.length > 0 && (
        <section className="panel document-list" aria-label="Tài liệu đã tải lên">
          <table>
            <thead>
              <tr><th>Tên tài liệu</th><th>Số trang</th><th>Ngày tải lên</th><th>Trạng thái</th></tr>
            </thead>
            <tbody>
              {rows.map((document) => (
                <tr key={document.id}>
                  <td>
                    <Link href={`/documents/${document.id}`} className="document-link">
                      <FileText size={19} aria-hidden />
                      <span>{document.display_name}</span>
                      <ArrowUpRight size={14} aria-hidden />
                    </Link>
                  </td>
                  <td>{document.page_count}</td>
                  <td>{dateFormat.format(new Date(document.created_at))}</td>
                  <td><StatusBadge status={document.job_status} /></td>
                </tr>
              ))}
            </tbody>
          </table>
          {documents.hasNextPage && (
            <footer className="list-footer">
              <button
                className="button" onClick={() => void documents.fetchNextPage()}
                disabled={documents.isFetchingNextPage}
              >
                {documents.isFetchingNextPage ? "Đang tải…" : "Xem thêm"}
              </button>
            </footer>
          )}
        </section>
      )}
      <p className="sr-only" role="status">
        {documents.isSuccess ? "API cục bộ đang hoạt động." : ""}
      </p>
    </main>
  );
}
