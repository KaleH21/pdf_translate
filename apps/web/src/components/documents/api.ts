export type Failure = {
  code: string;
  message?: string;
  page_number?: number | null;
  segment_id?: string | null;
};

export type JobStatus =
  | "QUEUED" | "ANALYZING" | "EXTRACTING" | "TRANSLATING"
  | "VALIDATING" | "COMPLETED" | "FAILED";

export type DocumentSummary = {
  id: string;
  display_name: string;
  page_count: number;
  created_at: string;
  job_id: string | null;
  job_status: JobStatus | null;
  export_id: string | null;
};

export type Job = {
  id: string;
  document_id: string;
  revision: number;
  status: JobStatus;
  total_pages: number | null;
  processed_pages: number;
  total_segments: number | null;
  resolved_segments: number;
  failure: Failure | null;
};

export type Model = {
  status: "READY" | "MISSING" | "INCOMPATIBLE";
  reason: string | null;
};

export type Page = {
  id: string; page_number: number; status: "TEXT" | "BLANK" | "UNSUPPORTED";
  method: "NATIVE" | "OCR" | "MIXED" | "BLANK" | "UNSUPPORTED" | null;
  confidence: number | null; warnings: string[]; columns: number | null; tables: number;
};
export type Segment = {
  id: string;
  kind: string;
  status: "PENDING" | "TRANSLATED" | "PRESERVED" | "FAILED";
  source_text: string;
  translated_text: string | null;
  failure: Failure | null;
  revision: number;
  origin: "MODEL" | "MEMORY" | "HUMAN" | null;
  issues: string[];
};

export type ExportFormat = "reflow" | "layout" | "bilingual";
export type ExportRecord = {
  id: string;
  status: "QUEUED" | "RUNNING" | "COMPLETED" | "FAILED";
  failure: Failure | null;
  format: ExportFormat;
  notes: { page_number: number; code: string }[];
};
export type Listing<T> = { items: T[]; next_cursor: string | null };

export const apiBase = "/api/local";

export class ApiError extends Error {
  constructor(readonly code: string, readonly details?: Record<string, unknown>) {
    super(code);
  }
}

export async function api<T>(path: string, options?: RequestInit): Promise<T> {
  const response = await fetch(`${apiBase}${path}`, { ...options, cache: "no-store" });
  if (!response.ok) {
    const data = await response.json().catch(() => undefined);
    throw new ApiError(data?.error?.code ?? "STORAGE_UNAVAILABLE", data?.error?.details);
  }
  if (response.status === 204) return undefined as T;
  return response.json() as Promise<T>;
}

export function cursorParam(cursor: string | null) {
  return cursor ? `&cursor=${encodeURIComponent(cursor)}` : "";
}

export const stageLabel: Record<JobStatus, string> = {
  QUEUED: "Đang chờ",
  ANALYZING: "Đang phân tích",
  EXTRACTING: "Đang trích xuất",
  TRANSLATING: "Đang dịch",
  VALIDATING: "Đang kiểm tra bản dịch",
  COMPLETED: "Dịch hoàn tất",
  FAILED: "Dịch thất bại",
};

const messages: Record<string, string> = {
  INVALID_PDF: "Không đọc được PDF này. Hãy chọn một bản PDF hợp lệ.",
  UNSUPPORTED_MEDIA_TYPE: "Tệp đã chọn không phải PDF.",
  PDF_ENCRYPTED: "PDF được mã hóa. Hãy chọn một bản không có mật khẩu.",
  UPLOAD_TOO_LARGE: "PDF vượt quá dung lượng cho phép.",
  ORIGIN_NOT_ALLOWED: "Yêu cầu bị từ chối vì nguồn truy cập không hợp lệ.",
  NOT_FOUND: "Không tìm thấy dữ liệu này.",
  MODEL_NOT_READY: "Hãy chuẩn bị mô hình OPUS-MT cục bộ rồi kiểm tra lại.",
  DOCUMENT_BUSY: "Bạn có thể xóa tài liệu khi quá trình xử lý kết thúc.",
  TRANSLATION_INCOMPLETE: "Có thể xuất PDF sau khi dịch hoàn tất.",
  EXPORT_NOT_READY: "PDF chưa sẵn sàng để tải xuống.",
  INVALID_REQUEST: "Vui lòng kiểm tra và thử lại.",
  STORAGE_UNAVAILABLE: "Không thể truy cập dữ liệu cục bộ. Vui lòng thử lại.",
  PROCESSING_LIMIT_EXCEEDED: "PDF vượt quá giới hạn xử lý đã cấu hình.",
  NO_TRANSLATABLE_TEXT: "PDF không có văn bản có thể dịch.",
  UNSUPPORTED_PAGE: "Có nội dung trên trang chưa được trích xuất đầy đủ.",
  EXTRACTION_FAILED: "Không thể trích xuất nội dung trang.",
  TRANSLATION_FAILED: "Mô hình không thể dịch đoạn văn này.",
  PROTECTED_CONTENT_MISMATCH: "Nội dung kỹ thuật thay đổi trong lúc dịch.",
  EXPORT_FAILED: "Không thể tạo PDF. Kiểm tra dung lượng lưu trữ rồi thử lại.",
  EXPORT_STALE: "Bản dịch đã thay đổi. Hãy tạo lại PDF.",
  INVALID_TRANSFER: "Kiểm tra định dạng, các cột và số bản ghi trong tệp.",
  EDIT_CONFLICT: "Đoạn này vừa được sửa. Hãy đóng hộp thoại và tải lại trang.",
  SEGMENT_NOT_EDITABLE: "Đoạn này chưa có bản dịch có thể sửa.",
  REQUEST_TOO_LARGE: "Yêu cầu vượt quá giới hạn kích thước.",
};

export function errorLabel(error: unknown) {
  if (error instanceof ApiError && error.code === "UPLOAD_TOO_LARGE") {
    const bytes = error.details?.max_bytes;
    if (typeof bytes === "number") return `PDF vượt quá giới hạn ${bytes / 1048576} MiB.`;
  }
  if (error instanceof ApiError) return messages[error.code] ?? messages.STORAGE_UNAVAILABLE;
  return messages.STORAGE_UNAVAILABLE;
}

export function failureLabel(failure: Failure) {
  return messages[failure.code] ?? messages.STORAGE_UNAVAILABLE;
}

export function isActive(status: JobStatus | undefined | null) {
  return !!status && status !== "COMPLETED" && status !== "FAILED";
}
