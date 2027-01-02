import { authority, useComparison } from "./comparison";
import { href, locator } from "./routes";
import { useLayoutEffect, useRef, useState, type ReactNode } from "react";
import { useApp, useRemote, Loading, date, type S } from "./shared";
import "./recommendations.css";

type Explanation = S["Explanation"];
type Options = S["Options"];
const usd = (n: string | number, precision = 2) =>
  Number(n).toLocaleString("en-US", {
    style: "currency",
    currency: "USD",
    maximumFractionDigits: precision,
  });
const signed = (n: string) => (Number(n) > 0 ? "+" : "") + usd(n);
const pct = (n: string, places = 2) =>
  Number((Number(n) * 100).toFixed(places)) + "%";
const link = (id: number, page = "decisions") =>
  href(page === "decisions" ? "Decisions" : "Portfolio", "explanation", id);
const issuerNames: Record<string, string> = {
  meridian: "Meridian Silicon",
  atlas: "Atlas",
};
function Data({ title, value }: { title: string; value: unknown }) {
  return (
    <details>
      <summary>{title}</summary>
      <pre>{JSON.stringify(value, null, 2)}</pre>
    </details>
  );
}

function Breakdown({
  mix,
  incompleteComposition,
}: {
  mix: S["Exposure"];
  incompleteComposition: boolean;
}) {
  const partial = Number(mix.coverage) < 1;
  return (
    <details>
      <summary>
        {partial && "At least "}
        {usd(mix.sectors.chips)} in semiconductors · {pct(mix.coverage)}{" "}
        coverage
      </summary>
      <p>
        WORLD contributes {usd(mix.chips.WORLD)} and CHIPS contributes{" "}
        {usd(mix.chips.CHIPS)}. Fund wrappers are counted only once.
      </p>
      {Object.entries(mix.shared).map(([issuer, weight]) => (
        <p key={issuer}>
          {issuerNames[issuer] ?? issuer} · {usd(mix.issuers[issuer].WORLD)}{" "}
          WORLD + {usd(mix.issuers[issuer].CHIPS)} CHIPS ={" "}
          <strong>{usd(mix.totals[issuer])}</strong> · {pct(weight)} overlap
          contribution
        </p>
      ))}
      <p>
        {incompleteComposition && "At least "}
        {pct(mix.overlap)} weighted overlap. Identified shared issuers account
        for {usd(mix.shared_usd)} of NAV.
      </p>
      <p>
        US equity by domicile {usd(mix.countries.US)} · Canada{" "}
        {usd(mix.countries.CA)} · bills {usd(mix.sectors.bills)} · cash{" "}
        {usd(mix.cash, 10)} · unknown {usd(mix.sectors.unknown)}.
      </p>
      {mix.rank ? (
        <p>
          Of {usd(mix.equity)} equity, the largest issuer is{" "}
          {pct(mix.rank.largest)} and the top five are {pct(mix.rank.five)}.
          Squared weights sum to {Number(mix.rank.hhi).toFixed(4)}, equivalent
          to {Number(mix.rank.effective).toFixed(1)} equal issuers.
        </p>
      ) : (
        <p>Incomplete coverage. Ranking and sector impacts withheld.</p>
      )}
      <Data title="All issuers and contributions in USD" value={mix.issuers} />
    </details>
  );
}

