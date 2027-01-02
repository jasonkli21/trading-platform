import { Universe, MarketCharts } from "./plots";
import { useState, useEffect } from "react";
import { Loading, request, useRemote, type S } from "./shared";
import "./history.css";

const stages = {
  Original: "2025-08-04T23:00",
  Pending: "2025-08-05T14:57",
  Amended: "2025-08-05T15:00",
  Restated: "2025-08-06T15:00",
  Missing: "2025-12-31T23:00",
  Repaired: "2026-01-02T15:00",
};
type Choice = { day: string; cutoff: string; mode: string };
type Comparison = { label: string; member: S["Member"] };
const percent = (v?: string | null) =>
  v == null
    ? "—"
    : Number(v).toLocaleString("en-US", {
        style: "percent",
        maximumFractionDigits: 2,
      });

export function DataHistory() {
  const [expanded, setExpanded] = useState(true);
  const [choice, setChoice] = useState<Choice>({
    day: "2025-08-04",
    cutoff: stages.Original,
    mode: "reconstructed",
  });
  const [asset, setAsset] = useState("NOVA");
  const [offset, setOffset] = useState(0);
  const [comparison, pin] = useState<Comparison>();
  const [refresh, reload] = useState(0);
  const [frozen, setFrozen] = useState("");
  const params = new URLSearchParams({
    ...choice,
    cutoff: choice.cutoff + "Z",
    asset,
    offset: String(offset),
  });
  const path = frozen
    ? "history/" +
      frozen +
      "?" +
      new URLSearchParams({ asset, offset: String(offset) })
    : "history?" + params;
  return (
    <details
      open
      className="card pad history"
      onToggle={(e) => setExpanded(e.currentTarget.open)}
    >
      <summary>
        Data history <small>Fictional · XNYS · USD</small>
      </summary>
      {expanded && (
        <>
          <p>
            Explore releases as of a decision, or compare with the latest
            revisions. Observed mode requires actual local receipt and
            confirmation.
          </p>
          <form
            className="history-controls"
            key={choice.cutoff + choice.day + choice.mode}
            onSubmit={(e) => {
              e.preventDefault();
              const form = new FormData(e.currentTarget);
              setChoice({
                day: String(form.get("day")),
                cutoff: String(form.get("cutoff")),
                mode: String(form.get("mode")),
              });
              setOffset(0);
              setFrozen("");
              reload(refresh + 1);
            }}
          >
            <label>
              Effective date
              <input
                required
                type="date"
                name="day"
                min="2022-01-03"
                max="2025-12-31"
                defaultValue={choice.day}
              />
            </label>
            <label>
              Knowledge cutoff (UTC)
              <input
                required
                type="datetime-local"
                name="cutoff"
                defaultValue={choice.cutoff}
              />
            </label>
            <label>
              Knowledge mode
              <select name="mode" defaultValue={choice.mode}>
                <option value="reconstructed">Reconstructed</option>
                <option value="observed">Observed</option>
                <option value="latest">Latest · exploration only</option>
              </select>
            </label>
            <button className="primary">Apply dates</button>
          </form>
          <div className="history-actions">
            {Object.entries(stages).map(([k, v]) => (
              <button
                key={k}
                aria-pressed={
                  choice.cutoff === v && choice.mode === "reconstructed"
                }
                onClick={() => {
                  setChoice({
                    day: v < stages.Missing ? "2025-08-04" : "2025-12-31",
                    cutoff: v,
                    mode: "reconstructed",
                  });
                  setAsset("NOVA");
                  setOffset(0);
                  setFrozen("");
                }}
              >
                {k}
              </button>
            ))}
          </div>
          <Results
            key={choice.mode + choice.cutoff + choice.day + frozen + refresh}
            path={path}
            choice={choice}
            frozen={frozen}
            inspect={(id) => {
              setFrozen(id);
              setOffset(0);
            }}
            asset={asset}
            pick={(a) => {
              setAsset(a);
              setOffset(0);
            }}
            comparison={comparison}
            pin={pin}
            offset={offset}
            page={setOffset}
          />
        </>
      )}
    </details>
  );
}

