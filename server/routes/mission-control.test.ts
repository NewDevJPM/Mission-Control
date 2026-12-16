import type { IncomingMessage, ServerResponse } from "node:http";
import { describe, expect, it, vi } from "vitest";

import type { RequestAuth } from "../request-auth.ts";
import { createMissionControl, effortDates, EFFORT_DAY_URL, NODES_URL, ORQ_URL, shapeHardware, shapeNodes, shapeSpend } from "./mission-control.ts";
import { PASS, type RouteContext } from "./pass.ts";

const STATUS = {
  queue: 2, running: [{ id: "job-1", title: "a job", token: "sk-secret-job" }],
  nodes: {
    jpmr: { healthy: true, busy: false, model: "qwen4-35b-a3b", base: "http://127.0.0.1:8080/v1", api_key: "sk-secret-node" },
    openrouter: { healthy: true, busy: true },
    lost: { healthy: false },
    junk: "not a node",
  },
  spend: { openrouter_usd: 10.5, cap_usd: 500, calls: 1409, key: "sk-secret-spend" },
};
const ORQ = {
  ok: true, counts: { running: 1, queued: 2, done: 1404, failed: 36 }, worker: { alive: true, workers: 2, pid: 35128 },
  budget: { ok: false, spent_today: 51.88, limit: 3000, reason: "budget file stale or missing (fail closed)" }, done: [{ id: "x" }],
};

const reply = (body: unknown, ok = true) => Promise.resolve({ ok, json: async () => body });
const owner: RequestAuth = { kind: "loopback", scopes: ["admin", "client"] };

function fetcher(overrides: Record<string, () => Promise<{ ok: boolean; json: () => Promise<unknown> }>> = {}) {
  return vi.fn(async (url: string) => {
    const key = Object.keys(overrides).find((prefix) => url.startsWith(prefix));
    if (key) return overrides[key]!();
    if (url === NODES_URL) return reply(STATUS);
    if (url === ORQ_URL) return reply(ORQ);
    if (url.startsWith(EFFORT_DAY_URL)) return reply({ ok: true, current: { hours: 2.5, cost: 250 } });
    throw new Error(`unexpected ${url}`);
  });
}

describe("Mission Control's server read", () => {
  it("copies only numbers, flags and short names, never a URL, token or key", async () => {
    const mission = createMissionControl({ fetch: fetcher(), now: () => new Date(2026, 11, 16, 16, 0) });
    const state = await mission.state();
    expect(state.nodes).toEqual({
      ok: true, queue: 2, running: 1,
      nodes: [
        { id: "jpmr", healthy: true, busy: false, model: "qwen4-35b-a3b" },
        { id: "openrouter", healthy: true, busy: true, model: null },
        { id: "lost", healthy: false, busy: false, model: null },
      ],
    });
    expect(state.spend).toEqual({ ok: true, usd: 10.5, capUsd: 500, calls: 1409 });
    expect(state.hardware).toEqual({
      ok: true, workerAlive: true, workers: 2, counts: { running: 1, queued: 2, done: 1404, failed: 36 },
      budget: { ok: false, spentToday: 51.88, limit: 3000, reason: "budget file stale or missing (fail closed)" },
    });
    const sent = JSON.stringify(state);
    for (const leak of ["sk-secret", "127.0.0.1", "pid", "token", "api_key"]) expect(sent).not.toContain(leak);
  });

  it("reads fourteen daily summaries ending today, oldest first", async () => {
    const get = fetcher();
    const mission = createMissionControl({ fetch: get, now: () => new Date(2026, 11, 16, 16, 0) });
    const { effort } = await mission.state();
    if (!effort.ok) throw new Error("effort should be online");
    expect(effort.days).toHaveLength(14);
    expect(effort.days[0]).toEqual({ date: "2026-12-03", hours: 2.5, cost: 250 });
    expect(effort.days[13]!.date).toBe("2026-12-16");
    expect(get.mock.calls.filter(([url]) => url.startsWith(EFFORT_DAY_URL))).toHaveLength(14);
    expect(effortDates("2026-03-02", 3)).toEqual(["2026-02-28", "2026-03-01", "2026-03-02"]);
  });

  it("marks only the endpoint that did not answer as offline", async () => {
    const down = () => Promise.reject(new Error("ECONNREFUSED"));
    const mission = createMissionControl({ fetch: fetcher({ [NODES_URL]: down, [EFFORT_DAY_URL]: () => reply({}, false) }), now: () => new Date(2026, 11, 16) });
    const state = await mission.state();
    expect(state.nodes).toEqual({ ok: false });
    expect(state.spend).toEqual({ ok: false });
    expect(state.effort).toEqual({ ok: false });
    expect(state.hardware).toMatchObject({ ok: true });
  });

  it("keeps a day the dashboard skipped as a gap while the rest show", async () => {
    let calls = 0;
    const flaky = () => (++calls === 3 ? Promise.reject(new Error("timeout")) : reply({ ok: true, current: { hours: 1, cost: 10 } }));
    const mission = createMissionControl({ fetch: fetcher({ [EFFORT_DAY_URL]: flaky }), now: () => new Date(2026, 11, 16) });
    const { effort } = await mission.state();
    if (!effort.ok) throw new Error("effort should be online");
    expect(effort.days.filter((day) => day.hours === null)).toHaveLength(1);
  });

  it("shares one read between asks that arrive close together, and reads again after the window", async () => {
    let at = 0;
    const get = fetcher();
    const mission = createMissionControl({ fetch: get, now: () => new Date(at), ttl: { nodes: 2000, hardware: 4000, effort: 60_000 } });
    await Promise.all([mission.state(), mission.state()]);
    const status = () => get.mock.calls.filter(([url]) => url === NODES_URL).length;
    expect(status()).toBe(1);
    at = 3000;
    await mission.state();
    expect(status()).toBe(2);
    expect(get.mock.calls.filter(([url]) => url === ORQ_URL)).toHaveLength(1);
  });

  it("refuses shapes it does not know instead of guessing", () => {
    expect(shapeNodes(null)).toEqual({ ok: false });
    expect(shapeNodes({ nodes: [] })).toEqual({ ok: false });
    expect(shapeSpend({ spend: { openrouter_usd: "10" } })).toEqual({ ok: false });
    expect(shapeHardware({ ok: false })).toEqual({ ok: false });
  });
});

describe("GET /api/mission-control", () => {
  const ask = async (auth: RequestAuth, method = "GET", path = "/api/mission-control") => {
    const mission = createMissionControl({ fetch: fetcher(), now: () => new Date(2026, 11, 16) });
    let answer: { status: number; body: unknown } | null = null;
    const ctx = {
      req: {} as IncomingMessage, res: { headersSent: false, writableEnded: false, setHeader: () => {} } as unknown as ServerResponse, url: new URL(path, "http://127.0.0.1"),
      path, method, auth, readBody: async () => ({}), json: (_res: unknown, status: number, body: unknown) => { answer = { status, body }; },
    } as unknown as RouteContext;
    const out = await mission.routes(ctx);
    return { out, answer: answer as { status: number; body: unknown } | null };
  };

  it("answers the owner, and only the owner or an admin", async () => {
    expect((await ask(owner)).answer?.status).toBe(200);
    expect((await ask({ kind: "loopback", scopes: ["client"], trust: "service" })).answer?.status).toBe(403);
    expect((await ask(owner, "POST")).answer?.status).toBe(405);
    expect((await ask(owner, "GET", "/api/other")).out).toBe(PASS);
  });
});