function Correlations({ w }: { w: S["Window"] }) {
  const [pair, pick] = useState("WORLD/CHIPS");
  const funds = ["WORLD", "CHIPS", "CASHX"];
  const v = w.correlations[pair];
  if (w.gaps.length || w.eligible !== 60)
    return (
      <p>
        Correlation withheld · gaps{" "}
        {w.gaps.join(", ") || "in the common return window"}.
      </p>
    );
  return (
    <section>
      <h3>Daily co-movement</h3>
      <p>
        60 aligned returns · {w.days[0]} to {w.days.at(-1)} · Pearson
        coefficient from −1 to +1. A flat series has no defined correlation.
      </p>
      <div
        className="scroll"
        tabIndex={0}
        role="region"
        aria-label="Correlation matrix · scroll for pairs"
      >
        <table className="matrix">
          <thead>
            <tr>
              <th>Pair</th>
              {funds.map((f) => (
                <th key={f}>{f}</th>
              ))}
            </tr>
          </thead>
          <tbody>
            {funds.map((f, i) => (
              <tr key={f}>
                <th>{f}</th>
                {funds.map((g, j) => {
                  const id = i < j ? f + "/" + g : g + "/" + f,
                    value = w.correlations[id];
                  return (
                    <td key={g}>
                      {i === j ? (
                        "—"
                      ) : (
                        <button
                          aria-pressed={pair === id}
                          aria-label={
                            f + " with " + g + " " + (value ?? "undefined")
                          }
                          onClick={() => pick(id)}
                        >
                          {value == null ? "n/a" : Number(value).toFixed(2)}
                        </button>
                      )}
                    </td>
                  );
                })}
              </tr>
            ))}
          </tbody>
        </table>
      </div>
      <p role="status">
        {pair} · {v ?? "Undefined (flat leg)"}
      </p>
    </section>
  );
}

