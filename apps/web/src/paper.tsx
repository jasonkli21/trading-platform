import { Scale } from "lucide-react";
import { Recommendations } from "./recommendations";
import { Strategies } from "./strategies";
import { useState, useEffect, useRef, useCallback } from "react";
import { href, locator } from "./routes";
import { useApp, request, Loading, money, date, Badge, type S } from "./shared";
import { Workbench, Percent, Track } from "./trials";
import "./paper.css";

export function RecordData({
  value,
  title = "Exact inputs",
}: {
  value: unknown;
  title?: string;
}) {
  return (
    <details>
      <summary>{title}</summary>
      <pre>{JSON.stringify(value, null, 2)}</pre>
    </details>
  );
}

export function useCommand() {
  const { reload } = useApp();
  const [error, setError] = useState("");
  const [busy, setBusy] = useState(false);
  const ref = useRef<HTMLParagraphElement>(null);
  useEffect(() => {
    if (error && !busy) ref.current?.focus();
  }, [error, busy]);
  const retry = useRef({ sig: "", key: "" });
  async function send<T>(
    path: string,
    body: unknown,
    done: (v: T) => void,
    rev?: number,
  ) {
    if (busy) return;
    setError("");
    setBusy(true);
    const sig = JSON.stringify([path, body, rev]);
    if (retry.current.sig !== sig)
      retry.current = { sig, key: crypto.randomUUID() };
    try {
      const response = await request<T>(
        path,
        "POST",
        body,
        rev,
        retry.current.key,
      );
      retry.current.sig = "";
      done(response);
    } catch (e) {
      setError((e as Error).message);
    } finally {
      setBusy(false);
      await reload();
    }
  }
  return {
    busy,
    send,
    issue: error && (
      <p tabIndex={-1} ref={ref} role="alert">
        {error}
      </p>
    ),
  };
}

export function FileInput({
  name,
  read,
}: {
  name: string;
  read: (v: unknown) => void;
}) {
  const [error, setError] = useState("");
  return (
    <>
      <label>
        {name}
        <input
          type="file"
          accept=".json,application/json"
          onChange={async (e) => {
            const f = e.target.files?.[0];
            if (!f) return;
            e.target.value = "";
            setError("");
            try {
              if (f.size > 4194304) throw Error();
              read(JSON.parse(await f.text()));
            } catch {
              setError("Select a valid JSON file up to 4 MiB.");
            }
          }}
        />
      </label>
      {error && <p role="alert">{error}</p>}
    </>
  );
}

