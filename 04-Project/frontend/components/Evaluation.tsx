import type { Analysis, Catalog, Model } from "@/lib/api";
import { integer, percent } from "@/lib/format";
import { PanelTitle, Tiles } from "./ui";

type Props = { data: Analysis; catalog: Catalog; model: Model };

export default function Evaluation({ data, catalog, model }: Props) {
  const { metrics: m, categories } = data.results[model];
  if (!m)
    return (
      <section className="panel message">
        <h2>This file has no label column</h2>
        <p>Predictions are available. Evaluation requires 0 for normal and 1 for attack.</p>
      </section>
    );
  const exceeds = (m.fpr ?? 0) > catalog.alert_limit || (m.false_block_rate ?? 0) > catalog.block_limit;
  return (
    <>
      <Tiles
        items={[
          { title: "Recall", value: percent(m.recall), detail: "Attacks detected", color: "allow" },
          {
            title: "Precision",
            value: percent(m.precision),
            detail: "Alerts that were attacks",
            color: "blue",
          },
          {
            title: "False positive rate",
            value: percent(m.fpr),
            detail: "Normal flows flagged",
            color: "block",
          },
          {
            title: "False block rate",
            value: percent(m.false_block_rate),
            detail: "Normal flows at T2",
            color: "review",
          },
        ]}
      />
      {exceeds && (
        <p className="note">
          This model exceeds at least one validation target on this file. The targets were{" "}
          {percent(catalog.alert_limit, 0)} for false alerts and {percent(catalog.block_limit, 0)} for
          false simulated blocks. Thresholds remain fixed.
        </p>
      )}
      <div className="matrices">
        <section className="panel">
          <PanelTitle
            title="Confusion matrix"
            subtitle="T1 counts Review and Simulate block as alerts."
          />
          <div className="table-wrap">
            <table>
              <thead>
                <tr>
                  <th>Actual</th>
                  <th>No alert</th>
                  <th>Alert</th>
                </tr>
              </thead>
              <tbody>
                <tr>
                  <td>Normal</td>
                  <td>{integer(m.TN)} TN</td>
                  <td>{integer(m.FP)} FP</td>
                </tr>
                <tr>
                  <td>Attack</td>
                  <td>{integer(m.FN)} FN</td>
                  <td>{integer(m.TP)} TP</td>
                </tr>
              </tbody>
            </table>
          </div>
        </section>
        <section className="panel">
          <PanelTitle title="Simulated prevention" subtitle="T2 is the stricter decision threshold." />
          <div className="table-wrap">
            <table>
              <thead>
                <tr>
                  <th>Actual</th>
                  <th>Below T2</th>
                  <th>At or above T2</th>
                </tr>
              </thead>
              <tbody>
                <tr>
                  <td>Normal</td>
                  <td>{integer(m.TN + m.FP - m.normal_blocks)}</td>
                  <td>{integer(m.normal_blocks)}</td>
                </tr>
                <tr>
                  <td>Attack</td>
                  <td>{integer(m.TP + m.FN - m.attack_blocks)}</td>
                  <td>{integer(m.attack_blocks)}</td>
                </tr>
              </tbody>
            </table>
          </div>
        </section>
      </div>
      <section className="panel">
        <PanelTitle
          title="Model comparison"
          subtitle="N/A means a required class or denominator is missing."
        />
        <div className="table-wrap">
          <table>
            <thead>
              <tr>
                {["Model", "Accuracy", "Recall", "Precision", "F1", "FPR", "ROC-AUC"].map((h) => (
                  <th key={h}>{h}</th>
                ))}
              </tr>
            </thead>
            <tbody>
              {catalog.models.map(({ id, name }) => {
                const row = data.results[id].metrics!;
                return (
                  <tr key={id} className={id === model ? "selected" : ""}>
                    <td>{name}</td>
                    <td>{percent(row.accuracy)}</td>
                    <td>{percent(row.recall)}</td>
                    <td>{percent(row.precision)}</td>
                    <td>{percent(row.f1)}</td>
                    <td>{percent(row.fpr)}</td>
                    <td>{row.roc_auc?.toFixed(5) ?? "N/A"}</td>
                  </tr>
                );
              })}
            </tbody>
          </table>
        </div>
      </section>
      {categories.length > 0 && (
        <section className="panel">
          <PanelTitle
            title="Detection by recorded category"
            subtitle="Categories come from the label file and are excluded from model inputs."
          />
          <div className="table-wrap">
            <table>
              <thead>
                <tr>
                  <th>Category</th>
                  <th>Detected</th>
                  <th>Attacks</th>
                  <th>Recall</th>
                </tr>
              </thead>
              <tbody>
                {categories.map((row) => (
                  <tr key={row.category}>
                    <td className="flow-text">{row.category}</td>
                    <td>{integer(row.detected)}</td>
                    <td>{integer(row.attacks)}</td>
                    <td>
                      <progress max="1" value={row.recall} aria-label={row.category + " recall"} />
                      {percent(row.recall)}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </section>
      )}
    </>
  );
}
