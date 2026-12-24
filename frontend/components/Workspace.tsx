import { useMemo, useState } from "react";
import { actions, sources, type Analysis, type Catalog, type Model, type ModelSpec } from "@/lib/api";
import { integer, percent, score } from "@/lib/format";
import DecisionMix from "./DecisionMix";
import DecisionLog from "./DecisionLog";
import Inspector from "./Inspector";
import Evaluation from "./Evaluation";
import Exports from "./Exports";
import type { Tab } from "./Sidebar";
import { Badge, PanelTitle, Tiles, tone } from "./ui";

const headings: Record<Tab, string> = {
  Overview: "Traffic overview",
  "Alert Review": "Alert review",
  Evaluation: "Model evaluation",
  Exports: "Reports & exports",
};

type Props = { data: Analysis; spec: ModelSpec; catalog: Catalog; tab: Tab };
const empty = new Set<number>();

// This component is unmounted whenever the file changes. Flags and inspector
// selection live only for this run, independent of immutable API results.
export default function Workspace({ data, spec, catalog, tab }: Props) {
  const { flows, results } = data;
  const model = spec.id;
  const n = flows.id.length;
  const { counts } = results[model];
  const [selection, select] = useState(String(flows.id[0]));
  const [flags, setFlags] = useState<Partial<Record<Model, Set<number>>>>({});
  const reviewed = flags[model] ?? empty;
  const index = useMemo(
    () => (/^[0-9]{1,15}$/.test(selection) ? flows.id.indexOf(Number(selection)) : -1),
    [flows, selection],
  );
  const unknown = Object.values(data.unknown).reduce((a, b) => a + b, 0);

  function toggle(id: number) {
    const next = new Set(reviewed);
    if (next.has(id)) next.delete(id);
    else next.add(id);
    setFlags({ ...flags, [model]: next });
  }

  const review = tab === "Alert Review";
  const inspector = (
    <Inspector
      {...{ data, spec, selection, select, index, reviewed }}
      onToggle={review ? toggle : undefined}
    />
  );
  const log = (
    <DecisionLog key={model + tab} {...{ data, model, index, reviewed, select }} alertsOnly={review} />
  );

  return (
    <>
      <header>
        <div>
          <div className="eyebrow">DeepGuard / Flow Analysis</div>
          <h1>{headings[tab]}</h1>
          <p>
            {sources[data.source]} / {spec.name} / {integer(n)} {n === 1 ? "flow" : "flows"}
          </p>
        </div>
        <span className="badge blue">{flows.label ? "Labels available" : "Unlabeled data"}</span>
      </header>
      {data.source === "upload" && (unknown > 0 || data.outside > 0) && (
        <p className="note">
          Input checks · {integer(unknown)} unknown categorical values encoded as zero blocks.{" "}
          {integer(data.outside)} rows outside the training range, kept without clipping.
        </p>
      )}
      {tab === "Overview" && (
        <>
          <Tiles
            items={[
              {
                title: "Flows analyzed",
                value: integer(n),
                detail: "Recorded connections",
                color: "blue",
              },
              ...actions.map((title, i) => ({
                title,
                value: integer(counts[i]),
                detail: percent(counts[i] / n, 1) + " of flows",
                color: tone(title),
              })),
            ]}
          />
          <div className="split">
            <DecisionMix values={results[model].actions} />
            {inspector}
          </div>
          {log}
        </>
      )}
      {review && (
        <>
          <p className="muted">
            <b>{integer(counts[1] + counts[2] - reviewed.size)} open alerts</b> ·{" "}
            {integer(reviewed.size)} reviewed. Status stays in this session for the selected model and
            file.
          </p>
          <div className="split review-layout">
            {log}
            {inspector}
          </div>
          <section className="panel">
            <PanelTitle
              title="Compare the selected flow"
              subtitle="Scores use each model’s own scale. Thresholds are fixed."
            />
            {index < 0 ? (
              <p>Choose a valid ID in the inspector.</p>
            ) : (
              <div className="table-wrap">
                <table>
                  <thead>
                    <tr>
                      {["Model", "Score", "T1", "T2", "Decision"].map((h) => (
                        <th key={h}>{h}</th>
                      ))}
                    </tr>
                  </thead>
                  <tbody>
                    {catalog.models.map(({ id, name, t1, t2 }) => (
                      <tr key={id} className={id === model ? "selected" : ""}>
                        <td>{name}</td>
                        <td>{score(results[id].scores[index], id)}</td>
                        <td>{score(t1, id)}</td>
                        <td>{score(t2, id)}</td>
                        <td>
                          <Badge action={results[id].actions[index]} />
                        </td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            )}
          </section>
        </>
      )}
      {tab === "Evaluation" && <Evaluation {...{ data, catalog, model }} />}
      {tab === "Exports" && <Exports {...{ data, catalog, model, reviewed }} />}
      <details className="panel checks">
        <summary>Input checks &amp; model details</summary>
        <p>42 raw fields → 39 scaled values + 154 indicators in the saved feature order.</p>
        <p>
          Unseen categories by field ·{" "}
          {Object.entries(data.unknown)
            .map(([field, count]) => field + " " + integer(count))
            .join(", ")}
          . Rows outside the training range · {integer(data.outside)}.
        </p>
        <p>
          T1 = {spec.t1} · T2 = {spec.t2}. Displayed scores are rounded. Decisions use stored precision.
        </p>
      </details>
    </>
  );
}
