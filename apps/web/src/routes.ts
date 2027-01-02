import {
  Sun,
  Files,
  Bell,
  ChartNoAxesCombined,
  ListChecks,
  BookOpen,
  Telescope,
  Scale,
  Wallet,
  History,
  Network,
  FlaskConical,
  Settings2,
} from "lucide-react";
export const routes = [
  ["Today", "Daily", Sun, true],
  ["Reports", "Daily", Files, true],
  ["Alerts", "Daily", Bell, false],
  ["Markets", "Research", ChartNoAxesCombined, false],
  ["Watchlist", "Research", ListChecks, true],
  ["Research", "Research", BookOpen, true],
  ["Discover", "Research", Telescope, false],
  ["Decisions", "Portfolio", Scale, false],
  ["Portfolio", "Portfolio", Wallet, false],
  ["Paper trading", "Portfolio", History, false],
  ["Strategies", "Test ideas", Network, false],
  ["Experiments", "Test ideas", FlaskConical, false],
  ["Settings", "Utility", Settings2, true],
] as const;
export type Page = (typeof routes)[number][0];
const uuid = /^[0-9a-f]{8}-(?:[0-9a-f]{4}-){3}[0-9a-f]{12}$/;
const hash = /^[0-9a-f]{64}$/;
const numeric = /^[1-9]\d{0,15}$/;
const targets = {
  explanation: [numeric, "Decisions", "Portfolio", "Paper trading"],
  proposal: [uuid, "Decisions"],
  note: [numeric, "Research", "Experiments"],
  report: [uuid, "Reports"],
  weekly: [hash, "Reports"],
  question: [uuid, "Research"],
  investigation: [hash, "Research"],
  alert: [numeric, "Alerts"],
  study: [hash, "Experiments"],
} as const;
type Key = keyof typeof targets;
const slug = (page: string) =>
  page === "Paper trading" ? "paper" : page.toLowerCase();
let scope = "";
export const workspace = () => scope;
export function bind(id: string) {
  scope = id;
}
export function href(page: Page, key?: Key, id?: string | number | null) {
  return (
    "/" +
    (key ? "?" + (scope ? "w=" + scope + "&" : "") + key + "=" + id : "") +
    "#" +
    slug(page)
  );
}
export function resolve(connected: boolean) {
  const route = routes.find(
    (r) =>
      slug(r[0]) === (location.hash.slice(1) || "today") &&
      (!connected || r[3]),
  );
  if (!route) return;
  const params = new URLSearchParams(location.search);
  const w = params.get("w");
  if (w !== null && (w !== scope || params.getAll("w").length !== 1)) return;
  params.delete("w");
  const page = route[0];
  if (!params.size && !w) return { page };
  if (params.size !== 1) return;
  const [name, id] = [...params][0];
  if (!Object.hasOwn(targets, name)) return;
  const key = name as Key;
  const [pattern, ...pages] = targets[key];
  if (
    !pages.some((p) => p === page) ||
    !pattern.test(id) ||
    (pattern === numeric && !Number.isSafeInteger(+id))
  )
    return;
  if (connected && key !== "report" && key !== "question") return;
  return { page, key, id };
}
export const locator = (key: Key) =>
  new URLSearchParams(location.search).get(key);
