import { useEffect, useRef, useState, type ReactNode } from "react";
import type { McEffort, McHardware, McNodes, McSpend, MissionControlState } from "../../../shared/mission-control";
import { cn } from "@/lib/cn";
import { activeLocale, t } from "@/lib/i18n";
import { meterBand } from "@/lib/usage-meter";
import { formatCost } from "@/lib/usage-trace";
import { api } from "@/state/api";
import { SettingRow, SettingsEmptyRow, SettingsGroup, SettingsRows, StatusDot } from "../SettingsPrimitives";

export const MISSION_CONTROL_POLL_MS = 5000;

/** The server's last answer (null before the first), re-asked every 5 seconds while this is on screen. A failed ask leaves
 * every section offline rather than showing numbers from before it. */
export function useMissionControl(pollMs = MISSION_CONTROL_POLL_MS): { state: MissionControlState | null; failed: boolean } {
  const [state, setState] = useState<MissionControlState | null>(null), [failed, setFailed] = useState(false);
  const reading = useRef(false);
  useEffect(() => {
    let alive = true;
    const read = () => {
      if (reading.current) return;
      reading.current = true;
      void api<MissionControlState>("/api/mission-control", { background: true, timeoutMs: 20_000 })
        .then((next) => { if (alive) { setState(next); setFailed(false); } })
        .catch(() => { if (alive) setFailed(true); })
        .finally(() => { reading.current = false; });
    };
    read();
    const timer = setInterval(read, pollMs);
    return () => { alive = false; clearInterval(timer); };
  }, [pollMs]);
  return { state, failed };
}

const percentOf = (used: number, cap: number) => (cap > 0 && used > 0 ? Math.min(100, Math.max(1, Math.floor((used / cap) * 100))) : 0);
const count = (value: number) => new Intl.NumberFormat(activeLocale()).format(value);
const hoursText = (value: number) => new Intl.NumberFormat(activeLocale(), { maximumFractionDigits: 1 }).format(value);
const dayText = (date: string) => new Intl.DateTimeFormat(activeLocale(), { month: "short", day: "numeric", timeZone: "UTC" }).format(new Date(`${date}T12:00:00Z`));

/** The ThisWeek row's thin bar: ink on an ink 8% track, warning or danger only near or at the limit. */
function ThinBar({ percent, label, text }: { percent: number; label: string; text: string }) {
  const band = meterBand(percent);
  return (
    <div role="progressbar" aria-label={label} aria-valuemin={0} aria-valuemax={100} aria-valuenow={percent} aria-valuetext={text}
      className="h-1.5 w-full overflow-hidden rounded-full bg-ink/[0.08]">
      <div className={cn("h-full rounded-full", band === "ok" ? "bg-ink" : band === "near" ? "bg-warning" : "bg-danger")} style={{ width: `${percent}%` }} />
    </div>
  );
}

/** One label-and-value row with a thin bar under it, as This week draws its allowances. */
function MeterLine({ id, label, value, percent, valueText }: { id: string; label: string; value: ReactNode; percent: number; valueText: string }) {
  return (
    <div data-mission-meter={id} className="flex flex-col gap-2 px-4 py-3">
      <div className="flex items-baseline justify-between gap-6">
        <span className="text-[14px] leading-5 text-ink">{label}</span>
        <span className="shrink-0 text-[13px] leading-5 tabular-nums text-ink-secondary">{value}</span>
      </div>
      <ThinBar percent={percent} label={label} text={valueText} />
    </div>
  );
}

/** The row an endpoint that did not answer leaves in its section. */
function OfflineRow({ source }: { source: string }) {
  return (
    <div data-mission-offline={source}>
      <SettingRow title={source} subtitle={t("settings.missionControl.offlineNote")}>
        <span className="text-[13px] leading-5 text-ink-secondary"><StatusDot tone="warning" />{t("settings.missionControl.offline")}</span>
      </SettingRow>
    </div>
  );
}

const NODE_NAME: Record<string, string> = { openrouter: "OpenRouter" };

function NodeSection({ nodes }: { nodes: McNodes | { ok: false } | null }) {
  const label = t("settings.missionControl.nodes");
  return (
    <SettingsGroup label={label} block="mission-nodes">
      <SettingsRows>
        {nodes === null ? <SettingsEmptyRow>{t("settings.missionControl.loading")}</SettingsEmptyRow>
          : !nodes.ok ? <OfflineRow source={label} />
          : <>
            {nodes.nodes.length === 0 && <SettingsEmptyRow>{t("settings.missionControl.nodesEmpty")}</SettingsEmptyRow>}
            {nodes.nodes.map((node) => (
              <div key={node.id} data-mission-node={node.id}>
                <SettingRow title={NODE_NAME[node.id] ?? node.id} subtitle={node.model ?? undefined}>
                  <span className="text-[13px] leading-5 text-ink-secondary">
                    <StatusDot tone={node.healthy ? "success" : "warning"} />
                    {t(node.healthy ? (node.busy ? "settings.missionControl.busy" : "settings.missionControl.idle") : "settings.missionControl.down")}
                  </span>
                </SettingRow>
              </div>
            ))}
            <div data-mission-queue="">
              <SettingRow title={t("settings.missionControl.queue")}>
                <span className="text-[13px] leading-5 tabular-nums text-ink-secondary">{t("settings.missionControl.queueValue", { waiting: count(nodes.queue), running: count(nodes.running) })}</span>
              </SettingRow>
            </div>
          </>}
      </SettingsRows>
    </SettingsGroup>
  );
}

