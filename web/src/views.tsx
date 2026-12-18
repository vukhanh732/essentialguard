import { GuideAction } from "./guide";
import { ShieldCheck, FileDown } from "lucide-react";
import { Link, useSearchParams } from "react-router-dom";
import { useState } from "react";
import { Reports } from "./reports";
import { type Props, type Case, stamp, api } from "./data";
export function Manual({ d, f, act }: Props & { f: Case }) {
  const a = d.attempts.find((a) => a.finding_id === f.id),
    r = a?.review;
  const path = "findings/" + f.id + "/";
  return (
    <section>
      <h2 className="icon-heading">
        <ShieldCheck aria-hidden="true" /> Validate the initial access request
      </h2>
      <p>
        LAB-ADM-01 v1 · Review the fictional administrator request against role
        needs. A different person must approve it.
      </p>
      {r && (
        <article>
          <b>
            {a?.actor} · {stamp(r.reviewed_at)}
          </b>
          <p>
            {r.basis} {r.comments}
          </p>
          <p>
            {r.expires_at <= d.now ? "Expired" : "Expires"}{" "}
            {stamp(r.expires_at)}
          </p>
        </article>
      )}
      {f.status === "Verified" ? (
        <a className="primary" href={"/api/v1/" + path + "report.pdf"}>
          <FileDown aria-hidden="true" /> Download evidence record
        </a>
      ) : d.role === "analyst" ? (
        <>
          <form
            onSubmit={(e) => {
              e.preventDefault();
              const form = new FormData(e.currentTarget);
              act(path + "submit", {
                version: f.version,
                basis: form.get("basis"),
                comments: form.get("comments"),
                reviewed_at: d.now,
                expires_at: new Date(
                  Date.parse(d.now) + 30 * 86400000,
                ).toISOString(),
              });
            }}
          >
            <label>
              Decision basis
              <input
                name="basis"
                required
                minLength={15}
                defaultValue={
                  d.demo
                    ? "Lab request ADM-31 matches the finance support roster."
                    : ""
                }
                placeholder="Request reference, approved scope and reason"
              />
            </label>
            <label>
              Comments
              <input
                name="comments"
                defaultValue={d.demo ? "Temporary group membership" : ""}
              />
            </label>
            <button className="primary">Submit for review</button>
          </form>
          <p>
            Valid for 30 days from {stamp(d.now)}.{" "}
            {d.demo
              ? "Switch to Oliver Reed in the role simulation to review."
              : "An independent reviewer must review this submission."}
          </p>
        </>
      ) : d.role === "reviewer" && r ? (
        <form
          onSubmit={(e) => {
            e.preventDefault();
            const fd = new FormData(e.currentTarget);
            act(path + "review", {
              version: f.version,
              accept: fd.get("result") === "Approve",
              comments: fd.get("comments"),
            });
          }}
        >
          <label>
            Decision
            <select name="result">
              <option>Return for work</option>
              <option>Approve</option>
            </select>
          </label>
          <label>
            Reviewer comments
            <input name="comments" required minLength={5} />
          </label>
          <button>Save review</button>
        </form>
      ) : (
        <p>Waiting for authorised submission or review.</p>
      )}
    </section>
  );
}
function Importer({ act }: Pick<Props, "act">) {
  const [preview, set] = useState<unknown>(),
    [error, fail] = useState("");
  return (
    <section>
      <h2>Local JSON inventory</h2>
      <input
        aria-label="Inventory file"
        type="file"
        accept=".json"
        onChange={async (e) => {
          set(undefined);
          fail("");
          try {
            const file = e.target.files?.[0];
            if (!file || file.size > 1048576)
              throw Error("Select a JSON file under 1 MB.");
            set(await api("evidence/preview", JSON.parse(await file.text())));
          } catch (e) {
            fail(String(e));
          }
        }}
      />
      {error && <p role="alert">{error}</p>}
      {!!preview && (
        <>
          <pre>{JSON.stringify(preview, null, 2)}</pre>
          <button
            onClick={() =>
              act("evidence/import", preview as object, () => set(undefined))
            }
          >
            Save inventory
          </button>
        </>
      )}
    </section>
  );
}
export function Views({
  page,
  id,
  d,
  act,
}: Props & { page: string; id: string }) {
  const [params, set] = useSearchParams();
  const device = d.devices.find((v) => v.id === id);
  const cases = id
    ? [...d.cases, ...d.guided_cases].filter((f) => f.device_id === id)
    : d.cases;
  const practiceFindings = new Set(d.guided_cases.map((f) => f.id));
  const open = cases.filter((f) => f.status !== "Verified");
  const links = cases.map((f) => (
    <p key={f.id}>
      <Link to={"/findings/" + f.id}>
        {f.code} · {f.title}
      </Link>{" "}
      · {f.status}
    </p>
  ));
  const evidence = d.evidence.filter((e) =>
    id
      ? e.id === id || e.device_id === id
      : !d.practice_devices.includes(e.device_id),
  );
  const history = evidence.map((e) => (
    <article key={e.id}>
      <Link to={"/evidence/" + e.id}>
        {e.snapshot.asset_id} · {e.id.slice(0, 8)}
      </Link>
      <p>
        {stamp(e.snapshot.collected_at)} · {e.snapshot.source}
      </p>
      {id && (
        <>
          <code>
            {e.snapshot.software
              .map((s) => s.product_id + " " + s.version)
              .join(", ") || "No products"}
          </code>
          <p>Received {stamp(e.received_at)}</p>
          <code>SHA-256 {e.digest}</code>
        </>
      )}
    </article>
  ));
  if (page === "devices")
    return (
      <>
        <h1>{device?.asset_id || "Devices"}</h1>
        {id ? (
          <section>
            {device ? (
              <>
                {device.windows} · {device.owner}
                <h2>Linked cases</h2>
                {links}
                <h2>Observation history</h2>
                {history}
              </>
            ) : (
              "Device unavailable"
            )}
          </section>
        ) : (
          <section className="queue">
            <table>
              <thead>
                <tr>
                  {[
                    "Asset",
                    "Windows",
                    "Last inventory",
                    "Freshness",
                    "Open",
                    "Owner",
                  ].map((t) => (
                    <th key={t}>{t}</th>
                  ))}
                </tr>
              </thead>
              <tbody>
                {d.devices
                  .filter((v) => !d.practice_devices.includes(v.id))
                  .map((v) => {
                    const at = d.evidence
                      .filter((e) => e.device_id === v.id)
                      .map((e) => e.snapshot.collected_at)
                      .sort()
                      .pop()!;
                    return (
                      <tr key={v.id}>
                        <td>
                          <Link to={"/devices/" + v.id}>{v.asset_id}</Link>
                        </td>
                        <td>{v.windows}</td>
                        <td>{stamp(at)}</td>
                        <td>
                          {Date.parse(d.now) - Date.parse(at) >
                          d.hours * 3600000
                            ? "Stale"
                            : "Current"}
                        </td>
                        <td>
                          {open.filter((f) => f.device_id === v.id).length}
                        </td>
                        <td>{v.owner}</td>
                      </tr>
                    );
                  })}
              </tbody>
            </table>
          </section>
        )}
      </>
    );
  if (page === "evidence")
    return (
      <>
        <div className="row">
          <h1>Evidence library</h1>
          <Link to="/intake">Review inventory ({d.intake.length})</Link>
        </div>
        <p>
          Digests help identify duplicates and changes. They cannot establish
          device identity or the truth of a claim.
        </p>
        {!d.demo && <Importer act={act} />}
        <section>
          <GuideAction d={d} act={act} label="Try sample inventories" />
          {history.length ? history : <p>No matching inventory.</p>}
        </section>
      </>
    );
  if (page === "activity") {
    const events = d.events.filter(
      (a) =>
        params.get("finding_id") === a.finding_id ||
        !practiceFindings.has(a.finding_id),
    );
    const filtered = events.filter((a) =>
      (["actor", "action", "finding_id"] as const).every(
        (k) => !params.get(k) || params.get(k) === a[k],
      ),
    );
    return (
      <>
        <h1>Activity</h1>
        <section>
          <div className="line">
            {(["actor", "action", "finding_id"] as const).map((k) => (
              <select
                key={k}
                aria-label={k}
                value={params.get(k) || ""}
                onChange={(e) => {
                  params.set(k, e.target.value);
                  set(params);
                }}
              >
                <option value="">
                  All {k === "finding_id" ? "cases" : k + "s"}
                </option>
                {[...new Set(events.map((a) => a[k]))]
                  .filter(Boolean)
                  .map((x) => (
                    <option key={x} value={x}>
                      {cases.find((c) => c.id === x)?.code || x}
                    </option>
                  ))}
              </select>
            ))}
          </div>
          {!filtered.length && <p>No events match these filters.</p>}
          {filtered.map((a) => (
            <article key={a.id}>
              <b>{a.action}</b> · {a.actor} · {stamp(a.at)}{" "}
              {a.finding_id && (
                <Link to={"/findings/" + a.finding_id}>
                  {
                    [...cases, ...d.guided_cases].find(
                      (c) => c.id === a.finding_id,
                    )?.code
                  }
                </Link>
              )}
              <p>{a.details}</p>
            </article>
          ))}
        </section>
      </>
    );
  }
  if (page === "reports") return <Reports d={d} />;
  return (
    <>
      <div className="portfolio">
        <div className="intro">
          <strong>EssentialGuard</strong>
          <h1>Verify Windows remediation with evidence</h1>
          <p>
            IT teams need to know whether a reported fix actually reached the
            device. EssentialGuard gives technicians a queue, reviewers a record
            of the decision and client leads a report they can share.
          </p>
          <div className="line">
            <GuideAction d={d} act={act} />
            <Link className="secondary" to="/findings">
              Open work queue
            </Link>
          </div>
          <p className="subtitle">
            Synthetic client data and simulated roles. No account required.
          </p>
        </div>
        <figure className="portfolio-shot">
          <img
            src="/preview.png"
            width="1440"
            height="900"
            alt="A Windows remediation case comparing the original inventory with fresh evidence and showing a resolution guide"
          />
          <figcaption>
            Evidence comparison from a synthetic remediation case
          </figcaption>
        </figure>
        <section>
          <h2>How verification works</h2>
          <p>
            Record the fix, then check a fresh snapshot for the same product and
            device. The server checks the collection time and installed version
            against a local policy. It records why evidence was rejected or
            accepted. Privileged access reviews require a separate reviewer.
          </p>
          <Link to="/reports">Explore client reports</Link>
        </section>
        <figure className="portfolio-shot">
          <img
            src="/report-preview.png"
            width="1440"
            height="900"
            loading="lazy"
            alt="Coral Works report with case status, overdue totals and a seven-day activity chart"
          />
          <figcaption>
            Client report with case status and seven days of activity
          </figcaption>
        </figure>
        <section>
          <h2>Architecture and scope</h2>
          <p>
            React and TypeScript render the work queue. FastAPI checks
            permissions and evidence on every decision. PostgreSQL stores each
            client’s records and audit history. Docker packages the application
            for local use and Render.
          </p>
          <p>
            Banksia Studio and Coral Works are fictional clients with separate
            inventories, cases and reports. EssentialGuard records evidence for
            selected Essential Eight checks. It cannot establish patch
            timeliness or organisational maturity.
          </p>
          <a href="https://github.com/vukhanh732/essentialguard">
            View source and engineering decisions on GitHub
          </a>
        </section>
      </div>
    </>
  );
}
