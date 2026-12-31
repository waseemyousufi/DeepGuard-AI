"use client";

import { useEffect, useState } from "react";
import { LoaderCircle } from "lucide-react";
import { analyze, getCatalog, type Analysis, type Catalog, type Model, type Source } from "@/lib/api";
import Sidebar, { type Tab } from "@/components/Sidebar";
import Workspace from "@/components/Workspace";

type Selection = { source: Source; file: File | null };
type Result = { selection: Selection; data?: Analysis; error?: string };

export default function Dashboard() {
  const [tab, setTab] = useState<Tab>("Overview");
  const [selection, setSelection] = useState<Selection>({ source: "test", file: null });
  const [catalog, setCatalog] = useState<Catalog | null>(null);
  const [catalogError, setCatalogError] = useState("");
  const [model, setModel] = useState<Model>();
  const [result, setResult] = useState<Result>();
  const [retry, setRetry] = useState(0);
  const { source, file } = selection;
  const spec = catalog?.models.find((m) => m.id === (model ?? catalog.primary));

  // Request metadata and the initial run in parallel. A stale response must
  // never replace the selected file, even when a large request finishes late.
  useEffect(() => {
    const controller = new AbortController();
    getCatalog(controller.signal)
      .then(setCatalog)
      .catch((error) => {
        if (!controller.signal.aborted) setCatalogError(error.message);
      });
    return () => controller.abort();
  }, [retry]);

  useEffect(() => {
    if (selection.source === "upload" && !selection.file) return;
    const controller = new AbortController();
    analyze(selection.source, selection.file, controller.signal)
      .then((data) => {
        if (!controller.signal.aborted) setResult({ selection, data });
      })
      .catch((error) => {
        if (!controller.signal.aborted) setResult({ selection, error: error.message });
      });
    return () => controller.abort();
  }, [selection, retry]);

  function choose(next: Selection) {
    setResult(undefined);
    setSelection(next);
  }

  const current = result?.selection === selection ? result : undefined;
  const error = catalogError || current?.error;

  return (
    <div className="dashboard">
      <Sidebar
        tab={tab}
        onTab={setTab}
        source={source}
        onSource={(source) => choose({ source, file: null })}
        file={file}
        onFile={(file) => choose({ source: "upload", file })}
        catalog={catalog}
        spec={spec}
        onModel={setModel}
      />
      <main>
        {error ? (
          <section className="panel message" role="alert">
            <h1>Analysis unavailable</h1>
            <p>{error}</p>
            <button
              onClick={() => {
                setCatalogError("");
                setResult(undefined);
                setRetry((n) => n + 1);
              }}
            >
              Try again
            </button>
          </section>
        ) : source === "upload" && !file ? (
          <section className="panel message">
            <h1>Upload recorded flows</h1>
            <p>
              Choose a UTF-8 CSV with the 42 UNSW-NB15 fields. You can also include id, label and
              attack_cat.
            </p>
            <p>Up to 36 MiB and 200,000 rows. The server processes your file in memory.</p>
            <a href="/api/downloads/features-only.csv" download>
              Download the CSV template
            </a>
          </section>
        ) : current?.data && catalog && spec ? (
          <Workspace data={current.data} tab={tab} catalog={catalog} spec={spec} />
        ) : (
          <div className="loading" role="status">
            <LoaderCircle size={20} />
            Scoring recorded flows with all three models…
          </div>
        )}
      </main>
    </div>
  );
}
