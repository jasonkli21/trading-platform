import { Inspector as PathInspector } from "./plots";
import { useState } from "react";
import {
  type S,
  useRemote,
  Loading,
  Badge,
  money,
  useApp,
  date,
} from "./shared";
import { FileInput, RecordData, useCommand } from "./paper";

export const Percent = (x?: string | null) =>
  x == null
    ? "—"
    : Number(x).toLocaleString("en-US", {
        style: "percent",
        maximumFractionDigits: 2,
      });
function difference(n: number) {
  const points = Math.abs(n) * 100;
  return points === 0
    ? "unchanged"
    : (points < 0.01 ? "<0.01" : points.toFixed(2)) +
        " pts " +
        (n > 0 ? "higher" : "lower");
}
const names: Record<string, string> = {
  higher: "Fixed 20%",
  lower: "Fixed 15%",
  model: "Trend",
  delayed: "Delayed",
  discretionary: "Discretionary",
};

function Register({
  desk,
  parent,
  select,
}: {
  desk: S["Desk"];
  parent?: S["Experiment"];
  select: (id: string) => void;
}) {
  const { send, issue, busy } = useCommand();
  const { close } = useApp();
  const [id, setId] = useState(parent?.dataset || desk.datasets[0].id);
  const data = desk.datasets.find((d) => d.id === id)!;
  const info = data.info;
  return (
    <form
      onSubmit={(e) => {
        e.preventDefault();
        const f = new FormData(e.currentTarget);
        send<S["Ref"]>(
          "experiments",
          {
            parent: parent?.id,
            dataset: id,
            portfolio: f.get("portfolio") || null,
            sample: f.get("sample"),
            start: f.get("start"),
            end: f.get("end"),
            downside: String(+(Number(f.get("downside")) / 100).toFixed(8)),
            sacrifice: String(+(Number(f.get("sacrifice")) / 100).toFixed(8)),
            netting: f.has("netting"),
            sandbox: f.has("sandbox"),
            lookthrough: f.has("lookthrough"),
          },
          (r) => {
            select(r.id);
            close();
          },
        );
      }}
    >
      <p>
        {desk.policy.question} Compare with constant sector exposures of 20% and
        15%. Historical capital starts at $50,000.
      </p>
      <label>
        Daily dataset
        <select value={id} onChange={(e) => setId(e.target.value)}>
          {desk.datasets.map((d) => (
            <option value={d.id} key={d.id}>
              {d.stream} v{d.rev} · {d.info.vintage}
            </option>
          ))}
        </select>
      </label>
      <div key={id} className="stack">
        <p>
          {info.universe.join(" / ")} · {info.count} sessions · {info.events}{" "}
          actions · {info.basis} · lag {info.lag_minutes} min
        </p>
        <div className="fields">
          <label>
            Start
            <input
              required
              type="date"
              name="start"
              defaultValue={info.vintage === "observed" ? info.end : info.start}
            />
          </label>
          <label>
            End
            <input type="date" name="end" required defaultValue={info.end} />
          </label>
        </div>
        <label>
          Sample
          <select name="sample">
            <option>exploratory</option>
            {info.vintage !== "latest" && <option>held-out</option>}
          </select>
        </label>
        <label>
          Forward portfolio
          <select name="portfolio">
            <option value="">Historical study only</option>
            {desk.holdings
              .filter(
                (h, i, a) =>
                  h.fictional &&
                  h.body.universe.join() === info.universe.join() &&
                  a.findIndex((x) => x.body.portfolio === h.body.portfolio) ===
                    i,
              )
              .map((h) => (
                <option key={h.id}>{h.body.portfolio}</option>
              ))}
          </select>
        </label>
        {info.vintage === "synthetic" && (
          <label className="line">
            <input name="sandbox" type="checkbox" />
            Use fictional paper stage with a practice portfolio
          </label>
        )}
      </div>
      <div className="fields">
        {[
          ["downside", "Minimum drawdown improvement"],
          ["sacrifice", "Maximum annual growth loss"],
        ].map(([k, n]) => (
          <label key={k}>
            {n} (points)
            <input
              required
              name={k}
              type="number"
              min="0"
              max="100"
              step=".01"
            />
          </label>
        ))}
      </div>
      <label className="line">
        <input name="netting" type="checkbox" defaultChecked />
        Allow same-event sale proceeds
      </label>
      <label className="line">
        <input name="lookthrough" type="checkbox" />
        Require fund overlap data (unavailable)
      </label>
      <details>
        <summary>Frozen rule and assumptions</summary>
        {Object.values(desk.policy).map((x) => (
          <p key={x}>{x}</p>
        ))}
      </details>
      {issue}
      <button className="primary" disabled={busy}>
        Freeze and queue trial
      </button>
    </form>
  );
}