function Results({
  path,
  choice,
  frozen,
  inspect,
  asset,
  pick,
  comparison,
  pin,
  offset,
  page,
}: {
  path: string;
  choice: Choice;
  frozen: string;
  inspect: (id: string) => void;
  asset: string;
  pick: (a: string) => void;
  comparison?: Comparison;
  pin: (c?: Comparison) => void;
  offset: number;
  page: (n: number) => void;
}) {
  const { data: current, error } = useRemote<S["HistoryView"]>(path);
  const [snapshot, setSnapshot] = useState("");
  const [preview, setPreview] = useState<S["PaperPreview"]>();
  const [message, setMessage] = useState("");
  const [busy, setBusy] = useState(false);
  const [last, remember] = useState<S["HistoryView"]>();
  useEffect(() => {
    if (current || error) remember(current);
  }, [current, error]);
  // The parent key scopes the universe to one date, cutoff, mode and snapshot.
  // Keep its controls mounted while switching securities, but never show the
  // previous security's evidence or permit freezing a pending read.
  const data = current ?? last;
  if (!data || error)
    return (
      <>
        {frozen && (
          <button onClick={() => inspect("")}>Return to current history</button>
        )}
        <Loading error={error} />
      </>
    );
  const selected = current?.members.find((m) => m.security === asset);
  const label =
    data.request.mode +
    " · " +
    data.request.day +
    " as of " +
    new Date(data.request.cutoff)
      .toISOString()
      .replace("T", " ")
      .replace("Z", " UTC");
  async function run(id?: string) {
    setBusy(true);
    setMessage("");
    setPreview(undefined);
    try {
      if (id) {
        setPreview(
          await request<S["PaperPreview"]>("history/" + id + "/preview"),
        );
      } else {
        const saved = await request<S["HistoryFreeze"]>(
          "history",
          "POST",
          { ...choice, cutoff: choice.cutoff + "Z" },
          data?.version,
        );
        setSnapshot(saved.id);
      }
    } catch (e) {
      setMessage((e as Error).message);
    } finally {
      setBusy(false);
    }
  }
  return (
    <>
      <p>
        <strong>
          {frozen && "Frozen · "}
          {label}
        </strong>{" "}
        · {data.eligible} eligible · {data.observed} priced · {data.excluded}{" "}
        excluded · {data.unresolved} unresolved
      </p>
      {frozen ? (
        <button onClick={() => inspect("")}>Return to current history</button>
      ) : (
        <p>
          Current intake · {data.files} confirmed files · Daily sync through{" "}
          {data.through ?? "unknown"} · {data.frozen.length} recent snapshots{" "}
          {data.failures.length > 0 && "· Failed " + data.failures.join(", ")}
        </p>
      )}
      {data.frozen.length > 0 && (
        <details>
          <summary>Recent frozen datasets</summary>
          {data.frozen.map((id) => (
            <p key={id}>
              <button onClick={() => inspect(id)}>
                Select {id.slice(0, 12)}
              </button>{" "}
              {id}
            </p>
          ))}
        </details>
      )}
      {!data.members.length ? (
        <p>
          No eligible membership evidence. Check the cutoff or run history-demo
          in the dedicated workspace.
        </p>
      ) : (
        <>
          <Universe members={data.members} asset={asset} pick={pick} />
          <div className="stack">
            {!current ? (
              <Loading />
            ) : !selected ? (
              <p>
                Security unavailable for this selection. Choose a covered
                listing.
              </p>
            ) : (
              <div>
                <h3>
                  {selected.symbol} · {selected.security} / {selected.issuer}
                </h3>
                <p>
                  Listing effective {selected.effective} · {selected.status} ·{" "}
                  {selected.valid} of {selected.expected} sessions
                </p>
                <p>
                  {selected.reasons.join(" · ")} {selected.gaps.join(", ")}
                </p>
                <div className="history-actions">
                  <button onClick={() => pin({ member: selected, label })}>
                    Pin for comparison
                  </button>
                  {comparison && (
                    <button onClick={() => pin()}>Clear comparison</button>
                  )}
                </div>
                {comparison && (
                  <p>
                    Pinned {comparison.member.symbol} · {comparison.label} ·
                    sales YoY {percent(comparison.member.values.yoy)}
                  </p>
                )}
                <h3>Sales YoY {percent(selected.values.yoy)}</h3>
                <p>
                  Sales {selected.values.sales ?? "—"} / comparative{" "}
                  {selected.values.prior ?? "—"} − 1 · original prior{" "}
                  {selected.values.original_prior ?? "—"} USD M
                </p>
                <p>
                  20-session return {percent(selected.values.return_20)} ·
                  Operating margin {percent(selected.values.operating_margin)} ·
                  Yield slope {selected.values.slope_bp ?? "—"} bp
                </p>
                <MarketCharts
                  key={asset + data.version}
                  data={data}
                  asset={asset}
                  frozen={frozen}
                />
                <details>
                  <summary>All metrics · {data.formula}</summary>
                  <p>
                    Ratios are fractions. Windows count sessions. A dash
                    indicates insufficient or unsupported inputs.
                  </p>
                  {Object.entries(selected.values).map(([k, v]) => (
                    <details key={k}>
                      <summary className="history-metric">
                        <span>{k.replaceAll("_", " ")}</span>
                        <b>
                          {v ?? "—"} {data.units[k]}
                        </b>
                        {comparison && (
                          <small>
                            pinned {comparison.member.values[k] ?? "—"}
                          </small>
                        )}
                      </summary>
                      <p>{formula(k)}</p>
                    </details>
                  ))}
                </details>
                <details open={offset > 0}>
                  <summary>Dated inputs and revisions</summary>
                  {data.evidence.map((r) => (
                    <details key={r.ref}>
                      <summary>
                        {r.entity} · {r.series} · {r.day}
                      </summary>
                      <p>
                        Published {r.published} · eligible {r.ready}
                      </p>
                      <dl>
                        {Object.entries(
                          JSON.parse(r.details) as Record<string, unknown>,
                        ).map(([name, value]) => (
                          <div className="history-metric" key={name}>
                            <dt>{name.replaceAll("_", " ")}</dt>
                            <dd>
                              {typeof value === "object" && value !== null
                                ? JSON.stringify(value)
                                : String(value ?? "—")}
                            </dd>
                          </div>
                        ))}
                      </dl>
                      <p>Revision {r.ref}</p>
                    </details>
                  ))}
                  <button disabled={!offset} onClick={() => page(offset - 25)}>
                    Newer
                  </button>{" "}
                  <button
                    disabled={data.evidence.length < 25}
                    onClick={() => page(offset + 25)}
                  >
                    Older
                  </button>
                </details>
              </div>
            )}
          </div>
          <div className="history-actions">
            {!frozen && (
              <button
                className="primary"
                disabled={busy || !current}
                onClick={() => run()}
              >
                Freeze snapshot
              </button>
            )}
            {snapshot && (
              <button onClick={() => inspect(snapshot)}>
                Inspect frozen snapshot
              </button>
            )}
            {(frozen || snapshot) && (
              <button
                disabled={busy || !current}
                onClick={() => run(frozen || snapshot)}
              >
                Preview paper dataset
              </button>
            )}
          </div>
          {(frozen || snapshot) && <p>Frozen {frozen || snapshot}</p>}
          {preview && (
            <p>
              Synthetic · {preview.assets.join(" / ")} · {preview.sessions}{" "}
              sessions · {preview.actions} actions · {preview.digest}. Confirm
              separately with the private CLI.
            </p>
          )}
          {busy && <p role="status">Checking evidence…</p>}
          {message && <p role="alert">{message}</p>}
        </>
      )}
    </>
  );
}

