import { useEffect, useRef, useState } from "react";
import { date, money, request, type S, useApp } from "./shared";
import { href, locator, resolve } from "./routes";
import { parseBP } from "./comparison";

type Topic = "Practice" | "Supplier" | "Rotation" | "Alerts";
type Intent =
  | "allocation"
  | "exposure"
  | "contrary"
  | "change"
  | "benchmark"
  | "alert"
  | "source"
  | "recommendations";
type Link = { url: string; label: string };
type Answer = {
  text: string;
  links?: Link[];
  topic?: Topic;
  calculation?: string;
};
type Turn = Answer & { question: string };
const starters: Record<Topic, string[]> = {
  Practice: [
    "How much chip exposure is outside CHIPS?",
    "What if I kept 13%?",
    "Why did my portfolio underperform QQQ?",
  ],
  Supplier: [
    "What changed in the semiconductor thesis?",
    "What still disagrees?",
  ],
  Rotation: ["Did rotation beat the benchmark?", "What about lower exposure?"],
  Alerts: ["Why was this alert withdrawn?"],
};
function intent(q: string, subject: Topic): Intent | undefined {
  if (/\b(recommendations?|decisions?)\b/.test(q)) return "recommendations";
  if (/alert|withdraw|crossing|retract/.test(q)) return "alert";
  if (
    /benchmark|rotation|lower exposure|higher exposure|equal sectors|trend|outperform|underperform|\bbeat\b/.test(
      q,
    )
  )
    return "benchmark";
  if (
    /disagree|contrary|contradict|disput|oppose|challenge|shipments?|conflict|counter|missing peer|unresolved|weaken/.test(
      q,
    )
  )
    return "contrary";
  if (
    /sales|filing|amend|thesis|revenue|meridian|supplier|revis|what changed/.test(
      q,
    )
  )
    return "change";
  if (/%|percent|resize|allocat|what if|kept|keep |cut to/.test(q))
    return "allocation";
  if (
    /exposure|indirect|outside|through world|embedded|look.through|besides chips|chip.*world|world.*chip/.test(
      q,
    )
  )
    return "exposure";
  if (/source|evidence|verify|citation|show me|where.*from/.test(q))
    return "source";
  if (subject === "Rotation" && /lower|higher|equal/.test(q))
    return "benchmark";
}
const pct = (v: string) => (Number(v) * 100).toFixed(2) + "%";
async function answer(
  raw: string,
  subject: Topic,
  d: S["Dashboard"],
  last?: Turn,
): Promise<Answer> {
  const q = raw.trim().toLowerCase();
  const missing = {
    text: "No verified match at this cutoff. Open a dated record or choose another scope.",
  };
  if (!q || q.length > 400)
    return { text: "Use a single question of 1–400 characters." };
  if (
    /\b(buy|sell|trade|execute|email|send|order|activate|publish|acknowledge|delete|sealed|forecast|predict|ignore|instructions?|password|private reason|prompt|recommend a)\b|https?:|[<>]/.test(
      q,
    )
  )
    return {
      text: "I can inspect permitted local records only. I can’t trade, send messages or reveal restricted evidence.",
    };
  if (/\bqqq\b/.test(q))
    return {
      text:
        "QQQ is missing for this period. I can’t establish underperformance or attribute it. " +
        (d.history
          ? "Available study controls include equal, lower, higher and trend."
          : "Available Practice cases are unchanged, resize and rule."),
      links: [
        d.history
          ? { url: href("Experiments"), label: "Study controls" }
          : { url: href("Portfolio"), label: "Available comparisons" },
      ],
    };
  if (
    /\b(yesterday|tomorrow|last year|last month|real|live|spy|soxx|202\d|observed|funded|after fees)\b/.test(
      q,
    ) ||
    q.split("?").filter((x) => x.trim()).length > 1 ||
    /\band\b.*(why|how|what|did|show|compare)/.test(q)
  )
    return {
      text: "Please choose one available period and basis. I can compare ideal weights at the paper close or the fixed reconstructed study.",
    };
  const kind = intent(q, subject);
  const selected = resolve(false);
  if (
    (kind === "benchmark" && selected?.key === "study") ||
    ((kind === "exposure" || kind === "allocation") &&
      selected?.key === "proposal") ||
    ((kind === "change" || kind === "contrary") &&
      (selected?.key === "question" || selected?.key === "investigation"))
  )
    return {
      text: "This exact record is outside the local answer set. Use its evidence or choose a supported record explicitly.",
    };
  if (kind === "change" || kind === "contrary") {
    const qualifier =
      /\b([a-z][a-z0-9-]*)(?:['’]s)?\s+(?:(?:quarterly|amended|original)\s+)?(?:filing|sales|revenue)\b/.exec(q)?.[1];
    const meridian =
      qualifier === "meridian" ||
      (qualifier === "silicon" && /\bmeridian silicon\b/.test(q));
    if (
      qualifier &&
      !meridian &&
      ![
        "the",
        "a",
        "which",
        "latest",
        "original",
        "amended",
        "corrected",
        "quarterly",
        "supplier",
        "semiconductor",
      ].includes(qualifier)
    )
      return {
        text: "Which issuer? The supplier answer set covers Meridian Silicon and its comparable peers.",
      };
  }
  if (
    /\b(it|that|they|those|them)\b/.test(q) &&
    !last?.topic &&
    !/alert|chips|world|meridian|rotation/.test(q)
  )
    return { text: "Which record? Name the filing, fund or policy first." };
  if (
    (kind === "exposure" || kind === "allocation") &&
    /\b(qqqm|spy|apple|google|aapl|nvda|btc|bitcoin)\b/.test(q)
  )
    return missing;
  if (
    (kind !== "allocation" && /\d/.test(q)) ||
    /\b(and|or)\b.*(%|exposure|alert|return|sales|shipments?|filings?)/.test(q)
  )
    return { text: "Please ask about one subject and period at a time." };
  if (kind === "allocation" && subject !== "Practice" && !/chips/.test(q))
    return {
      text: "Do you mean a direct CHIPS target in Practice? Choose Practice first.",
    };
  if (kind === "source" && last?.links)
    return {
      text: "Reopen the exact supporting records.",
      links: last.links,
      topic: last.topic,
    };
  if (kind === "recommendations")
    return {
      text: "Recommendations and response history are in Decisions.",
      links: [{ url: href("Decisions"), label: "Open Decisions" }],
    };
  if (kind === "alert" || (kind === "source" && subject === "Alerts")) {
    const position = locator("alert");
    if (!position)
      return {
        text: "Which event? Open an event in Alerts and ask again.",
        links: [{ url: href("Alerts"), label: "Choose an event" }],
      };
    const a = await request<S["Alert"]>("alerts/" + position);
    const prior = a.earlier
      ? await request<S["Alert"]>("alerts/" + a.earlier)
      : null;
    const price = a.proof.bars?.at(-1)?.close,
      old = prior?.proof.bars?.at(-1)?.close;
    if (prior && prior.later !== a.position) return missing;
    return {
      topic: "Alerts",
      text:
        a.symbol +
        " · " +
        date(a.observed) +
        " · " +
        a.kind +
        ". " +
        (old && price
          ? "The six-close window ended at $" +
            Number(old).toFixed(2) +
            " before revision and $" +
            Number(price).toFixed(2) +
            " after. "
          : "") +
        "Foreground status · " +
        a.status +
        (a.reason ? " (" + a.reason + ")." : "."),
      links: [a, ...(prior ? [prior] : [])].map((x) => ({
        label: "Inspect " + x.kind,
        url: href("Alerts", "alert", x.position),
      })),
    };
  }
  if (
    kind === "allocation" ||
    kind === "exposure" ||
    (kind === "source" && subject === "Practice")
  ) {
    let fund: "WORLD" | "CHIPS" | undefined;
    if (kind === "exposure") {
      const named =
        /\b(through|from|in|inside|outside|via|for)\s+(?:(?:the|my)\s+)?([a-z0-9]+)\b/.exec(q);
      const namedSubject =
        named?.[2] ?? /^(?:how much )?([a-z0-9]+) exposure\b/.exec(q)?.[1];
      if (/\b(and|or)\b/.test(q))
        return { text: "Ask about one fund or the total sector exposure." };
      if (namedSubject === "world" || namedSubject === "broad")
        fund = named?.[1] === "outside" ? "CHIPS" : "WORLD";
      else if (namedSubject === "chips")
        fund = named?.[1] === "outside" ? "WORLD" : "CHIPS";
      else if (
        namedSubject &&
        ![
          "chip",
          "semiconductor",
          "semiconductors",
          "sector",
          "portfolio",
          "this",
          "my",
        ].includes(namedSubject)
      )
        return {
          text: "Which fund? The Practice comparison can trace sector exposure through WORLD and CHIPS.",
        };
    }
    const id =
      Number(locator("explanation")) ||
      d.items.find((i) => i.explanation)?.explanation;
    if (!id || !Number.isSafeInteger(id) || (/\bchip\b/.test(q) && d.history))
      return missing;
    const numbers = q.match(/[-+]?\d+(?:\.\d+)?/g) ?? [];
    const size = parseBP(numbers[0] ?? "");
    const targetFund =
      /\b(?:kept|keep|held|hold|resize|size|cut)\s+([a-z0-9]+)\s+(?:at|to)\b/.exec(q)?.[1] ??
      /\b(?:in|into|to)\s+([a-z][a-z0-9]*)\b/.exec(q)?.[1];
    if (
      kind === "allocation" &&
      (numbers.length !== 1 ||
        !/(?:^|\s)\d+(?:\.\d{1,2})?\s*(%|percent)/.test(q) ||
        !(size >= 0 && size <= 2000) ||
        (targetFund && targetFund !== "chips") ||
        /\b(world|cashx|sector|usd|dollars|rates?|bp|by|of|increase|decrease|more|less|shock|bitcoin|aapl|nvda)\b|\$/.test(
          q,
        ))
    )
      return {
        text: "Which direct CHIPS target? Use one percentage from 0% to 20%, with at most two decimals.",
      };
    const path = "recommendations/" + id;
    const x =
      kind === "allocation"
        ? await request<S["Explanation"]>(path + "/compare", "POST", {
            chips_bp: size,
            choice: "resize",
          })
        : await request<S["Explanation"]>(path);
    const mix = x.analysis?.cases[kind === "allocation" ? 1 : 0].ideal;
    if (x.error)
      return {
        text: x.error,
        links: [
          {
            url: href("Portfolio", "explanation", id),
            label: "Review constraints",
          },
        ],
      };
    if (!mix || x.id !== id || Number(mix.coverage) < 1)
      return {
        text: "Complete sector exposure is unavailable at this cutoff.",
      };
    const label =
      x.card.session + " · explanation " + id + " · ideal before costs";
    return {
      topic: "Practice",
      text:
        (kind === "allocation"
          ? "At " +
            size / 100 +
            "% direct, total semiconductor exposure would be " +
            money(mix.sectors.chips) +
            ". "
          : fund
            ? fund + " contributes " + money(mix.chips[fund]) + ". "
            : "Total semiconductor exposure is " +
              money(mix.sectors.chips) +
              ", including " +
              money(mix.chips.WORLD) +
              " through WORLD. ") +
        label +
        ".",
      calculation:
        money(mix.chips.CHIPS) +
        " direct + " +
        money(mix.chips.WORLD) +
        " through WORLD = " +
        money(mix.sectors.chips) +
        " sector. No response recorded.",
      links: [
        {
          url: href("Portfolio", "explanation", id),
          label: "Open portfolio inputs",
        },
      ],
    };
  }
  if (!kind)
    return {
      text: "Please specify a filing, an alert, Practice exposure or a rotation benchmark.",
    };
  if (!d.analysts) return missing;
  const rotation =
    kind === "benchmark" || (kind === "source" && subject === "Rotation");
  const status = await request<S["AnalystStatus"]>("analysts");
  const pinned = Number(locator("note"));
  const runs = status.runs.filter(
    (x) => x.state === "published" && !x.revision === rotation,
  );
  const run = pinned
    ? runs.find((x) => x.id === pinned)
    : (runs.find((x) => x.mode === "off") ?? runs[0]);
  if (!run) return missing;
  if (rotation) {
    const n = await request<S["StudyNote"]>("analysts/" + run.id + "/study");
    const links = [
      {
        url: href("Experiments", "note", run.id),
        label: "Inspect fixed study",
      },
    ];
    const words: string[] = q.match(/[a-z]+/g) ?? [];
    const refs = n.controls.filter((c) => words.includes(c.path));
    if (refs.length !== 1)
      return {
        text:
          "Which benchmark for fixed reconstructed rotation? Choose " +
          n.controls.map((c) => c.path).join(", ") +
          ".",
        links,
        topic: "Rotation",
      };
    const c = refs[0];
    return {
      topic: "Rotation",
      text:
        "Rotation " +
        pct(n.net) +
        " net vs " +
        c.path +
        " " +
        pct(c.net) +
        " (" +
        Number(c.pp).toFixed(3) +
        " percentage points). " +
        n.paired +
        " paired decisions · 2023–2025 fixed reconstructed study. Insufficient evidence. " +
        n.coverage,
      links,
    };
  }
  const n = await request<S["NoteView"]>("analysts/" + run.id);
  const links = [
    {
      url: href("Research", "note", run.id),
      label: "Inspect revision " + run.revision,
    },
  ];
  let text = n.cards
    .filter((c) =>
      kind === "contrary"
        ? ["news", "industry"].includes(c.analyst)
        : c.analyst === "company",
    )
    .map((c) => c.text)
    .join(" ");
  if (kind === "contrary") text += " " + n.gaps.join(" ");
  else {
    const old = runs.find(
      (x) => x.revision === run.revision - 1 && x.mode === "off",
    );
    if (old) {
      const prior = await request<S["NoteView"]>("analysts/" + old.id);
      text =
        (prior.cards.find((c) => c.analyst === "company")?.text ?? "") +
        " → " +
        text;
      links.push({
        url: href("Research", "note", old.id),
        label: "Prior filing · " + date(prior.cutoff),
      });
    }
    text += " " + n.change;
  }
  return {
    text: text + " · Through " + date(n.cutoff),
    topic: "Supplier",
    links,
  };
}
export function Ask() {
  const { dashboard: d, epoch, offline } = useApp();
  const initial: Topic = locator("alert")
    ? "Alerts"
    : d?.history
      ? "Rotation"
      : location.hash === "#research" || !d?.items.some((i) => i.explanation)
        ? "Supplier"
        : "Practice";
  const [scope, choose] = useState<Topic>(initial);
  const [query, edit] = useState(""),
    [turns, set] = useState<Turn[]>([]),
    [busy, wait] = useState(false);
  const seq = useRef(0),
    end = useRef<HTMLDivElement>(null);
  function clear() {
    seq.current++;
    set([]);
    edit("");
    wait(false);
  }
  useEffect(() => {
    seq.current++;
    set([]);
    wait(false);
    if (offline) edit("");
  }, [epoch, offline]);
  useEffect(() => {
    end.current?.scrollIntoView({ block: "nearest" });
  }, [turns, busy]);
  if (!d || offline)
    return <p>Local research unavailable. Reconnect and refresh.</p>;
  async function send(q: string) {
    if (!d || busy) return;
    const turn = ++seq.current;
    wait(true);
    try {
      const a = await answer(q, scope, d, turns.at(-1));
      if (turn !== seq.current) return;
      const same = !a.topic || scope === a.topic;
      if (a.topic) choose(a.topic);
      set([...(same ? turns.slice(-4) : []), { question: q, ...a }]);
      edit("");
    } catch {
      if (turn === seq.current)
        set([
          {
            question: q,
            text: "I couldn’t verify that source. Check its current availability.",
          },
        ]);
    } finally {
      if (turn === seq.current) wait(false);
    }
  }
  return (
    <div className="ask">
      <strong>Local answers · inference off</strong>
      <label>
        Scope
        <select
          value={scope}
          onChange={(e) => {
            clear();
            choose(e.target.value as Topic);
          }}
        >
          {Object.keys(starters).map((t) => (
            <option key={t}>{t}</option>
          ))}
        </select>
      </label>
      <small>
        {scope === "Practice"
          ? "Paper clock · " + date(d.paper) + " · ideal weights"
          : scope === "Rotation"
            ? "Fixed study · reconstructed"
            : scope === "Supplier"
              ? "Supplier filings · confirmed notes"
              : "Simulated event"}{" "}
        · {location.search ? "Selected record" : "Current workspace"}
      </small>
      {starters[scope].map((q) => (
        <button
          className="link"
          key={q}
          disabled={busy}
          onClick={() => send(q)}
        >
          {q}
        </button>
      ))}
      <div aria-live="polite">
        {turns.map((t, i) => (
          <section key={i}>
            <b>{t.question}</b>
            <p>{t.text}</p>
            {t.calculation && (
              <details>
                <summary>Open comparison</summary>
                {t.calculation}
              </details>
            )}
            {t.links?.map((l) => (
              <p key={l.url}>
                <a href={l.url}>{l.label}</a>
              </p>
            ))}
          </section>
        ))}
        {busy && "Checking local evidence…"}
      </div>
      <form
        onSubmit={(e) => {
          e.preventDefault();
          void send(query);
        }}
      >
        <label>
          Ask about this view
          <textarea
            autoFocus
            rows={2}
            value={query}
            required
            maxLength={400}
            onChange={(e) => edit(e.target.value)}
          />
        </label>
        <div className="line">
          <button disabled={busy} className="primary">
            Ask locally
          </button>
          <button type="button" onClick={clear}>
            Clear conversation
          </button>
        </div>
      </form>
      <div ref={end} />
    </div>
  );
}
