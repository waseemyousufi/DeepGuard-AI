import { useMemo, useState } from "react";
import { actions, type Action } from "@/lib/api";
import { integer, percent } from "@/lib/format";
import { PanelTitle, tone } from "./ui";

// Match views.distribution: group consecutive input rows, never sort by label.
function distribution(values: Action[]) {
  const n = values.length;
  const k = Math.min(n, 52);
  return Array.from({ length: k }, (_, i) => {
    const first = Math.floor((i * n) / k);
    const end = Math.floor(((i + 1) * n) / k);
    const counts = [0, 0, 0];
    for (let row = first; row < end; row++) counts[actions.indexOf(values[row])]++;
    return {
      label: first + 1 === end ? `Row ${integer(end)}` : `Rows ${integer(first + 1)}–${integer(end)}`,
      counts,
      size: end - first,
    };
  });
}

export default function DecisionMix({ values }: { values: Action[] }) {
  const groups = useMemo(() => distribution(values), [values]);
  const [active, setActive] = useState<number | null>(null);
  const current = active === null ? null : groups[active];
  return (
    <section className="panel chart">
      <div className="toolbar">
        <PanelTitle title="Decision mix" subtitle="Share of each decision across consecutive rows" />
        <div className="legend">
          {actions.map((action) => (
            <span key={action}>
              <i className={`dot ${tone(action)}`} />
              {action}
            </span>
          ))}
        </div>
      </div>
      <div className="plot">
        {[100, 75, 50, 25, 0].map((tick) => (
          <div key={tick} className="tick" style={{ bottom: tick + "%" }}>
            <span>{tick}%</span>
          </div>
        ))}
        <div className="bars" onMouseLeave={() => setActive(null)}>
          {groups.map(({ label, counts, size }, i) => (
            <div
              className="bar"
              key={i}
              onMouseEnter={() => setActive(i)}
              onClick={() => setActive(i)}
              tabIndex={i === (active ?? 0) ? 0 : -1}
              role="img"
              onKeyDown={(event) => {
                const target = event.currentTarget;
                if (event.key === "ArrowRight")
                  (target.nextElementSibling as HTMLElement | null)?.focus();
                if (event.key === "ArrowLeft")
                  (target.previousElementSibling as HTMLElement | null)?.focus();
                if (event.key === "Escape") target.blur();
              }}
              onFocus={() => setActive(i)}
              onBlur={() => setActive(null)}
              aria-label={`${label}. ${actions.map((a, j) => a + " " + counts[j]).join(", ")}`}
            >
              {actions.map((action, j) => (
                <div
                  key={action}
                  className={tone(action)}
                  style={{ height: (counts[j] / size) * 100 + "%" }}
                />
              ))}
            </div>
          ))}
        </div>
        {current && active !== null && (
          <div
            className="tooltip"
            style={{ left: `clamp(102px, ${((active + 0.5) / groups.length) * 100}%, 100% - 102px)` }}
          >
            <b>{current.label}</b>
            {actions.map((action, j) => (
              <div key={action}>
                <span>{action}</span>
                {integer(current.counts[j])} · {percent(current.counts[j] / current.size)}
              </div>
            ))}
          </div>
        )}
      </div>
      <div className="caption">
        Row 1 to {integer(values.length)} · {groups.length} {groups.length === 1 ? "group" : "groups"} ·
        Hover for counts.
      </div>
    </section>
  );
}
