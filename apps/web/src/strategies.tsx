import { href, locator } from "./routes";
import { Paths } from "./plots";
import { CompanionLink } from "./analysts";
import { useEffect, useState, useRef } from "react";
import { type S, request, useRemote, Loading, money } from "./shared";
import { RecordData } from "./paper";
import { Percent } from "./trials";
import "./strategies.css";

type Rule = S["Rule"];
type Study = S["Study"];
type Preview = S["Preview"];
const rules: Record<Rule["family"], string> = {
  rotation: "Rank CHIP and GRID against WORLD. Hold BILL if neither leads.",
  trend:
    "Compare CHIP with its ten-month mean. Reduce its weight to 10% at or below the mean.",
  absolute: "Hold CHIP only on positive momentum.",
  relative: "Choose the stronger of WORLD and CHIP, even if both fall.",
  dual: "Require the relative winner to beat BILL.",
  crossover: "Hold CHIP when its 20-day mean exceeds its 60-day mean.",
  reversion: "Hold the weaker five-session sector for one week.",
  volatility: "Scale CHIP to 12% annual volatility using 60 daily returns.",
  fundamental: "Rank NOVA and ARCH by sales growth acceleration.",
  quality: "Compare trailing four-quarter operating margins.",
  value: "Choose the lower positive trailing P/E.",
  macro: "Hold CHIP when the 10Y minus 2Y slope is positive.",
  accumulation: "Increase CHIP at 5% and 10% declines from its 60-level high.",
  blend: "Combine rotation and volatility targeting before applying limits.",
};
type Metric = {
  net: string;
  cost: string;
  drawdown: string;
  completed: number;
  blocks: number;
  holds: number;
  sharpe: number | null;
  sortino: number | null;
};
type Data = {
  paths: string[];
  protocol: { paths: string[] };
  checkpoint: {
    prior: string | null;
    choice: {
      variants: {
        window: number;
        eligible: boolean;
        mean_pp: string | null;
        folds: {
          label: string;
          stats: Metric | null;
          issues: string[];
          excess_pp: string | null;
        }[];
      }[];
    };
  };
  summary: {
    verdict: string;
    reason: string;
    test: string;
    winner: number | null;
    sample: string;
    excess_pp?: string;
    against?: Record<string, string>;
    coverage_warning?: string;
    comparison?: string;
    metrics?: Record<string, Metric>;
    varying_pp: string;
    cells: { bp: number; delay: number; excess_pp: string }[];
    frequencies: number[];
    downside_cells?: number;
    sampled_downside?: number;
    paired_decisions?: number;
    intervals?: { low: number; high: number; length: number }[];
  };
};
type Trace = {
  day: string;
  status: string;
  ready: string;
  reason?: string;
  operands?: Record<string, unknown>;
  members: Record<
    string,
    { prices: { day: string; close: string; published: string }[] }
  >;
  weights?: Record<string, string>;
  mark?: { nav: string };
  fills?: { asset: string; price: string; fee: string; units: string }[];
  due?: string;
};
type Mark = {
  day: string;
  nav: string;
  cash: string;
  unsettled: string;
  receivable: string;
  drawdown: string;
};
const points = (x: string | number) => Number(x).toFixed(3) + " pp";
const short = (id: string) => id.slice(0, 10);

