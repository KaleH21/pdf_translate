"use client";

import { zodResolver } from "@hookform/resolvers/zod";
import * as Dialog from "@radix-ui/react-dialog";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { useState } from "react";
import { useForm } from "react-hook-form";
import { z } from "zod";
import { api, errorLabel, type Segment } from "./api";
import { Modal } from "./controls";

export const domains = {
  general: "Tổng quát",
  machine_learning: "Học máy",
  deep_learning: "Học sâu",
  software_engineering: "Kỹ nghệ phần mềm",
  computer_science: "Khoa học máy tính",
  mathematics: "Toán học",
  finance: "Tài chính",
  engineering: "Kỹ thuật",
  medical: "Y khoa",
  legal: "Pháp lý",
};

export type Domain = keyof typeof domains;
export type Glossary = {
  id: string; name: string; domain: Domain; version: number;
  terms: { source: string; target: string; mode: "translate" | "preserve" | "bilingual"; verified: boolean }[];
};
export type Profile = {
  domain: Domain | null; glossary_id: string | null; glossary_version: number;
  context_key: string | null; effective_terms: Glossary["terms"];
};
type Suggestion = {
  id: string; source: string; target: string; score: number;
  verified: boolean; exact: boolean; context_matches: boolean;
};

export const glossaryKey = ["glossaries"];

export function DomainOptions() {
  return Object.entries(domains).map(([key, label]) => (
    <option key={key} value={key}>{label}</option>
  ));
}

export const qualityLabels: Record<string, string> = {
  EMPTY_TRANSLATION: "Bản dịch trống",
  TERMINOLOGY_MISMATCH: "Thuật ngữ khác glossary",
  ADDED_QUANTITY: "Có thêm giá trị số",
  POSSIBLE_OMISSION: "Có thể thiếu nội dung",
  UNCHANGED_TEXT: "Đoạn văn vẫn giống bản gốc",
  PROTECTED_CONTENT_MISMATCH: "Nội dung kỹ thuật bị thay đổi",
  TRANSLATION_FAILED: "Mô hình không dịch được đoạn",
};

const editSchema = z.object({
  translated_text: z.string().trim().min(1, "Nhập nội dung bản dịch.").max(16000),
  verify: z.boolean(),
});

function Editor({ documentId, jobId, segment, close }: {
  documentId: string; jobId: string; segment: Segment; close: () => void;
}) {
  const client = useQueryClient();
  const [show, setShow] = useState(false);
  const path = `/documents/${documentId}/segments/${segment.id}`;
  const form = useForm({
    resolver: zodResolver(editSchema),
    defaultValues: { translated_text: segment.translated_text ?? "", verify: true },
  });
  const choices = useQuery({
    queryKey: ["suggestions", documentId, segment.id],
    queryFn: ({ signal }) => api<Suggestion[]>(`${path}/suggestions`, { signal }),
    enabled: show,
  });
  const patch = useMutation({
    mutationFn: (values: z.infer<typeof editSchema>) => api(path, {
      method: "PATCH", headers: { "Content-Type": "application/json" },
      body: JSON.stringify({ ...values, revision: segment.revision }),
    }),
    onSuccess: () => {
      void client.invalidateQueries({ queryKey: ["segments", documentId] });
      void client.invalidateQueries({ queryKey: ["job", jobId] });
      void client.invalidateQueries({ queryKey: ["export"] });
      close();
    },
  });
  return (
    <Modal title="Sửa bản dịch" description="Rà soát văn bản gốc trước khi lưu." pending={patch.isPending}>
      <form className="technical-form" onSubmit={form.handleSubmit((value) => patch.mutate(value))}>
        <p className="source-excerpt">{segment.source_text}</p>
        <label>Bản dịch <textarea rows={5} {...form.register("translated_text")} /></label>
        {form.formState.errors.translated_text && (
          <p role="alert" className="error-text">{form.formState.errors.translated_text.message}</p>
        )}
        <label className="check-label"><input type="checkbox" {...form.register("verify")} />
          Xác minh để dùng lại khi ngữ cảnh khớp
        </label>
        <button className="button" type="button" onClick={() => setShow(!show)}>
          {show ? "Ẩn gợi ý" : "Gợi ý từ bộ nhớ dịch"}
        </button>
        {show && <div className="memory-choices">
          {choices.isPending && <p role="status">Đang tìm gợi ý…</p>}
          {choices.error && <p role="alert" className="error-text">{errorLabel(choices.error)}</p>}
          {choices.data?.length === 0 && <p className="muted">Chưa có gợi ý phù hợp.</p>}
          {choices.data?.map((item) => (
            <div key={item.id} className="source-excerpt">
              <p className="muted">{item.exact ? "Khớp nguyên văn" : `Độ tương đồng ${item.score}/100`}
                {item.verified ? " · Đã xác minh" : " · Chưa xác minh"}
                {!item.context_matches && " · Khác cấu hình"}</p>
              <p>{item.source}</p><p>{item.target}</p>
              <button className="button" type="button"
                onClick={() => form.setValue("translated_text", item.target, { shouldValidate: true })}>
                Điền gợi ý
              </button>
            </div>
          ))}
        </div>}
        {patch.error && <p role="alert" className="error-text">{errorLabel(patch.error)}</p>}
        <footer className="modal-actions">
          <Dialog.Close className="button" disabled={patch.isPending}>Hủy</Dialog.Close>
          <button className="button primary" disabled={patch.isPending}>Lưu bản dịch</button>
        </footer>
      </form>
    </Modal>
  );
}

export function SegmentEditor({ documentId, jobId, segment, disabled }: {
  documentId: string; jobId: string; segment: Segment; disabled: boolean;
}) {
  const [open, setOpen] = useState(false);
  return (
    <Dialog.Root open={open} onOpenChange={setOpen}>
      <Dialog.Trigger className="button" disabled={disabled}>Sửa đoạn</Dialog.Trigger>
      {open && <Editor documentId={documentId} jobId={jobId} segment={segment} close={() => setOpen(false)} />}
    </Dialog.Root>
  );
}
