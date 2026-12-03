import type { Metadata } from "next";
import type { ReactNode } from "react";
import { AppHeader } from "../components/documents/controls";
import { DataProvider } from "../components/documents/provider";
import "./globals.css";

export const metadata: Metadata = {
  title: "DocuTranslate",
  description: "Công cụ dịch tài liệu PDF tiếng Anh sang tiếng Việt trên máy tính.",
};

export default function RootLayout({ children }: { children: ReactNode }) {
  return (
    <html lang="vi">
      <body className="antialiased">
        <AppHeader />
        <DataProvider>{children}</DataProvider>
      </body>
    </html>
  );
}
