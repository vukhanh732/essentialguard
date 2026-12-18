import {
  BarChart3,
  CalendarClock,
  ClipboardList,
  FileDown,
  Hourglass,
  ShieldCheck,
} from "lucide-react";
import { Link } from "react-router-dom";
import { day, stamp, type Data } from "./data";

const shortDay = new Intl.DateTimeFormat("en-AU", {
  day: "numeric",
  month: "short",
  timeZone: "UTC",
});

export function Reports({ d }: { d: Data }) {
  const client = d.orgs.find((org) => org.id === d.org);
  const report = d.report;
  const outstanding = d.cases.filter((f) => f.status !== "Verified");
  const max = Math.max(
    2,
    ...report.activity.flatMap(({ opened, verified }) => [opened, verified]),
  );
  const scale = 2 * Math.ceil(max / 2);
  const metrics = [
    {
      label: "Unresolved",
      count: report.unresolved,
      icon: ClipboardList,
      filter: "",
    },
    {
      label: "Overdue",
      count: report.overdue,
      icon: CalendarClock,
      filter: "Overdue",
    },
    {
      label: "Awaiting evidence",
      count: report.awaiting_evidence,
      icon: Hourglass,
      filter: "Awaiting evidence",
    },
    {
      label: "Verified",
      count: report.total - report.unresolved,
      icon: ShieldCheck,
      filter: "Verified",
    },
  ];
  return (
    <>
      <div className="row">
        <div>
          <h1>{client?.name} report</h1>
          <p className="subtitle">
            Selected Essential Eight checks · As of {stamp(d.now)}
          </p>
        </div>
        <a className="primary" href="/api/v1/reports/summary.pdf">
          <FileDown aria-hidden="true" /> Download PDF
        </a>
      </div>
      <div className="report-metrics">
        {metrics.map(({ label, count, icon: Icon, filter }) => (
          <Link
            key={label}
            to={
              filter
                ? "/findings?status=" + encodeURIComponent(filter)
                : "/findings"
            }
          >
            <Icon aria-hidden="true" />
            <span>
              <strong>{count}</strong>
              {label}
            </span>
          </Link>
        ))}
      </div>
      <div className="report-charts">
        <section aria-labelledby="case-status-title">
          <h2 className="icon-heading" id="case-status-title">
            <ClipboardList aria-hidden="true" /> Case status
          </h2>
          <p className="subtitle">
            Current status across {report.total} cases.
          </p>
          <ul className="status-bars">
            {report.statuses.map(({ label, count }) => (
              <li key={label}>
                <div>
                  <span>{label}</span>
                  <strong>{count}</strong>
                </div>
                <div className="status-track" aria-hidden="true">
                  <span
                    data-series={label === "Verified" ? "verified" : "opened"}
                    style={{ width: `${(count / (report.total || 1)) * 100}%` }}
                  />
                </div>
              </li>
            ))}
          </ul>
        </section>
        <section aria-labelledby="case-activity-title">
          <h2 className="icon-heading" id="case-activity-title">
            <BarChart3 aria-hidden="true" /> Case activity
          </h2>
          <p className="subtitle">
            Cases opened and verification events over seven Sydney dates.
          </p>
          <div className="chart-legend">
            <span data-series="opened">Opened</span>
            <span data-series="verified">Verified</span>
          </div>
          <div className="activity-chart" aria-hidden="true">
            <div className="chart-ticks">
              <span>{scale}</span>
              <span>{scale / 2}</span>
              <span>0</span>
            </div>
            {report.activity.map(({ date, opened, verified }) => (
              <div className="chart-day" key={date}>
                <div className="chart-columns">
                  <span
                    data-series="opened"
                    style={{ height: `${(opened / scale) * 100}%` }}
                    title={`Opened: ${opened}`}
                  >
                    {opened > 0 && <b>{opened}</b>}
                  </span>
                  <span
                    data-series="verified"
                    style={{ height: `${(verified / scale) * 100}%` }}
                    title={`Verified: ${verified}`}
                  >
                    {verified > 0 && <b>{verified}</b>}
                  </span>
                </div>
                <span className="chart-date">
                  {shortDay.format(new Date(date + "T00:00Z"))}
                </span>
              </div>
            ))}
          </div>
          <details className="chart-data">
            <summary>View daily counts</summary>
            <table>
              <thead>
                <tr>
                  <th>Sydney date</th>
                  <th>Opened</th>
                  <th>Verified</th>
                </tr>
              </thead>
              <tbody>
                {report.activity.map(({ date, opened, verified }) => (
                  <tr key={date}>
                    <td>{day(date)}</td>
                    <td>{opened}</td>
                    <td>{verified}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </details>
        </section>
      </div>
      <section>
        <h2>Outstanding actions</h2>
        <p className="subtitle">
          An overdue case can also be awaiting evidence.
        </p>
        {outstanding.length === 0 && (
          <p>No unresolved cases for this client.</p>
        )}
        {outstanding.map((f) => (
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
}
