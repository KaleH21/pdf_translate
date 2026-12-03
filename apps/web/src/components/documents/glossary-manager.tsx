"use client";

import { zodResolver } from "@hookform/resolvers/zod";
import * as AlertDialog from "@radix-ui/react-alert-dialog";
import { useMutation, useQuery, useQueryClient } from "@tanstack/react-query";
import { useState } from "react";
import { useFieldArray, useForm } from "react-hook-form";
import { z } from "zod";
import { api, apiBase, errorLabel } from "./api";
import { DomainOptions, domains, glossaryKey, type Domain, type Glossary } from "./technical";

const schema = z.object({
  name: z.string().trim().min(1).max(100),
  domain: z.custom<Domain>((value) => typeof value === "string" && Object.hasOwn(domains, value)),
  terms: z.array(z.object({
    source: z.string().trim().min(1).max(160),
    target: z.string().trim().max(320),
    mode: z.enum(["translate", "preserve", "bilingual"]),
    verified: z.boolean(),
  })).max(400),
});

const emptyTerm = { source: "", target: "", mode: "translate" as const, verified: false };
const blank = { name: "", domain: "general" as const, terms: [] };
type Format = "csv" | "json";

function json(method: string, data: unknown): RequestInit {
  return { method, headers: { "Content-Type": "application/json" }, body: JSON.stringify(data) };
}

function GlossaryForm({ record, done }: { record: Glossary | null; done: () => void }) {
  const form = useForm({ resolver: zodResolver(schema), defaultValues: record ?? blank });
  const rows = useFieldArray({ control: form.control, name: "terms" });
  const save = useMutation({
    mutationFn: (values: z.infer<typeof schema>) => api<Glossary>(
      record ? `/glossaries/${record.id}` : "/glossaries", json(record ? "PUT" : "POST", values),
    ),
    onSuccess: done,
  });
  return (
    <form className="panel technical-form technical-card"
      onSubmit={form.handleSubmit((values) => save.mutate(values))}>
      <h2>{record ? `Sửa ${record.name}` : "Tạo glossary"}</h2>
      <label>Tên glossary <input {...form.register("name")} /></label>
      <label>Chuyên ngành <select {...form.register("domain")}><DomainOptions /></select></label>
      {rows.fields.map((row, index) => (
        <fieldset className="term-editor" key={row.id}>
          <legend>Thuật ngữ {index + 1}</legend>
          <label>Tiếng Anh <input {...form.register(`terms.${index}.source`)} /></label>
          <label>Tiếng Việt <input {...form.register(`terms.${index}.target`)} /></label>
          <label>Cách hiển thị <select {...form.register(`terms.${index}.mode`)}>
            <option value="translate">Dịch sang tiếng Việt</option>
            <option value="preserve">Giữ tiếng Anh</option>
            <option value="bilingual">Tiếng Việt (tiếng Anh)</option>
          </select></label>
          <label className="check-label">
            <input type="checkbox" {...form.register(`terms.${index}.verified`)} /> Đã xác minh
          </label>
          <button className="button" type="button" onClick={() => rows.remove(index)}>Bỏ thuật ngữ</button>
        </fieldset>
      ))}
      <div className="header-actions">
        <button className="button" type="button" disabled={rows.fields.length === 400}
          onClick={() => rows.append(emptyTerm)}>Thêm thuật ngữ</button>
        <button className="button primary" disabled={save.isPending}>Lưu glossary</button>
      </div>
      {Object.keys(form.formState.errors).length > 0 &&
        <p role="alert" className="error-text">Kiểm tra tên và các thuật ngữ đã nhập.</p>}
      {save.error && <p role="alert" className="error-text">{errorLabel(save.error)}</p>}
    </form>
  );
}

function RemoveGlossary({ record, done }: { record: Glossary; done: () => void }) {
  const [open, setOpen] = useState(false);
  const deletion = useMutation({
    mutationFn: () => api(`/glossaries/${record.id}`, { method: "DELETE" }),
    onSuccess: () => { setOpen(false); done(); },
  });
  return <AlertDialog.Root open={open} onOpenChange={setOpen}>
    <AlertDialog.Trigger className="button">Xóa glossary</AlertDialog.Trigger>
    <AlertDialog.Portal>
      <AlertDialog.Overlay className="modal-overlay" />
      <AlertDialog.Content className="modal">
        <AlertDialog.Title className="modal-heading">Xóa {record.name}?</AlertDialog.Title>
        <AlertDialog.Description className="muted">
          Các bản dịch đã bắt đầu tiếp tục dùng phiên bản glossary đã lưu.
        </AlertDialog.Description>
        {deletion.error && <p role="alert" className="error-text">{errorLabel(deletion.error)}</p>}
        <footer className="modal-actions">
          <AlertDialog.Cancel disabled={deletion.isPending} className="button">Hủy</AlertDialog.Cancel>
          <AlertDialog.Action className="button danger" disabled={deletion.isPending}
            onClick={(event) => { event.preventDefault(); deletion.mutate(); }}>Xóa glossary</AlertDialog.Action>
        </footer>
      </AlertDialog.Content>
    </AlertDialog.Portal>
  </AlertDialog.Root>;
}

