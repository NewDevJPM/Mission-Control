// GET /api/mission-control: what Settings > Plan & billing > Mission Control shows, read from the node dispatcher and the
// Mission Control dashboard on this computer's loopback. The window cannot read those itself (the dispatcher refuses any
// request that carries an Origin), so this server asks them and answers with a fixed shape: only numbers, booleans and
// short names are copied across, never a URL, token or key, whatever the source sent.
import { ownerOrAdmin } from "../request-auth.ts";
import type { McEffort, McEffortDay, McHardware, McNode, McNodes, McOffline, McSpend, MissionControlState } from "../../shared/mission-control.ts";
import { PASS, type RouteContext } from "./pass.ts";

export const MISSION_CONTROL_PATH = "/api/mission-control";
export const NODES_URL = "http://127.0.0.1:8795/status";
export const ORQ_URL = "http://127.0.0.1:8773/api/orq";
/** The dashboard has no daily list; one day's summary is its smallest unit, so the chart reads fourteen of them. */
export const EFFORT_DAY_URL = "http://127.0.0.1:8773/api/effort/summary";
export const EFFORT_DAYS = 14;

const OFFLINE: McOffline = { ok: false };
const isRecord = (value: unknown): value is Record<string, unknown> => typeof value === "object" && value !== null && !Array.isArray(value);
const num = (value: unknown): number | null => (typeof value === "number" && Number.isFinite(value) ? value : null);
const text = (value: unknown, max = 80): string | null => (typeof value === "string" && value.trim() ? value.trim().slice(0, max) : null);

export function shapeNodes(body: unknown): McNodes | McOffline {
  if (!isRecord(body) || !isRecord(body.nodes)) return OFFLINE;
  const nodes: McNode[] = Object.entries(body.nodes).filter(([, node]) => isRecord(node)).slice(0, 24).map(([id, raw]) => {
    const node = raw as Record<string, unknown>;
    return { id: id.slice(0, 48), healthy: node.healthy === true, busy: node.busy === true, model: text(node.model) };
  });
  return { ok: true, nodes, queue: num(body.queue) ?? 0, running: Array.isArray(body.running) ? body.running.length : 0 };
}

export function shapeSpend(body: unknown): McSpend | McOffline {
  if (!isRecord(body) || !isRecord(body.spend)) return OFFLINE;
  const usd = num(body.spend.openrouter_usd), capUsd = num(body.spend.cap_usd);
  if (usd === null || capUsd === null) return OFFLINE;
  return { ok: true, usd, capUsd, calls: num(body.spend.calls) ?? 0 };
}

export function shapeHardware(body: unknown): McHardware | McOffline {
  if (!isRecord(body) || body.ok === false || !isRecord(body.counts)) return OFFLINE;
  const worker = isRecord(body.worker) ? body.worker : {}, budget = isRecord(body.budget) ? body.budget : {};
  const counts = body.counts;
  return {
    ok: true, workerAlive: worker.alive === true, workers: num(worker.workers) ?? 0,
    counts: { running: num(counts.running) ?? 0, queued: num(counts.queued) ?? 0, done: num(counts.done) ?? 0, failed: num(counts.failed) ?? 0 },
    budget: { ok: budget.ok === true, spentToday: num(budget.spent_today) ?? 0, limit: num(budget.limit) ?? 0, reason: text(budget.reason, 120) },
  };
}

/** One day's summary, or null when the dashboard did not answer for that day. */
export function shapeEffortDay(date: string, body: unknown): McEffortDay | null {
  if (!isRecord(body) || body.ok === false || !isRecord(body.current)) return null;
  return { date, hours: num(body.current.hours) ?? 0, cost: num(body.current.cost) ?? 0 };
}

/** The last `EFFORT_DAYS` calendar days ending on `today` (YYYY-MM-DD), oldest first. */
export function effortDates(today: string, days = EFFORT_DAYS): string[] {
  const end = new Date(`${today}T12:00:00Z`);
  return Array.from({ length: days }, (_, index) => {
    const day = new Date(end.getTime() - (days - 1 - index) * 86_400_000);
    return day.toISOString().slice(0, 10);
  });
}

const localDate = (now: Date) => `${now.getFullYear()}-${String(now.getMonth() + 1).padStart(2, "0")}-${String(now.getDate()).padStart(2, "0")}`;

export interface MissionControlDeps {
  fetch?: (url: string, init: { signal: AbortSignal }) => Promise<{ ok: boolean; json: () => Promise<unknown> }>;
  now?: () => Date;
  /** how long a read is reused, by source (the window asks every 5 seconds; the dashboard is slow and its effort is daily) */
  ttl?: { nodes: number; hardware: number; effort: number };
}

export function createMissionControl(deps: MissionControlDeps = {}) {
  const get = deps.fetch ?? ((url, init) => fetch(url, { signal: init.signal, headers: { accept: "application/json" } }));
  const now = deps.now ?? (() => new Date());
  const ttl = deps.ttl ?? { nodes: 2000, hardware: 4000, effort: 60_000 };
  const cache = new Map<string, { at: number; value: Promise<unknown> }>();
  /** Concurrent and repeated asks inside `ms` share one read, so several windows never multiply load on a local service. */
  const shared = <T>(key: string, ms: number, read: () => Promise<T>): Promise<T> => {
    const hit = cache.get(key);
    if (hit && now().getTime() - hit.at < ms) return hit.value as Promise<T>;
    const value = read();
    cache.set(key, { at: now().getTime(), value });
    return value;
  };
  const read = async (url: string, ms: number): Promise<unknown | null> => {
    try {
      const res = await get(url, { signal: AbortSignal.timeout(ms) });
      return res.ok ? await res.json() : null;
    } catch { return null; }
  };

  const nodes = () => shared("nodes", ttl.nodes, async () => {
    const body = await read(NODES_URL, 4000);
    return { nodes: shapeNodes(body), spend: shapeSpend(body) };
  });
  const hardware = () => shared("hardware", ttl.hardware, async () => shapeHardware(await read(ORQ_URL, 10_000)));
  const effort = () => shared("effort", ttl.effort, async (): Promise<McEffort | McOffline> => {
    const dates = effortDates(localDate(now()));
    const days = await Promise.all(dates.map(async (date) => shapeEffortDay(date, await read(`${EFFORT_DAY_URL}?tf=day&date=${date}`, 10_000))));
    if (days.every((day) => day === null)) return OFFLINE;
    return { ok: true, days: days.map((day, index) => day ?? { date: dates[index]!, hours: null, cost: null }) };
  });

  async function state(): Promise<MissionControlState> {
    const [first, hardwareState, effortState] = await Promise.all([nodes(), hardware(), effort()]);
    return { nodes: first.nodes, spend: first.spend, hardware: hardwareState, effort: effortState };
  }

  async function routes({ res, auth, path, method, json }: RouteContext): Promise<typeof PASS | void> {
    if (path !== MISSION_CONTROL_PATH) return PASS;
    if (method !== "GET") return json(res, 405, { error: "GET only" });
    if (!ownerOrAdmin(auth)) return json(res, 403, { error: "Only the owner or an admin sees Mission Control." });
    res.setHeader("cache-control", "no-store");
    return json(res, 200, await state());
  }
  return { state, routes };
}

const missionControl = createMissionControl();
// A function declaration, not a const: table.ts lists it, and a declaration is ready even when this module is the one
// imported first.
export function missionControlRoutes(ctx: RouteContext): Promise<typeof PASS | void> { return missionControl.routes(ctx); }

