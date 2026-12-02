import { connection } from "next/server";
import { checkApiHealth } from "./api-health";

export default async function HomePage() {
  await connection();
  const healthy = await checkApiHealth();

  return (
    <main className="mx-auto max-w-2xl px-6 py-16">
      <h1 className="text-3xl font-semibold tracking-tight">DocuTranslate</h1>
      <p className="mt-2 text-slate-700">Dịch PDF tiếng Anh sang tiếng Việt trên máy tính.</p>
      <p role="status" className="mt-6 rounded-lg border border-slate-200 bg-white p-4">
        {healthy ? "API cục bộ đang hoạt động." : "Chưa kết nối được với API cục bộ."}
      </p>
    </main>
  );
}