function Amounts({ plan }: { plan: S["Plan"] }) {
  return (
    <div className="amounts">
      <div className="scroll">
        <table>
          <thead>
            <tr>
              <th>Fund</th>
              <th>Before</th>
              <th>Target</th>
              <th>Change</th>
              <th>Funded</th>
            </tr>
          </thead>
          <tbody>
            {plan.legs.map((l) => (
              <tr key={l.asset}>
                <th>
                  {l.asset}
                  <small>{l.action}</small>
                </th>
                <td>
                  {money(l.current)}
                  <small>{Percent(String(+l.current / +plan.nav))}</small>
                </td>
                <td>
                  {Percent(l.weight)}
                  <small>{money(l.target)}</small>
                </td>
                <td>{money(l.desired)}</td>
                <td>
                  <strong>{money(l.feasible)}</strong>
                  <small>to {money(l.after)}</small>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
      <p>
        Estimated cost {money(plan.indicative_cost)} before sizing ·{" "}
        {Number(plan.cost).toFixed(4)} USD after sizing. Free cash after trades{" "}
        {Number(plan.free).toFixed(6)} USD.
      </p>
      <p>
        {plan.netting
          ? "Same-event rotation using net proceeds"
          : "Sale proceeds settle next session"}{" "}
        · Fractional units · 5 bp per side
      </p>
      {plan.constraints.length > 0 && (
        <div className="line">
          {plan.constraints.map((c) => (
            <Badge warn key={c}>
              {c}
            </Badge>
          ))}
        </div>
      )}
      <RecordData
        value={plan}
        title="Positions, pending commitments and exact costs"
      />
    </div>
  );
}

function Card({ c, desk }: { c: S["Proposal"]; desk: S["Desk"] }) {
  const { offline } = useApp();
  const { send, busy, issue } = useCommand();
  const [pct, setPct] = useState("12");
  const [reason, setReason] = useState("");
  const [preview, setPreview] = useState<S["Plan"]>();
  const { signal, plan } = c.body;
  const policy = desk.trials.find((t) => t.id === c.trial)?.spec.policy;
  const data = desk.datasets.find((d) => d.id === c.dataset);
  const holding = desk.holdings.find((h) => h.id === c.snapshot);
  const leg =
    plan?.legs.find((l) => l.action === "reduce" || l.action === "exit") ??
    plan?.legs.find((l) => l.action === "increase");
  const buying = plan?.legs.filter((l) => l.action === "increase");
  const when = (t: string) => date(t, "America/New_York");
  function review(choice: string, check = false) {
    const body = {
      choice,
      reason,
      target_weight:
        choice === "resize"
          ? pct.trim()
            ? String(+(Number(pct) / 100).toFixed(8))
            : ""
          : null,
    };
    send<S["Plan"]>(
      "proposals/" + c.id + (check ? "/preview" : "/decisions"),
      body,
      (v) => setPreview(check ? v : undefined),
      c.version,
    );
  }
  const open = c.status === "action" && desk.enabled && !offline;
  return (
    <article className="layout">
      <div className="card">
        <div className={"cover " + (open ? "" : "archived")}>
          <div className="line">
            <span className="label">
              Monthly trend v1 · {c.stage} · {data?.info.vintage}
            </span>
            <Badge warn={!open}>{c.status}</Badge>
          </div>
          <h2>
            {leg && open ? (
              <>
                {leg.action[0].toUpperCase() + leg.action.slice(1)} {leg.asset}{" "}
                by {money(Math.abs(Number(leg.feasible)))}
              </>
            ) : c.status === "hold" ? (
              "Keep the current mix"
            ) : c.status === "superseded" ? (
              "Replaced proposal"
            ) : (
              "Monthly evaluation"
            )}
          </h2>
          {plan && (
            <div className="line">
              {money(plan.nav)} portfolio · {c.session} · Revision {c.rev}
            </div>
          )}
          {open && <div className="line due">Review by {when(c.expires)}</div>}
        </div>
        <div className="pad">
          {c.body.reason && <p className="notice">{c.body.reason}</p>}
          {signal && (
            <>
              <h2>
                {Number(signal.last)}{" "}
                {Number(signal.last) > Number(signal.mean)
                  ? "above"
                  : Number(signal.last) < Number(signal.mean)
                    ? "below"
                    : "at"}{" "}
                the {+Number(signal.mean).toFixed(4)} average
              </h2>
              <p>
                The last of ten monthly total-return levels sets a{" "}
                {Percent(signal.sector)} sector target. Staying invested could
                work better in a sharp rebound.
              </p>
            </>
          )}
          {plan && (
            <>
              <h3>{open ? "Funding the change" : "Sizing at evaluation"}</h3>
              <p>
                {money(plan.available)} available
                {plan.netting &&
                  Number(plan.sale_net) > 0 &&
                  " plus " + money(plan.sale_net) + " after sale fees"}
                .{" "}
                {buying
                  ?.map(
                    (l) => "Buy " + money(l.feasible) + " of " + l.asset + ".",
                  )
                  .join(" ")}
              </p>
              <Amounts plan={plan} />
            </>
          )}
          <details>
            <summary>Rule, limits and evidence</summary>
            <p>
              {policy?.rule} {policy?.limits} {policy?.freshness}
            </p>
            <p>
              {data?.info.source} · {data?.stream} v{data?.rev} ·{" "}
              {data?.info.basis}
            </p>
            <p>
              Ready {when(c.at)} · Model open{" "}
              {c.body.model_open ? when(c.body.model_open) : "—"} · Next review{" "}
              {signal?.next_review ?? "—"}
            </p>
            {signal && (
              <dl>
                {Object.entries(signal.levels)
                  .sort()
                  .map(([d, x]) => (
                    <div key={d}>
                      <dt>{d}</dt>
                      <dd>{x}</dd>
                    </div>
                  ))}
              </dl>
            )}
            <RecordData
              title="Frozen record"
              value={{
                rule: c.trial,
                stageRevision: c.stage_rev,
                data,
                holding,
              }}
            />
          </details>
        </div>
      </div>
      <aside className="card pad">
        <span className="label">
          <Scale /> Fictional review
        </span>
        <h2>{open ? "Record a choice" : c.status}</h2>
        <p>
          {open ? "Expires" : "Deadline"} {when(c.expires)}
        </p>
        {c.status === "superseded" && (
          <p>
            Inputs changed. A recorded choice stays with this revision only.
          </p>
        )}
        {open && (
          <>
            <p>
              Follow uses the target at the review deadline’s closing price. The
              paper ledger trades its own holdings, so amounts can differ from
              this snapshot. Skip keeps the current mix. Deferring keeps this
              deadline. No order or real fill is created.
            </p>
            <label>
              Reason (optional)
              <textarea
                maxLength={500}
                value={reason}
                rows={2}
                onChange={(e) => setReason(e.target.value)}
              />
            </label>
            <div className="line controls">
              {["Follow", "Defer", "Skip"].map((x) => (
                <button
                  key={x}
                  className={x === "Follow" ? "primary" : ""}
                  disabled={busy}
                  onClick={() => review(x.toLowerCase())}
                >
                  {x}
                </button>
              ))}
            </div>
            <section>
              <h3>Try another size</h3>
              <label>
                Sector target (%)
                <input
                  type="number"
                  min="0"
                  max="20"
                  step=".01"
                  disabled={busy}
                  value={pct}
                  onChange={(e) => {
                    setPreview(undefined);
                    setPct(e.target.value);
                  }}
                />
              </label>
              <div className="line controls">
                <button disabled={busy} onClick={() => review("resize", true)}>
                  Preview resize
                </button>
              </div>
              {preview && (
                <>
                  <h3>
                    Your plan ·{" "}
                    {preview.legs
                      .map((l) => Number(l.weight) * 100)
                      .join(" / ")}
                  </h3>
                  <Amounts plan={preview} />
                  <button
                    disabled={busy}
                    className="primary"
                    onClick={() => review("resize")}
                  >
                    Record resize
                  </button>
                </>
              )}
            </section>
          </>
        )}
        {issue}
        {c.events.map((e, i) => (
          <section key={i}>
            <strong>
              {e.choice} · {when(e.at)}
            </strong>
            <p>{String(e.body.reason)}</p>
            {e.body.target_weight != null && (
              <p>Sector target {Percent(String(e.body.target_weight))}</p>
            )}
            {e.body.plan != null && e.choice === "resize" && (
              <Amounts plan={e.body.plan as S["Plan"]} />
            )}
            <RecordData title="Recorded choice" value={e.body} />
          </section>
        ))}
      </aside>
    </article>
  );
}

function Positions({ body }: { body: S["Snapshot-Output"] }) {
  return (
    <>
      <p>
        {body.portfolio} · {body.source_revision} · {date(body.as_of)}
      </p>
      <dl>
        <div>
          <dt>Available</dt>
          <dd>{money(body.available)}</dd>
        </div>
        <div>
          <dt>Unsettled</dt>
          <dd>{money(body.unsettled)}</dd>
        </div>
        {body.positions.map((p) => (
          <div key={p.asset}>
            <dt>{p.asset}</dt>
            <dd>
              {p.quantity} units {p.mark && " × " + money(p.mark)}{" "}
              {p.mark &&
                Number(body.total) > 0 &&
                " · " +
                  Percent(
                    String(
                      (Number(p.quantity) * Number(p.mark)) /
                        Number(body.total),
                    ),
                  )}
            </dd>
          </div>
        ))}
        <div>
          <dt>Pending</dt>
          <dd>
            {body.pending
              .map((p) => p.asset + " " + money(p.value))
              .join(", ") || "None"}
          </dd>
        </div>
        <div>
          <dt>Declared total</dt>
          <dd>{body.total ? money(body.total) : "Not supplied"}</dd>
        </div>
      </dl>
    </>
  );
}

function Portfolio({ desk }: { desk: S["Desk"] }) {
  const [draft, setDraft] = useState<S["Draft"]>();
  const heading = useRef<HTMLHeadingElement>(null);
  useEffect(() => {
    if (draft) {
      heading.current?.focus({ preventScroll: true });
      heading.current?.scrollIntoView({ block: "center" });
    }
  }, [draft]);
  const [dataset, setData] = useState("");
  const { busy, issue, send } = useCommand();
  const [message, setMessage] = useState("");
  const stage = (body?: unknown) => {
    setMessage("");
    setDraft(undefined);
    send<S["Draft"]>(
      body === undefined
        ? "practice" +
            (dataset === "pending"
              ? "?pending=true"
              : dataset
                ? "?dataset=" + dataset
                : "")
        : "portfolio-imports",
      body,
      setDraft,
    );
  };
  return (
    <>
      <div className="layout">
        <div className="stack">
          {draft && (
            <div className="card pad">
              <div className="label">
                Preview · {draft.fictional ? "Fictional" : "Context only"}
              </div>
              <h2 tabIndex={-1} ref={heading}>
                Confirm these holdings?
              </h2>
              <Positions body={draft.body} />
              {draft.previous ? (
                <>
                  <h3>Previous snapshot</h3>
                  <Positions body={draft.previous} />
                </>
              ) : (
                <p>This will be the first confirmed snapshot.</p>
              )}
              <RecordData title="Check dated marks and digest" value={draft} />
              <div className="line controls">
                <button
                  className="primary"
                  disabled={busy}
                  onClick={() =>
                    send(
                      "portfolio-imports/" + draft.id + "/confirm",
                      undefined,
                      () => {
                        setMessage("Snapshot confirmed.");
                        setDraft(undefined);
                      },
                      draft.prior,
                    )
                  }
                >
                  Confirm snapshot
                </button>
                <button onClick={() => setDraft(undefined)}>Cancel</button>
              </div>
            </div>
          )}
          {message && <b role="status">{message}</b>}
          {desk.holdings.length === 0 && !draft && (
            <div className="card pad">
              <h2>Start with practice money</h2>
              <p>
                Preview $50,000 split between broad equity and sector funds. Add
                a dataset in Experiments to study a different universe.
              </p>
            </div>
          )}
          {desk.holdings.map((h, i) => {
            const previous = desk.holdings
              .slice(0, i)
              .some((p) => p.body.portfolio === h.body.portfolio);
            return (
              <div key={h.id} className="card pad">
                <span className="label">
                  {previous ? "Previous" : "Current"} ·{" "}
                  {h.fictional ? "Fictional" : "Imported · context only"}
                </span>
                <h2>{h.body.total ? money(h.body.total) : h.body.portfolio}</h2>
                <Positions body={h.body} />
                <p>
                  Confirmed {date(h.confirmed)} ·{" "}
                  {Date.parse(desk.now) - Date.parse(h.body.as_of) > 86400000
                    ? "Over 24 hours old"
                    : "Within 24 hours"}
                </p>
                <RecordData value={h} />
              </div>
            );
          })}
        </div>
        <aside className="card pad">
          <h2>Add a snapshot</h2>
          <p>Only generated holdings can receive fictional proposals.</p>
          <label>
            Practice portfolio
            <select value={dataset} onChange={(e) => setData(e.target.value)}>
              <option value="">80 / 20 · WORLD and CHIPS</option>
              <option value="pending">80 / 20 · $1,000 pending sale</option>
              {desk.datasets.map((d) => (
                <option key={d.id} value={d.id}>
                  {d.stream} v{d.rev} · cash start
                </option>
              ))}
            </select>
          </label>
          <div className="controls">
            <button
              className="primary"
              disabled={busy || !desk.enabled}
              onClick={() => stage()}
            >
              Preview fictional portfolio
            </button>
          </div>
          <section>
            <FileInput name="Import holdings JSON" read={stage} />
            <p>
              Use an opaque name. Include every position and outstanding
              commitment.
            </p>
            <a href="/v1/examples/snapshot" download>
              Download an example
            </a>
          </section>
          {issue}
        </aside>
      </div>
      <Track desk={desk} />
    </>
  );
}

export function Paper({ page }: { page: string }) {
  const { data, dashboard } = useApp();
  const [desk, setDesk] = useState<S["Desk"]>();
  const [error, setError] = useState("");
  const refresh = useCallback(async (alive: () => boolean) => {
    try {
      const d = await request<S["Desk"]>("paper");
      if (alive()) {
        setDesk(d);
        setError("");
      }
    } catch (e) {
      if (alive()) setError((e as Error).message);
    }
  }, []);
  useEffect(() => {
    let live = true;
    refresh(() => live);
    return () => {
      live = false;
    };
  }, [refresh, data, page]);
  if (!desk || error)
    return (
      <>
        <Loading error={error} />
      </>
    );
  const priority = (p: S["Proposal"]) =>
    p.status === "action"
      ? 0
      : p.status === "blocked"
        ? 1
        : p.status === "pending"
          ? 3
          : p.status === "superseded"
            ? 4
            : 2;
  const cards = [...desk.proposals].sort((a, b) => priority(a) - priority(b));
  const id = locator("proposal");
  const independent = cards.filter(
    (c) =>
      dashboard && !dashboard.published.includes(c.id) && (!id || c.id === id),
  );
  if (id && !independent.length)
    return (
      <p role="alert">
        Resource unavailable. Open the current recommendations.
      </p>
    );
  if (page === "Strategies")
    return dashboard?.history ? (
      <Strategies />
    ) : (
      <p>
        Use the historical workspace to inspect or fork a strategy.{" "}
        <a href={href("Experiments")}>Monthly trials</a>
      </p>
    );
  const journal = independent.map((c) => <Card key={c.id} c={c} desk={desk} />);
  return (
    <div className="paper stack">
      {!desk.enabled && (
        <span className="notice">Paper work paused · read only</span>
      )}
      {page === "Portfolio" ? (
        <Recommendations page={page}>
          <Portfolio desk={desk} />
        </Recommendations>
      ) : page === "Paper trading" ? (
        <Recommendations page={page}>
          <p>Fictional statements · no live connection</p>
        </Recommendations>
      ) : page === "Decisions" ? (
        <>
          <span className="label">Recommendations</span>
          {id ? (
            journal
          ) : (
            <Recommendations page={page}>
              {independent.length > 0 &&
                (dashboard?.published.length ? (
                  <details>
                    <summary>Independent paper journal</summary>
                    {journal}
                  </details>
                ) : (
                  journal
                ))}
              {!cards.length && !locator("explanation") && (
                <section className="card pad">
                  <h2>No monthly evaluations yet</h2>Set up a{" "}
                  <a href="/#portfolio">fictional portfolio</a>, then register
                  an <a href="/#experiments">experiment</a>.
                </section>
              )}
            </Recommendations>
          )}
        </>
      ) : (
        <>
          {dashboard?.history && <Strategies />}
          <Workbench desk={desk} />
        </>
      )}
    </div>
  );
}
