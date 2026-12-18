import { Check, Play, RotateCcw } from "lucide-react";
import { Link, useNavigate } from "react-router-dom";
import type { Props } from "./data";

export function GuideAction({
  d,
  act,
  restart = false,
  label = "Try the 90-second demo",
}: Props & { restart?: boolean; label?: string }) {
  const go = useNavigate();
  if (!d.demo) return null;
  if (d.role !== "analyst") {
    return (
      <span className="subtitle">Select Mia Chen to run the guided demo.</span>
    );
  }
  const Icon = restart ? RotateCcw : Play;
  return (
    <button
      className={restart ? "secondary" : "primary"}
      onClick={() =>
        act("demo/guide", { restart }, ({ id }) => go("/findings/" + id))
      }
    >
      <Icon aria-hidden="true" /> {label}
    </button>
  );
}

const steps = [
  "Review finding",
  "Record remediation",
  "Check evidence",
  "Verify resolution",
  "Download evidence record",
];

export function GuideProgress({
  d,
  act,
  step,
  downloaded,
}: Props & { step: number; downloaded: boolean }) {
  return (
    <section className="guide-panel" aria-labelledby="guide-title">
      <div className="row">
        <div>
          <h2 id="guide-title">Guided demo</h2>
          <p className="subtitle" role="status">
            {downloaded
              ? "Practice run complete"
              : `Step ${step + 1} of ${steps.length}`}
          </p>
        </div>
        <div className="line">
          <GuideAction d={d} act={act} restart label="Restart demo" />
          <Link to="/about">Exit demo</Link>
        </div>
      </div>
      <ol>
        {steps.map((label, index) => (
          <li
            key={label}
            aria-current={!downloaded && index === step ? "step" : undefined}
            data-complete={downloaded || index < step}
          >
            <span aria-hidden="true">
              {downloaded || index < step ? <Check /> : index + 1}
            </span>
            {label}
          </li>
        ))}
      </ol>
      <p className="guide-help">
        This practice case has its own evidence. Your client queue and reports
        stay separate.
      </p>
    </section>
  );
}
