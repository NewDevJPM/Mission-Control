// What GET /api/mission-control answers and Settings > Plan & billing > Mission Control draws (server/routes/mission-control.ts).
export type McOffline = { ok: false };
export type McNode = { id: string; healthy: boolean; busy: boolean; model: string | null };
export type McNodes = { ok: true; nodes: McNode[]; queue: number; running: number };
export type McSpend = { ok: true; usd: number; capUsd: number; calls: number };
export type McHardware = {
  ok: true; workerAlive: boolean; workers: number;
  counts: { running: number; queued: number; done: number; failed: number };
  budget: { ok: boolean; spentToday: number; limit: number; reason: string | null };
};
export type McEffortDay = { date: string; hours: number | null; cost: number | null };
export type McEffort = { ok: true; days: McEffortDay[] };
export interface MissionControlState { nodes: McNodes | McOffline; spend: McSpend | McOffline; hardware: McHardware | McOffline; effort: McEffort | McOffline }

