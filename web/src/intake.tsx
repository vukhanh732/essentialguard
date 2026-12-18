import { Link, useNavigate } from "react-router-dom";
import { useState } from "react";
import { ArrowLeft, ArrowRight } from "lucide-react";
import { stamp, type Props, type Case, type Data } from "./data";

export function AssignmentFields({
  due,
  owner,
}: {
  due: string;
  owner?: string | null;
}) {
  return (
    <>
      <label>
        Owner
        <select name="owner" defaultValue={owner || "Mia Chen"}>
          <option>Mia Chen</option>
          <option>Oliver Reed</option>
        </select>
      </label>
      <label>
        Due date
        <input required name="due" type="date" defaultValue={due} />
      </label>
    </>
  );
}
export function Handover({ f, act }: { f: Case; act: Props["act"] }) {
  const [editing, set] = useState(false);
  return editing ? (
    <form
      onSubmit={(e) => {
        e.preventDefault();
        act(
          "findings/" + f.id + "/assign",
          {
            version: f.version,
            ...Object.fromEntries(new FormData(e.currentTarget)),
          },
          () => set(false),
        );
      }}
    >
      <AssignmentFields due={f.due} owner={f.owner} />
      <button className="primary">Save assignment</button>
      <button type="button" onClick={() => set(false)}>
        Cancel
      </button>
    </form>
  ) : (
    <p>
      <button onClick={() => set(true)}>Edit assignment</button>
    </p>
  );
}
export function Intake({ d, act }: Props) {
  const go = useNavigate();
  const [id, set] = useState("");
  const key = (i: Data["intake"][number]) => i.id + ":" + i.policy_id;
  const item = d.intake.find((i) => key(i) === id) || d.intake[0];
  return (
    <>
      <Link to="/findings">
        <ArrowLeft /> Work queue
      </Link>
      <h1>Review new inventory</h1>
      <section>
        <h2>Untracked updates</h2>
        <p>
          Only the latest inventory for each device is considered. A finding
          needs a current reading below the local minimum and no existing update
          case.
        </p>
        {!item ? (
          <p>
            No new updates need triage.{" "}
            <Link to="/evidence">View evidence</Link>
          </p>
        ) : (
          <>
            <label>
              Device and product{" "}
              <select value={key(item)} onChange={(e) => set(e.target.value)}>
                {d.intake.map((i) => (
                  <option key={key(i)} value={key(i)}>
                    {i.asset} · {i.product}
                  </option>
                ))}
              </select>
            </label>
            <div className="compare">
              <article>
                {item.product} · Installed<h2>{item.installed}</h2>
                {stamp(item.collected)} ·{" "}
                <Link to={"/evidence/" + item.id}>Inspect snapshot</Link>
              </article>
              <article>
                Local minimum<h2>{item.minimum}</h2>
                {item.reference}
              </article>
            </div>
            <p>
              Assign the update and collect another inventory once the work is
              done.
            </p>
            {d.role === "analyst" ? (
              <form
                onSubmit={(e) => {
                  e.preventDefault();
                  act(
                    "findings",
                    {
                      evidence_id: item.id,
                      policy_id: item.policy_id,
                      ...Object.fromEntries(new FormData(e.currentTarget)),
                    },
                    (result) => go("/findings/" + result.id),
                  );
                }}
              >
                <AssignmentFields due={d.today} />
                <label>
                  Priority
                  <select name="priority">
                    <option>Medium</option>
                    <option>High</option>
                    <option>Low</option>
                  </select>
                </label>
                <button className="primary">
                  Create finding <ArrowRight />
                </button>
              </form>
            ) : (
              <p>Analyst permission required.</p>
            )}
          </>
        )}
      </section>
    </>
  );
}