function Scenarios({
  a,
  basis,
  o,
}: {
  a: S["Analysis"];
  basis: "ideal" | "funded";
  o: Options;
}) {
  const [other, choose] = useState(1);
  const scale = Math.max(
    1,
    ...a.cases.map((c) => Number(c[basis].sectors.chips)),
  );
  const [pinned, pin] = useState(0);
  const selected = a.cases[pinned][basis];
  const shocks = {
    sector: "Sector " + o.shock_bp / 100 + "%",
    rebound: "Rebound +20%",
    wrapper: "CHIPS only",
    rates: "Bills " + o.rate_bp + " bp",
  };
  const rows = a.cases.map((c) => {
    const x = c[basis],
      partial = Number(x.coverage) < 1 ? "At least " : "";
    return [
      pct(x.direct.CHIPS, 4),
      usd(x.chips.CHIPS),
      usd(x.chips.WORLD),
      partial + usd(x.sectors.chips),
      partial + pct(x.chip_weight, 4),
      ...Object.keys(shocks).map((k) => {
        const v = c.impacts[basis][k];
        return v ? (
          <>
            {signed(v.delta)}
            <small>{pct(v.fraction)}</small>
            <small>
              {v.difference === null
                ? "Difference unavailable"
                : signed(v.difference) + " vs base"}
            </small>
          </>
        ) : (
          "Unknown"
        );
      }),
      c.plan ? usd(c.plan.cost, 4) : "—",
    ];
  });
  return (
    <section>
      <h3>Semiconductor contributions</h3>
      <small>
        From zero to {usd(scale)} · solid CHIPS then striped WORLD. Select a mix
        to see its known contributions.
      </small>
      {a.cases.map((c, i) => {
        const x = c[basis];
        return (
          <button
            className="contribution"
            key={c.name}
            aria-pressed={pinned === i}
            onClick={() => pin(i)}
          >
            {c.name}
            <svg
              aria-hidden="true"
              viewBox="0 0 300 14"
              preserveAspectRatio="none"
            >
              <defs>
                <pattern
                  id={"stripe" + i}
                  width="5"
                  height="5"
                  patternUnits="userSpaceOnUse"
                >
                  <rect width="5" height="5" fill="#35579B" />
                  <path d="M0 0L5 5" stroke="white" />
                </pattern>
              </defs>
              <rect
                width={(300 * Number(x.chips.CHIPS)) / scale}
                height="14"
                fill="#14574d"
              />
              <rect
                x={(300 * Number(x.chips.CHIPS)) / scale}
                width={(300 * Number(x.chips.WORLD)) / scale}
                height="14"
                fill={"url(#stripe" + i + ")"}
              />
            </svg>
            {Number(x.coverage) < 1 ? "≥ " : ""}
            {usd(x.sectors.chips)}
          </button>
        );
      })}
      <p aria-live="polite">
        {a.cases[pinned].name} · {usd(selected.chips.CHIPS)} direct +{" "}
        {usd(selected.chips.WORLD)} through WORLD · {pct(selected.coverage)}{" "}
        known
      </p>
      <label className="small-choice">
        Against unchanged
        <select value={other} onChange={(e) => choose(+e.target.value)}>
          {a.cases.slice(1).map((c, i) => (
            <option key={i} value={i + 1}>
              {c.name}
            </option>
          ))}
        </select>
      </label>
      <table className="scenarios">
        <thead>
          <tr>
            <th>USD</th>
            {a.cases.map((c, i) => (
              <th key={c.name} className={i && other !== i ? "wide-only" : ""}>
                {c.name}
              </th>
            ))}
          </tr>
        </thead>
        <tbody>
          {[
            "CHIPS",
            "Direct",
            "Through WORLD",
            "Total sector",
            "Sector weight",
            ...Object.values(shocks),
            "Plan fees",
          ].map((label, j) => (
            <tr key={label}>
              <th>{label}</th>
              {rows.map((r, i) => (
                <td
                  key={i}
                  data-case={a.cases[i].name}
                  className={i && other !== i ? "wide-only" : ""}
                >
                  {r[j]}
                </td>
              ))}
            </tr>
          ))}
        </tbody>
      </table>
    </section>
  );
}
function Comparison({ a, o }: { a: S["Analysis"]; o: Options }) {
  const [basis, setBasis] = useState<"ideal" | "funded">("ideal");
  const w = a.window;
  const incompleteComposition = Number(a.cases[0].ideal.coverage) < 1;
  return (
    <>
      <div className="line">
        <h3>Three choices at the same close</h3>
        <label>
          Comparison basis
          <select
            value={basis}
            onChange={(e) => setBasis(e.target.value as typeof basis)}
          >
            <option value="funded">Funded after costs</option>
            <option value="ideal">Ideal before costs</option>
          </select>
        </label>
      </div>
      <p>
        USD change from {usd(a.cases[0].ideal.nav)}. Each shock is independent.
        The rate shift applies once. Plan fees are included only in funded
        values.
      </p>
      <Scenarios a={a} basis={basis} o={o} />
      <div className="mixes">
        {a.cases.map((c) => {
          const x = c[basis];
          return (
            <section key={c.name}>
              <h3>
                {c.name} · {Number(x.coverage) < 1 && "at least "}
                {pct(x.chip_weight, 4)} sector
              </h3>
              <meter
                min="0"
                max="1"
                value={Number(x.chip_weight)}
                aria-label={c.name + " semiconductor weight"}
              />
              <p>
                WORLD {usd(x.funds.WORLD)} · CHIPS {usd(x.funds.CHIPS)} · CASHX{" "}
                {usd(x.funds.CASHX)}
              </p>
              <p>
                NAV {usd(x.nav, 8)} · settled cash {usd(x.cash, 10)}
                {x.unsettled && " · unsettled " + usd(x.unsettled, 10)}
              </p>
              <Breakdown
                mix={x}
                incompleteComposition={incompleteComposition}
              />
              <details>
                <summary>Impact versus unchanged</summary>
                {Object.entries(c.impacts[basis]).map(([key, v]) => (
                  <p key={key}>
                    {key} on {usd(v.covered)} → {usd(v.end)} NAV (
                    {v.difference === null
                      ? "unchanged comparison unavailable"
                      : signed(v.difference) + " vs unchanged"}
                    )
                    {v.months.length > 0 &&
                      " · monthly price effect " +
                        v.months.map(signed).join(" / ")}
                  </p>
                ))}
              </details>
              {c.plan && (
                <details>
                  <summary>
                    Funded legs · {pct(c.turnover)} gross turnover
                  </summary>
                  <Legs plan={c.plan} />
                </details>
              )}
              {c.risk && (
                <p>
                  Annual volatility {pct(c.risk.vol)} · drawdown{" "}
                  {pct(c.risk.loss)} from {c.risk.peak} to {c.risk.trough}
                </p>
              )}
            </section>
          );
        })}
      </div>
      <Correlations w={w} />
      <details>
        <summary>
          Risk and shock assumptions · {w.eligible}/60 common returns
        </summary>
        <p>
          Hypothetical daily rebalance to funded weights, zero cash return and
          no additional costs. Synthetic XNYS levels from {w.days[0]} to{" "}
          {w.days.at(-1)}. Sample volatility × √252. Drawdown uses compounded
          wealth from the running peak.
        </p>
        {Object.entries(w.correlations).map(([k, v]) => (
          <p key={k}>
            {k} Pearson correlation · {v ?? "undefined (flat leg)"}
          </p>
        ))}
        <p>
          Three monthly checkpoints hold the same shift. CASHX duration is 0.25
          years. Price only, excluding carry, convexity, reinvestment and equity
          response. Scenarios have no forecast probabilities.
        </p>
        <Data title="Sessions and gaps" value={w} />
      </details>
    </>
  );
}

