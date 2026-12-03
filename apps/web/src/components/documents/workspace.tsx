"use client";

import * as AlertDialog from "@radix-ui/react-alert-dialog";
import * as Tabs from "@radix-ui/react-tabs";
import { useInfiniteQuery, useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { ArrowLeft, ChevronLeft, ChevronRight, Download, Trash2 } from "lucide-react";
import Link from "next/link";
import { useRouter } from "next/navigation";
import { useEffect, useState } from "react";
import { createStore, useStore } from "zustand";
import {
  api, apiBase, cursorParam, errorLabel, failureLabel, isActive, stageLabel,
  type DocumentSummary, type ExportRecord, type Job, type Listing, type Model,
  type Page, type Segment,
} from "./api";
import { StatusBadge } from "./controls";
import { PdfViewer } from "./pdf-viewer";

function useJob(jobId: string | null | undefined) {
  const client = useQueryClient();
  const [connection, setConnection] = useState<"connecting" | "online" | "retrying">("connecting");
  const query = useQuery({
    queryKey: ["job", jobId],
    queryFn: ({ signal }) => api<Job>(`/jobs/${jobId}`, { signal }),
    enabled: !!jobId,
    structuralSharing: (previous, next) =>
      previous && (previous as Job).revision > (next as Job).revision ? previous : next,
  });
  const active = !!jobId && (!query.data || isActive(query.data.status));

  useEffect(() => {
    if (!jobId || !active) return;
    const key = ["job", jobId];
    const stream = new EventSource(`${apiBase}/jobs/${jobId}/events`);
    stream.onopen = () => setConnection("online");
    stream.onerror = () => {
      setConnection("retrying");
      void client.invalidateQueries({ queryKey: key });
    };
    stream.addEventListener("job.snapshot", (event: MessageEvent<string>) => {
      const latest = JSON.parse(event.data) as Job;
      client.setQueryData<Job>(key, (previous) =>
        previous && previous.revision > latest.revision ? previous : latest);
      setConnection("online");
      if (!isActive(latest.status)) stream.close();
    });
    return () => stream.close();
  }, [active, client, jobId]);

  return { ...query, connection };
}

function JobProgress({ job, connection }: { job: Job; connection: string }) {
  const busy = isActive(job.status);
  const pageStage = job.status === "EXTRACTING";
  const segmentStage = job.status === "TRANSLATING";
  const total = pageStage ? job.total_pages : segmentStage ? job.total_segments : null;
  const value = pageStage ? job.processed_pages : job.resolved_segments;
  return (
    <div className="job-progress" role="status">
      <StatusBadge status={job.status} />
      {busy && (
        <progress aria-label={stageLabel[job.status]} value={total ? value : undefined}
          max={total || undefined} />
      )}
      {!!total && <span>{value}/{total} {pageStage ? "trang" : "đoạn đã xử lý"}</span>}
      {busy && connection === "retrying" && <span>Đang kết nối lại…</span>}
      {busy && connection === "connecting" && <span>Đang kết nối…</span>}
    </div>
  );
}

function TranslatedPage({ id, number, job }: { id: string; number: number; job?: Job }) {
  const client = useQueryClient();
  const ready = !!job && number <= job.processed_pages;
  const revision = job?.revision;
  const page = useQuery({
    queryKey: ["page", id, number],
    queryFn: ({ signal }) => api<Page>(`/documents/${id}/pages/${number}`, { signal }),
    enabled: ready,
    staleTime: Infinity,
  });
  const lines = useInfiniteQuery({
    queryKey: ["segments", id, number],
    queryFn: ({ pageParam, signal }) => api<Listing<Segment>>(
      `/documents/${id}/segments?page_number=${number}&limit=40${cursorParam(pageParam)}`,
      { signal },
    ),
    initialPageParam: null as string | null,
    getNextPageParam: (entry) => entry.next_cursor,
    enabled: ready && !!page.data && page.data.status !== "BLANK",
  });

  useEffect(() => {
    if (ready) void client.invalidateQueries({ queryKey: ["segments", id, number] });
  }, [client, id, number, ready, revision]);

  const segments = lines.data?.pages.flatMap((entry) => entry.items) ?? [];
  const visible = segments.filter((segment) => segment.status !== "PENDING");
  const error = page.error || lines.error;
  return (
    <div className="translated-page">
      {job && job.status !== "COMPLETED" && visible.length > 0 && (
        <p className="notice">Bản dịch chưa hoàn chỉnh</p>
      )}
      {error && (
        <div className="pane-message">
          <p className="error-text" role="alert">{errorLabel(error)}</p>
          <button className="button" onClick={() => void (page.error ? page.refetch() : lines.refetch())}>
            Tải lại
          </button>
        </div>
      )}
      {!ready && <p className="pane-message">Trang chưa được xử lý.</p>}
      {ready && !error && (page.isPending || (lines.isLoading && page.data?.status !== "BLANK")) && (
        <p className="pane-message" role="status">Đang tải trang…</p>
      )}
      {page.data?.status === "BLANK" && <p className="pane-message">Trang trắng.</p>}
      {page.data?.status === "UNSUPPORTED" && (
        <p className="notice">Trang chưa được hỗ trợ đầy đủ.</p>
      )}
      {page.data?.status === "TEXT" && !error && !lines.isLoading && !visible.length && (
        <p className="pane-message">
          {job?.status === "FAILED" ? "Chưa có đoạn dịch được lưu trên trang này."
            : "Đang chờ bản dịch của trang này."}
        </p>
      )}
      {visible.map((segment) => {
        const content = segment.translated_text;
        return (
          <article key={segment.id} id={segment.id} className="translation-segment">
            {segment.failure && (
              <p className="error-text">Đoạn lỗi · {failureLabel(segment.failure)} · Văn bản gốc</p>
            )}
            {segment.kind === "code" || segment.kind === "formula" ? <pre>{content}</pre>
              : segment.kind === "heading" ? <h3>{content}</h3> : <p>{content}</p>}
          </article>
        );
      })}
      {lines.hasNextPage && (
        <button className="button" onClick={() => void lines.fetchNextPage()}
          disabled={lines.isFetchingNextPage}>Xem thêm đoạn</button>
      )}
    </div>
  );
}

const exportLabels = { QUEUED: "Đang chờ xuất PDF", RUNNING: "Đang tạo PDF" };

function ExportButton({ record, error, disabled, pending, onRequest }: {
  record?: ExportRecord; error: unknown; disabled: boolean; pending: boolean; onRequest: () => void;
}) {
  if (record?.status === "COMPLETED") {
    return (
      <a className="button primary" href={`${apiBase}/exports/${record.id}/download`}>
        <Download size={17} /> Tải PDF xuống
      </a>
    );
  }
  const running = record?.status === "QUEUED" || record?.status === "RUNNING";
  return (
    <div className="export-control">
      <button className="button" onClick={onRequest} disabled={disabled || pending || running}>
        <Download size={17} />
        {running ? exportLabels[record.status as keyof typeof exportLabels]
          : pending ? "Đang gửi…" : record?.status === "FAILED" ? "Tạo lại PDF" : "Xuất PDF"}
      </button>
      {record?.failure && <span className="error-text" role="alert">{failureLabel(record.failure)}</span>}
      {!!error && <span className="error-text" role="alert">{errorLabel(error)}</span>}
    </div>
  );
}

function DeleteDialog({ id, disabled, refresh }: { id: string; disabled: boolean; refresh: () => void }) {
  const [open, setOpen] = useState(false);
  const router = useRouter();
  const client = useQueryClient();
  const deletion = useMutation({
    mutationFn: () => api<void>(`/documents/${id}`, { method: "DELETE" }),
    onSuccess: () => {
      void client.invalidateQueries({ queryKey: ["documents"] });
      router.replace("/");
    },
    onError: refresh,
  });
  return (
    <AlertDialog.Root open={open} onOpenChange={(value) => {
      if (!deletion.isPending) {
        setOpen(value);
        if (!value) deletion.reset();
      }
    }}>
      <AlertDialog.Trigger asChild>
        <button className="button" type="button" disabled={disabled}>
          <Trash2 size={17} /> Xóa tài liệu
        </button>
      </AlertDialog.Trigger>
      <AlertDialog.Portal>
        <AlertDialog.Overlay className="modal-overlay" />
        <AlertDialog.Content className="modal" onEscapeKeyDown={(event) => {
          if (deletion.isPending) event.preventDefault();
        }}>
          <AlertDialog.Title className="modal-heading">Xóa tài liệu?</AlertDialog.Title>
          <AlertDialog.Description className="muted">
            PDF gốc, bản dịch và tệp đã xuất sẽ bị xóa khỏi máy.
          </AlertDialog.Description>
          {deletion.error && <p role="alert" className="error-text">{errorLabel(deletion.error)}</p>}
          <footer className="modal-actions">
            <AlertDialog.Cancel className="button" disabled={deletion.isPending}>Hủy</AlertDialog.Cancel>
            <AlertDialog.Action className="button danger" onClick={(event) => {
              event.preventDefault();
              deletion.mutate();
            }} disabled={deletion.isPending || disabled}>
              {deletion.isPending ? "Đang xóa…" : "Xóa tài liệu"}
            </AlertDialog.Action>
          </footer>
        </AlertDialog.Content>
      </AlertDialog.Portal>
    </AlertDialog.Root>
  );
}

export function Workspace({ id }: { id: string }) {
  const client = useQueryClient();
  const [review] = useState(() => createStore(() => ({ page: 1, pane: "source" })));
  const number = useStore(review, (state) => state.page);
  const pane = useStore(review, (state) => state.pane);
  const document = useQuery({
    queryKey: ["document", id],
    queryFn: ({ signal }) => api<DocumentSummary>(`/documents/${id}`, { signal }),
  });
  const doc = document.data;
  const job = useJob(doc?.job_id);
  const model = useQuery({
    queryKey: ["model"],
    queryFn: ({ signal }) => api<Model>("/models/status", { signal }),
    enabled: !!doc && !doc.job_id,
  });
  const exportQuery = useQuery({
    queryKey: ["export", doc?.export_id],
    queryFn: ({ signal }) => api<ExportRecord>(`/exports/${doc?.export_id}`, { signal }),
    enabled: !!doc?.export_id,
    refetchInterval: (query) => {
      const status = query.state.data?.status;
      return !status || status === "QUEUED" || status === "RUNNING" ? 800 : false;
    },
  });
  const start = useMutation({
    mutationFn: () => api<Job>("/jobs", {
      method: "POST", headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ document_id: id }),
    }),
    onSuccess: (snapshot) => {
      client.setQueryData(["job", snapshot.id], snapshot);
      client.setQueryData<DocumentSummary>(["document", id], (previous) =>
        previous && { ...previous, job_id: snapshot.id, job_status: snapshot.status });
      void client.invalidateQueries({ queryKey: ["documents"] });
    },
  });
  const requestExport = useMutation({
    mutationFn: () => api<ExportRecord>(`/documents/${id}/exports`, { method: "POST" }),
    onSuccess: (record) => {
      client.setQueryData(["export", record.id], record);
      client.setQueryData<DocumentSummary>(["document", id], (previous) =>
        previous && { ...previous, export_id: record.id });
    },
  });
  const record = exportQuery.data;
  const jobStatus = job.data?.status ?? doc?.job_status;
  const busy = isActive(jobStatus) || record?.status === "QUEUED" || record?.status === "RUNNING";
  const issue = job.data?.failure;

  return (
    <main className="shell workspace">
      <Link href="/" className="back-link"><ArrowLeft size={16} /> Tài liệu</Link>
      {document.isPending && <p role="status">Đang tải tài liệu…</p>}
      {document.error && !doc && (
        <div className="panel empty">
          <p role="alert">{errorLabel(document.error)}</p>
          <button className="button" onClick={() => void document.refetch()}>Tải lại</button>
        </div>
      )}
      {doc && (
        <>
          <div className="page-heading">
            <div>
              <h1>{doc.display_name}</h1>
              <p className="muted">Tiếng Anh → Tiếng Việt</p>
            </div>
            <div className="header-actions">
              <ExportButton record={record} error={requestExport.error || exportQuery.error}
                disabled={jobStatus !== "COMPLETED"} pending={requestExport.isPending}
                onRequest={() => requestExport.mutate()} />
              <DeleteDialog id={id} disabled={busy || start.isPending || requestExport.isPending}
                refresh={() => { void document.refetch(); void job.refetch(); }} />
            </div>
          </div>
          {busy && <p className="muted action-hint">Có thể xóa tài liệu sau khi xử lý xong.</p>}
          {!doc.job_id && (
            <div className="panel status-panel">
              <div role="status">
                <strong>{model.isPending ? "Đang kiểm tra mô hình…"
                  : model.data?.status === "READY" ? "Có thể bắt đầu dịch"
                  : "Mô hình chưa sẵn sàng"}</strong>
                {model.isSuccess && model.data.status !== "READY" && (
                  <p className="muted">Chạy bước chuẩn bị OPUS-MT trong docs/DEVELOPMENT.md rồi kiểm tra lại.</p>
                )}
                {model.error && <p role="alert" className="error-text">{errorLabel(model.error)}</p>}
                {start.error && <p role="alert" className="error-text">{errorLabel(start.error)}</p>}
              </div>
              <div className="header-actions">
                {model.data?.status !== "READY" &&
                  <button className="button" onClick={() => void model.refetch()}
                    disabled={model.isFetching}>Kiểm tra lại</button>}
                <button className="button primary" disabled={model.data?.status !== "READY"
                  || model.isFetching || start.isPending} onClick={() => start.mutate()}>
                  {start.isPending ? "Đang gửi…" : "Bắt đầu dịch"}
                </button>
              </div>
            </div>
          )}
          {doc.job_id && (
            <section className="panel status-panel" aria-label="Tiến độ dịch">
              {job.data ? <JobProgress job={job.data} connection={job.connection} />
                : <p role="status">{job.error ? errorLabel(job.error) : "Đang tải tiến độ…"}</p>}
              {issue && (
                <p className="error-text" role="alert">
                  {issue.page_number ? `Trang gốc ${issue.page_number} · ` : ""}{failureLabel(issue)}
                  {!!issue.page_number && (
                    <button className="button text-button" onClick={() =>
                      review.setState({ page: issue.page_number!, pane: "translation" })}>Xem trang</button>
                  )}
                </p>
              )}
            </section>
          )}
          <nav className="page-controls" aria-label="Chọn trang gốc">
            <button className="button icon-button" aria-label="Trang trước" disabled={number <= 1}
              onClick={() => review.setState({ page: number - 1 })}><ChevronLeft size={19} /></button>
            <span>Trang gốc <strong>{number}</strong> / {doc.page_count}</span>
            <button className="button icon-button" aria-label="Trang sau" disabled={number >= doc.page_count}
              onClick={() => review.setState({ page: number + 1 })}><ChevronRight size={19} /></button>
          </nav>
          <Tabs.Root value={pane} onValueChange={(value) => review.setState({ pane: value })}>
            <Tabs.List className="mobile-tabs" aria-label="Nội dung xem trước">
              <Tabs.Trigger value="source">PDF gốc</Tabs.Trigger>
              <Tabs.Trigger value="translation">Bản dịch</Tabs.Trigger>
            </Tabs.List>
            <div className="preview-grid">
              <Tabs.Content forceMount value="source" className="panel preview-card">
                <h2>PDF gốc</h2>
                <div className="source-page">
                  <PdfViewer url={`${apiBase}/documents/${id}/preview`} pageNumber={number} />
                </div>
              </Tabs.Content>
              <Tabs.Content forceMount value="translation" className="panel preview-card">
                <h2>Bản dịch tiếng Việt</h2>
                <TranslatedPage id={id} number={number} job={job.data} />
              </Tabs.Content>
            </div>
          </Tabs.Root>
        </>
      )}
    </main>
  );
}