function formula(name: string) {
  const key = name.replace(/^ttm_/, "");
  const rules: Record<string, string> = {
    yoy: "Quarterly sales / same-filing comparative − 1",
    sequential: "Sales / preceding quarter sales − 1",
    acceleration_pp: "100 × change in consecutive year-over-year growth rates",
    market_cap: "Raw close × ending common shares. Single class only.",
    pe: "Market cap / trailing income available to common",
    ps: "Market cap / trailing sales",
    pfcf: "Market cap / trailing free cash flow",
    roic: "Trailing operating income × 0.75 / average opening and closing capital. Capital equals debt plus equity less cash.",
    debt: "Short debt + long debt",
    net_debt: "Debt − cash",
    current_ratio: "Current assets / current liabilities",
    debt_equity: "Debt / equity",
    fcf: "Operating cash flow − capital spending",
    slope_bp: "100 × (10-year yield − 2-year yield)",
    inflation_yoy: "CPI / CPI twelve months earlier − 1",
    daily_return:
      "Split-adjusted close plus ex-date distributions, divided by prior raw close, less one.",
    level:
      "Growth of one unit with distributions reinvested at the ex-date close.",
    drawdown: "Total return level / running peak − 1",
    worst: "Minimum signed drawdown since inception",
    recovery_index:
      "First session back to the peak after the worst drawdown. Zero-based, blank if unrecovered.",
    share_change:
      "Ending shares / previous quarter shares − 1, on the same share basis.",
    prior: "Comparative in the selected filing",
    original_prior: "Year-ago filing as known at this cutoff",
  };
  const label = name.startsWith("ttm_") ? "Four consecutive quarters. " : "";
  if (rules[key]) return label + rules[key];
  if (key.endsWith("_margin"))
    return label + key.replace("_margin", "") + " / sales";
  if (key.startsWith("volatility_"))
    return "Sample standard deviation of returns × √252";
  if (key.startsWith("volume_")) return "Arithmetic mean of daily volume";
  if (key.startsWith("return_"))
    return "Product of one plus each daily total return, less one";
  if (key.startsWith("corr_"))
    return "Pearson correlation of aligned daily returns";
  if (key.startsWith("relative_"))
    return "Compounded growth factor / benchmark growth factor − 1";
  if (key.endsWith("_days"))
    return "Effective date less economic observation date";
  if (key.endsWith("_change_bp"))
    return "100 × change in the reported percentage rate";
  if (key.endsWith("_change")) return "Change since preceding observation";
  return (
    label +
    (name.startsWith("ttm_")
      ? "Sum of reported flows."
      : "Reported input from the latest eligible release. See dated inputs below.")
  );
}
