import {
  ChartColumnIncreasing,
  ClipboardCheck,
  Download,
  House,
  Upload,
  SlidersHorizontal,
} from "lucide-react";
import { sources, type Catalog, type Model, type ModelSpec, type Source } from "@/lib/api";
import { score } from "@/lib/format";
import { Select } from "./ui";

const tabs = [
  { title: "Overview", icon: House },
  { title: "Alert Review", icon: ClipboardCheck },
  { title: "Evaluation", icon: ChartColumnIncreasing },
  { title: "Exports", icon: Download },
] as const;
export type Tab = (typeof tabs)[number]["title"];

type Props = {
  tab: Tab;
  onTab: (tab: Tab) => void;
  source: Source;
  onSource: (source: Source) => void;
  file: File | null;
  onFile: (file: File) => void;
  catalog: Catalog | null;
  spec?: ModelSpec;
  onModel: (id: Model) => void;
};

export default function Sidebar({
  tab,
  onTab,
  source,
  onSource,
  file,
  onFile,
  catalog,
  spec,
  onModel,
}: Props) {
  return (
    <aside>
      <div className="brand">
        <span className="shield" />
        <div>
          DeepGuard AI<small>Network analysis</small>
        </div>
      </div>
      <nav aria-label="Workspace">
        {tabs.map(({ title, icon: Icon }) => (
          <button
            key={title}
            aria-current={tab === title ? "page" : undefined}
            onClick={() => onTab(title)}
          >
            <Icon size={21} strokeWidth={1.8} />
            {title}
          </button>
        ))}
      </nav>
      <section className="settings">
        <h2 className="small-title">Analysis settings</h2>
        <label>
          Flow source
          <Select value={source} onChange={(event) => onSource(event.target.value as Source)}>
            {Object.entries(sources).map(([value, name]) => (
              <option key={value} value={value}>
                {name}
              </option>
            ))}
          </Select>
        </label>
        {source === "upload" && (
          <div className="upload">
            <label className="button">
              <Upload size={16} />
              {file ? "Replace CSV" : "Choose CSV"}
              <input
                type="file"
                accept=".csv,text/csv"
                aria-label="Upload a flow table"
                onChange={(event) => {
                  const chosen = event.target.files?.[0];
                  if (chosen) onFile(chosen);
                  event.target.value = "";
                }}
              />
            </label>
            {file && <span className="filename">{file.name}</span>}
            <a href="/api/downloads/features-only.csv" download>
              CSV template
            </a>
          </div>
        )}
        <label>
          Detection model
          <Select
            value={spec?.id ?? ""}
            disabled={!spec}
            onChange={(event) => onModel(event.target.value as Model)}
          >
            {!spec && <option value="">Loading models…</option>}
            {catalog?.models.map((m) => (
              <option key={m.id} value={m.id}>
                {m.name}
              </option>
            ))}
          </Select>
        </label>
        {spec && (
          <section className="thresholds">
            <h3 className="small-title">
              <SlidersHorizontal size={14} />
              Fixed thresholds
            </h3>
            <div>
              T1 · Review <b>{score(spec.t1, spec.id)}</b>
            </div>
            <div>
              T2 · Simulate block <b>{score(spec.t2, spec.id)}</b>
            </div>
          </section>
        )}
      </section>
      <div className="offline">
        <span className="shield" />
        <div>
          <b>Offline simulation</b>
          <p>Recorded flows only. No traffic is captured or blocked.</p>
        </div>
      </div>
    </aside>
  );
}
