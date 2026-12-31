import { ChevronDown } from "lucide-react";
import { actions, type Action } from "@/lib/api";

const colors = ["allow", "review", "block"];
export const tone = (action: Action) => colors[actions.indexOf(action)];

export function Badge({ action }: { action: Action }) {
  return <span className={`badge ${tone(action)}`}>{action}</span>;
}

export function Select({ children, ...props }: React.SelectHTMLAttributes<HTMLSelectElement>) {
  return (
    <span className="select">
      <select {...props}>{children}</select>
      <ChevronDown size={16} aria-hidden />
    </span>
  );
}

type Tile = { title: string; value: string; detail: string; color: string };

export function Tiles({ items }: { items: Tile[] }) {
  return (
    <div className="tiles">
      {items.map(({ title, value, detail, color }) => (
        <section className="panel tile" key={title}>
          <h2 className="small-title">
            <i className={`dot ${color}`} />
            {title}
          </h2>
          <strong>{value}</strong>
          <span className="muted">{detail}</span>
        </section>
      ))}
    </div>
  );
}

export function PanelTitle({ title, subtitle }: { title: string; subtitle?: string }) {
  return (
    <div>
      <h2>{title}</h2>
      {subtitle && <p className="muted">{subtitle}</p>}
    </div>
  );
}
