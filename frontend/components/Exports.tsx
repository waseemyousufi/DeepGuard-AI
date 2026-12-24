import { Download } from "lucide-react";
import type { Analysis, Catalog, Model } from "@/lib/api";
import { downloadDecisions, downloadMetrics } from "@/lib/exports";
import { PanelTitle } from "./ui";

type Props = { data: Analysis; catalog: Catalog; model: Model; reviewed: ReadonlySet<number> };

function DownloadLink({ file, title }: { file: string; title: string }) {
  return (
    <a className="button" href={`/api/downloads/${file}`} download={file}>
      <Download size={16} />
      {title}
    </a>
  );
}

export default function Exports({ data, catalog, model, reviewed }: Props) {
  return (
    <>
      <section className="panel exports">
        <PanelTitle
          title="Decision log"
          subtitle="Flow ID, model, score, action, threshold rule and review status. Labels and raw traffic are excluded."
        />
        <div>
          <button onClick={() => downloadDecisions(data, model, reviewed, false)}>
            <Download size={16} />
            All decisions
          </button>
          <button onClick={() => downloadDecisions(data, model, reviewed, true)}>
            <Download size={16} />
            Open alerts
          </button>
        </div>
      </section>
      <section className="panel exports">
        <PanelTitle
          title="Evaluation report"
          subtitle="Counts, thresholds and rates for all three models on this file. Rates are stored as fractions."
        />
        {data.flows.label ? (
          <div>
            <button onClick={() => downloadMetrics(data, catalog)}>
              <Download size={16} />
              Model comparison
            </button>
          </div>
        ) : (
          <p className="muted">Evaluation requires a label column.</p>
        )}
      </section>
      <section className="panel exports">
        <PanelTitle title="Input samples" subtitle="Use either example with Upload CSV." />
        <div>
          <DownloadLink file="sample-flows.csv" title="12 labeled flows" />
          <DownloadLink file="features-only.csv" title="42 features only" />
        </div>
      </section>
      <section className="panel exports">
        <PanelTitle
          title="Archived evaluation reports"
          subtitle="Original UNSW-NB15 experiment results, independent of the selected file."
        />
        <div>
          <DownloadLink file="test-metrics.csv" title="Test metrics" />
          <DownloadLink file="validation.csv" title="Validation" />
          <DownloadLink file="unmatched-test.csv" title="Unmatched test flows" />
        </div>
      </section>
    </>
  );
}
