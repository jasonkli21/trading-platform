import { useState, type ReactNode } from "react";
import { type S, useRemote, Loading, money, date } from "./shared";

type Point = { day: string; values: (string | null)[]; event?: string };
type Axis = { name: string; unit: string; labels: string[]; rows: Point[] };
const palette = ["#14574D", "#35579B", "#854900"];
function Plot({
  axis,
  index,
  pick,
  hidden,
}: {
  axis: Axis;
  index: number;
  pick: (i: number) => void;
  hidden: number[];
}) {
  const { rows, unit } = axis;
  const xs = rows.map((r) => Date.parse(r.day));
  const x = (i: number) =>
    108 + ((xs[i] - xs[0]) * 478) / (xs.at(-1)! - xs[0] || 1);
  const all = rows.flatMap((r) =>
    r.values.flatMap((v, i) =>
      v == null || hidden.includes(i) ? [] : [Number(v)],
    ),
  );
  if (!all.length) return <p>{axis.name} unavailable in this range.</p>;
  const low = Math.min(...all),
    high = Math.max(...all);
  const y = (v: number) =>
    high === low ? 94 : 164 - ((v - low) * 146) / (high - low);
  const fmt = (v: number) =>
    unit === "fraction"
      ? (v * 100).toFixed(2) + "%"
      : v.toLocaleString("en-US", {
          maximumSignificantDigits: 4,
          notation: Math.abs(v) >= 10000 ? "compact" : "standard",
        });
  function nearest(client: number, rect: DOMRect) {
    const px = ((client - rect.left) * 606) / rect.width;
    return rows.reduce(
      (best, _, i) => (Math.abs(px - x(i)) < Math.abs(px - x(best)) ? i : best),
      0,
    );
  }
  return (
    <figure>
      <figcaption>
        {axis.name} · {unit === "fraction" ? "%" : unit} ·{" "}
        {rows.filter((r) => r.values.every((v) => v != null)).length}/
        {rows.length} complete
      </figcaption>
      <svg
        className="plot"
        viewBox="0 0 606 202"
        role="img"
        aria-label={axis.name + " · use date controls or exact table"}
        onClick={(e) =>
          pick(nearest(e.clientX, e.currentTarget.getBoundingClientRect()))
        }
      >
        {[...new Set([low, (low + high) / 2, high])].map((v) => (
          <g key={v}>
            <line x1="108" x2="586" y1={y(v)} y2={y(v)} stroke="#ccd6d0" />
            <text x="102" y={y(v) + 5} textAnchor="end">
              {fmt(v)}
            </text>
          </g>
        ))}
        {axis.labels.map((label, j) =>
          hidden.includes(j) ? null : (
            <path
              key={label}
              fill="none"
              stroke={palette[j]}
              strokeWidth="2.5"
              strokeDasharray={j === 1 ? "7 4" : undefined}
              d={rows
                .map((r, i) =>
                  r.values[j] == null
                    ? ""
                    : (i && rows[i - 1].values[j] != null ? "L" : "M") +
                      x(i) +
                      " " +
                      y(Number(r.values[j])),
                )
                .join(" ")}
            />
          ),
        )}
        {rows.map((r, i) =>
          r.event || r.values.some((v) => v == null) ? (
            <path
              key={r.day}
              d={"M" + x(i) + " 6v15"}
              stroke="#854900"
              strokeWidth={3}
            />
          ) : null,
        )}
        <line x1={x(index)} x2={x(index)} y1="10" y2="170" stroke="#1b312e" />
        {rows[index].values.map((v, i) =>
          v == null || hidden.includes(i) ? null : (
            <circle
              key={i}
              cx={x(index)}
              cy={y(Number(v))}
              r="5"
              fill={palette[i]}
            />
          ),
        )}
        <text x="108" y="194">
          {rows[0].day}
        </text>
        <text x="586" y="194" textAnchor="end">
          {rows.at(-1)?.day}
        </text>
      </svg>
    </figure>
  );
}
// All panels share one date index and one data table. No network reads on selection.
export function Inspector({
  axes,
  source,
  label = "Inspect date",
}: {
  label?: string;
  axes: Axis[];
  source: (index: number) => ReactNode;
}) {
  const rows = axes[0].rows;
  const [show, expand] = useState(false);
  const [pin, pick] = useState<number>();
  const [hidden, toggle] = useState<number[]>([]);
  if (!rows.length) return <p>No eligible dates for this range.</p>;
  const i = Math.min(pin ?? rows.length - 1, rows.length - 1),
    row = rows[i];
  return (
    <section
      className="inspector"
      onKeyDown={(e) => {
        if (e.key === "Escape") pick(undefined);
      }}
    >
      {axes[0].labels.length > 1 && (
        <div className="line">
          {axes[0].labels.map((name, j) => (
            <button
              key={name}
              aria-pressed={!hidden.includes(j)}
              onClick={() =>
                toggle(hidden.includes(j) ? hidden.filter((h) => h !== j) : [j])
              }
            >
              {j ? "┄" : "━"} {name}
            </button>
          ))}
        </div>
      )}
      {axes.map((axis) => (
        <Plot
          key={axis.name}
          axis={axis}
          index={i}
          pick={pick}
          hidden={hidden}
        />
      ))}
      <input
        aria-label={label}
        type="range"
        min={0}
        max={rows.length - 1}
        value={i}
        aria-valuetext={row.day}
        onChange={(e) => pick(+e.target.value)}
      />
      <div className="line">
        <button disabled={!i} onClick={() => pick(i - 1)}>
          Previous date
        </button>
        <button disabled={i === rows.length - 1} onClick={() => pick(i + 1)}>
          Next date
        </button>
        <button
          onClick={() => {
            pick(undefined);
            toggle([]);
          }}
        >
          Clear selection
        </button>
      </div>
      <div className="readout" aria-live="polite">
        <strong>
          {row.day} {row.event}
        </strong>
        {axes.map((a) => (
          <div key={a.name}>
            {a.name} ·{" "}
            {a.rows[i].values.map((v, j) =>
              hidden.includes(j) ? null : (
                <span key={j}>
                  {a.labels[j]}{" "}
                  {v == null
                    ? "Gap"
                    : a.unit === "fraction"
                      ? (Number(v) * 100).toFixed(2) + "%"
                      : a.unit === "USD"
                        ? money(v)
                        : v + " " + a.unit}{" "}
                </span>
              ),
            )}
          </div>
        ))}
      </div>
      {rows.some((r) => r.event) && (
        <label>
          Events · amber marks
          <select
            value={row.event ? i : ""}
            onChange={(e) => pick(+e.target.value)}
          >
            <option value="" disabled>
              Choose event
            </option>
            {rows.map(
              (r, k) =>
                r.event && (
                  <option key={r.day} value={k}>
                    {r.day} — {r.event}
                  </option>
                ),
            )}
          </select>
        </label>
      )}
      {source(i)}
      <details onToggle={(e) => expand(e.currentTarget.open)}>
        <summary>Exact values and sources</summary>
        {show && (
          <div
            className="scroll"
            tabIndex={0}
            role="region"
            aria-label="Exact rows · scroll across for all series"
          >
            <table>
              <thead>
                <tr>
                  <th>Session</th>
                  {axes.map((a) =>
                    a.labels.map((l) => (
                      <th key={l + a.name}>
                        {l} · {a.name} ({a.unit})
                      </th>
                    )),
                  )}
                  <th>Event</th>
                </tr>
              </thead>
              <tbody>
                {rows.map((r, k) => (
                  <tr key={r.day} className={k === i ? "chosen" : ""}>
                    <th>
                      <button aria-pressed={k === i} onClick={() => pick(k)}>
                        {r.day}
                      </button>
                    </th>
                    {axes.map((a) =>
                      a.rows[k].values.map((v, j) => (
                        <td key={a.name + j}>{v ?? "Gap"}</td>
                      )),
                    )}
                    <td>{r.event}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </details>
    </section>
  );
}
function Source({ r }: { r: S["Observation"] }) {
  return (
    <details>
      <summary>Source · {r.day}</summary>
      <p>
        {r.event} · release {date(r.released)} · local confirmation{" "}
        {date(r.confirmed)}
      </p>
      <small>{r.source ?? "No eligible record"}</small>
      <dl>
        {Object.entries(r.fields).map(([k, v]) => (
          <div key={k}>
            <dt>{k}</dt>
            <dd>{v ?? "Unavailable"}</dd>
          </div>
        ))}
      </dl>
    </details>
  );
}
export function MarketCharts({
  data,
  asset,
  frozen,
}: {
  data: S["HistoryView"];
  asset: string;
  frozen: string;
}) {
  const q = data.request;
  const params = new URLSearchParams({
    asset,
    mode: q.mode!,
    day: q.day,
    cutoff: q.cutoff,
    version: String(data.version),
  });
  if (frozen) params.set("frozen", frozen);
  const { data: result, error } = useRemote<S["Series"]>(
    "dashboard/series?" + params,
  );
  const [limit, set] = useState(60);
  if (!result) return <Loading error={error} />;
  const prices = result.prices.slice(-limit),
    quarters = result.quarters;
  const axis = (
    name: string,
    unit: string,
    points: S["Observation"][],
    field?: string,
  ): Axis => ({
    name,
    unit,
    labels: [asset],
    rows: points.map((r) => ({
      day: r.day,
      event: r.event,
      values: [field ? (r.fields[field] ?? null) : r.value],
    })),
  });
  return (
    <section className="paper">
      <h3>{asset} · raw closes</h3>
      <small>
        Retrospective at one cutoff · {q.mode} · {date(q.cutoff)}. Splits and
        distributions can move raw prices. Missing sessions break the line.
      </small>
      <div className="line">
        {[20, 60, 252].map((n) => (
          <button key={n} aria-pressed={limit === n} onClick={() => set(n)}>
            {n} sessions
          </button>
        ))}
        <button onClick={() => set(60)}>Reset range</button>
      </div>
      <Inspector
        key={limit}
        axes={[axis("Close", "USD", prices)]}
        source={(i) => <Source r={prices[i]} />}
      />
      {quarters.length ? (
        <>
          <h3>Reported quarters</h3>
          <p>
            Latest eligible filing for each fiscal period. P/E uses the
            quarter-end close and four consecutive quarters of income. Missing
            share basis or nonpositive income prevents valuation.
          </p>
          <Inspector
            axes={[
              axis("Sales", "USD M", quarters),
              axis(
                "Operating margin",
                "fraction",
                quarters,
                "operating_margin",
              ),
              axis("Trailing P/E", "×", quarters, "pe"),
            ]}
            source={(i) => <Source r={quarters[i]} />}
          />
        </>
      ) : (
        <p>No eligible issuer fundamentals. Fund statements are unsupported.</p>
      )}
    </section>
  );
}
export function Paths({ id, names }: { id: string; names: string[] }) {
  const { data, error } = useRemote<S["PathView"]>("dashboard/paths/" + id);
  const [choice, choose] = useState(names[1]);
  if (!data) return <Loading error={error} />;
  const labels = [names[0], choice],
    left = data.paths[labels[0]],
    right = data.paths[choice];
  if (
    !left ||
    !right ||
    left.length !== right.length ||
    left.some((r, i) => r.day !== right[i].day)
  )
    return <p>Paths do not align.</p>;
  function axis(name: string, unit: string, field: "nav" | "drawdown"): Axis {
    return {
      name,
      unit,
      labels,
      rows: left.map((r, i) => ({
        day: r.day,
        values: [r[field], right[i][field]],
        event: data?.decisions[r.day],
      })),
    };
  }
  return (
    <section>
      <h3>Same capital, different policies</h3>
      <small>
        {data.mode} · regular closes · 5 bp per side, no additional delay.
        Positive drawdown is loss from peak.
      </small>
      <label>
        Reference policy
        <select value={choice} onChange={(e) => choose(e.target.value)}>
          {names.slice(1).map((n) => (
            <option key={n}>{n}</option>
          ))}
        </select>
      </label>
      <p>
        {labels[0]} finished{" "}
        {Number(left.at(-1)?.nav) > Number(right.at(-1)?.nav)
          ? "ahead of"
          : Number(left.at(-1)?.nav) === Number(right.at(-1)?.nav)
            ? "level with"
            : "behind"}{" "}
        {choice}. A single comparison cannot establish an advantage.
      </p>
      <Inspector
        key={choice}
        axes={[
          axis("Closing equity", "USD", "nav"),
          axis("Drawdown", "fraction", "drawdown"),
        ]}
        source={(i) => (
          <details>
            <summary>Ledger · {left[i].day}</summary>
            {[left[i], right[i]].map((r, k) => (
              <p key={k}>
                {labels[k]} · cash {money(r.cash)} · receivable{" "}
                {money(r.receivable)} · unsettled {money(r.unsettled)}
              </p>
            ))}
            {data.decisions[left[i].day] && (
              <a
                href={
                  "/v1/strategies/" +
                  id +
                  "/evidence?day=" +
                  left[i].day +
                  "&path=" +
                  encodeURIComponent(labels[0])
                }
              >
                Frozen decision evidence
              </a>
            )}
            <small>
              Snapshot {data.snapshot} · result {data.artifact}
            </small>
          </details>
        )}
      />
    </section>
  );
}
export function Universe({
  members,
  asset,
  pick,
}: {
  members: S["Member"][];
  asset: string;
  pick: (a: string) => void;
}) {
  const [group, filter] = useState("All"),
    [window, horizon] = useState("20"),
    [order, sort] = useState(-1);
  const metric = "return_" + window;
  const value = (m: S["Member"]) => m.values[metric];
  const ranked = members
    .filter((m) => group === "All" || m.sector === group)
    .sort((a, b) =>
      value(a) == null
        ? value(b) == null
          ? 0
          : 1
        : value(b) == null
          ? -1
          : order * (Number(value(a)) - Number(value(b))),
    );
  function format(n?: string | null) {
    return n == null
      ? "Gap"
      : Number(n).toLocaleString("en-US", {
          style: "percent",
          signDisplay: "exceptZero",
          minimumFractionDigits: 2,
        });
  }
  return (
    <section className="paper">
      <h2>Covered markets</h2>
      <p>
        {ranked.filter((m) => value(m) != null).length}/{ranked.length} usable ·
        adjusted total return over {window} XNYS sessions. Equal tiles, darker
        beyond ±5%. Gray means missing or excluded.
      </p>
      <div className="line">
        <label>
          Group
          <select value={group} onChange={(e) => filter(e.target.value)}>
            {["All", ...new Set(members.map((m) => m.sector))].map((k) => (
              <option key={k}>{k}</option>
            ))}
          </select>
        </label>
        <label>
          Sessions
          <select value={window} onChange={(e) => horizon(e.target.value)}>
            <option>20</option>
            <option>60</option>
          </select>
        </label>
        <button
          onClick={() => {
            sort(-1);
            filter("All");
            horizon("20");
          }}
        >
          Reset filters
        </button>
      </div>
      <div className="heat">
        {ranked.map((m) => {
          const v = value(m),
            n = Number(v);
          return (
            <button
              key={m.security}
              aria-pressed={asset === m.security}
              onClick={() => pick(m.security)}
              className={
                v == null
                  ? "gap"
                  : n > 0.05
                    ? "rise"
                    : n > 0
                      ? "gain"
                      : n < -0.05
                        ? "fall"
                        : n < 0
                          ? "loss"
                          : ""
              }
            >
              {m.symbol}
              {m.symbol !== m.security ? " · " + m.security : ""}
              <strong>{format(v)}</strong>
            </button>
          );
        })}
      </div>
      <details>
        <summary>Ranked security table</summary>
        <div
          className="scroll"
          tabIndex={0}
          role="region"
          aria-label="Universe returns"
        >
          <table>
            <thead>
              <tr>
                <th>Security</th>
                <th aria-sort={order < 0 ? "descending" : "ascending"}>
                  <button onClick={() => sort(-order)}>
                    Return {order < 0 ? "↓" : "↑"}
                  </button>
                </th>
                <th>Coverage</th>
              </tr>
            </thead>
            <tbody>
              {ranked.map((m) => (
                <tr
                  key={m.security}
                  className={m.security === asset ? "chosen" : ""}
                >
                  <th>
                    <button
                      aria-pressed={asset === m.security}
                      onClick={() => pick(m.security)}
                    >
                      {m.security} · {m.symbol}
                    </button>
                  </th>
                  <td>{format(value(m))}</td>
                  <td>
                    {m.status} · {m.valid}/{m.expected}
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </details>
    </section>
  );
}
