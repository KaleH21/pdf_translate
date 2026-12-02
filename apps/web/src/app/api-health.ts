type HealthResponse = { status: "ok" };
const loopbackHosts = new Set(["127.0.0.1", "localhost", "[::1]"]);

function isHealthy(payload: unknown): payload is HealthResponse {
  return typeof payload === "object" && payload !== null &&
    "status" in payload && payload.status === "ok";
}

export async function checkApiHealth(
  baseUrl = process.env.DOCUTRANSLATE_API_URL ?? "http://127.0.0.1:8000",
): Promise<boolean> {
  try {
    const healthUrl = new URL("/api/v1/health", baseUrl);
    if (healthUrl.protocol !== "http:" || !loopbackHosts.has(healthUrl.hostname)) {
      return false;
    }

    const response = await fetch(healthUrl, {
      cache: "no-store",
      redirect: "error",
      signal: AbortSignal.timeout(2000),
    });
    return response.ok && isHealthy(await response.json());
  } catch {
    return false;
  }
}