function Contrast({
  id,
  path,
  day,
  offset,
}: {
  id: string;
  path: string;
  day: string;
  offset: number;
}) {
  const { data, error } = useRemote<{ rows: Trace[] }>(
    `strategies/${id}?part=trace&offset=${offset}&path=${encodeURIComponent(path)}`,
  );
  if (!data) return <Loading error={error} />;
  const match = data.rows.find((t) => t.day === day);
  if (!match) return <p>Dates do not align.</p>;
  return (
    <aside className="answer">
      <strong>
        {path} · {day}
      </strong>
      <p>
        {match.reason ?? match.status} ·{" "}
        {Object.entries(match.weights ?? {})
          .map(([a, w]) => a + " " + Percent(w))
          .join(" · ")}
      </p>
      <RecordData title="Comparison fills and mark" value={match} />
    </aside>
  );
}
function Ledger({ id, names }: { id: string; names: string[] }) {
  const [path, setPath] = useState(names[0]);
  const [part, setPart] = useState("trace");
  const [offset, page] = useState(0);
  const { data, error } = useRemote<{ total: number; rows: (Trace & Mark)[] }>(
    `strategies/${id}?part=${part}&offset=${offset}&path=${encodeURIComponent(path)}`,
  );
  const other = path === names[0] ? names[1] : names[0];
  const [compare, setCompare] = useState("");
  return (
    <section className="stack">
      <h3>Follow the ledger</h3>
      <div className="line">
        <label>
          Path
          <select
            value={path}
            onChange={(e) => {
              setPath(e.target.value);
              page(0);
            }}
          >
            {names.map((x) => (
              <option key={x}>{x}</option>
            ))}
          </select>
        </label>
        <label>
          Evidence
          <select
            value={part}
            onChange={(e) => {
              setPart(e.target.value);
              page(0);
            }}
          >
            <option value="trace">Decisions</option>
            <option value="values">Daily equity and drawdown</option>
            <option value="events">Postings</option>
          </select>
        </label>
      </div>
      {!data ? (
        <Loading error={error} />
      ) : (
        <>
          <div className="line">
            <button disabled={!offset} onClick={() => page(offset - 20)}>
              Previous
            </button>
            {data.total ? offset + 1 : 0}–{Math.min(offset + 20, data.total)} of{" "}
            {data.total}
            <button
              disabled={offset + 20 >= data.total}
              onClick={() => page(offset + 20)}
            >
              Next
            </button>
          </div>
          {part === "values" && data.rows.length ? (
            <div className="scroll">
              <table>
                <caption>USD at close · drawdown as positive loss</caption>
                <thead>
                  <tr>
                    <th>Session</th>
                    <th>Equity</th>
                    <th>Cash</th>
                    <th>Unsettled sales</th>
                    <th>Receivable</th>
                    <th>Drawdown</th>
                  </tr>
                </thead>
                <tbody>
                  {data.rows.map((r) => (
                    <tr key={r.day}>
                      <th>{r.day}</th>
                      <td>{money(r.nav)}</td>
                      <td>{money(r.cash)}</td>
                      <td>{money(r.unsettled)}</td>
                      <td>{money(r.receivable)}</td>
                      <td>{Percent(r.drawdown)}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          ) : part === "events" ? (
            <RecordData title="Ledger events" value={data.rows} />
          ) : (
            data.rows.map((r) => (
              <details key={r.day}>
                <summary>
                  {r.day} · {r.status} ·{" "}
                  {r.weights
                    ? Object.entries(r.weights)
                        .filter(([, v]) => Number(v))
                        .map(([a, v]) => a + " " + Percent(v))
                        .join(" · ")
                    : r.reason}
                </summary>
                <p>
                  Ready {r.ready} {r.due && " · Due " + r.due}
                </p>
                {r.operands && (
                  <p>
                    {Object.entries(r.operands)
                      .filter(([, value]) => typeof value === "string")
                      .map(([key, value]) => key + " · " + String(value))
                      .join(" / ")}
                  </p>
                )}
                {Object.entries(r.members).map(([asset, m]) => {
                  const price = m.prices.at(-1);
                  return (
                    price && (
                      <small key={asset}>
                        {asset} close {money(price.close)} · released{" "}
                        {price.published}
                      </small>
                    )
                  );
                })}
                {r.reason && <p>{r.reason}</p>}
                {r.fills?.map((f) => (
                  <p key={f.asset}>
                    {f.asset} · {f.units} units at {money(f.price)} · fee{" "}
                    {money(f.fee)}
                  </p>
                ))}
                {r.mark && <p>Closing equity {money(r.mark.nav)}</p>}
                <p>
                  <a
                    href={`/v1/strategies/${id}/evidence?day=${r.day}&path=${encodeURIComponent(path)}`}
                  >
                    Open frozen evidence for {r.day}
                  </a>
                </p>
                {other && !path.includes(" ") && !other.includes(" ") && (
                  <button
                    onClick={() => setCompare(compare === r.day ? "" : r.day)}
                  >
                    Compare with {other}
                  </button>
                )}
                {compare === r.day && other && (
                  <Contrast
                    key={other}
                    id={id}
                    path={other}
                    offset={offset}
                    day={r.day}
                  />
                )}
                <RecordData title="Inputs, releases and weights" value={r} />
              </details>
            ))
          )}
          <a
            href={`/v1/strategies/${id}?part=${part}&offset=${offset}&path=${encodeURIComponent(path)}`}
            download
          >
            Save this evidence page
          </a>
        </>
      )}
    </section>
  );
}

function Compared({
  parent,
  summary,
}: {
  parent: string;
  summary: Data["summary"];
}) {
  const { data, error } = useRemote<Data>("strategies/" + parent);
  if (!data) return <Loading error={error} />;
  return (
    <p>
      {summary.comparison &&
      data.summary.comparison === summary.comparison &&
      summary.excess_pp &&
      data.summary.excess_pp
        ? "Change from parent " +
          points(Number(summary.excess_pp) - Number(data.summary.excess_pp))
        : "Parent comparison unavailable for different controls, samples or incomplete results."}
    </p>
  );
}

function Report({ study }: { study: Study }) {
  const { data, error } = useRemote<Data>("strategies/" + study.id);
  if (!data) return <Loading error={error} />;
  const s = data.summary;
  return (
    <div className="stack">
      <div className="answer">
        <small>
          {s.test === "exploratory"
            ? "Exploratory"
            : s.test === "sealed"
              ? "Validation · 2025 sealed"
              : s.sample + " · 2025 opened"}
          {data.checkpoint.prior ? " · prior exposure" : ""}
        </small>
        <h3>{s.verdict}</h3>
        {s.excess_pp != null && (
          <p>
            <strong>{points(s.excess_pp)}</strong> vs {data.protocol.paths[1]}{" "}
            after 5 bp per side · no extra delay
          </p>
        )}
        {s.against?.lower && data.protocol.paths[1] !== "lower" && (
          <p>{points(s.against.lower)} vs fixed lower exposure (15% CHIP).</p>
        )}
        <p>
          {s.coverage_warning} {s.reason}
        </p>
      </div>
      {study.rule.parent && <Compared parent={study.rule.parent} summary={s} />}
      {data.checkpoint.choice.variants.length > 0 && (
        <section>
          <h3>
            Validation ·{" "}
            {s.winner ? s.winner + " sessions selected" : "no selection"}
          </h3>
          {data.checkpoint.choice.variants.map((v) => (
            <details key={v.window}>
              <summary>
                {v.window} sessions ·{" "}
                {v.mean_pp == null ? "Incomplete" : points(v.mean_pp)} ·{" "}
                {v.eligible ? "eligible" : "excluded"}
              </summary>
              {v.folds.map((f) => (
                <p key={f.label}>
                  {f.label} ·{" "}
                  {f.excess_pp == null ? "Unavailable" : points(f.excess_pp)} ·{" "}
                  {f.stats ? `${f.stats.completed}/6 completed` : "Path failed"}{" "}
                  {f.issues.join(", ")}
                </p>
              ))}
            </details>
          ))}
        </section>
      )}
      {s.metrics && s.excess_pp != null && (
        <>
          <div className="scroll">
            <table>
              <caption>
                Common valuation dates · {s.paired_decisions} paired decisions ·
                cumulative returns and maximum loss
              </caption>
              <thead>
                <tr>
                  <th>Path</th>
                  <th>Net</th>
                  <th>Loss</th>
                  <th>Fees</th>
                  <th>Completed</th>
                  <th>Blocks</th>
                </tr>
              </thead>
              <tbody>
                {data.protocol.paths.map((name) => {
                  const m = s.metrics![name];
                  return (
                    <tr key={name}>
                      <th>{name}</th>
                      <td>{Percent(m.net)}</td>
                      <td>{Percent(m.drawdown)}</td>
                      <td>{money(m.cost)}</td>
                      <td>{m.completed}</td>
                      <td>{m.blocks}</td>
                    </tr>
                  );
                })}
              </tbody>
            </table>
          </div>
          {s.test !== "sealed" && (
            <Paths id={study.id} names={data.protocol.paths} />
          )}
          <details>
            <summary>
              Cost and delay ·{" "}
              {points(Math.min(...s.cells.map((c) => Number(c.excess_pp))))}{" "}
              worst
            </summary>
            {s.cells.map((c, i) => (
              <p key={i}>
                <meter
                  aria-label={
                    "Excess magnitude " + c.bp + " bp delay " + c.delay
                  }
                  min={0}
                  max={Math.max(
                    ...s.cells.map((x) => Math.abs(Number(x.excess_pp))),
                    0.001,
                  )}
                  value={Math.abs(Number(c.excess_pp))}
                />{" "}
                {c.bp} bp · +{c.delay} session · {points(c.excess_pp)} ·{" "}
                {s.frequencies[i]} draws
              </p>
            ))}
            <p>
              Varying delay at 5 bp · {points(s.varying_pp)}. These hypothetical
              scenarios have equal sampling weights. Excess at or below zero in{" "}
              {s.downside_cells} of {s.cells.length} cells and{" "}
              {s.sampled_downside} of{" "}
              {s.frequencies.reduce((sum, frequency) => sum + frequency, 0)}{" "}
              draws.
            </p>
          </details>
          <details>
            <summary>Uncertainty and risk</summary>
            {s.intervals?.map((i) => (
              <p key={i.length}>
                {i.length}-session blocks · conditional 95% interval{" "}
                {points(i.low)} to {points(i.high)}
              </p>
            )) ?? (
              <p>
                Inference unavailable. Check coverage, decisions, dispersion and
                block counts.
              </p>
            )}
            <p>
              Sharpe and Sortino use a zero daily hurdle. A zero denominator
              leaves the ratio undefined. Resamples are not independent
              decisions. Intervals omit search uncertainty.
            </p>
            <RecordData
              title="Statistics and monthly sensitivity"
              value={s.metrics}
            />
          </details>
        </>
      )}
      <p>
        Frozen snapshot · {short(study.rule.snapshot)} ·{" "}
        {rules[study.rule.family]}
      </p>
      {data.paths.length > 0 && <Ledger id={study.id} names={data.paths} />}
      <RecordData title="Protocol, identities and diagnostics" value={data} />
      <a download href={"/v1/strategies/" + study.id}>
        Save study summary
      </a>
    </div>
  );
}

function Desk() {
  const [refresh, setRefresh] = useState(0);
  const { data, error } = useRemote<S["Catalog"]>(
    "strategies?refresh=" + refresh,
  );
  const [selected, setSelected] = useState(() => locator("study") ?? "");
  const [draft, setDraft] = useState<Partial<Rule>>({
    family: "rotation",
    search: true,
  });
  const [preview, setPreview] = useState<Preview>();
  const [status, message] = useState("");
  const [busy, setBusy] = useState("");
  const [reason, setReason] = useState("");
  const [working, setWorking] = useState<Study>();
  const editor = useRef<HTMLDetailsElement>(null);
  const study = selected
    ? data?.studies.find((r) => r.id === selected)
    : data?.studies[0];
  const workingId =
    busy === "tick" || study?.state === "running" ? study?.id : undefined;
  useEffect(() => {
    if (!workingId) return;
    let active = true;
    const task = window.setInterval(() => {
      void request<S["Catalog"]>("strategies")
        .then((result) => {
          const current = result.studies.find((item) => item.id === workingId);
          if (active && current) setWorking(current);
        })
        .catch(() => {});
    }, 1500);
    return () => {
      active = false;
      window.clearInterval(task);
    };
  }, [workingId]);
  if (!data) return <Loading error={error} />;
  if (selected && !study) return <p role="alert">Study unavailable</p>;
  const trials = (workingId === working?.id ? working : study)?.trials ?? {};
  const family = draft.family ?? "rotation";
  const rule = { snapshot: data.snapshots[0], ...draft };
  function select(id: string) {
    history.replaceState(
      history.state,
      "",
      href(
        location.hash === "#strategies" ? "Strategies" : "Experiments",
        "study",
        id,
      ),
    );
    setSelected(id);
  }
  function edit(v: Partial<Rule>) {
    setDraft({ ...draft, ...v });
    setPreview(undefined);
    message("");
  }
  async function act(action: string) {
    setBusy(action);
    message("");
    try {
      if (action === "preview")
        setPreview(await request<Preview>("strategies/preview", "POST", rule));
      else if (action === "verify") {
        if (!study) return;
        await request("strategies/" + study.id + "/verify");
        message("Reproduced from frozen evidence.");
      } else {
        const confirm = action === "confirm";
        const id = confirm ? preview?.id : study?.id;
        if (!id) return;
        const current =
          action === "cancel" && busy === "tick"
            ? (await request<S["Catalog"]>("strategies")).studies.find(
                (s) => s.id === id,
              )
            : undefined;
        if (
          current &&
          current.state !== study?.state &&
          current.state !== "running"
        )
          throw Error("Study changed. Refresh studies.");
        await request(
          "strategies",
          "POST",
          { action, id, rule: confirm ? rule : undefined, reason },
          confirm ? preview?.version : (current?.rev ?? study?.rev),
        );
        select(id);
        setReason("");
        setPreview(undefined);
        if (confirm && editor.current) editor.current.open = false;
        setRefresh((x) => x + 1);
      }
    } catch (e) {
      message((e as Error).message);
      setPreview(undefined);
      if (action === "tick") setRefresh((x) => x + 1);
    } finally {
      setBusy("");
    }
  }
  const issuer = ["quality", "value", "fundamental"].includes(family);
  const options = issuer
    ? ["price", "equal"]
    : family === "reversion"
      ? []
      : ["lower", "higher"];
  return (
    <div className="stack">
      <p>
        Fictional USD · $0 service cost · historical simulation only. No
        activation.
      </p>
      <details ref={editor} open={!study}>
        <summary>
          {draft.parent ? "Fork " + short(draft.parent) : "New study"}
        </summary>
        {!data.snapshots.length ? (
          <p>
            Freeze a full reconstructed universe through December 2025 in Data
            history.
          </p>
        ) : (
          <fieldset disabled={!!busy} className="stack">
            <label>
              Frozen snapshot
              <select
                value={rule.snapshot}
                onChange={(e) => edit({ snapshot: e.target.value })}
              >
                {data.snapshots.map((id) => (
                  <option key={id} value={id}>
                    {short(id)}
                  </option>
                ))}
              </select>
            </label>
            <label>
              <input
                type="checkbox"
                checked={draft.netting ?? true}
                onChange={(e) => edit({ netting: e.target.checked })}
              />{" "}
              Reuse sale proceeds at the same open
            </label>
            <label>
              Template
              <select
                value={family}
                onChange={(e) =>
                  edit({
                    family: e.target.value as Rule["family"],
                    search: false,
                    comparison: "default",
                    horizon: 60,
                    rotation_share: 50,
                  })
                }
              >
                {Object.keys(rules).map((k) => (
                  <option key={k}>{k}</option>
                ))}
              </select>
            </label>
            <p>{rules[family]}</p>
            {family === "rotation" && (
              <label>
                <input
                  type="checkbox"
                  checked={draft.search ?? false}
                  onChange={(e) =>
                    edit({
                      search: e.target.checked,
                      horizon: 60,
                      comparison: "default",
                    })
                  }
                />{" "}
                Validate 20, 60 and 120 sessions before 2025
              </label>
            )}
            {!draft.search &&
              ["rotation", "absolute", "relative", "dual", "blend"].includes(
                family,
              ) && (
                <label>
                  Lookback
                  <select
                    value={draft.horizon ?? 60}
                    onChange={(e) =>
                      edit({
                        horizon: Number(e.target.value) as Rule["horizon"],
                      })
                    }
                  >
                    {[20, 60, 120].map((n) => (
                      <option key={n}>{n}</option>
                    ))}
                  </select>
                </label>
              )}
            {!draft.search && options.length > 0 && (
              <label>
                Comparison
                <select
                  value={draft.comparison ?? "default"}
                  onChange={(e) =>
                    edit({ comparison: e.target.value as Rule["comparison"] })
                  }
                >
                  {["default", ...options].map((k) => (
                    <option key={k}>{k}</option>
                  ))}
                </select>
              </label>
            )}
            <label>
              Knowledge
              <select
                value={draft.mode ?? "reconstructed"}
                onChange={(e) => edit({ mode: e.target.value as Rule["mode"] })}
              >
                <option>reconstructed</option>
                <option>observed</option>
              </select>
            </label>
            <div className="line">
              {(
                [
                  ["capital", "Capital USD", 50000],
                  ["draws", "Draws", 2000],
                  ["cap", "Asset cap %", 20],
                  ["group", "Risk group %", 20],
                  ["band", "Band bp", 0],
                  ["minimum", "Minimum USD", 0],
                  ["rotation_share", "Rotation %", 50],
                ] as const
              ).map(([k, label, v]) =>
                k === "rotation_share" && family !== "blend" ? null : (
                  <label key={k}>
                    {label}
                    <input
                      type="number"
                      value={draft[k] ?? v}
                      onChange={(e) => edit({ [k]: Number(e.target.value) })}
                    />
                  </label>
                ),
              )}
            </div>
            <button onClick={() => act("preview")}>Preview protocol</button>
            {preview && (
              <>
                <p>
                  {String(preview.protocol.question)}{" "}
                  {String(preview.protocol.range)} ·{" "}
                  {(preview.protocol.budget as { path_days: number }).path_days}{" "}
                  path-days maximum · {preview.remaining} slots.{" "}
                  {preview.warning}
                </p>
                <RecordData
                  value={preview.protocol}
                  title="Registered settings and limits"
                />
                <button
                  disabled={preview.remaining <= 0}
                  onClick={() => act("confirm")}
                >
                  Confirm study
                </button>
              </>
            )}
          </fieldset>
        )}
      </details>
      <div className="line">
        <button onClick={() => setRefresh((x) => x + 1)}>
          Refresh studies
        </button>
        {busy && (
          <span role="status">
            {busy === "tick" ? "Working · up to 180 seconds" : "Checking…"}
          </span>
        )}
      </div>
      {status && <p role="status">{status}</p>}
      {study && (
        <>
          <label>
            Saved study
            <select
              disabled={!!busy}
              value={study.id}
              onChange={(e) => {
                select(e.target.value);
                message("");
                setReason("");
              }}
            >
              {data.studies.map((r) => (
                <option value={r.id} key={r.id}>
                  {r.rule.family} · {r.rule.search ? "search" : r.rule.mode} ·{" "}
                  {short(r.id)}
                </option>
              ))}
            </select>
          </label>
          <p>
            {study.state} · {study.lifecycle} · attempt {study.attempt}/3{" "}
            {study.reason}
          </p>
          {study.available && study.state === "completed" && (
            <CompanionLink source={study.id} study />
          )}
          {Object.keys(trials).length > 0 && (
            <RecordData
              title={`${Object.values(trials).filter((status) => status !== "started").length}/16 validation paths finished`}
              value={trials}
            />
          )}
          {study.attempt > 0 && study.available && (
            <a href={`/v1/strategies/${study.id}/attempts`}>
              Open run attempts
            </a>
          )}
          <div className="line">
            {study.available &&
              (study.state === "registered" || study.expired) && (
                <button disabled={!!busy} onClick={() => act("tick")}>
                  Run study
                </button>
              )}
            {study.available &&
              ["running", "registered"].includes(study.state) && (
                <button
                  disabled={!!busy && busy !== "tick"}
                  onClick={() => act("cancel")}
                >
                  Cancel study
                </button>
              )}
            {study.available &&
              study.state === "failed" &&
              study.attempt < 3 && (
                <button disabled={!!busy} onClick={() => act("retry")}>
                  Retry
                </button>
              )}
            <button
              disabled={!!busy || !study.available}
              onClick={() => {
                edit({ ...study.rule, parent: study.id });
                if (editor.current) {
                  editor.current.open = true;
                  editor.current.scrollIntoView();
                }
              }}
            >
              Fork version
            </button>
            {study.available && study.state === "completed" && (
              <button disabled={!!busy} onClick={() => act("verify")}>
                Verify replay
              </button>
            )}
          </div>
          {study.available && study.state === "completed" && (
            <Report key={study.id} study={study} />
          )}
          {study.available && study.lifecycle === "active" && (
            <details>
              <summary>Record a conclusion</summary>
              <label>
                Reason
                <input
                  maxLength={240}
                  value={reason}
                  onChange={(e) => setReason(e.target.value)}
                />
              </label>
              <p>
                Ends new work on this version. Completed evidence stays
                available.
              </p>
              <div className="line">
                {["rejected", "suspended", "retired"].map((k) => (
                  <button
                    key={k}
                    disabled={!!busy || !reason.trim()}
                    onClick={() => act(k)}
                  >
                    Mark {k}
                  </button>
                ))}
              </div>
            </details>
          )}
        </>
      )}
    </div>
  );
}
export function Strategies() {
  const direct = location.hash === "#strategies";
  const [open, toggle] = useState(direct || !!locator("study"));
  if (direct) return <Catalog />;

  return (
    <details
      open={open}
      className="card pad strategies"
      onToggle={(e) => toggle(e.currentTarget.open)}
    >
      <summary>Strategy research</summary>
      {open && <Desk />}
    </details>
  );
}
function Catalog() {
  const { data, error } = useRemote<S["Catalog"]>("strategies");
  if (!data) return <Loading error={error} />;
  return (
    <section className="card pad strategies">
      <h2>Versioned rules</h2>
      <p>
        Fictional studies cannot activate a rule. Inspect the costs, coverage
        and rejection criteria before forking.
      </p>
      {data.studies.map((s) => (
        <section key={s.id}>
          <h3>
            {s.rule.family} · {s.rule.mode} · {short(s.id)}
          </h3>
          <p>
            {rules[s.rule.family]} {s.lifecycle} · {s.state} ·{" "}
            {s.verdict ?? s.reason}
          </p>
          {s.rule.parent && (
            <a href={href("Experiments", "study", s.rule.parent)}>
              Parent version
            </a>
          )}{" "}
          <a href={href("Experiments", "study", s.id)}>
            Inspect study and fork version
          </a>
        </section>
      ))}
      {!data.studies.length && <p>No versions registered yet.</p>}
      <details>
        <summary>Supported rule families</summary>
        {Object.entries(rules).map(([name, description]) => (
          <p key={name}>
            <strong>{name}</strong> · {description}
          </p>
        ))}
      </details>
      <a href="/#experiments">Register a new study</a>
    </section>
  );
}