function Stage({ trial }: { trial: S["Experiment"] }) {
  const { send, busy, issue } = useCommand();
  const [current] = trial.stages;
  const [message, set] = useState("");
  return (
    <details>
      <summary>Stage history and controls</summary>
      {trial.stages.map((s) => (
        <p key={s.rev}>
          <b>{s.name}</b> · {date(s.at)} · {s.actor} · {s.reason} · {s.evidence}
        </p>
      ))}
      {current.name !== "retired" && (
        <form
          onSubmit={(e) => {
            e.preventDefault();
            const f = new FormData(e.currentTarget);
            set("");
            send(
              "experiments/" + trial.id + "/stage",
              Object.fromEntries(f),
              () => set("Stage recorded"),
              current.rev,
            );
          }}
        >
          <label>
            Stage
            <select name="stage">
              {current.name === "suspended" ? (
                <option>resume</option>
              ) : (
                <>
                  <option>suspended</option>
                  {current.name === "exploratory" && <option>shadow</option>}
                  {current.name === "shadow" && <option>paper</option>}
                </>
              )}
              <option>retired</option>
            </select>
          </label>
          <label>
            Reason
            <input minLength={5} required name="reason" />
          </label>
          <label>
            Review evidence
            <input minLength={8} required name="evidence" />
          </label>
          <p>
            Promotion requires qualifying held-out evidence. Retirement is
            permanent.
          </p>
          {issue}
          <button disabled={busy}>Record stage</button>
        </form>
      )}
      <p role="status">{message}</p>
    </details>
  );
}

function Plot({ paths, path }: { paths: S["Results"]["paths"]; path: string }) {
  const alternatives = Object.keys(paths).filter((k) => k !== path);
  const [reference, choose] = useState(alternatives[0]);
  const a = paths[path],
    b = paths[reference];
  if (
    !b ||
    !a.values.length ||
    a.values.length !== b.values.length ||
    a.values.some((v, i) => v.day !== b.values[i].day)
  )
    return <p>No aligned reference available.</p>;
  const labels = [names[path], names[reference]];
  const events = new Map<string, string[]>();
  for (const [j, book] of [a, b].entries())
    for (const e of book.events) {
      const day = String(e.day);
      events.set(day, [...(events.get(day) ?? []), labels[j] + " " + e.kind]);
    }
  const axes = (["wealth", "drawdown"] as const).map((field) => ({
    name: field === "wealth" ? "Time-weighted wealth" : "Drawdown",
    unit: field === "wealth" ? "×" : "fraction",
    labels,
    rows: a.values.map((v, i) => ({
      day: v.day,
      values: [v[field], b.values[i][field]],
      event: events.get(v.day)?.join(" · "),
    })),
  }));
  return (
    <>
      <label>
        Reference ledger
        <select value={reference} onChange={(e) => choose(e.target.value)}>
          {alternatives.map((k) => (
            <option key={k} value={k}>
              {names[k]}
            </option>
          ))}
        </select>
      </label>
      <p>
        Net growth of one dollar with external flows removed. Drawdown measures
        loss from peak. See costs above and select a session to check flows and
        marks.
      </p>
      <PathInspector
        key={reference}
        axes={axes}
        label="Valuation session"
        source={(i) => (
          <>
            {[a, b].map((book, j) => {
              const v = book.values[i];
              return (
                <section key={j}>
                  <b>
                    {labels[j]} · {money(v.nav)}
                  </b>{" "}
                  · Free {money(v.cash)} · Unsettled {money(v.unsettled)} · Due{" "}
                  {money(v.receivable)} · Deposit {money(v.flow)}
                  <RecordData
                    title="Units and closing marks"
                    value={{
                      ...v,
                      events: book.events.filter((e) => e.day === v.day),
                    }}
                  />
                </section>
              );
            })}
          </>
        )}
      />
    </>
  );
}

