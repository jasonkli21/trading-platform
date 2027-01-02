import {
  createContext,
  useContext,
  useEffect,
  useLayoutEffect,
  useRef,
  useState,
  type ReactNode,
} from "react";
import { X, ArrowUpRight, FileText, Clock3 } from "lucide-react";
import { bind, workspace } from "./routes";
import type { components } from "./schema";

export type S = components["schemas"];
export type Today = S["Today"];
export type Question = S["Version_Question_"];
export type Watch = S["Version_Watchlist_"];
export type Action = { title: string; content: ReactNode };
export const Context = createContext<{
  data: Today;
  dashboard?: S["Dashboard"];
  offline: boolean;
  epoch: number;

  reload: () => Promise<void>;
  open: (action: Action) => void;
  close: () => void;
  go: (page: string) => void;
}>(null!);
export const useApp = () => useContext(Context);
const pending = new Map<string, Promise<unknown>>();
let generation = 0;
export function invalidate() {
  generation++;
  pending.clear();
}
export function request<T>(
  path: string,
  method = "GET",
  body?: unknown,
  rev?: number | string,
  key?: string,
): Promise<T> {
  if (method !== "GET") return fetchOne<T>(path, method, body, rev, key);
  if (!pending.has(path)) {
    const result = fetchOne<T>(path).finally(() => {
      if (pending.get(path) === result) pending.delete(path);
    });
    pending.set(path, result);
  }
  return pending.get(path) as Promise<T>;
}
async function fetchOne<T>(
  path: string,
  method = "GET",
  body?: unknown,
  rev?: number | string,
  key?: string,
): Promise<T> {
  if (
    method !== "GET" &&
    (!navigator.onLine || document.querySelector(".disconnected"))
  )
    throw Error("Reconnect and refresh first.");
  const start = generation;
  const response = await fetch("/v1/" + path, {
    method,
    cache: "no-store",
    signal: AbortSignal.timeout(path === "strategies" ? 210000 : 45000),

    headers: {
      "Content-Type": "application/json",
      "X-Research": "1",
      ...(workspace() ? { "X-Workspace": workspace() } : {}),
      ...(rev === undefined ? {} : { "If-Match": String(rev) }),
      ...(method === "POST" || key !== undefined
        ? { "Idempotency-Key": key ?? crypto.randomUUID() }
        : {}),
    },
    body: JSON.stringify(body),
  });
  const id = response.headers.get("X-Workspace") ?? "";
  if (start !== generation) throw Error("Session changed.");
  if (
    response.status === 401 ||
    response.status === 403 ||
    (workspace() && workspace() !== id && response.ok)
  ) {
    window.dispatchEvent(new Event("accesslost"));
    throw Error("Owner or workspace changed. Reopen Today.");
  }
  if (path === "today" && response.ok) bind(id);
  if (!response.ok) {
    const error = await response.json().catch(() => null);
    throw new Error(
      error?.detail?.message ??
        (response.status === 403
          ? "Owner access required."
          : "Unable to load this item. Please retry."),
    );
  }
  const result = await response.json();
  if (start !== generation) throw Error("Session changed.");
  return result;
}
export function useRemote<T>(path: string) {
  const { epoch } = useApp();
  const [state, set] = useState<{ path?: string; data?: T; error?: string }>(
    {},
  );
  useEffect(() => {
    if (!path) return;
    let alive = true;
    request<T>(path)
      .then((data) => {
        if (alive) set({ path, data });
      })
      .catch((e) => {
        if (alive) set({ path, error: e.message });
      });
    return () => {
      alive = false;
    };
  }, [path, epoch]);
  return state.path === path ? state : {};
}
export function Loading({ error }: { error?: string }) {
  const { reload } = useApp();
  return error ? (
    <p role="alert">
      {error} <button onClick={reload}>Retry</button>
    </p>
  ) : (
    <p role="status">Loading…</p>
  );
}
export function date(
  value?: string | null,
  zone = "America/Los_Angeles",
  day = false,
  weekday = false,
) {
  if (!value) return "—";
  try {
    new Intl.DateTimeFormat("en-US", { timeZone: zone });
  } catch {
    return new Date(value).toISOString() + " (UTC fallback)";
  }
  return new Date(value).toLocaleString("en-US", {
    timeZone: zone,
    month: day ? "long" : "short",
    day: "numeric",
    year: "numeric",
    ...(weekday ? { weekday: "short" as const } : {}),
    ...(day
      ? { weekday: "long" }
      : { hour: "numeric", minute: "2-digit", timeZoneName: "short" }),
  });
}
export const signed = (v?: string | null) =>
  Number(v)
    .toLocaleString("en-US", {
      signDisplay: "exceptZero",
      maximumFractionDigits: 2,
    })
    .replace("-", "−");
export const money = (n: string | number) =>
  Number(n).toLocaleString("en-US", {
    style: "currency",
    currency: "USD",
    maximumFractionDigits: 2,
    minimumFractionDigits: 0,
  });
