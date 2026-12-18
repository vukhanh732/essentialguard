import {
  ArrowRight,
  BookOpen,
  ClipboardCheck,
  ExternalLink,
  FileSearch,
  History,
  Laptop,
  Package,
  ShieldCheck,
} from "lucide-react";
import { Link } from "react-router-dom";
import type { Case, Decision } from "./data";

export function TicketIcon({ kind }: { kind: string }) {
  const Icon = kind === "manual" ? ShieldCheck : Package;
  return (
    <span className="ticket-icon" data-kind={kind}>
      <Icon aria-hidden="true" />
    </span>
  );
}

const acsc =
  "https://www.cyber.gov.au/publication/essential-eight-maturity-model";
const assessment =
  "https://www.cyber.gov.au/publication/essential-eight-assessment-process-guide";
const apps =
  "https://learn.microsoft.com/en-us/intune/app-management/deployment/enhanced-app-inventory";
const windowsReleases =
  "https://learn.microsoft.com/en-us/windows/release-health/windows11-release-information";
const privilege =
  "https://learn.microsoft.com/en-us/intune/intune-service/protect/epm-overview";

const recovery: Record<string, [string, string]> = {
  pre_fix: [
    "Collect another inventory",
    "Use the same device after the recorded fix. Compare its collection time with the fix entry in Activity.",
  ],
  stale: [
    "Refresh the device inventory",
    "Ask the device owner to bring it online or arrange an approved inventory collection. Check the collection time before retrying.",
  ],
  wrong_device: [
    "Confirm the asset ID",
    "Open the device record and match its asset ID to the inventory. Similar hostnames can belong to different devices.",
  ],
  missing_product: [
    "Find out why the product is missing",
    "Check the installed-app record and collection scope. An absent product could indicate incomplete inventory. If removal was intentional, record it for manual review.",
  ],
  below: [
    "Check whether the update reached the device",
    "Review the deployment result and the installed version. Check for a failed install, a pending restart or an older copy, then record the corrected work and collect again.",
  ],
  future: [
    "Check the collection clock",
    "Confirm the timestamp and time zone on the inventory source. Collect again once the source clock is correct.",
  ],
  older: [
    "Use the newest inventory",
    "Open the device history and use the newest relevant observation. If it lacks the product or has aged out, collect again.",
  ],
  unsupported_version: [
    "Confirm the installed release",
    "Check the product’s version in the approved software catalogue. Ask the owner to review ambiguous versions.",
  ],
  conflicting: [
    "Resolve the conflicting readings",
    "Check both the collection source and installed copies on the device, then collect a clean inventory.",
  ],
};

function patchSteps(
  asset: string,
  product: string,
  minimum: string,
  hours: number,
  endpoint: boolean,
) {
  return [
    [
      "Confirm the finding",
      `Open ${asset}’s inventory and confirm ${product} is below ${minimum}. Check the collection time and the local baseline.`,
    ],
    [
      "Plan and apply the update",
      endpoint
        ? "Compare the reported Windows build with the approved update ring. Check rollout and restart status in your endpoint management tool. Record the build and deployment outcome."
        : "Use the approved package catalogue and release notes. Check prerequisites, restart requirements and the maintenance window. Record the change reference, version installed and outcome.",
    ],
    [
      "Verify on the same device",
      `Collect inventory after the recorded fix and within the last ${hours} hours. Confirm the device, product and installed version, then retain the evidence record for handover.`,
    ],
  ];
}

const accessSteps = [
  [
    "Check the access request",
    "Find the approved request or renewal in your service desk. Check who asked, the device, the group or role, the task, the approver and the requested expiry.",
  ],
  [
    "Compare request with actual access",
    "Check the device’s local administrator membership and any groups or endpoint policies that grant access. Confirm the level and duration are justified. Escalate unexplained access through the approved process.",
  ],
  [
    "Record and review independently",
    "Record the request reference, evidence date, scope and why the access is justified. A different reviewer should compare the evidence with the request and record their decision and expiry.",
  ],
];

