import { useMemo, useState } from "react";
import { ChevronLeft, ChevronRight, Search } from "lucide-react";
import { actions, type Analysis, type Model } from "@/lib/api";
import { integer, reviewStatus, score } from "@/lib/format";
import { Badge, Select } from "./ui";

type Props = {
  data: Analysis;
  model: Model;
  alertsOnly: boolean;
  index: number;
  reviewed: ReadonlySet<number>;
  select: (id: string) => void;
};

export default function DecisionLog({ data, model, alertsOnly, index, reviewed, select }: Props) {
  const { flows } = data;
  const result = data.results[model];
  const options = alertsOnly
    ? ["All alerts", "Open", "Reviewed", "Review", "Simulate block"]
    : ["All flows", ...actions];
  const [filter, setFilter] = useState(options[0]);
  const [page, setPage] = useState(1);
  const indices = useMemo(() => {
    const rows: number[] = [];
    result.actions.forEach((action, i) => {
      if (alertsOnly && action === "Allow") return;
      if (
        filter === "All flows" ||
        filter === "All alerts" ||
        filter === action ||
        filter === reviewStatus(action, flows.id[i], reviewed)
      )
        rows.push(i);
    });
    return rows;
  }, [alertsOnly, result, reviewed, flows, filter]);
  const pages = Math.max(1, Math.ceil(indices.length / 10));
  const current = Math.min(page, pages);
  const start = (current - 1) * 10;
  const rows = indices.slice(start, start + 10);
  return (
    <section className="panel log">
      <div className="toolbar">
        <h2>{alertsOnly ? "Alert queue" : "Decision log"}</h2>
        <div className="filters">
          <Select
            aria-label="Filter decisions"
            value={filter}
            onChange={(e) => {
              setFilter(e.target.value);
              setPage(1);
            }}
          >
            {options.map((option) => (
              <option key={option}>{option}</option>
            ))}
          </Select>
          <div className="pager">
            <button
              aria-label="Previous page"
              disabled={current === 1}
              onClick={() => setPage(current - 1)}
            >
              <ChevronLeft size={17} />
            </button>
            <div>
              <input
                type="number"
                key={current}
                aria-label="Page"
                min={1}
                max={pages}
                defaultValue={current}
                style={{ width: Math.max(2, String(current).length + 1) + "ch" }}
                onFocus={(e) => e.target.select()}
                onKeyDown={(e) => {
                  if (e.key === "Enter") e.currentTarget.blur();
                }}
                onBlur={(e) => {
                  const requested = Math.trunc(e.target.valueAsNumber);
                  const safe = requested >= 1 && requested <= pages ? requested : current;
                  e.target.value = String(safe);
                  setPage(safe);
                }}
              />{" "}
              / {integer(pages)}
            </div>
            <button
              aria-label="Next page"
              disabled={current === pages}
              onClick={() => setPage(current + 1)}
            >
              <ChevronRight size={17} />
            </button>
          </div>
        </div>
      </div>
      {rows.length === 0 ? (
        <p className="muted">No rows match this filter.</p>
      ) : (
        <>
          <div className="table-wrap">
            <table>
              <thead>
                <tr>
                  {["Flow ID", "Protocol", "Service", "Model score", "Decision", "Status"].map((h) => (
                    <th key={h}>{h}</th>
                  ))}
                </tr>
              </thead>
              <tbody>
                {rows.map((i) => {
                  const id = flows.id[i];
                  const action = result.actions[i];
                  const status = reviewStatus(action, id, reviewed);
                  return (
                    <tr
                      key={id}
                      className={i === index ? "selected" : undefined}
                      onClick={() => select(String(id))}
                    >
                      <td>
                        <button className="row-id" aria-label={`Inspect flow ${id}`}>
                          {id}
                        </button>
                      </td>
                      <td className="flow-text">{flows.proto[i].toUpperCase()}</td>
                      <td className="flow-text">{flows.service[i]}</td>
                      <td>{score(result.scores[i], model)}</td>
                      <td>
                        <Badge action={action} />
                      </td>
                      <td>{status === "Not applicable" ? "—" : status}</td>
                    </tr>
                  );
                })}
              </tbody>
            </table>
          </div>
          <div className="toolbar footer">
            <span className="caption">
              {integer(start + 1)}–{integer(start + rows.length)} of {integer(indices.length)}
            </span>
            {alertsOnly && (
              <button onClick={() => select(String(flows.id[rows[0]]))}>
                <Search size={15} />
                Inspect first match
              </button>
            )}
          </div>
        </>
      )}
    </section>
  );
}
