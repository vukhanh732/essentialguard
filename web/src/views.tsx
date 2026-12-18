import { Link, useSearchParams } from "react-router-dom";
import { useState } from "react";
import { type Props, type Case, stamp, day, api } from "./data";
export function Manual({ d, f, act }: Props & { f: Case }) {
  const a = d.attempts.find((a) => a.finding_id === f.id),
    r = a?.review;
  const path = "findings/" + f.id + "/";
  return (
    <section>
      <h2>Validate the initial access request</h2>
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
        <a href={"/api/v1/" + path + "report.pdf"}>Download evidence record</a>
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
                defaultValue="Lab request ADM-31 matches the finance support roster."
              />
            </label>
            <label>
              Comments
              <input
                name="comments"
                defaultValue="Temporary group membership"
              />
            </label>
            <button className="primary">Submit for review</button>
          </form>
          <p>
            Valid for 30 days from {stamp(d.now)}. Switch to Oliver Reed in the
            role simulation to review.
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
  const cases = d.cases.filter((f) => !id || f.device_id === id);
  const open = cases.filter((f) => f.status !== "Verified");
  const links = cases.map((f) => (
    <p key={f.id}>
      <Link to={"/findings/" + f.id}>
        {f.code} · {f.title}
      </Link>{" "}
      · {f.status}
    </p>
  ));
  const evidence = d.evidence.filter(
    (e) => !id || e.id === id || e.device_id === id,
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
                {d.devices.map((v) => {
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
                        {Date.parse(d.now) - Date.parse(at) > d.hours * 3600000
                          ? "Stale"
                          : "Current"}
                      </td>
                      <td>{open.filter((f) => f.device_id === v.id).length}</td>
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
          <Link to={"/findings/" + d.cases[0].id + "?guide=1"}>
            Try sample inventories in {d.cases[0].code}
          </Link>
          {history.length ? history : <p>No matching inventory.</p>}
        </section>
      </>
    );
  if (page === "activity") {
    const filtered = d.events.filter((a) =>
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
                {[...new Set(d.events.map((a) => a[k]))]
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
                  {cases.find((c) => c.id === a.finding_id)?.code}
                </Link>
              )}
              <p>{a.details}</p>
            </article>
          ))}
        </section>
      </>
    );
  }
  if (page === "reports")
    return (
      <>
        <div className="row">
          <h1>Client summary</h1>
          <a className="primary" href="/api/v1/reports/summary.pdf">
            Download PDF
          </a>
        </div>
        <section>
          <h2>
            {d.orgs.find((o) => o.id === d.org)?.name} · Selected checks only
          </h2>
          <p>As of {stamp(d.now)}</p>
          <b>
            {open.length} unresolved · {open.filter((f) => f.overdue).length}{" "}
            overdue ·{" "}
            {open.filter((f) => f.status === "Awaiting evidence").length}{" "}
            awaiting evidence
          </b>
          <p>
            Open includes all unresolved cases. Cases past their Sydney due date
            can also be awaiting evidence.
          </p>
          <h2>Opened and verified by day</h2>
          <table>
            <thead>
              <tr>
                <th>Sydney date</th>
                <th>Opened</th>
                <th>Verified</th>
              </tr>
            </thead>
            <tbody>
              {[...new Set(d.events.map((a) => stamp(a.at).split(",")[0]))].map(
                (date) => (
                  <tr key={date}>
                    <td>{date}</td>
                    {["Opened", "Verified"].map((action) => {
                      const n = d.events.filter(
                        (a) =>
                          a.action === action &&
                          stamp(a.at).split(",")[0] === date,
                      ).length;
                      return (
                        <td key={action}>
                          {action} {n}{" "}
                          <meter
                            aria-label={action}
                            value={n}
                            max={cases.length}
                          />
                        </td>
                      );
                    })}
                  </tr>
                ),
              )}
            </tbody>
          </table>
        </section>
        <section>
          <h2>Outstanding actions</h2>
          {open.map((f) => (
            <article key={f.id}>
              <Link to={"/findings/" + f.id}>
                {f.code} · {f.title}
              </Link>
              <p>
                {f.owner || "Unassigned"} · {f.overdue ? "Overdue" : "Due"}{" "}
                {day(f.due)} · {f.status} · {f.observation}
              </p>
            </article>
          ))}
        </section>
      </>
    );
  return (
    <>
      <div className="portfolio">
        <div className="intro">
          <strong>EssentialGuard / Windows remediation</strong>
          <h1>Can this ticket be closed?</h1>
          <p>
            A technician reports an update. Check what the laptop reported
            afterwards before signing off.
          </p>
          <div className="line">
            <Link
              className="primary"
              to={"/findings/" + d.cases[0].id + "?guide=1"}
            >
              Open interactive demo
            </Link>
            <a
              className="secondary"
              href="https://github.com/vukhanh732/essentialguard"
            >
              View repository
            </a>
          </div>
        </div>
        <img
          src="/preview.png"
          width="1440"
          height="900"
          alt="Papertrail Reader before and after the update on FIN-LT-014"
        />
        <section>
          <h2>Three tasks to try</h2>
          <article>
            <Link to="/intake">Triage an inventory</Link>
            <p>
              Inspect a fresh observation, set priority and assign the update to
              an analyst.
            </p>
          </article>
          <article>
            <Link to={"/findings/" + d.cases[0].id + "?guide=1"}>
              Verify a reported fix
            </Link>
            <p>
              Try a pre-fix inventory, then a fresh snapshot. Download the
              evidence behind the decision.
            </p>
          </article>
          <article>
            <Link to={"/findings/" + d.cases[5].id}>
              Review privileged access
            </Link>
            <p>
              Submit a renewal as Mia. Switch to Oliver to record an independent
              decision.
            </p>
          </article>
        </section>
        <h2>How the demo works</h2>
        <p>
          React displays server decisions. FastAPI checks the device, product,
          version and timestamps. PostgreSQL stores evidence and audit events in
          a private four-hour sandbox.
        </p>
        <p>
          Harbour IT and both clients are fictional. Roles are simulated. Use
          synthetic data only. The app records work performed elsewhere. A
          version check cannot establish patch timeliness or organisational
          maturity.
        </p>
        <a href="https://www.cyber.gov.au/publication/essential-eight-maturity-model">
          Essential Eight maturity model
        </a>
      </div>
    </>
  );
}
