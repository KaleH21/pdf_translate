import { afterEach, describe, expect, it, vi } from "vitest";
import { checkApiHealth } from "./api-health";

afterEach(() => vi.unstubAllGlobals());

describe("checkApiHealth", () => {
  const baseUrl = "http://127.0.0.1:8100";

  it("checks the versioned endpoint and recognizes the health response", async () => {
    const fetchMock = vi.fn().mockResolvedValue(Response.json({ status: "ok" }));
    vi.stubGlobal("fetch", fetchMock);

    await expect(checkApiHealth(baseUrl)).resolves.toBe(true);
    expect(fetchMock).toHaveBeenCalledWith(new URL("/api/v1/health", baseUrl),
      expect.objectContaining({ cache: "no-store", redirect: "error" }));
  });

  it.each([
    { status: 503, payload: { status: "ok" } },
    { status: 200, payload: { status: "unexpected" } },
  ])("treats an unexpected response with HTTP $status as unavailable", async ({ status, payload }) => {
    vi.stubGlobal("fetch", vi.fn().mockResolvedValue(Response.json(payload, { status })));

    await expect(checkApiHealth(baseUrl)).resolves.toBe(false);
  });

  it("handles a connection failure", async () => {
    vi.stubGlobal("fetch", vi.fn().mockRejectedValue(new TypeError("Connection refused")));

    await expect(checkApiHealth(baseUrl)).resolves.toBe(false);
  });

  it("keeps health requests on loopback", async () => {
    const fetchMock = vi.fn();
    vi.stubGlobal("fetch", fetchMock);

    await expect(checkApiHealth("https://example.com")).resolves.toBe(false);
    expect(fetchMock).not.toHaveBeenCalled();
  });
});