export function Modal({ action }: { action: Action }) {
  const ref = useRef<HTMLDialogElement>(null);
  const { close } = useApp();
  useLayoutEffect(() => {
    const d = ref.current!;
    d.showModal();
    return () => d.close();
  }, []);
  return (
    <dialog
      aria-label={action.title}
      ref={ref}
      onCancel={(e) => {
        e.preventDefault();
        close();
      }}
      onClick={(e) => {
        if (e.target === ref.current) close();
      }}
    >
      <div>
        <div className="modalHead row">
          <h2>{action.title}</h2>
          <button className="icon" aria-label="Close" onClick={close}>
            <X />
          </button>
        </div>
        <div className="pad">{action.content}</div>
      </div>
    </dialog>
  );
}
export function Badge({
  children,
  warn = false,
}: {
  children: ReactNode;
  warn?: boolean;
}) {
  return (
    <span className={"badge " + (warn ? "warn" : "")}>
      {warn && <Clock3 />}
      {children}
    </span>
  );
}
export function sourceName(src: string, data: Today) {
  if (src.startsWith("etf:")) return src.slice(4);
  for (const w of data.watchlists) {
    const found = [w.spec.issuer, ...w.spec.peers].find(
      (i) => i.cik === src.slice(4),
    );
    if (found) return found.name;
  }
  return src;
}
export function Proof({ id, children }: { id: string; children: ReactNode }) {
  const { open } = useApp();
  return (
    <button
      className="link"
      onClick={() =>
        open({ title: "Source record", content: <Evidence id={id} /> })
      }
    >
      {children}
      <ArrowUpRight />
    </button>
  );
}
function Evidence({ id }: { id: string }) {
  const { data: app } = useApp();
  const { data: e, error } = useRemote<S["Evidence"]>("evidence/" + id);
  if (!e) return <Loading error={error} />;
  const zone = app.preferences.spec.zone;
  const { url, ...fields } = e.data;
  return (
    <>
      <div className="row">
        <strong>
          {e.kind === "bar" ? "Daily price" : e.data.form} · {e.source}
        </strong>
        <Badge warn={!e.verified}>
          {e.verified ? "Verified" : "Unverified"}
        </Badge>
      </div>
      <h3>
        {e.data.value
          ? money(e.data.value) + " revenue"
          : e.data.close
            ? money(e.data.close) + " close"
            : e.data.accession}
      </h3>
      {e.predecessor && <Proof id={e.predecessor}>Previous evidence</Proof>}
      {e.successors.map((i) => (
        <Proof key={i} id={i}>
          Replacement evidence
        </Proof>
      ))}
      {typeof url === "string" &&
        url.startsWith("https://www.sec.gov/Archives/edgar/data/") && (
          <a target="_blank" rel="noreferrer" href={url}>
            Open SEC filing ↗
          </a>
        )}
      <dl>
        {Object.entries({
          Published: date(e.published, zone),
          "First seen": date(e.seen, zone),
          Recorded: date(e.recorded, zone),
          Verified: date(e.verified, zone),
          ...fields,
          Revision: id,
          "SHA-256": e.digest,
        }).map(([k, val]) => (
          <div key={k}>
            <dt>{k}</dt>
            <dd>{val}</dd>
          </div>
        ))}
      </dl>
    </>
  );
}
export function Figures({ r }: { r: S["Result"] }) {
  if (!r.value || !r.base || r.state !== "verified")
    return (
      <div>
        {r.reason}{" "}
        {r.ids.map((i) => (
          <Proof id={i} key={i}>
            Record
          </Proof>
        ))}
      </div>
    );
  return (
    <span className="figures">
      <Proof id={r.ids[0]}>{money(r.value)}</Proof> vs.{" "}
      <Proof id={r.ids[1]}>{money(r.base)}</Proof>
    </span>
  );
}
export function Finding({
  body: b,
  issuer,
}: {
  body: S["Body"];
  issuer?: string;
}) {
  const { data } = useApp();
  const m = b.main;
  const verified = m.state === "verified";
  const contrary = b.peers.find((p) => p.signal === "contradicts");
  return (
    <div className="finding">
      <div className="line">
        <b>{issuer ?? m.source}</b>
        <span className="muted">{m.period && "Quarter ended " + m.period}</span>
      </div>
      {verified ? (
        <>
          <div className="line">
            <strong className="number">{signed(m.change)}%</strong>
            <span>
              Revenue year over year
              <br />
              <span className="muted">{b.interpretation} · one issuer</span>
            </span>
          </div>
          {b.delta != null && (
            <>
              <p className="revision">
                Revised by {signed(b.delta)} percentage points
              </p>
              {b.previous_result && (
                <details>
                  <summary>
                    Previous calculation · {signed(b.previous_result.change)}%
                  </summary>
                  <Figures r={b.previous_result} />
                </details>
              )}
            </>
          )}
        </>
      ) : (
        <Badge warn>{m.state}</Badge>
      )}
      <Figures r={m} />
      {verified && (
        <details>
          <summary>Calculation &amp; verification</summary>
          <p>
            100 × (current revenue ÷ prior-year revenue − 1). Standalone fiscal
            quarters in USD, consolidated US GAAP.
          </p>
          <small>
            {b.method} · Expires {date(m.expires, data.preferences.spec.zone)}
          </small>
        </details>
      )}
      {verified && (
        <div className="peers">
          <div className="row">
            <b>Peer check</b>
            <small>
              {b.peers.length
                ? b.observed + " of " + b.peers.length + " observed"
                : "None selected"}
            </small>
          </div>
          {b.peers.length > 0 && (
            <small>
              {b.peers.filter((p) => p.signal === "confirms").length} confirm
              this direction · {b.peers.length - b.observed} missing
            </small>
          )}
          {b.peers.map((p) => (
            <div className="row peer" key={p.source}>
              <span>
                {p.name}
                <small>{p.signal === "missing" ? p.reason : p.signal}</small>
              </span>
              {p.signal === "missing" ? (
                <span className="muted">Missing</span>
              ) : (
                <Proof id={p.ids[0]}>{signed(p.change)}%</Proof>
              )}
            </div>
          ))}
          {b.peers
            .filter((p) => p.ids.length > 0)
            .map((p) => (
              <details className="peerSources" key={p.source}>
                <summary>{p.name} · sources</summary>
                <small>{p.period && "Quarter ended " + p.period}</small>
                <Figures r={p} />
              </details>
            ))}
          {contrary && (
            <p>
              {contrary.name} moved in the opposite direction. One issuer alone
              cannot establish a sector trend.
            </p>
          )}
          <small>{b.followup}</small>
        </div>
      )}
    </div>
  );
}
export function Coverage({
  items,
  full = false,
}: {
  items: S["Health"][];
  full?: boolean;
}) {
  const { data } = useApp();
  const zone = data.preferences.spec.zone;
  return (
    <div>
      {items.map((h) => (
        <div key={h.source} className="health">
          <div className="row">
            <div>
              <b>{h.name ?? h.source}</b>
              <small>
                {h.source.startsWith("sec:") ? "SEC EDGAR" : "Tiingo"} ·{" "}
                {h.status}
              </small>
            </div>
            <Badge warn={!h.healthy}>
              {h.healthy ? "Current" : h.overdue ? "Overdue" : "Check"}
            </Badge>
          </div>
          {h.price?.change && (
            <p>
              <Proof id={h.price.ids[0]}>{money(h.price.close!)} close</Proof> ·{" "}
              <Proof id={h.price.ids[1]}>
                {signed(h.price.change)}% adjusted
              </Proof>
              <small>
                {h.price.session} · Split and dividend adjusted change vs. prior
                session
              </small>
            </p>
          )}
          <small>Last success {date(h.success, zone)}</small>
          {full && (
            <small>
              {h.source} · {h.delay}
              <br />
              Last attempt {date(h.attempt, zone)}
              <br />
              Newest observation {h.newest ?? "none"}
              <br />
              Next check {date(h.due, zone)}
              {h.gap && (
                <>
                  <br />
                  {h.gap}
                </>
              )}
            </small>
          )}
        </div>
      ))}
      {items.length === 0 && <p>No active sources</p>}
    </div>
  );
}
export function Brief({ id }: { id: string }) {
  const { data: r, error } = useRemote<S["Report"]>("reports/" + id);
  if (!r) return <Loading error={error} />;
  const a = r.artifact;
  return (
    <>
      <div className="row">
        <span className="label">
          <FileText /> Original · {a.run.session}
        </span>
        <Badge warn={a.status !== "complete"}>{a.status}</Badge>
      </div>
      <p>Cutoff {date(r.cutoff, String(a.run.zone))}</p>
      <small>
        {a.previous
          ? "Since " + date(a.previous, String(a.run.zone))
          : "First scheduled brief"}{" "}
        · Published {date(r.created, String(a.run.zone))}
      </small>
      {r.corrections.length > 0 && (
        <p className="notice">
          Corrected later. The original figures below are preserved.{" "}
          <a
            href="#corrections"
            onClick={(e) => {
              e.preventDefault();
              document.querySelector("#corrections")?.scrollIntoView();
            }}
          >
            See corrections ↓
          </a>
        </p>
      )}
      <h3>{a.summary}</h3>
      {a.sections.map((s) => (
        <section key={s.id}>
          <h3>{s.title}</h3>
          <small>{s.funds.join(" · ")}</small>
          <Finding body={s.body} issuer={s.issuer ?? undefined} />
        </section>
      ))}
      <p>{a.note}</p>
      <details>
        <summary>Coverage at cutoff</summary>
        <Coverage items={a.coverage} full />
      </details>
      {r.corrections.length > 0 && (
        <section id="corrections">
          <h2>Corrections</h2>
          {r.corrections.map((c) => (
            <div key={c.input}>
              <Proof id={c.input}>Replacement record</Proof>
              <p>{date(c.at, String(a.run.zone))}</p>
              {c.body && <Finding body={c.body} />}
            </div>
          ))}
        </section>
      )}
    </>
  );
}
