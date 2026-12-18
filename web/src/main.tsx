import { GuideAction, GuideProgress } from "./guide";
import { TicketIcon, TicketPlaybook } from "./playbook";
import { Intake, Handover, AssignmentFields } from "./intake";
import { Views, Manual } from "./views";
import { createRoot } from "react-dom/client";
import { useState, useEffect } from "react";
import {
  BrowserRouter,
  NavLink,
  Link,
  useLocation,
  useNavigate,
  useSearchParams,
} from "react-router-dom";
import {
  QueryClient,
  QueryClientProvider,
  useQuery,
} from "@tanstack/react-query";
import {
  ListChecks,
  Laptop,
  Files,
  ChartColumn,
  History,
  Info,
  RotateCcw,
  Building2,
  Search,
  ChevronRight,
  Menu,
  ArrowLeft,
  Clock3,
  Circle,
  CircleCheck,
  CircleDashed,
  CalendarClock,
  FileDown,
  FileSearch,
  UserRound,
  Wrench,
} from "lucide-react";
import "@fontsource-variable/inter/index.css";
import {
  load,
  api,
  stamp,
  day,
  type Case,
  type Candidate,
  type Props,
} from "./data";
import css from "./style.module.css";
const client = new QueryClient();
const nav = [
  ["findings", "Work queue", ListChecks],
  ["devices", "Devices", Laptop],
  ["evidence", "Evidence", Files],
  ["reports", "Reports", ChartColumn],
  ["activity", "Activity", History],
  ["about", "About", Info],
] as const;
function App() {
  const q = useQuery({
    queryKey: ["workspace"],
    queryFn: load,
    retry: false,
    refetchOnWindowFocus: false,
  });
  const [error, setError] = useState(""),
    [busy, setBusy] = useState(false),
    [menu, toggle] = useState(false);
  const loc = useLocation(),
    go = useNavigate();
  const [, segment, id] = loc.pathname.split("/");
  const page = segment || "about";
  useEffect(() => {
    document.title =
      (nav.find((n) => n[0] === page)?.[1] || "Work queue") +
      " · EssentialGuard";
    window.scrollTo(0, 0);
    toggle(false);
    setError("");
  }, [loc.pathname]);
  const d = q.data;
  if (!d)
    return (
      <p role="status">
        {q.error ? (
          <>
            {q.error.message}{" "}
            <button onClick={() => location.reload()}>Reload</button>
          </>
        ) : (
          "Opening your workspace…"
        )}
      </p>
    );
  const act: Props["act"] = async (path, body = {}, done) => {
    setError("");
    setBusy(true);
    try {
      const result = await api<Candidate>(path, body);
      if (path === "demo/reset") {
        location.assign("/findings");
        return;
      }
      if (path === "organisation") {
        // Keep the current view but discard ticket IDs and filters from the previous client.
        location.assign(page ? "/" + page : "/findings");
        return;
      }
      await q.refetch({ throwOnError: true });
      await done?.(result);
    } catch (e) {
      setError(String(e));
    } finally {
      setBusy(false);
    }
  };
  const f = [...d.cases, ...d.guided_cases].find((c) => c.id === id);
  return (
    <div className={css.app}>
      <a className="skip" href="#main">
        Skip to content
      </a>
      <nav className={menu ? "show" : ""}>
        <strong>
          <img width="36" height="36" src="/mark.svg" alt="" />
          EssentialGuard
        </strong>
        <small>Harbour IT</small>
        {nav.map(([path, name, Icon]) => (
          <NavLink
            key={path}
            to={path === "about" && !segment ? "/" : "/" + path}
          >
            <Icon />
            {name}
          </NavLink>
        ))}
        <footer>Selected Essential Eight checks</footer>
      </nav>
      <header>
        <button
          className="mobile"
          aria-label="Navigation"
          aria-expanded={menu}
          onClick={() => toggle(!menu)}
        >
          <Menu />
        </button>
        <Building2 />
        <select
          aria-label="Client"
          value={d.org}
          disabled={busy}
          onChange={(e) =>
            act("organisation", { organisation_id: e.target.value })
          }
        >
          {d.orgs.map((o) => (
            <option key={o.id} value={o.id}>
              {o.name}
            </option>
          ))}
        </select>
        <span className="demo">{d.demo ? "Synthetic demo" : "Local lab"}</span>
        <button
          aria-label="Reset sandbox"
          onClick={() =>
            confirm(
              "Replace both clients in your sandbox with the original samples?",
            ) && act("demo/reset")
          }
        >
          <RotateCcw />
          <span>Reset</span>
        </button>
        {d.demo ? (
          <select
            aria-label="Simulate role"
            value={d.role}
            onChange={(e) => act("simulate", { role: e.target.value })}
          >
            <option value="analyst">Mia Chen · Analyst (simulation)</option>
            <option value="reviewer">
              Oliver Reed · Reviewer (simulation)
            </option>
            <option value="viewer">Alex Morgan · Viewer (simulation)</option>
          </select>
        ) : (
          d.actor
        )}
      </header>
      <main id="main">
        <div aria-live="polite">{busy ? "Saving…" : ""}</div>
        {error && (
          <p role="alert">
            {error} <button onClick={() => location.reload()}>Reload</button>
          </p>
        )}
        <fieldset disabled={busy}>
          {page === "intake" ? (
            <Intake d={d} act={act} />
          ) : page === "findings" && id ? (
            f ? (
              <Detail key={id + d.role} d={d} f={f} act={act} />
            ) : (
              <p>
                Case unavailable. <Link to="/findings">Return to queue</Link>
              </p>
            )
          ) : page !== "findings" ? (
            <Views page={page} id={id} d={d} act={act} />
          ) : (
            <Queue d={d} act={act} go={go} />
          )}
        </fieldset>
      </main>
    </div>
  );
}
function Status({ f }: { f: Case }) {
  const Icon =
    { Open: Circle, "In progress": CircleDashed, Verified: CircleCheck }[
      f.status
    ] || Clock3;
  return (
    <span className="status" data-state={f.status}>
      <Icon />
      {f.status}
    </span>
  );
}
function Queue({ d, act, go }: Props & { go: ReturnType<typeof useNavigate> }) {
  const [p, set] = useSearchParams();
  function update(key: string, value: string) {
    const n = new URLSearchParams(p);
    n.delete("page");
    if (value) n.set(key, value);
    else n.delete(key);
    set(n, { replace: true });
  }
  const client = d.orgs.find((org) => org.id === d.org);
  const open = d.cases.filter((c) => c.status !== "Verified");
  const groups = [
    ["All open", open],
    ["Overdue", open.filter((c) => c.overdue)],
    ["Awaiting evidence", open.filter((c) => c.status === "Awaiting evidence")],
    ["Verified", d.cases.filter((c) => c.status === "Verified")],
  ] as const;
  const tab = groups.find((g) => g[0] === p.get("status")) || groups[0];
  const list = tab[1].filter(
    (c) =>
      (c.title + c.code)
        .toLowerCase()
        .includes((p.get("q") || "").toLowerCase()) &&
      (!p.get("owner") || (c.owner || "Unassigned") === p.get("owner")) &&
      (!p.get("priority") || c.priority === p.get("priority")),
  );
  if (p.get("sort") === "Due date")
    list.sort((a, b) => a.due.localeCompare(b.due));
  const page = Math.max(1, Number(p.get("page")) || 1);
  return (
    <>
      <div className="row">
        <div>
          <h1>Remediation queue</h1>
          <div className="subtitle">
            <strong>
              {client?.name}
              {client?.industry && " · " + client.industry}
            </strong>
            {client?.summary && (
              <span className="client-description">{client.summary}</span>
            )}
          </div>
        </div>
        <div className="line">
          <Link className="secondary" to="/intake">
            Review inventory ({d.intake.length})
          </Link>
          <GuideAction d={d} act={act} label="Try a sample case" />
        </div>
      </div>
      <section className="queue">
        <div className="tabs">
          {groups.map(([name, items]) => (
            <button
              key={name}
              aria-pressed={name === tab[0]}
              onClick={() => update("status", name)}
            >
              {name} <b>{items.length}</b>
            </button>
          ))}
        </div>
        <div className="filters">
          <label>
            <Search />
            <input
              type="search"
              aria-label="Search"
              placeholder="Search device or case…"
              value={p.get("q") || ""}
              onChange={(e) => update("q", e.target.value)}
            />
          </label>
          {Object.entries({
            Owner: ["Unassigned", "Mia Chen", "Oliver Reed"],
            Priority: ["High", "Medium", "Low"],
            Sort: ["Case ID", "Due date"],
          }).map(([k, v]) => (
            <select
              aria-label={k}
              key={k}
              value={p.get(k.toLowerCase()) || ""}
              onChange={(e) => update(k.toLowerCase(), e.target.value)}
            >
              <option value="">{k}</option>
              {v.map((x) => (
                <option key={x}>{x}</option>
              ))}
            </select>
          ))}
          <button onClick={() => set({})}>Clear</button>
        </div>
        <table>
          <thead>
            <tr>
              {[
                "Finding / device",
                "Priority",
                "Owner",
                "Due",
                "Status",
                "",
              ].map((x) => (
                <th key={x}>{x || "View"}</th>
              ))}
            </tr>
          </thead>
          <tbody>
            {list.slice((page - 1) * 8, page * 8).map((c) => (
              <tr
                key={c.id}
                onClick={() => go("/findings/" + c.id + location.search)}
              >
                <td>
                  <Link
                    onClick={(e) => e.stopPropagation()}
                    to={"/findings/" + c.id + location.search}
                  >
                    <span className="ticket-line">
                      <TicketIcon kind={c.kind} />
                      <span>
                        {c.title.split(" on ")[0]}
                        <code>
                          {c.code} · {c.title.split(" on ")[1]}
                        </code>
                      </span>
                    </span>
                  </Link>
                </td>
                <td>
                  <strong data-level={c.priority}>{c.priority}</strong>
                </td>
                <td>{c.owner || "Unassigned"}</td>
                <td>
                  <span className={c.overdue ? "late" : ""}>
                    {c.overdue ? "Overdue · " : ""}
                    {c.due === d.today ? "Today" : day(c.due)}
                  </span>
                </td>
                <td>
                  <Status f={c} />
                </td>
                <td>
                  <ChevronRight />
                </td>
              </tr>
            ))}
          </tbody>
        </table>
        {!list.slice((page - 1) * 8, page * 8).length && (
          <p>No matching cases. Clear the filters to see open work.</p>
        )}
        <div className="filters">
          {list.length} cases{" "}
          <button
            disabled={page <= 1}
            onClick={() => update("page", String(page - 1))}
          >
            Previous
          </button>
          {page}
          <button
            disabled={page * 8 >= list.length}
            onClick={() => update("page", String(page + 1))}
          >
            Next
          </button>
        </div>
      </section>
    </>
  );
}
function Detail({ d, f, act }: Props & { f: Case }) {
  const [candidate, choose] = useState<Candidate>(),
    [kind, setKind] = useState(d.demo ? "pre-fix" : f.before_id);
  const regression =
    f.status === "Open" &&
    d.events.find(
      (event) => event.finding_id === f.id && event.action === "Reopened",
    );
  const path = "findings/" + f.id + "/",
    guide = !!f.parent_id,
    before = d.evidence.find((e) => e.id === f.before_id)!,
    decision = d.decisions.find(
      (v) =>
        v.finding_id === f.id &&
        (f.status === "Verified" ||
          (f.status !== "Open" &&
            f.fixed_at &&
            Date.parse(v.at) >= Date.parse(f.fixed_at))),
    ),
    after =
      candidate ||
      d.evidence.find(
        (e) =>
          e.id ===
          (regression ? regression.evidence_id : decision?.evidence_id),
      ),
    result = candidate?.decision || decision?.result;
  const policy = d.policies.find((p) => p.id === f.policy_id)!;
  const original = before.snapshot.software.find(
    (p) => p.product_id === policy.product_id,
  )?.version;
  const downloadKey = "eg-guide-download:" + f.id;
  const [downloaded, setDownloaded] = useState(
    () => guide && sessionStorage.getItem(downloadKey) === "1",
  );
  const guideStep =
    f.status === "Open"
      ? 0
      : f.status === "In progress"
        ? 1
        : f.status === "Verified"
          ? 4
          : candidate
            ? 3
            : 2;
  const change = (action: string, body = {}) =>
    act(path + action, { version: f.version, ...body }, () =>
      choose(undefined),
    );
  return (
    <>
      <Link to={"/findings" + (guide ? "" : location.search)}>
        <ArrowLeft />
        Work queue
      </Link>
      <div className="ticket-title">
        <TicketIcon kind={f.kind} />
        <h1>{f.title}</h1>
      </div>
      <div className="line">
        {f.code} · {f.priority} priority <Status f={f} />
        <Link to={"/devices/" + f.device_id}>{before.snapshot.asset_id}</Link>
        <a className="guide-jump" href="#playbook-title">
          Resolution guide ↓
        </a>
      </div>
      {guide && (
        <GuideProgress
          d={d}
          act={act}
          step={guideStep}
          downloaded={downloaded}
        />
      )}
      <div className="split">
        <div>
          {guide && (
            <p className="hint">
              {f.status === "Open"
                ? "Choose Mia and a due date, then start work."
                : f.status === "In progress"
                  ? "Record the update performed outside EssentialGuard."
                  : f.status === "Verified"
                    ? "Download the evidence record or return to Verified."
                    : candidate
                      ? "Review the comparison before you verify and close."
                      : "Check the pre-fix sample, then try a fresh inventory."}
            </p>
          )}
          {f.kind === "manual" && f.status !== "Open" ? (
            <Manual f={f} d={d} act={act} />
          ) : (
            <>
              {f.kind === "application" && (
                <section>
                  <h2 className="icon-heading">
                    <FileSearch aria-hidden="true" /> Inventory comparison
                  </h2>
                  <p>
                    {policy.product} was below the local minimum{" "}
                    <b>{policy.minimum}</b> · {policy.reference}
                  </p>
                  <div className="compare">
                    {[before, after].map((e, i) => (
                      <article key={i}>
                        <b>
                          {i
                            ? regression
                              ? "Regression snapshot"
                              : "Verification snapshot"
                            : "Original inventory"}
                        </b>
                        {e ? (
                          <>
                            <h2>
                              {e.snapshot.software.find(
                                (v) => v.product_id === policy.product_id,
                              )?.version || "Missing"}
                            </h2>
                            <code>{e.snapshot.asset_id}</code>
                            {policy.product}
                            <br />
                            <time title={e.snapshot.collected_at}>
                              {stamp(e.snapshot.collected_at)}
                            </time>
                            <br />
                            {e.snapshot.source} ·{" "}
                            <Link to={"/evidence/" + e.id}>
                              {e.id.slice(0, 8)}
                            </Link>
                          </>
                        ) : (
                          <p>Waiting for a new snapshot</p>
                        )}
                      </article>
                    ))}
                  </div>
                  {regression && (
                    <p className="fail">
                      <b>Reopened</b> · New inventory fell below the baseline.
                      The previous verification remains in Activity.
                    </p>
                  )}
                  {result && (
                    <p
                      role="status"
                      className={result.eligible ? "hint" : "fail"}
                    >
                      <b>{result.observation}</b> · {result.reason}
                    </p>
                  )}
                  <p>
                    Local freshness window of {d.hours} hours. Installation time
                    and patch timeliness remain unknown.
                  </p>
                </section>
              )}
              <section>
                <h2 className="icon-heading">
                  <Wrench aria-hidden="true" /> Next action
                </h2>
                {f.status === "Verified" ? (
                  <a
                    className="primary"
                    href={"/api/v1/" + path + "report.pdf"}
                    onClick={() => {
                      if (guide) {
                        sessionStorage.setItem(downloadKey, "1");
                        setDownloaded(true);
                      }
                    }}
                  >
                    <FileDown aria-hidden="true" /> Download evidence record
                  </a>
                ) : d.role !== "analyst" ? (
                  <p>Analyst permission required.</p>
                ) : f.status === "Open" ? (
                  <form
                    key={f.version}
                    onSubmit={(e) => {
                      e.preventDefault();
                      change(
                        "start",
                        Object.fromEntries(new FormData(e.currentTarget)),
                      );
                    }}
                  >
                    <AssignmentFields due={f.due} owner={f.owner} />
                    <button className="primary">Start work</button>
                  </form>
                ) : f.status === "In progress" ? (
                  <form
                    key={f.version}
                    onSubmit={(e) => {
                      e.preventDefault();
                      change("record-fix", {
                        note: new FormData(e.currentTarget).get("note"),
                      });
                    }}
                  >
                    <label>
                      Work performed elsewhere
                      <input
                        required
                        minLength={8}
                        name="note"
                        defaultValue={
                          guide
                            ? `Updated ${policy.product} to ${policy.sample_version}`
                            : ""
                        }
                      />
                    </label>
                    <button className="primary">Record fix</button>
                  </form>
                ) : (
                  <div className="line">
                    <select
                      aria-label="Sample"
                      value={kind}
                      onChange={(e) => {
                        setKind(e.target.value);
                        choose(undefined);
                      }}
                    >
                      {(d.demo
                        ? [
                            "pre-fix",
                            "wrong-device",
                            "outdated",
                            "stale",
                            "missing-product",
                            "fresh",
                          ]
                        : []
                      ).map((k) => (
                        <option key={k} value={k}>
                          {
                            {
                              "pre-fix": "Before the fix",
                              "wrong-device": "Different device",
                              outdated: original
                                ? "Still outdated · " + original
                                : "Still outdated",
                              stale: "Expired inventory",
                              "missing-product": "Product missing",
                              fresh:
                                "Fresh inventory · " + policy.sample_version,
                            }[k]
                          }
                        </option>
                      ))}
                      {d.evidence
                        .filter((e) => e.device_id === f.device_id)
                        .map((e) => (
                          <option key={e.id} value={e.id}>
                            {e.id.slice(0, 8)} ·{" "}
                            {stamp(e.snapshot.collected_at)}
                          </option>
                        ))}
                    </select>
                    <button
                      onClick={() =>
                        act(
                          kind.length > 20
                            ? path + "inspect/" + kind
                            : path + "sample",
                          kind.length > 20 ? {} : { kind },
                          (c) => {
                            if (c.decision.eligible) choose(c);
                            else return change("verify", { evidence_id: c.id });
                          },
                        )
                      }
                    >
                      Check evidence
                    </button>
                    {candidate && (
                      <button
                        className="primary"
                        onClick={() =>
                          change("verify", { evidence_id: candidate.id })
                        }
                      >
                        Verify and close
                      </button>
                    )}
                  </div>
                )}
              </section>
            </>
          )}
        </div>
        <aside>
          <TicketPlaybook
            f={f}
            asset={before.snapshot.asset_id}
            beforeId={before.id}
            minimum={policy.minimum}
            product={policy.product}
            endpoint={policy.product_id === "windows-11-24h2"}
            hours={d.hours}
            reason={result}
            role={d.role}
          />
          <section>
            <h2 className="icon-heading">
              <UserRound aria-hidden="true" /> Assignment
            </h2>
            <div>{f.owner || "Unassigned"}</div>
            <div className="assignment-due">
              <CalendarClock aria-hidden="true" />{" "}
              {f.overdue ? "Overdue" : "Due"} {day(f.due)}
            </div>
            {d.role === "analyst" && f.status !== "Verified" && (
              <Handover f={f} act={act} />
            )}
          </section>
          <section>
            <h2 className="icon-heading">
              <History aria-hidden="true" /> Activity
            </h2>
            {d.events
              .filter((a) => a.finding_id === f.id)
              .map((a) => (
                <p key={a.id}>
                  <b>{a.action}</b> · {a.actor}
                  <br />
                  {a.details}
                  <code>
                    {stamp(a.at)}{" "}
                    {a.evidence_id && (
                      <Link to={"/evidence/" + a.evidence_id}>
                        Snapshot {a.evidence_id.slice(0, 8)}
                      </Link>
                    )}
                  </code>
                </p>
              ))}
          </section>
        </aside>
      </div>
    </>
  );
}
createRoot(document.getElementById("root")!).render(
  <QueryClientProvider client={client}>
    <BrowserRouter>
      <App />
    </BrowserRouter>
  </QueryClientProvider>,
);
