import { useEffect, useState } from "react";
import { Menu } from "lucide-react";
import { routes, href, type Page } from "./routes";
import { useApp } from "./shared";
const shortcuts = ["Today", "Research", "Decisions", "Portfolio"];
function Directory({ compact = false }: { compact?: boolean }) {
  const { data } = useApp();
  const [query, set] = useState("");
  const matches = routes.filter(
    (r) =>
      (data.mode !== "connected" || r[3]) &&
      (r[0] + (r[0] === "Decisions" ? " recommendations" : ""))
        .toLowerCase()
        .includes(query.trim().toLowerCase()),
  );
  return (
    <>
      {compact && (
        <label>
          Find a page
          <input
            type="search"
            value={query}
            onChange={(e) => set(e.target.value)}
          />
        </label>
      )}
      {!matches.length && (
        <p>
          No matching pages.{" "}
          <button onClick={() => set("")}>Reset search</button>
        </p>
      )}
      {matches.map(([name, group, Icon], i) => (
        <div key={name}>
          {matches[i - 1]?.[1] !== group && (
            <span className="group">{group}</span>
          )}
          <a
            href={href(name)}
            aria-current={
              location.hash === href(name).slice(1) ||
              (!location.hash && name === "Today")
                ? "page"
                : undefined
            }
          >
            <Icon />
            {name}
          </a>
        </div>
      ))}
    </>
  );
}
export function Navigation({
  page,
  brand,
}: {
  page?: Page;
  brand: React.ReactNode;
}) {
  const { data, open } = useApp();
  return (
    <nav aria-label="Main">
      <div className="rail">
        {brand}
        <Directory />
      </div>
      <div className="bottom">
        {routes
          .filter(
            (r) =>
              shortcuts.includes(r[0]) && (r[3] || data.mode !== "connected"),
          )
          .map(([name, , Icon]) => (
            <a
              key={name}
              href={href(name)}
              aria-current={name === page ? "page" : undefined}
            >
              <Icon />
              {name}
            </a>
          ))}
        <button
          onClick={() =>
            open({
              title: "More",
              content: (
                <div className="directory">
                  <Directory compact />
                </div>
              ),
            })
          }
        >
          <Menu />
          More
        </button>
      </div>
    </nav>
  );
}
// Keep only random entry handles in browser history. Return points live in this tab.
export function useNavigation(closeAll: () => void) {
  const [url, set] = useState(location.href);
  useEffect(() => {
    const points = new Map<
      string,
      { x: number; focus: string; opened: number[] }
    >();
    let handle = history.state?.entry ?? crypto.randomUUID();
    history.replaceState({ entry: handle }, "");
    history.scrollRestoration = "manual";
    let stop = () => {};
    function changed() {
      stop();
      closeAll();
      set(location.href);
      handle = history.state?.entry ?? crypto.randomUUID();
      if (!history.state?.entry) history.replaceState({ entry: handle }, "");
      const point = points.get(handle);
      window.scrollTo(0, 0);
      let done = false;
      const restore = () => {
        const title = document.querySelector<HTMLElement>("h1");
        if (!title) return;
        if (!point) {
          title.focus({ preventScroll: true });
          return true;
        }
        const links = [
          ...document.querySelectorAll<HTMLAnchorElement>("main a"),
        ];
        const link = links.find((a) => a.href === point.focus);
        if (point.focus && !link) return;
        document.querySelectorAll("main details").forEach((d, i) => {
          if (point.opened.includes(i)) d.setAttribute("open", "");
        });
        (link ?? title).focus({ preventScroll: true });
        window.scrollTo(0, point.x);
        return true;
      };
      const start = performance.now();
      const frame = () => {
        if (!done && !restore() && performance.now() - start < 5000)
          requestAnimationFrame(frame);
      };
      requestAnimationFrame(frame);
      stop = () => {
        done = true;
      };
    }
    function click(e: MouseEvent) {
      const link = e.target instanceof Element ? e.target.closest("a") : null;
      if (
        !link ||
        e.defaultPrevented ||
        e.button ||
        e.metaKey ||
        e.altKey ||
        e.ctrlKey ||
        e.shiftKey ||
        link.target ||
        link.download ||
        link.origin !== location.origin ||
        link.pathname !== "/" ||
        !link.hash
      )
        return;
      e.preventDefault();
      points.set(handle, {
        x: scrollY,
        focus: link.closest("main") ? link.href : "",
        opened: [
          ...document.querySelectorAll<HTMLDetailsElement>("main details"),
        ].flatMap((d, i) => (d.open ? [i] : [])),
      });
      if (points.size > 64) points.delete(points.keys().next().value!);
      if (link.href !== location.href)
        history.pushState({ entry: crypto.randomUUID() }, "", link.href);
      changed();
    }
    document.addEventListener("click", click);
    window.addEventListener("popstate", changed);
    window.addEventListener("hashchange", changed);
    return () => {
      stop();
      document.removeEventListener("click", click);
      window.removeEventListener("popstate", changed);
      window.removeEventListener("hashchange", changed);
    };
  }, [closeAll]);
  return url;
}
