export type Row = { id: string };
export type Case = Row & {
  observation: string;
  code: string;
  title: string;
  owner: string | null;
  status: string;
  priority: string;
  due: string;
  overdue: boolean;
  version: number;
  device_id: string;
  before_id: string;
  policy_id: string;
  kind: string;
  fixed_at: string | null;
  parent_id: string | null;
};
export type Snapshot = {
  asset_id: string;
  collected_at: string;
  source: string;
  software: { product_id: string; version: string }[];
};
export type Evidence = Row & {
  snapshot: Snapshot;
  digest: string;
  received_at: string;
  device_id: string;
};
export type Decision = {
  code?: string;
  reason: string;
  eligible: boolean;
  observation: string;
};
export type Candidate = Row & { snapshot: Snapshot; decision: Decision };
export type Data = {
  intake: (Row & {
    asset: string;
    installed: string;
    minimum: string;
    policy_id: string;
    product: string;
    reference: string;
    collected: string;
  })[];
  hours: number;
  orgs: (Row & { name: string; industry?: string; summary?: string })[];
  report: {
    total: number;
    unresolved: number;
    overdue: number;
    awaiting_evidence: number;
    statuses: { label: string; count: number }[];
    activity: { date: string; opened: number; verified: number }[];
  };
  org: string;
  actor: string;
  role: string;
  demo: boolean;
  now: string;
  today: string;
  cases: Case[];
  guided_cases: Case[];
  practice_devices: string[];
  devices: (Row & { asset_id: string; windows: string; owner: string })[];
  policies: (Row & {
    minimum: string;
    reference: string;
    product_id: string;
    product: string;
    sample_version: string;
  })[];
  events: (Row & {
    action: string;
    at: string;
    actor: string;
    details: string;
    finding_id: string;
    evidence_id: string;
  })[];
  evidence: Evidence[];
  attempts: (Row & {
    finding_id: string;
    note: string;
    actor: string;
    review?: {
      basis: string;
      expires_at: string;
      reviewed_at: string;
      comments: string;
    };
  })[];
  decisions: (Row & {
    finding_id: string;
    at: string;
    result: Decision;
    evidence_id: string;
  })[];
};
export const stamp = (v: string) =>
  new Date(v).toLocaleString("en-AU", {
    timeZone: "Australia/Sydney",
    dateStyle: "medium",
    timeStyle: "long",
  });
export const day = (v: string) =>
  new Date(v + "T00:00Z").toLocaleDateString("en-AU", {
    day: "numeric",
    month: "short",
    year: "numeric",
    timeZone: "UTC",
  });
export const root = "/api/v1/";
let csrf = "";
export async function api<T>(path: string, body?: unknown): Promise<T> {
  const r = await fetch(
    root + path,
    body
      ? {
          method: "POST",
          headers: { "Content-Type": "application/json", "X-CSRF": csrf },
          body: JSON.stringify(body),
        }
      : {},
  );
  const data = await r.json();
  if (!r.ok)
    throw Error(
      typeof data.detail === "string"
        ? data.detail
        : data.detail?.[0]?.msg || "Request failed. Reload and retry.",
    );
  return data;
}
export async function load() {
  if (!csrf) csrf = (await api<{ csrf: string }>("demo/sessions", {})).csrf;
  return api<Data>("findings");
}
export type Props = {
  d: Data;
  act: (path: string, body?: object, done?: (c: Candidate) => void) => void;
};
