import { ArrowLeft, ArrowRight } from "lucide-react";
import { useState } from "react";
import type { Action, Analysis, ModelSpec } from "@/lib/api";
import { score } from "@/lib/format";
import { Badge } from "./ui";

const explanation: Record<Action, string> = {
  Allow: "Below the alert threshold T1.",
  Review: "At or above T1 and below T2.",
  "Simulate block": "At or above the stricter threshold T2.",
};

function Label({ truth, action }: { truth: number; action: Action }) {
  const [visible, setVisible] = useState(false);
  const verdict =
    action === "Allow"
      ? truth
        ? "Missed attack"
        : "Correct allow"
      : truth
        ? "Correct alert"
        : "False alert";
  return (
    <>
      <label className="switch">
        Reveal label
        <input type="checkbox" checked={visible} onChange={(e) => setVisible(e.target.checked)} />
      </label>
      {visible && (
        <p className="truth">
          {truth ? "Attack" : "Normal"} · {verdict} at T1
        </p>
      )}
    </>
  );
}

type Props = {
  data: Analysis;
  spec: ModelSpec;
  index: number;
  selection: string;
  select: (id: string) => void;
  reviewed: ReadonlySet<number>;
  onToggle?: (id: number) => void;
};

export default function Inspector({ data, spec, index, selection, select, reviewed, onToggle }: Props) {
  const { flows } = data;
  const { scores, actions } = data.results[spec.id];
  const action = actions[index];
  const id = flows.id[index];
  return (
    <section className="panel inspector">
      <h2>Flow inspector</h2>
      <label>
        Flow ID
        <input
          inputMode="numeric"
          type="text"
          value={selection}
          placeholder="Enter a numeric ID"
          onChange={(e) => select(e.target.value)}
        />
      </label>
      {index < 0 ? (
        <p className="muted" role="status">
          Choose a numeric flow ID from this file.
        </p>
      ) : (
        <>
          <div>
            <span className="label">
              {spec.id === "Autoencoder" ? "Reconstruction MSE" : "Sigmoid score"}
            </span>
            <div className="score-line">
              <strong>{score(scores[index], spec.id)}</strong>
              <Badge action={action} />
            </div>
          </div>
          <div>
            <span className="label">Threshold reason</span>
            <p className="muted">{explanation[action]}</p>
          </div>
          <div className="pair">
            <button disabled={index === 0} onClick={() => select(String(flows.id[index - 1]))}>
              <ArrowLeft size={16} />
              Previous
            </button>
            <button
              disabled={index === flows.id.length - 1}
              onClick={() => select(String(flows.id[index + 1]))}
            >
              Next
              <ArrowRight size={16} />
            </button>
          </div>
          {flows.label && <Label key={spec.id + ":" + id} truth={flows.label[index]} action={action} />}
          {onToggle && (
            <>
              {action === "Allow" ? (
                <p className="muted">Only alerts can be marked reviewed.</p>
              ) : (
                <button className="primary" onClick={() => onToggle(id)}>
                  {reviewed.has(id) ? "Reopen alert" : "Mark reviewed"}
                </button>
              )}
              <dl className="details">
                <div>
                  <dt>Protocol</dt>
                  <dd>{flows.proto[index]}</dd>
                </div>
                <div>
                  <dt>Service</dt>
                  <dd>{flows.service[index]}</dd>
                </div>
                <div>
                  <dt>State</dt>
                  <dd>{flows.state[index]}</dd>
                </div>
              </dl>
            </>
          )}
        </>
      )}
    </section>
  );
}