function Legs({ plan }: { plan: S["Plan"] }) {
  return (
    <>
      {plan.legs.map((l) => (
        <p key={l.asset}>
          {l.action} {l.asset} · {Number(l.units)} shares at {usd(l.mark)} ·
          target {pct(l.weight)} · fee {usd(l.fee, 10)}
        </p>
      ))}
      <p>
        Net sales {usd(plan.sale_net)} · total fees {usd(plan.cost, 10)} ·
        remaining cash {usd(plan.free, 10)}. {plan.constraints.join(" · ")}
      </p>
      <Data title="Exact commitments, slack and lots" value={plan} />
    </>
  );
}

function History({ id, withheld }: { id: number; withheld: boolean }) {
  const { data, error } = useRemote<S["Outcome"]>(
    "recommendations/" + id + "/outcome",
  );
  if (!data) return <Loading error={error} />;
  const b = data.books.at(-1);
  return (
    <section className="card pad">
      <h2>Response history</h2>
      <p>
        Practice through {date(data.cohort.at)} ·{" "}
        {Object.entries(data.cohort.totals)
          .map(([k, n]) => n + " " + k)
          .join(" · ")}
      </p>
      <Data
        title="Sessions, revisions and delays in seconds"
        value={data.cohort.rows}
      />
      <details>
        <summary>Observed coverage · 1 and 21 sessions</summary>
        <p>
          One opportunity per trial and session. Delays overlap terminal groups.
          Censored means the horizon has not closed yet. Silence does not
          establish that anyone saw a proposal.
        </p>
        <div className="scroll" tabIndex={0}>
          <table>
            <thead>
              <tr>
                {[
                  "Sessions",
                  "Response",
                  "Eligible",
                  "Matched",
                  "Missing",
                  "Censored",
                ].map((k) => (
                  <th key={k}>{k}</th>
                ))}
              </tr>
            </thead>
            <tbody>
              {Object.entries(data.cohort.horizons).flatMap(([n, groups]) =>
                Object.entries(groups).map(([k, g]) => (
                  <tr key={n + k}>
                    <th>{n}</th>
                    <th>{k}</th>
                    <td>{g.eligible}</td>
                    <td>{g.matched}</td>
                    <td>{g.missing}</td>
                    <td>{g.censored}</td>
                  </tr>
                )),
              )}
            </tbody>
          </table>
        </div>
      </details>
      {!withheld && data.research && (
        <details>
          <summary>Research check · {date(data.research.cutoff)}</summary>
          <p>
            “{data.research.claim}” ·{" "}
            {data.research.demand.incorrect === 1
              ? "Contradicted by the independent filing check."
              : data.research.demand.correct === 1
                ? "Supported by the independent filing check."
                : "Unresolved."}
          </p>
          <p>
            All weekly claims · {data.research.counts.correct} correct of{" "}
            {data.research.counts.resolved} resolved,{" "}
            {data.research.counts.unresolved} pending and{" "}
            {data.research.counts.unscorable} unscorable. These labels do not
            assess the trading rule or settle the shipment dispute.
          </p>
          <Data
            title="Weekly source and scoring counts"
            value={data.research}
          />
        </details>
      )}
      {!b ? (
        <p>No matched activity. Outcome attribution unavailable.</p>
      ) : (
        <>
          <h3>
            {b.matched
              ? "Matched close · " + usd(String(b.result.equity))
              : "Withheld until reconciled"}
          </h3>
          {b.matched && (
            <>
              <p>
                {b.result.end} ·{" "}
                {b.result.quantity
                  .map(
                    (q, i) =>
                      Number(q) +
                      " " +
                      ["WORLD", "CHIPS", "CASHX"][i] +
                      " at " +
                      usd(b.marks[i]),
                  )
                  .join(", ")}{" "}
                and {usd(b.result.cash)} cash.
                {b.frozen !== null &&
                  " Frozen holdings mark to " + usd(b.frozen) + "."}
              </p>
              {b.observed.map((r, i) => (
                <p key={i}>
                  Observed {r.side} · {r.quantity} {r.asset} at {usd(r.price)} ·
                  fee {usd(r.fee)} · {date(r.executed)}
                </p>
              ))}
              {!b.observed.some(
                (r) => r.asset === "CASHX" && r.side === "buy",
              ) && <p>No bill purchase was observed.</p>}
              {b.simulated
                .filter((r) => r.kind === "fill" && r.asset === "CHIPS")
                .map((r, i) => (
                  <p key={i}>
                    Simulated CHIPS change at close · {String(r.units)} shares
                  </p>
                ))}
              <p>
                {b.frozen !== null &&
                  Number(b.frozen) === Number(b.result.equity) &&
                  "The observed cash and remaining positions sum to the same value as leaving the original units untouched. The strategy, timing, owner and execution effects offset against unchanged. "}
                Window {b.result.start} to {b.result.end}. The policy sizes
                again at the close. The model uses the later open. Timing
                measures those clocks, independently of owner deferrals.
              </p>
              <div className="scroll" tabIndex={0}>
                <table>
                  <thead>
                    <tr>
                      <th>USD vs</th>
                      {[
                        "Strategy",
                        "Timing",
                        "Owner",
                        "Execution",
                        "Total",
                      ].map((k) => (
                        <th key={k}>{k}</th>
                      ))}
                    </tr>
                  </thead>
                  <tbody>
                    {Object.entries(b.terms).map(([k, t]) => (
                      <tr key={k}>
                        <th>{k}</th>
                        {[
                          "strategy",
                          "timing",
                          "owner",
                          "execution",
                          "total",
                        ].map((name) => (
                          <td key={name}>{signed(t[name])}</td>
                        ))}
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </>
          )}
          <details>
            <summary>Reconciliation history</summary>
            {data.books.map((row) => (
              <p key={row.revision}>
                v{row.revision} · {date(row.at)} ·{" "}
                {row.observed
                  .map((r) => r.asset + " at " + usd(r.price))
                  .join(", ")}{" "}
                · {usd(row.result.equity)} ·{" "}
                {row.matched
                  ? "Matched"
                  : row.result.gaps.join(" · ") || "No proposal match"}
              </p>
            ))}
          </details>
          {b.matched &&
            b.result.comparisons
              .filter((r) => r.path === "observed" && r.base === "selected")
              .map((r) => (
                <details key="execution">
                  <summary>
                    Observed versus discretionary · execution detail
                  </summary>
                  <p>
                    Quantity {signed(String(r.quantity))} · timing{" "}
                    {signed(String(r.timing))} · price{" "}
                    {signed(String(r.execution))} · fees{" "}
                    {signed(String(r.fees))} · actions{" "}
                    {signed(String(r.actions))} · unrelated{" "}
                    {signed(String(r.unrelated))} · unexplained{" "}
                    {signed(String(r.residual))}
                  </p>
                  <Data
                    title="Verified close balances and net return fractions"
                    value={b.result.paths}
                  />
                </details>
              ))}
          <Data title="Simulated close fills" value={b.simulated} />
          <Data
            title="Statement revisions, matches and residuals"
            value={data.books}
          />
        </>
      )}
    </section>
  );
}

function Review({ source, page }: { source: Explanation; page: string }) {
  const {
    d,
    form,
    edit,
    applied,
    ready,
    reason,
    explain,
    stale,
    error,
    busy,
    send,
    unknown,
    reconcile,
    changed,
    preview,
  } = useComparison(source);
  const { data, reload, offline } = useApp();
  const { card, analysis: a, dependencies: p } = d;
  const n = stale ? null : d.context;
  const signal = card.body.signal;
  const portfolio = page === "Portfolio";
  const previewHeading = useRef<HTMLHeadingElement>(null);
  const previewButton = useRef<HTMLButtonElement>(null);
  useLayoutEffect(() => {
    if (!ready || !previewHeading.current) return;
    previewHeading.current.focus({ preventScroll: true });
    previewHeading.current.scrollIntoView({ block: "start" });
  }, [ready]);
  if (!a || !signal)
    return (
      <div className="stack recommendation">
        <section className="card pad">
          <h2>Paper only · {card.status}</h2>
          <p>
            {card.body.reason || "Comparison unavailable for this revision."}
          </p>
          {d.prior && <a href={link(d.prior)}>Earlier explanation</a>}
          {d.next && <a href={link(d.next)}>Open replacement</a>}
        </section>
        <History id={d.id} withheld={stale || !n} />
      </div>
    );
  const [current, resize, rule] = a.cases;
  const chosen =
    applied.choice === "follow"
      ? rule
      : applied.choice === "resize"
        ? resize
        : current;
  return (
    <div className="stack recommendation">
      <article className="card">
        <div className="cover">
          <span className="label">
            Paper only · {card.status} · {card.session}{" "}
            {card.rev > 1 ? "correction" : "review"}
          </span>
          <h2>
            {portfolio
              ? "Inside the Practice portfolio"
              : card.body.status === "hold"
                ? "Hold CHIPS at " + pct(signal.sector)
                : (d.allowed && !stale
                    ? "Reduce CHIPS from "
                    : "Original plan · reduce CHIPS from ") +
                  pct(current.ideal.direct.CHIPS) +
                  " to " +
                  pct(signal.sector)}
          </h2>
          <p>
            {Number(current.ideal.coverage) < 1
              ? "Partial coverage · at least "
              : ""}
            {pct(current.ideal.chip_weight)} semiconductor exposure at cutoff →{" "}
            {pct(rule.ideal.chip_weight)} before fees. Monthly close{" "}
            {Number(signal.last)} vs ten-month mean {Number(signal.mean)}.
            Balance to CASHX. Estimated fees {usd(rule.plan?.cost ?? 0)}.
          </p>
          <strong>
            Deadline{" "}
            {date(card.expires, data.preferences.spec.zone, false, true)} ·{" "}
            {date(card.expires, "America/New_York")}
          </strong>
          <p>
            {p.run
              ? "Insufficient strategy evidence. " +
                p.run.summary.returns +
                " returns and " +
                p.run.summary.eligible +
                (p.run.summary.eligible === 1
                  ? " eligible month."
                  : " eligible months.")
              : "Insufficient strategy evidence. Trial unavailable."}{" "}
            {rule.impacts.ideal.rebound &&
              Number(rule.impacts.ideal.rebound.difference) < 0 &&
              "A 20% rebound would leave the rule " +
                usd(-Number(rule.impacts.ideal.rebound.difference)) +
                " behind unchanged before fees."}
          </p>
        </div>
        <div className="pad">
          <div className="line">
            <button
              className="primary"
              onClick={() => document.getElementById("comparison")?.focus()}
            >
              {portfolio || !d.allowed ? "Compare options" : "Review response"}
            </button>
            <a href={link(d.id, portfolio ? "decisions" : "portfolio")}>
              {portfolio ? "Review decision" : "Explore portfolio"}
            </a>
            {d.prior && <a href={link(d.prior)}>Earlier explanation</a>}
            {d.next && <a href={link(d.next)}>Open replacement</a>}
            <button
              onClick={() =>
                document.getElementById("responses")?.scrollIntoView()
              }
            >
              Response history
            </button>
          </div>
          {!d.current && (
            <p role="status">
              Historical explanation. Responses stay with the original proposal.
            </p>
          )}
          {card.status === "expired" && (
            <p>
              Deadline passed. Silence is neither a skip nor evidence of
              attention.
            </p>
          )}
          {card.events.map((e, i) => (
            <div
              id={i === card.events.length - 1 ? "receipt" : undefined}
              tabIndex={-1}
              className="receipt"
              key={i}
            >
              <h3>
                Recorded {e.choice} · {date(e.at)}
              </h3>
              <p>
                Paper response recorded. No fill was created.{" "}
                {e.body.target_weight
                  ? "Direct " + pct(String(e.body.target_weight))
                  : ""}
              </p>
              <p>{String(e.body.reason ?? "")}</p>
              <a href={href("Paper trading", "explanation", d.id)}>
                View outcomes
              </a>
              <Data title="Journal receipt and chosen estimate" value={e} />
            </div>
          ))}
          {!portfolio && (
            <>
              <h3>What would change this?</h3>
              {card.rev > 1 && (
                <p>
                  The October level was corrected. The rule is unchanged.
                  Compare the earlier version before drawing a conclusion.
                </p>
              )}
              <p>
                {card.session} · {signal.last}{" "}
                {Number(signal.last) > Number(signal.mean)
                  ? "exceeds"
                  : "does not exceed"}{" "}
                the ten-month mean of {signal.mean}. Strictly above selects 20%,
                otherwise 10%. WORLD stays at 80% and the balance goes to bills.{" "}
                {card.body.reason}
              </p>
              <p>
                Next review {signal.next_review}. A corrected level, refreshed
                holding or suspended trial can invalidate this version.
              </p>
              <details>
                <summary>Monthly trend v1 · dates, limits and trial</summary>
                <p>
                  Levels ready {date(p.ready)} · Decision {date(card.at)} ·
                  model open{" "}
                  {card.body.model_open ? date(card.body.model_open) : "—"} ·
                  analyzed {date(d.analyzed)}
                </p>
                <p>
                  {d.policy.objective} {d.policy.funding} Direct caps 80/20/20%,
                  turnover limit 110%. This overlay cannot satisfy mandatory
                  look-through.
                </p>
                <Data title="Ten monthly levels" value={signal.levels} />
                <Data
                  title="Exact trial and controls"
                  value={p.run ?? "Trial result unavailable"}
                />
              </details>
              <details>
                <summary>Meridian Silicon · later context only</summary>
                {n ? (
                  <>
                    <p>
                      Filing cutoff {date(n.cutoff)} · note generated{" "}
                      {date(n.generated)}. Excluded from the signal. A single
                      filing cannot establish a sector downturn.
                    </p>
                    <p>{n.change}</p>
                    <p>{n.status}</p>
                    {n.cards.map((c) => (
                      <p key={c.analyst}>{c.text}</p>
                    ))}
                    <a href={href("Research", "note", p.note)}>
                      Open verified sources and both shipment accounts
                    </a>
                  </>
                ) : (
                  <p>Verified note unavailable or restricted.</p>
                )}
              </details>
            </>
          )}
          {!n && <p>Weekly evidence unavailable or restricted.</p>}
          <Breakdown
            mix={current.funded}
            incompleteComposition={Number(current.ideal.coverage) < 1}
          />
          {portfolio && (
            <a href={href("Paper trading", "explanation", d.id)}>
              Find activity and statements
            </a>
          )}
          <Data title="Source revisions and composition" value={p} />
          {portfolio && (
            <Data
              title="Read-only sample change · ineligible for review"
              value={d.adapter}
            />
          )}
        </div>
      </article>
      <section className="card pad">
        <form
          id="comparison"
          tabIndex={-1}
          onSubmit={(e) => {
            e.preventDefault();
            void send(false);
          }}
        >
          <fieldset disabled={busy || stale || unknown}>
            <legend>Compare without recording</legend>
            {(["chips_bp", "shock_bp", "rate_bp"] as const).map((key, i) => (
              <label key={key}>
                {["Resize CHIPS (%)", "Sector shock (%)", "Rate shift (bp)"][i]}
                <input
                  inputMode={i === 2 ? "numeric" : "decimal"}
                  required
                  maxLength={9}
                  value={form[key]}
                  aria-invalid={!!error}
                  aria-describedby={error ? "comparison-error" : undefined}
                  onChange={(e) => edit({ ...form, [key]: e.target.value })}
                />
              </label>
            ))}
            {d.allowed && !portfolio && (
              <label>
                Paper response
                <select
                  value={form.choice}
                  onChange={(e) => {
                    preview(false);
                    edit({
                      ...form,
                      choice: e.target.value as Options["choice"],
                    });
                  }}
                >
                  {["resize", "follow", "defer", "skip"].map((k) => (
                    <option key={k} value={k}>
                      {k === "follow"
                        ? "Follow rule"
                        : k[0].toUpperCase() + k.slice(1)}
                    </option>
                  ))}
                </select>
              </label>
            )}
            <button className="primary" ref={previewButton}>
              {busy ? "Checking…" : "Update comparison"}
            </button>
          </fieldset>
        </form>
        {!portfolio && d.allowed && (
          <p>
            Preview before recording a response. Defer keeps the deadline. Skip
            records a choice. Doing nothing leaves no response.
          </p>
        )}
        {error && (
          <p role="alert" id="comparison-error">
            {error}
          </p>
        )}
        {unknown && (
          <button disabled={busy} onClick={reconcile}>
            Check journal
          </button>
        )}
        {changed && (
          <strong role="status">
            Previous comparison · {applied.chips_bp / 100}% direct
          </strong>
        )}
        {!changed && (
          <strong role="status">
            Resize at {applied.chips_bp / 100}% ·{" "}
            {usd(resize.ideal.sectors.chips)}{" "}
            {Number(resize.ideal.coverage) < 1 ? "known" : ""} ideal sector
            exposure
          </strong>
        )}
        {stale && (
          <p role="alert">
            Inputs changed or unavailable. This preview is frozen.{" "}
            <button
              onClick={async () => {
                await reload();
                location.reload();
              }}
            >
              Refresh Decisions
            </button>
          </p>
        )}
        {ready && d.allowed && !portfolio && !stale && (
          <section className="notice">
            <h3 tabIndex={-1} ref={previewHeading}>
              Confirm {applied.choice} · revision {card.rev} · version{" "}
              {card.version}
            </h3>
            <p>
              {pct(chosen.ideal.direct.CHIPS)} direct target ·{" "}
              {pct(chosen.funded.chip_weight, 4)} estimated funded semiconductor
              exposure.{" "}
              {applied.choice === "defer"
                ? "Deferral keeps the original deadline."
                : ""}{" "}
              Review by {date(card.expires, "America/New_York")}. No fill is
              recorded. A sector rebound can favor unchanged holdings.
            </p>
            {chosen.plan && <Legs plan={chosen.plan} />}
            {d.error ? (
              <p role="alert">{d.error}</p>
            ) : (
              <>
                <label>
                  Private reason (optional)
                  <textarea
                    value={reason}
                    maxLength={500}
                    disabled={busy || stale || unknown}
                    onChange={(e) => explain(e.target.value)}
                  />
                </label>
                <button
                  className="primary"
                  disabled={busy || stale || offline || !d.token}
                  onClick={() => send(true)}
                >
                  Confirm paper {applied.choice}
                </button>{" "}
                <button
                  onClick={() => {
                    preview(false);
                    previewButton.current?.focus();
                  }}
                >
                  Back to editing
                </button>
              </>
            )}
          </section>
        )}
        <Comparison a={a} o={applied} />
      </section>
      <div id="responses">
        <History id={d.id} withheld={stale || !n} />
      </div>
    </div>
  );
}

function Exact({ id, page }: { id: number; page: string }) {
  const { data, error } = useRemote<Explanation>("recommendations/" + id);
  return data && data.id === id ? (
    page === "Paper trading" ? (
      <History id={id} withheld={!data.context} />
    ) : (
      <Review key={authority(data)} source={data} page={page} />
    )
  ) : (
    <Loading error={error} />
  );
}
export function Recommendations({
  page,
  children,
}: {
  page: string;
  children: ReactNode;
}) {
  const { dashboard } = useApp();
  const id =
    Number(locator("explanation")) ||
    dashboard?.items.find((i) => i.explanation)?.explanation;
  if (!id) return children;
  if (!Number.isSafeInteger(id))
    return <p role="alert">Resource unavailable</p>;
  return (
    <>
      <Exact key={page + id} page={page} id={id} />
      {children}
    </>
  );
}