export function TicketPlaybook({
  f,
  asset,
  beforeId,
  hours,
  minimum,
  product,
  endpoint,
  reason,
  role,
}: {
  f: Case;
  asset: string;
  beforeId: string;
  hours: number;
  minimum: string;
  product: string;
  endpoint: boolean;
  reason?: Decision;
  role: string;
}) {
  const manual = f.kind === "manual";
  const steps = manual
    ? accessSteps
    : patchSteps(asset, product, minimum, hours, endpoint);
  const step =
    f.status === "Verified"
      ? 3
      : f.status === "Open"
        ? 0
        : f.status === "In progress"
          ? 1
          : 2;
  const tip =
    (step < 3 && !manual && reason?.code && recovery[reason.code]) ||
    (step === 3
      ? [
          "Keep the decision with the ticket",
          "Download the evidence record and link it in the service desk. Retain the approval or change reference for the next review.",
        ]
      : !manual && reason?.eligible
        ? [
            "Review the comparison and sign off",
            "Confirm the asset, installed version and collection time shown in the comparison. Verify and close once they match the completed work.",
          ]
        : manual && step === 2 && role === "reviewer"
          ? [
              "Check the submitted basis",
              "Compare the submission against the approved request and observed access. Return it if the role, scope or expiry cannot be confirmed.",
            ]
          : steps[step]);
  const [title, description] = tip;
  return (
    <section className="playbook" aria-labelledby="playbook-title">
      <div className="playbook-heading">
        <span className="ticket-icon">
          <ClipboardCheck aria-hidden="true" />
        </span>
        <div>
          <h2 id="playbook-title" tabIndex={-1}>
            Resolution guide
          </h2>
          <p>
            {manual
              ? "Privileged access review"
              : endpoint
                ? "Windows endpoint update"
                : "Application update"}
          </p>
        </div>
      </div>
      <div className="playbook-next">
        <ArrowRight aria-hidden="true" />
        <div>
          <h3>{title}</h3>
          <p>{description}</p>
        </div>
      </div>
      <details>
        <summary>
          <ClipboardCheck aria-hidden="true" /> Full checklist
        </summary>
        <ol>
          {steps.map(([label, detail]) => (
            <li key={label}>
              <b>{label}</b>
              <p>{detail}</p>
            </li>
          ))}
        </ol>
      </details>
      <details>
        <summary>
          <BookOpen aria-hidden="true" /> Where to look
        </summary>
        <ul className="playbook-links">
          <li>
            <Link to={"/devices/" + f.device_id}>
              <Laptop aria-hidden="true" /> Device record and inventory
            </Link>
          </li>
          {!manual && (
            <li>
              <Link to={"/evidence/" + beforeId}>
                <FileSearch aria-hidden="true" /> Original inventory snapshot
              </Link>
            </li>
          )}
          <li>
            <Link to={"/activity?finding_id=" + encodeURIComponent(f.id)}>
              <History aria-hidden="true" /> Case activity
            </Link>
          </li>
          <li>
            <a
              href={manual ? privilege : endpoint ? windowsReleases : apps}
              target="_blank"
              rel="noreferrer"
            >
              {manual
                ? "Microsoft Learn · Endpoint Privilege Management"
                : endpoint
                  ? "Microsoft Learn · Windows release information"
                  : "Microsoft Learn · Windows app inventory"}{" "}
              <ExternalLink aria-label="(opens in a new tab)" />
            </a>
          </li>
          <li>
            <a
              href={manual ? acsc : assessment}
              target="_blank"
              rel="noreferrer"
            >
              {manual
                ? "ACSC · Essential Eight maturity model"
                : "ACSC · Essential Eight assessment guide"}{" "}
              <ExternalLink aria-label="(opens in a new tab)" />
            </a>
          </li>
        </ul>
        <p className="playbook-note">
          {manual
            ? "Intune guidance applies if your organisation uses it. Check the service desk and your access policy for the approved request."
            : "The demo baseline is fictional. For live work, use the vendor advisory and your approved software catalogue or update ring."}
        </p>
      </details>
    </section>
  );
}