function ImportForm({ kind, done }: { kind: "glossaries" | "translation-memory"; done?: () => void }) {
  const [name, setName] = useState("");
  const [domain, setDomain] = useState<Domain>("general");
  const [file, setFile] = useState<File>();
  const importer = useMutation({
    mutationFn: async () => {
      if (!file || file.size > 1_000_000) throw new Error("IMPORT_SIZE");
      const format = file.name.toLowerCase().endsWith(".csv") ? "csv" : "json";
      const fields = kind === "glossaries" ? { name, domain } : {};
      return api(`/${kind}/import`, json("POST", { format, data: await file.text(), ...fields }));
    },
    onSuccess: done,
  });
  return <form className="technical-form" onSubmit={(event) => {
    event.preventDefault();
    importer.mutate();
  }}>
    {kind === "glossaries" && <>
      <label>Tên glossary nhập <input value={name} required maxLength={100}
        onChange={(event) => setName(event.target.value)} /></label>
      <label>Chuyên ngành glossary nhập <select value={domain}
        onChange={(event) => setDomain(event.target.value as Domain)}><DomainOptions /></select></label>
    </>}
    <label>Tệp CSV hoặc JSON <input type="file" accept=".csv,.json" required
      onChange={(event) => { setFile(event.target.files?.[0]); importer.reset(); }} /></label>
    <button className="button" disabled={importer.isPending}>Nhập tệp</button>
    {importer.isSuccess && <p role="status">Đã nhập tệp.</p>}
    {importer.error && <p role="alert" className="error-text">{
      importer.error.message === "IMPORT_SIZE" ? "Chọn tệp tối đa 1 MB." : errorLabel(importer.error)
    }</p>}
  </form>;
}

function MemoryTransfer() {
  const [domain, setDomain] = useState("");
  const [format, setFormat] = useState<Format>("json");
  const [offset, setOffset] = useState(0);
  const [next, setNext] = useState<number>();
  const transfer = useMutation({
    mutationFn: async (cursor: number) => {
      const query = new URLSearchParams({ format, offset: String(cursor) });
      if (domain) query.set("domain", domain);
      const response = await fetch(`${apiBase}/translation-memory/export?${query}`);
      if (!response.ok) throw new Error("EXPORT");
      const blob = await response.blob();
      const link = document.createElement("a");
      link.href = URL.createObjectURL(blob);
      link.download = `translation-memory-${cursor}.${format}`;
      link.click();
      window.setTimeout(() => URL.revokeObjectURL(link.href), 5000);
      return response.headers.get("x-next-offset");
    },
    onSuccess: (header, cursor) => { setOffset(cursor); setNext(header ? Number(header) : undefined); },
  });

  return <section className="panel technical-card technical-form">
    <h2>Bộ nhớ dịch</h2>
    <ImportForm kind="translation-memory" />
    <div className="technical-form">
      <label>Chuyên ngành xuất <select value={domain} onChange={(event) => {
        setDomain(event.target.value); setOffset(0); setNext(undefined);
      }}><option value="">Tất cả</option><DomainOptions /></select></label>
      <label>Định dạng <select value={format} onChange={(event) => {
        setFormat(event.target.value as Format); setOffset(0); setNext(undefined);
      }}><option value="json">JSON</option><option value="csv">CSV</option></select></label>
      <div className="header-actions">
        <button className="button" disabled={transfer.isPending} onClick={() => transfer.mutate(0)}>
          Xuất bộ nhớ
        </button>
        {next !== undefined && next > offset && <button className="button" disabled={transfer.isPending}
          onClick={() => transfer.mutate(next)}>Tải phần tiếp theo</button>}
      </div>
      {transfer.error && <p role="alert" className="error-text">{errorLabel(transfer.error)}</p>}
    </div>
  </section>;
}

export function GlossaryManager() {
  const client = useQueryClient();
  const list = useQuery({ queryKey: glossaryKey, queryFn: () => api<Glossary[]>("/glossaries") });
  const [selected, setSelected] = useState<Glossary | null>(null);
  const [generation, setGeneration] = useState(0);
  function refresh() {
    setSelected(null);
    setGeneration((value) => value + 1);
    void client.invalidateQueries({ queryKey: glossaryKey });
  }
  return <main className="shell workspace technical-form">
    <div className="page-heading"><h1>Thuật ngữ và bộ nhớ dịch</h1></div>
    <section className="panel technical-card technical-form">
      <h2>Glossary cá nhân</h2>
      {list.isPending && <p role="status">Đang tải glossary…</p>}
      {list.error && <p className="error-text" role="alert">{errorLabel(list.error)}</p>}
      {list.data?.length === 0 && <p>Chưa có glossary cá nhân.</p>}
      {list.data?.map((item) => <div key={item.id} className="terminology-row">
        <div><strong>{item.name}</strong><p className="muted">{domains[item.domain]} · Phiên bản {item.version}</p></div>
        <div className="header-actions">
          <button className="button" onClick={() => setSelected(item)}>Sửa glossary</button>
          <a className="button" href={`${apiBase}/glossaries/${item.id}/export?format=json`}>JSON</a>
          <a className="button" href={`${apiBase}/glossaries/${item.id}/export?format=csv`}>CSV</a>
          <RemoveGlossary record={item} done={refresh} />
        </div>
      </div>)}
      <button className="button" onClick={refresh}>Glossary mới</button>
    </section>
    <GlossaryForm key={`${selected?.id ?? "new"}-${generation}`} record={selected} done={refresh} />
    <section className="panel technical-card technical-form">
      <h2>Nhập glossary</h2><ImportForm kind="glossaries" done={refresh} />
    </section>
    <MemoryTransfer />
  </main>;
}
