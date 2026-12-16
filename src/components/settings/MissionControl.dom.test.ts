// @vitest-environment happy-dom
import { act, createElement } from "react";
import { createRoot, type Root } from "react-dom/client";
import { afterEach, beforeEach, expect, it, vi } from "vitest";
import type { MissionControlState } from "../../../shared/mission-control";

const fixture = vi.hoisted(() => ({ answer: null as unknown, calls: [] as string[] }));
vi.mock("@/state/api", () => ({
  api: async (path: string) => {
    fixture.calls.push(path);
    if (fixture.answer instanceof Error) throw fixture.answer;
    return fixture.answer;
  },
}));
import { MissionControlTab } from "./MissionControl";

const ONLINE: MissionControlState = {
  nodes: { ok: true, queue: 3, running: 1, nodes: [{ id: "jpmr", healthy: true, busy: false, model: "qwen4-35b-a3b" }, { id: "jatenordan", healthy: false, busy: false, model: null }] },
  spend: { ok: true, usd: 125, capUsd: 500, calls: 1409 },
  hardware: { ok: true, workerAlive: true, workers: 2, counts: { running: 0, queued: 1, done: 1404, failed: 36 }, budget: { ok: true, spentToday: 600, limit: 3000, reason: null } },
  effort: { ok: true, days: Array.from({ length: 14 }, (_, index) => ({ date: `2026-12-${String(3 + index).padStart(2, "0")}`, hours: index === 5 ? null : index, cost: index * 100 })) },
};

let container: HTMLDivElement, root: Root;
beforeEach(() => {
  vi.stubGlobal("IS_REACT_ACT_ENVIRONMENT", true);
  vi.useFakeTimers();
  fixture.calls = [];
  container = document.createElement("div"); document.body.append(container); root = createRoot(container);
});
afterEach(async () => { await act(async () => root.unmount()); container.remove(); vi.useRealTimers(); vi.unstubAllGlobals(); });

const flush = async () => { await act(async () => { await Promise.resolve(); await Promise.resolve(); }); };

it("draws all four sections from one answer, with thin bars for spend and budget", async () => {
  fixture.answer = ONLINE;
  await act(async () => root.render(createElement(MissionControlTab)));
  await flush();
  expect(container.querySelector("[data-mission-node=jpmr]")?.textContent).toContain("Idle");
  expect(container.querySelector("[data-mission-node=jatenordan]")?.textContent).toContain("Down");
  expect(container.querySelector("[data-mission-queue]")?.textContent).toContain("3 waiting · 1 running");
  const spend = container.querySelector<HTMLElement>("[data-mission-meter=spend] [role=progressbar]")!;
  expect(spend.getAttribute("aria-valuenow")).toBe("25");
  expect(container.querySelector("[data-mission-meter=spend]")?.textContent).toContain("of");
  expect(container.querySelector("[data-mission-meter=budget] [role=progressbar]")?.getAttribute("aria-valuenow")).toBe("20");
  expect(container.querySelector("[data-mission-jobs]")?.textContent).toContain("1,404 done");
  expect(container.querySelectorAll("[data-effort-day]")).toHaveLength(14);
  expect(container.querySelector("[data-mission-offline]")).toBeNull();
});

it("shows an offline row for an endpoint that did not answer and leaves the others", async () => {
  fixture.answer = { ...ONLINE, nodes: { ok: false }, spend: { ok: false } };
  await act(async () => root.render(createElement(MissionControlTab)));
  await flush();
  expect(container.querySelectorAll("[data-mission-offline]")).toHaveLength(2);
  expect(container.querySelector("[data-mission-offline]")?.textContent).toContain("Offline");
  expect(container.querySelector("[data-mission-jobs]")).not.toBeNull();
});

it("shows every section offline, with no old numbers, when the server cannot be asked", async () => {
  fixture.answer = ONLINE;
  await act(async () => root.render(createElement(MissionControlTab)));
  await flush();
  fixture.answer = new Error("down");
  await act(async () => { await vi.advanceTimersByTimeAsync(5000); });
  await flush();
  expect(container.querySelectorAll("[data-mission-offline]")).toHaveLength(4);
  expect(container.querySelector("[data-mission-node]")).toBeNull();
  expect(container.querySelector("[data-effort-day]")).toBeNull();
});

it("asks again every 5 seconds and stops when it is closed", async () => {
  fixture.answer = ONLINE;
  await act(async () => root.render(createElement(MissionControlTab)));
  await flush();
  expect(fixture.calls).toEqual(["/api/mission-control"]);
  await act(async () => { await vi.advanceTimersByTimeAsync(4900); });
  expect(fixture.calls).toHaveLength(1);
  await act(async () => { await vi.advanceTimersByTimeAsync(200); });
  expect(fixture.calls).toHaveLength(2);
  await act(async () => root.unmount());
  await act(async () => { await vi.advanceTimersByTimeAsync(20_000); });
  expect(fixture.calls).toHaveLength(2);
  root = createRoot(container);
});
