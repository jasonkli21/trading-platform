import { useState } from "react";
import { Badge, date, Loading, money, useRemote, type S } from "./shared";
import { RecordData, useCommand } from "./paper";

const header =
  "version,portfolio,source,order,event,asset,side,kind,executed,quantity,total,price,currency,fee,settlement,reference,convention";
const fields = header.split(",");
const initial = [
  "1",
  "Lab",
  "Tape",
  "A",
  "F2",
  "FABX",
  "buy",
  "fill",
  "2026-08-05T11:00:00-04:00",
  "2",
  "10",
  "103",
  "USD",
  "1",
  "2026-08-06",
  "",
  "incremental",
];
const usd = (v: unknown) => money(String(v));
export function Outcome({ result: r }: { result: S["Balance"] }) {
  return (
    <>
      <p>
        {r.start} – {r.end} · USD · {r.quantity.join(" / ")} shares
      </p>
      <div className="stats">
        {[
          ["Cash", r.cash],
          ["Equity", r.equity],
          ["Unsettled", r.unsettled],
          ["Receivable", r.receivable],
        ].map(([k, v]) => (
          <div key={k}>
            <small>{k}</small>
            <strong>{money(v)}</strong>
          </div>
        ))}
      </div>
      {r.gaps.length ? (
        <div className="notice">
          Attribution incomplete · {r.gaps.join(" · ")}
        </div>
      ) : (
        <>
          <h3>Same close · separate paths</h3>
          <div className="scroll" tabIndex={0}>
            <table>
              <thead>
                <tr>
                  <th>Path</th>
                  <th>Cash</th>
                  <th>Equity</th>
                  <th>vs model</th>
                </tr>
              </thead>
              <tbody>
                {Object.entries(r.paths).map(([k, v]) => (
                  <tr key={k} className={k === "observed" ? "chosen" : ""}>
                    <th>{k}</th>
                    <td>{usd(v.cash)}</td>
                    <td>{usd(v.equity)}</td>
                    <td>
                      {usd(
                        r.comparisons.find(
                          (c) => c.path === k && c.base === "model",
                        )?.gap ?? 0,
                      )}
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
          <p>
            Each comparison stands alone. Idle cash earns zero. Quantity
            includes missed appreciation. Timing uses the execution day’s open.
            Fees and price differences are separate.
          </p>
          {r.comparisons.map((c, i) => (
            <details key={i} open={c.path === "observed" && c.base === "model"}>
              <summary>
                {String(c.path)} vs {String(c.base)} · {usd(c.gap)}
              </summary>
              <p>
                Quantity {usd(c.quantity)} · timing {usd(c.timing)} · execution{" "}
                {usd(c.execution)} · fees {usd(c.fees)} · actions{" "}
                {usd(c.actions)} · unrelated {usd(c.unrelated)} · residual{" "}
                {usd(c.residual)}
              </p>
            </details>
          ))}
        </>
      )}
      <RecordData value={r.events} title="Ledger postings" />
    </>
  );
}
function History({ name }: { name: string }) {
  const { data, error } = useRemote<S["Record_Book_"][]>(
    "portfolios/" + name + "/attribution",
  );
  if (!data) return <Loading error={error} />;
  return (
    <>
      {data.map((r) => (
        <details key={r.rev}>
          <summary>
            v{r.rev} · {date(r.at)} · {money(r.body.result.equity)}
          </summary>
          <Outcome result={r.body.result} />
          <RecordData
            value={r.body.links}
            title="Allocation at this revision"
          />
        </details>
      ))}
    </>
  );
}
function Book({ book }: { book: S["Record_Book_"] }) {
  const { send, issue, busy } = useCommand();
  const [history, setHistory] = useState(false);
  const b = book.body;
  function match(event: string, proposal: string) {
    send(
      "portfolios/" + book.name + "/matches",
      { event, proposal },
      () => {},
      book.rev,
    );
  }
  return (
    <article className="card pad">
      <div className="line">
        <span className="label">Observed · fictional · v{book.rev}</span>
        <Badge warn={!!b.result.gaps.length}>
          {b.result.gaps.length ? "Incomplete" : "Reconciled"}
        </Badge>
      </div>
      <h2>{book.name} activity</h2>
      <p>
        {String(b.spec.choice)} · {(b.spec.assets as string[]).join(" / ")}
      </p>
      <Outcome result={b.result} />
      <h3>Match executions</h3>
      {!b.active.length && <p>No confirmed activity yet.</p>}
      {b.active.map((r) => {
        const allocated = b.links[r.event];
        return (
          <div key={r.event} className="activity">
            <strong>
              {r.event} · {r.kind === "cancel" ? "cancel" : r.side} {r.quantity}{" "}
              {r.asset}
            </strong>
            <small>
              {date(r.executed)} ·{" "}
              {r.kind === "cancel"
                ? "Unfilled remainder"
                : money(r.price) + " per share · " + money(r.fee) + " fee"}
            </small>
            {r.kind !== "cancel" && (
              <>
                <p>
                  {allocated
                    ? "Matched · " + allocated
                    : r.suggestions.length > 1
                      ? "Ambiguous · choose a proposal"
                      : "Unmatched"}
                </p>
                <div className="line">
                  {[...r.suggestions, "unrelated"]
                    .filter((p) => p !== allocated)
                    .map((p) => (
                      <button
                        disabled={busy}
                        key={p}
                        aria-label={r.event + " · " + p}
                        onClick={() => match(r.event, p)}
                      >
                        {p === "unrelated" ? "Mark unrelated" : "Match " + p}
                      </button>
                    ))}
                </div>
              </>
            )}
          </div>
        );
      })}
      {issue}
      <RecordData value={b.entries} title="Originals and corrections" />
      <RecordData value={b.spec} title="Statement, proposal and controls" />
      <details onToggle={(e) => setHistory(e.currentTarget.open)}>
        <summary>Earlier balances and matches</summary>
        {history && <History name={book.name} />}
      </details>
    </article>
  );
}

function Import() {
  const { send, busy, issue } = useCommand();
  const [manual, setManual] = useState(false);
  const [csv, setCsv] = useState("");
  const [values, setValues] = useState(initial);
  const [draft, setDraft] = useState<S["Batch"]>();
  const [result, setResult] = useState("");
  async function read(file?: File) {
    setDraft(undefined);
    setResult("");
    try {
      if (!file) return;
      if (file.size > 262144) throw Error();
      setCsv(
        new TextDecoder("utf-8", { fatal: true }).decode(
          await file.arrayBuffer(),
        ),
      );
    } catch {
      setCsv("");
      setResult("Use a UTF-8 CSV up to 256 KiB.");
    }
  }
  const text = manual
    ? header +
      "\n" +
      values.map((v) => '"' + v.replaceAll('"', '""') + '"').join(",")
    : csv;
  return (
    <article className="card pad">
      <h2>Import activity</h2>
      <p>
        Fictional practice only. Enter incremental executions with an explicit
        fee and UTC offset. A decision never records a fill.
      </p>
      <div className="line">
        {["complete", "correction", "restore"].map((k) => (
          <a key={k} download href={"/v1/fills/examples/" + k}>
            {k}.csv
          </a>
        ))}
      </div>
      <button
        onClick={() => {
          setManual(!manual);
          setDraft(undefined);
          setResult("");
        }}
      >
        {manual ? "Use CSV" : "Enter one event"}
      </button>
      {manual ? (
        <div className="entry">
          {fields.map((k, i) => (
            <label key={k}>
              {k}
              <input
                value={values[i]}
                readOnly={[0, 12, 16].includes(i)}
                onChange={(e) => {
                  setDraft(undefined);
                  setValues(
                    values.map((v, n) => (n === i ? e.target.value : v)),
                  );
                }}
              />
            </label>
          ))}
        </div>
      ) : (
        <>
          <label>
            Activity CSV
            <input
              type="file"
              accept=".csv"
              onChange={(e) => read(e.target.files?.[0])}
            />
          </label>
          <label>
            Paste v1 rows with header
            <textarea
              value={csv}
              onChange={(e) => {
                setCsv(e.target.value);
                setDraft(undefined);
              }}
            />
          </label>
        </>
      )}
      <button
        className="primary"
        disabled={!text || busy}
        onClick={() => {
          setResult("");
          send<S["Batch"]>("fills/imports", { csv_text: text }, setDraft);
        }}
      >
        Preview activity
      </button>
      {issue}
      {result && <p role="status">{result}</p>}
      {draft && (
        <div aria-live="polite">
          <h3>
            Review {draft.portfolio} · v{draft.prior}
          </h3>
          <p>
            {draft.rows.length} normalized · {draft.duplicates.length}{" "}
            duplicates ignored
          </p>
          {draft.errors.map((error, i) => (
            <p key={i} role="alert">
              {error}
            </p>
          ))}
          {draft.rows.map((r, i) => (
            <p key={i}>
              {String(r.event)} · {String(r.kind)} {String(r.side)}{" "}
              {String(r.quantity)} {String(r.asset)} · {usd(r.price)} · fee{" "}
              {usd(r.fee)}
            </p>
          ))}
          <RecordData title="Normalized rows" value={draft.rows} />
          {draft.after && (
            <>
              <p>
                Cash {money(draft.before.cash)} →{" "}
                {money(draft.after.result.cash)}
                <br />
                Positions {draft.before.quantity.join("/")} →{" "}
                {draft.after.result.quantity.join("/")}
              </p>
              {draft.after.active
                .filter((r) => r.kind !== "cancel")
                .map((r) => (
                  <small key={r.event}>
                    {r.event} ·{" "}
                    {draft.after!.links[r.event] ||
                      r.suggestions.join(", ") ||
                      "No match"}
                  </small>
                ))}
              <button
                className="primary"
                disabled={busy}
                onClick={() =>
                  send(
                    "fills/imports/" + draft.id + "/confirm",
                    {},
                    () => {
                      setResult("Activity confirmed. Review matches.");
                      setDraft(undefined);
                      setCsv("");
                    },
                    draft.prior,
                  )
                }
              >
                Confirm activity
              </button>
            </>
          )}
        </div>
      )}
    </article>
  );
}
export function Activity({ desk }: { desk: S["ReviewDesk"] }) {
  const s = desk.sandbox;
  return (
    <div className="layout">
      <div className="stack">
        {desk.books.length ? (
          desk.books.map((b) => <Book key={b.name + b.rev} book={b} />)
        ) : (
          <div className="card pad">
            The activity interval opens after the closing statement arrives.
          </div>
        )}
      </div>
      <aside className="stack">
        {!!desk.books.length && <Import />}
        <article className="card pad">
          <div className="label">Separate ledger</div>
          <h2>Paper reconciliation</h2>
          {s.state === "empty" ? (
            <p>No local session yet.</p>
          ) : (
            <>
              <p>
                Lost acknowledgment recovered by client ID.{" "}
                {String(s.executions)} execution · {String(s.quantity)} shares ·{" "}
                {usd(s.cash)} cash · {String(s.open)} open · {String(s.state)}
              </p>
              {(s.differences as S["Row"][]).map((d) => (
                <div className="activity" key={String(d.snapshot)}>
                  <Badge warn={!d.resolved}>
                    {d.resolved ? "Explained" : "Unresolved"}
                  </Badge>
                  <p>
                    {String(d.snapshot)} · {usd(d.residual)} residual ·{" "}
                    {usd(d.omitted_dividend)} dividend omitted
                  </p>
                </div>
              ))}
            </>
          )}
        </article>
      </aside>
    </div>
  );
}
