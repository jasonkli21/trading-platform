import { useEffect, useRef, useState, type ReactNode } from "react";
import { request, useRemote, Loading, date, type S } from "./shared";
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
  "?explanation=" + id + "#" + page;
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

function Comparison({ a, o }: { a: S["Analysis"]; o: Options }) {
  const [basis, setBasis] = useState<"ideal" | "funded">("funded");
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
        USD change from {usd(a.cases[0].ideal.nav)}. Each column is a separate
        shock. The rate shift applies once.
      </p>
      <div className="scroll" tabIndex={0}>
        <table>
          <thead>
            <tr>
              <th>Choice</th>
              <th>CHIPS</th>
              <th>Total sector</th>
              <th>Sector {o.shock_bp / 100}%</th>
              <th>Rebound +20%</th>
              <th>CHIPS only</th>
              <th>Bills {o.rate_bp} bp</th>
            </tr>
          </thead>
          <tbody>
            {a.cases.map((c) => {
              const x = c[basis];
              return (
                <tr key={c.name}>
                  <th>{c.name}</th>
                  <td>{pct(x.direct.CHIPS, 4)}</td>
                  <td>
                    {Number(x.coverage) < 1 && "At least "}
                    {pct(x.chip_weight, 4)}
                    <small>{usd(x.sectors.chips)}</small>
                  </td>
                  {["sector", "rebound", "wrapper", "rates"].map((k) => {
                    const v = c.impacts[basis][k];
                    return (
                      <td key={k}>
                        {v ? (
                          <>
                            {signed(v.delta)}
                            <small>{pct(v.fraction)}</small>
                          </>
                        ) : (
                          "Unknown"
                        )}
                      </td>
                    );
                  })}
                </tr>
              );
            })}
          </tbody>
        </table>
      </div>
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
                v{row.revision} · {date(row.at)} · {usd(row.result.equity)} ·{" "}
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

const initial: Options = {
  chips_bp: 1200,
  shock_bp: -3000,
  rate_bp: 200,
  choice: "resize",
};
function Review({ source, page }: { source: Explanation; page: string }) {
  const [d, set] = useState(source),
    [form, edit] = useState(initial),
    [applied, apply] = useState(initial);
  const [reason, explain] = useState(""),
    [busy, wait] = useState(false),
    [error, fail] = useState(""),
    [stale, block] = useState(false);
  const [ready, preview] = useState(false);
  const retry = useRef({ payload: "", key: "" });
  const path = "recommendations/" + d.id;
  useEffect(() => {
    let live = true;
    async function check() {
      try {
        const fresh = await request<Explanation>(path);
        if (
          live &&
          (fresh.token !== source.token ||
            fresh.current !== source.current ||
            !!fresh.context !== !!source.context ||
            fresh.card.version !== source.card.version ||
            fresh.card.status !== source.card.status)
        )
          block(true);
      } catch {
        if (live) block(true);
      }
    }
    const timer = setInterval(check, 10000);
    window.addEventListener("focus", check);
    return () => {
      live = false;
      clearInterval(timer);
      window.removeEventListener("focus", check);
    };
  }, [path, source]);
  async function send(confirm: boolean) {
    if (busy) return;
    wait(true);
    fail("");
    try {
      if (confirm) {
        const body = { options: applied, reason, token: d.token };
        const payload = JSON.stringify(body);
        if (retry.current.payload !== payload)
          retry.current = { payload, key: crypto.randomUUID() };
        await request(
          path + "/review",
          "POST",
          body,
          d.card.version,
          retry.current.key,
        );
        history.replaceState(null, "", link(d.id));
        location.reload();
      } else {
        const fresh = await request<Explanation>(
          path + "/compare",
          "POST",
          form,
        );
        if (
          (source.allowed && !fresh.allowed) ||
          fresh.card.version !== source.card.version
        ) {
          block(true);
          return;
        }
        set(fresh);
        apply(form);
        preview(true);
      }
    } catch (e) {
      fail((e as Error).message);
      if (confirm && /changed|refresh|paused/i.test((e as Error).message))
        block(true);
    } finally {
      wait(false);
    }
  }
  const { card, analysis: a, dependencies: p } = d;
  const n = stale ? null : d.context;
  const signal = card.body.signal;
  const portfolio = page === "Portfolio";
  if (!a || !signal)
    return (
      <div className="stack recommendation">
        <section className="card pad">
          <h2>Fictional paper · {card.status}</h2>
          <p>
            {card.body.reason || "Comparison unavailable for this revision."}
          </p>
          {d.prior && <a href={link(d.prior)}>Earlier explanation</a>}
          {d.next && <a href={link(d.next)}>Replacement explanation</a>}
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
            Fictional paper · {card.status} · October{" "}
            {card.rev > 1 ? "correction" : "review"}
          </span>
          <h2>
            {portfolio
              ? "Inside the Practice portfolio"
              : card.body.status === "hold"
                ? "Hold CHIPS at " + pct(signal.sector)
                : (d.allowed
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
            {pct(rule.funded.chip_weight, 4)} under the rule. Estimated fees{" "}
            {usd(rule.plan?.cost ?? 0)}.
          </p>
          <strong>Deadline {date(card.expires, "America/New_York")}</strong>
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
            {rule.impacts.funded.rebound &&
              Number(rule.impacts.funded.rebound.difference) < 0 &&
              "A 20% rebound would leave the rule " +
                usd(-Number(rule.impacts.funded.rebound.difference)) +
                " behind unchanged holdings."}
          </p>
        </div>
        <div className="pad">
          <div className="line">
            <a href={link(d.id, portfolio ? "decisions" : "portfolio")}>
              {portfolio ? "Review decision" : "Explore portfolio"}
            </a>
            {d.prior && <a href={link(d.prior)}>Earlier explanation</a>}
            {d.next && <a href={link(d.next)}>Replacement explanation</a>}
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
          {card.events.map((e, i) => (
            <div key={i}>
              <h3>
                Recorded {e.choice} · {date(e.at)}
              </h3>
              <p>{String(e.body.reason ?? "")}</p>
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
                    <a href={"?note=" + p.note + "#research"}>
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
            <button
              onClick={() =>
                document.getElementById("activity")?.scrollIntoView()
              }
            >
              Find activity and statements
            </button>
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
          onSubmit={(e) => {
            e.preventDefault();
            void send(false);
          }}
        >
          <fieldset disabled={busy || stale}>
            <legend>Compare without recording</legend>
            {(["chips_bp", "shock_bp", "rate_bp"] as const).map((key, i) => (
              <label key={key}>
                {["Resize CHIPS (%)", "Sector shock (%)", "Rate shift (bp)"][i]}
                <input
                  type="number"
                  step={i === 2 ? 1 : 0.01}
                  min={[0, -100, -1000][i]}
                  max={[20, 100, 1000][i]}
                  required
                  value={
                    Number.isNaN(form[key])
                      ? ""
                      : form[key] / (i === 2 ? 1 : 100)
                  }
                  onChange={(e) => {
                    preview(false);
                    edit({
                      ...form,
                      [key]: Math.round(
                        e.target.valueAsNumber * (i === 2 ? 1 : 100),
                      ),
                    });
                  }}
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
                    <option key={k}>{k}</option>
                  ))}
                </select>
              </label>
            )}
            <button className="primary">Update comparison</button>
          </fieldset>
        </form>
        {error && <p role="alert">{error}</p>}
        {stale && (
          <p role="alert">
            Inputs changed or unavailable. This preview is frozen.{" "}
            <button
              onClick={() => {
                history.replaceState(null, "", "/#decisions");
                location.reload();
              }}
            >
              Refresh Decisions
            </button>
          </p>
        )}
        {ready && d.allowed && !portfolio && (
          <section className="notice">
            <h3>
              Confirm {applied.choice} · revision {card.rev} · version{" "}
              {card.version}
            </h3>
            <p>
              {pct(chosen.ideal.direct.CHIPS)} direct ·{" "}
              {pct(chosen.funded.chip_weight, 4)} semiconductor exposure.{" "}
              {applied.choice === "defer"
                ? "Deferral keeps the original deadline."
                : ""}{" "}
              Review by {date(card.expires, "America/New_York")}. No fill is
              recorded.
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
                    disabled={busy || stale}
                    onChange={(e) => explain(e.target.value)}
                  />
                </label>
                <button
                  disabled={busy || stale || !d.token}
                  onClick={() => send(true)}
                >
                  Confirm paper {applied.choice}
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
  return data ? (
    <Review source={data} page={page} />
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
  const { data, error } = useRemote<number[]>("recommendations");
  const selected = new URLSearchParams(location.search).get("explanation");
  if (selected !== null && !/^[1-9]\d{0,14}$/.test(selected))
    return <p role="alert">Unknown explanation</p>;
  if (!data) return <Loading error={error} />;
  const id = selected === null ? data[0] : Number(selected);
  if (!id) return children;
  return (
    <>
      <Exact key={page + id} id={id} page={page} />
      {page === "Portfolio" ? (
        children
      ) : (
        <details>
          <summary>Independent paper journal</summary>
          {children}
        </details>
      )}
    </>
  );
}