function SpendSection({ spend }: { spend: McSpend | { ok: false } | null }) {
  const label = t("settings.missionControl.spend");
  return (
    <SettingsGroup label={label} block="mission-spend" footnote={spend?.ok ? t("settings.missionControl.spendCalls", { count: count(spend.calls) }) : undefined}>
      <SettingsRows>
        {spend === null ? <SettingsEmptyRow>{t("settings.missionControl.loading")}</SettingsEmptyRow>
          : !spend.ok ? <OfflineRow source={label} />
          : (() => {
            const percent = percentOf(spend.usd, spend.capUsd);
            const value = t("settings.missionControl.spendValue", { used: formatCost(spend.usd), cap: formatCost(spend.capUsd), percent: String(percent) });
            return <MeterLine id="spend" label={label} value={value} percent={percent} valueText={value} />;
          })()}
      </SettingsRows>
    </SettingsGroup>
  );
}

function HardwareSection({ hardware }: { hardware: McHardware | { ok: false } | null }) {
  const label = t("settings.missionControl.hardware");
  return (
    <SettingsGroup label={label} block="mission-hardware">
      <SettingsRows>
        {hardware === null ? <SettingsEmptyRow>{t("settings.missionControl.loading")}</SettingsEmptyRow>
          : !hardware.ok ? <OfflineRow source={label} />
          : <>
            <div data-mission-worker="">
              <SettingRow title={t("settings.missionControl.worker")} subtitle={hardware.workerAlive ? t("settings.missionControl.workers", { count: count(hardware.workers) }) : undefined}>
                <span className="text-[13px] leading-5 text-ink-secondary"><StatusDot tone={hardware.workerAlive ? "success" : "warning"} />{t(hardware.workerAlive ? "settings.missionControl.running" : "settings.missionControl.stopped")}</span>
              </SettingRow>
            </div>
            <div data-mission-jobs="">
              <SettingRow title={t("settings.missionControl.jobs")}>
                <span className="text-[13px] leading-5 tabular-nums text-ink-secondary">{t("settings.missionControl.jobsValue", {
                  running: count(hardware.counts.running), queued: count(hardware.counts.queued), done: count(hardware.counts.done), failed: count(hardware.counts.failed),
                })}</span>
              </SettingRow>
            </div>
            {(() => {
              const percent = percentOf(hardware.budget.spentToday, hardware.budget.limit);
              const value = t("settings.missionControl.budgetValue", { used: formatCost(hardware.budget.spentToday), cap: formatCost(hardware.budget.limit) });
              return <>
                <MeterLine id="budget" label={t("settings.missionControl.budget")} value={value} percent={percent} valueText={value} />
                {!hardware.budget.ok && hardware.budget.reason && <p role="status" className="px-4 pb-3 text-[12px] leading-4 text-ink-secondary">{hardware.budget.reason}</p>}
              </>;
            })()}
          </>}
      </SettingsRows>
    </SettingsGroup>
  );
}

/** Fourteen thin ink columns on the card, one per day, as tall as that day's hours; the day's numbers are in each title. */
function EffortSection({ effort }: { effort: McEffort | { ok: false } | null }) {
  const label = t("settings.missionControl.effort");
  const days = effort?.ok ? effort.days : [];
  const max = Math.max(0, ...days.map((day) => day.hours ?? 0));
  const total = days.reduce((sum, day) => sum + (day.hours ?? 0), 0);
  return (
    <SettingsGroup label={label} block="mission-effort" footnote={effort?.ok ? t("settings.missionControl.effortTotal", { hours: hoursText(total) }) : undefined}>
      <SettingsRows>
        {effort === null ? <SettingsEmptyRow>{t("settings.missionControl.loading")}</SettingsEmptyRow>
          : !effort.ok ? <OfflineRow source={label} />
          : (
            <div data-mission-effort="" role="img" aria-label={t("settings.missionControl.effortAria", { hours: hoursText(total), days: String(days.length) })} className="flex flex-col gap-2 px-4 py-3">
              <div className="flex h-24 items-end gap-1">
                {days.map((day) => (
                  <div key={day.date} data-effort-day={day.date} className="flex h-full min-w-0 flex-1 items-end rounded-sm bg-ink/[0.04]"
                    title={day.hours === null ? `${dayText(day.date)} · ${t("settings.missionControl.offline")}` : `${dayText(day.date)} · ${t("settings.missionControl.hoursValue", { hours: hoursText(day.hours) })} · ${formatCost(day.cost)}`}>
                    {day.hours !== null && day.hours > 0 && <div className="w-full rounded-sm bg-ink" style={{ height: `${Math.max(2, (day.hours / max) * 100)}%` }} />}
                  </div>
                ))}
              </div>
              <div className="flex justify-between text-[12px] leading-4 tabular-nums text-ink-secondary">
                <span>{dayText(days[0]!.date)}</span>
                <span>{dayText(days[days.length - 1]!.date)}</span>
              </div>
            </div>
          )}
      </SettingsRows>
    </SettingsGroup>
  );
}

/** Plan & billing's Mission Control tab: the node view of this person's local work, four sections, refreshed every 5 seconds. */
export function MissionControlTab({ pollMs }: { pollMs?: number }) {
  const { state, failed } = useMissionControl(pollMs);
  const offline = { ok: false } as const;
  // Never numbers from before a failed ask: an unreachable server leaves every section offline.
  const view = failed ? { nodes: offline, spend: offline, hardware: offline, effort: offline } : state;
  return <div data-mission-control="" className="contents">
    <NodeSection nodes={view?.nodes ?? null} />
    <SpendSection spend={view?.spend ?? null} />
    <HardwareSection hardware={view?.hardware ?? null} />
    <EffortSection effort={view?.effort ?? null} />
  </div>;
}
