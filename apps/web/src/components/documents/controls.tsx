"use client";

import * as Dialog from "@radix-ui/react-dialog";
import { FileText, X } from "lucide-react";
import Link from "next/link";
import type { ReactNode } from "react";
import { stageLabel, type JobStatus } from "./api";

export function AppHeader() {
  return (
    <header className="topbar">
      <div className="shell">
        <Link href="/" className="brand">
          <span className="brand-icon"><FileText size={19} aria-hidden /></span>
          DocuTranslate
        </Link>
        <nav className="technical-nav" aria-label="Thiết lập dịch">
          <Link href="/terminology">Thuật ngữ và bộ nhớ dịch</Link>
        </nav>
      </div>
    </header>
  );
}

export function Modal({
  title, description, children, pending,
}: {
  title: string; description: string; children: ReactNode; pending: boolean;
}) {
  return (
    <Dialog.Portal>
      <Dialog.Overlay className="modal-overlay" />
      <Dialog.Content
        className="modal"
        onEscapeKeyDown={(event) => { if (pending) event.preventDefault(); }}
        onPointerDownOutside={(event) => { if (pending) event.preventDefault(); }}
      >
        <div className="modal-heading">
          <Dialog.Title>{title}</Dialog.Title>
          <Dialog.Close className="button icon-button" aria-label="Đóng" disabled={pending}>
            <X size={18} />
          </Dialog.Close>
        </div>
        <Dialog.Description className="muted">{description}</Dialog.Description>
        {children}
      </Dialog.Content>
    </Dialog.Portal>
  );
}

export function StatusBadge({ status }: { status: JobStatus | null }) {
  const tone = status === "FAILED" ? "bad" : status === "COMPLETED" ? "good"
    : status ? "active" : "neutral";
  return <span className={`status-badge ${tone}`}>{status ? stageLabel[status] : "Chưa dịch"}</span>;
}