function Results({ run }: { run: S["Run"] }) {
  const { data, error } = useRemote<S["Results"]>("runs/" + run.id);
  const [path, setPath] = useState("model");
  const { send, busy, issue } = useCommand();
  const [verified, setVerified] = useState("");
  const [offset, move] = useState(0);
  if (!data) return <Loading error={error} />;
  const s = data.summary,
    book = data.paths[path];
  return (
    <>
      <div className="row">
        <h2>
          {s.sample} · {s.vintage}
        </h2>
        <Badge warn={s.verdict !== "met"}>{s.verdict}</Badge>
      </div>
      <p>
        {s.start} – {s.end} · {s.returns} daily returns · {s.eligible} eligible
        · {s.blocked} blocked · {s.expired} expired
      </p>
      {!s.unchanged && (
        <p className="notice">
          Revised history. Prior raw executions remain on their first recorded
          prices.
        </p>
      )}
      <div className="scroll">
        <table>
          <thead>
            <tr>
              {[
                "Path",
                "Net",
                "Growth",
                "Volatility",
                "Drawdown",
                "Underwater",
                "Turnover",
                "Costs",
                "Acted",
                "Blocked",
              ].map((n) => (
                <th key={n}>{n}</th>
              ))}
            </tr>
          </thead>
          <tbody>
            {Object.entries(s.metrics).map(([k, m]) => (
              <tr key={k} className={k === path ? "chosen" : ""}>
                <th>{names[k]}</th>
                <td>{Percent(m.net)}</td>
                <td>{Percent(m.growth)}</td>
                <td>{Percent(m.volatility)}</td>
                <td>{Percent(m.drawdown)}</td>
                <td>{m.underwater ?? "—"}</td>
                <td>{Percent(m.turnover)}</td>
                <td>{money(m.cost)}</td>
                <td>{m.acted}</td>
                <td>{m.blocked}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
      <p>
        Daily time-weighted returns · 252 sessions/year · Longest drawdown in
        sessions · Gross traded ÷ average equity. A dash means insufficient
        history. Annual growth and volatility use 252 sessions. Threshold
        comparisons require 252 returns, 12 eligible months and no gaps after
        warm-up. Instrument coverage and delisted funds are not independently
        verified. The selected universe can bias results.
      </p>
      {Object.entries(s.comparisons).map(([k, c]) => (
        <div key={k}>
          <b>Against {names[k]}</b> ·{" "}
          {c ? (
            <>
              {c.met ? "Met" : "Missed"} · drawdown{" "}
              {difference(-Number(c.reduction))} · annual growth{" "}
              {difference(-Number(c.loss))}
            </>
          ) : (
            "Insufficient evidence"
          )}
        </div>
      ))}
      <section>
        <div className="line">
          <h3>Ledger</h3>
          <select
            aria-label="Ledger"
            value={path}
            onChange={(e) => {
              setPath(e.target.value);
              move(0);
            }}
          >
            {Object.keys(s.metrics).map((k) => (
              <option key={k} value={k}>
                {names[k]}
              </option>
            ))}
          </select>
        </div>
        <p>
          {run.forward
            ? "First recorded raw prices · discretionary fills require a recorded choice."
            : "Scripted discretionary path skips every third signal."}{" "}
          No selection attribution.
        </p>
        <Plot key={path} path={path} paths={data.paths} />
        <details>
          <summary>Ledger events · {book.events.length}</summary>
          {book.events.slice(offset, offset + 10).map((e, i) => (
            <RecordData
              key={i}
              value={e}
              title={[
                e.day,
                e.kind,
                e.asset,
                e.amount != null ? money(String(e.amount)) : "",
              ].join(" ")}
            />
          ))}
          <div className="line controls">
            <button disabled={!offset} onClick={() => move(offset - 10)}>
              Previous
            </button>
            <button
              disabled={offset + 10 >= book.events.length}
              onClick={() => move(offset + 10)}
            >
              Next
            </button>
          </div>
        </details>
        <details>
          <summary>Monthly decisions · {data.signals.length}</summary>
          {data.signals.map((e, i) => (
            <RecordData
              key={i}
              title={[e.day, e.status, e.reason].join(" ")}
              value={e}
            />
          ))}
        </details>
        <details>
          <summary>Sensitivity · 18 combinations</summary>
          <div className="scroll">
            <table>
              <thead>
                <tr>
                  <th>Policy</th>
                  <th>bp</th>
                  <th>Extra days</th>
                  <th>Net</th>
                  <th>Drawdown</th>
                  <th>Costs</th>
                </tr>
              </thead>
              <tbody>
                {data.cells.map((c, i) => (
                  <tr key={i}>
                    <th>{names[c.policy]}</th>
                    <td>{c.bp}</td>
                    <td>{c.delay}</td>
                    <td>{Percent(c.metrics.net)}</td>
                    <td>{Percent(c.metrics.drawdown)}</td>
                    <td>{money(c.metrics.cost)}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </details>
        <section>
          <button
            disabled={busy}
            onClick={() =>
              send<{ digest: string }>(
                "runs/" + run.id + "/replay",
                undefined,
                (v) => setVerified(v.digest),
              )
            }
          >
            {busy ? "Recomputing…" : "Replay offline"}
          </button>
          {issue}
          {verified && <p role="status">Replay matched · {verified}</p>}
        </section>
      </section>
    </>
  );
}

function Inspector({
  trial,
  initial,
}: {
  trial: S["Experiment"];
  initial?: string;
}) {
  const [id, setId] = useState(initial);
  const run = trial.runs.find((r) => r.id === id) ?? trial.runs[0];
  return (
    <div className="card pad">
      <label>
        Run
        <select value={run.id} onChange={(e) => setId(e.target.value)}>
          {trial.runs.map((r) => (
            <option key={r.id} value={r.id}>
              {r.forward ? "Forward" : "Historical"} · {date(r.at)} · {r.state}{" "}
              · {r.id.slice(0, 6)}
            </option>
          ))}
        </select>
      </label>
      <section>
        {run.summary ? (
          <Results key={run.id} run={run} />
        ) : (
          <p role="status">
            {run.state} ·{" "}
            {run.reason ??
              "Waiting for the local paper worker. Refresh to check progress."}
          </p>
        )}
      </section>
    </div>
  );
}

export function Track({ desk }: { desk: S["Desk"] }) {
  const [id, setId] = useState("");
  const trials = desk.trials
    .filter((t) => t.runs.some((r) => r.summary))
    .sort((a, b) => Number(b.runs[0].forward) - Number(a.runs[0].forward));
  const trial = trials.find((t) => t.id === id) ?? trials[0];
  if (!trial)
    return (
      <p>
        Run an <a href="#experiments">experiment</a> to compare five paper
        paths.
      </p>
    );
  return (
    <>
      <h2>Paper portfolios</h2>
      <label>
        Trial
        <select value={trial.id} onChange={(e) => setId(e.target.value)}>
          {trials.map((t) => (
            <option value={t.id} key={t.id}>
              {label(t)}
            </option>
          ))}
        </select>
      </label>
      <Inspector key={trial.id} trial={trial} />
    </>
  );
}
const label = (t: S["Experiment"]) =>
  t.spec.info.stream + " v" + t.spec.info.revision + " · " + t.id.slice(0, 6);

export function Workbench({ desk }: { desk: S["Desk"] }) {
  const { open } = useApp();
  const { issue, send, busy } = useCommand();
  const [selected, set] = useState("");
  const t =
    desk.trials.find((x) => x.id === selected) ??
    desk.trials.find((x) =>
      x.runs.some((r) => r.summary && r.summary.returns >= 252),
    ) ??
    desk.trials[0];
  const [message, notice] = useState("");
  const register = (parent?: S["Experiment"]) =>
    open({
      title: parent ? "Register a child trial" : "Register a trial",
      content: <Register desk={desk} parent={parent} select={set} />,
    });
  const collect = (v?: unknown) =>
    send(v === undefined ? "datasets/example" : "datasets", v, () =>
      notice("Daily series available. Review coverage before registering."),
    );
  return (
    <>
      <div className="row">
        <h2>Monthly trend</h2>
        <button
          className="primary"
          disabled={!desk.enabled || !desk.datasets.length}
          onClick={() => register()}
        >
          Register trial
        </button>
      </div>
      <details open={!desk.datasets.length || !!message} className="card pad">
        <summary>Daily datasets · {desk.datasets.length}</summary>
        <p>
          Include one row per exchange session, raw prices and dated actions.
          Coverage must be continuous.{" "}
          <a href="/v1/examples/history" download>
            Download example
          </a>
        </p>
        <div className="line">
          <button disabled={busy} onClick={() => collect()}>
            Load synthetic series
          </button>
          <FileInput name="Import daily JSON" read={collect} />
        </div>
        {issue}
        <p role="status">{message}</p>
        {desk.datasets.map((d) => (
          <RecordData
            key={d.id}
            title={
              d.stream +
              " v" +
              d.rev +
              " · " +
              d.info.vintage +
              " · " +
              d.info.start +
              " – " +
              d.info.end +
              " · " +
              d.info.count +
              " sessions"
            }
            value={d}
          />
        ))}
      </details>
      {t && (
        <>
          <div className="card pad">
            {desk.datasets.some(
              (d) =>
                d.stream === t.spec.info.stream && d.rev > t.spec.info.revision,
            ) && (
              <p className="notice">
                New data available. This trial retains the original historical
                inputs. Register a new version to compare.
              </p>
            )}
            <div className="fields">
              <label>
                Registered trial
                <select value={t.id} onChange={(e) => set(e.target.value)}>
                  {desk.trials.map((x) => (
                    <option key={x.id} value={x.id}>
                      {label(x)} · {x.runs[0].state}
                    </option>
                  ))}
                </select>
              </label>
              <button onClick={() => register(t)}>New version</button>
            </div>
            <h3>{t.spec.policy.question}</h3>
            <p>
              {t.stages[0].name} · {t.spec.info.universe.join(" / ")} · Drawdown
              improvement ≥ {Percent(t.spec.downside)} · Growth loss ≤{" "}
              {Percent(t.spec.sacrifice)} ·{" "}
              {t.spec.netting ? "Same-event netting" : "Strict settlement"}
            </p>
            <p>
              {t.spec.info.vintage} · {t.spec.info.basis} ·{" "}
              {t.spec.info.lag_minutes} minute lag · {t.spec.info.count}{" "}
              continuous sessions. Ten completed months required. Historical
              capital stays in cash until entry.
            </p>
            <p>
              {t.spec.policy.timing} {t.spec.policy.cost}
            </p>
            <RecordData
              title="Frozen assumptions and provenance"
              value={{
                version: t.id,
                parent: t.parent,
                dataset: t.dataset,
                ...t.spec,
              }}
            />
            <Stage key={t.id} trial={t} />
          </div>
          <Inspector
            key={t.id}
            trial={t}
            initial={t.runs.find((r) => !r.forward)?.id}
          />
        </>
      )}
    </>
  );
}
