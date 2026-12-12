import React, { useState, useEffect, useRef, useCallback } from "react";
import { createPortal } from "react-dom";
import { createRoot } from "react-dom/client";
import {
  Asterisk,
  Compass,
  Layers,
  LayoutGrid,
  List,
  ArrowUpRight,
  ChevronLeft,
  ChevronRight,
  Ticket,
  LogOut,
  SlidersHorizontal,
  Search,
  MapPin,
  CalendarDays,
  X,
  Plus,
  Minus,
  Trash2,
  Pencil,
  ArrowRight,
  Heart,
  Eye,
  EyeOff,
  ShieldCheck,
  User,
  Printer,
  BarChart3,
  CheckCircle2,
  XCircle,
  Clock,
  TrendingUp,
  Users,
  IndianRupee,
  Star,
  Zap,
  Filter,
  AlertCircle,
  RefreshCw,
  Tag,
  Music,
  Mic,
  Trophy,
  Theater,
} from "lucide-react";
import "@fontsource-variable/dm-sans";
import "./style.css";
import "./studio.css";

// ── Utilities ─────────────────────────────────────────────────────────────────
const money = (v) =>
  new Intl.NumberFormat("en-IN", {
    style: "currency",
    currency: "INR",
    minimumFractionDigits: 0,
  }).format(v / 100);
const date = (stamp, options = { dateStyle: "medium", timeStyle: "short" }) =>
  new Date(stamp * 1000).toLocaleString("en-IN", {
    ...options,
    timeZone: "Asia/Kolkata",
  });
const photo = (e) => "/" + e.picture + ".jpg";
const started = (e) => Date.now() >= e.starts * 1000;
const fields = (form) => Object.fromEntries(new FormData(form));
const categoryIcon = (cat = "") => {
  const c = cat.toLowerCase();
  if (c.includes("music") || c.includes("concert")) return <Music size={13} />;
  if (c.includes("sport")) return <Trophy size={13} />;
  if (c.includes("theatre") || c.includes("theater"))
    return <Theater size={13} />;
  if (c.includes("conference") || c.includes("talk")) return <Mic size={13} />;
  return <Star size={13} />;
};

// ── Toast notification system ─────────────────────────────────────────────────
function Toast({ toasts, remove }) {
  return (
    <div className="toast-stack">
      {toasts.map((t) => (
        <div key={t.id} className={`toast toast-${t.type}`}>
          {t.type === "success" ? (
            <CheckCircle2 size={18} />
          ) : (
            <AlertCircle size={18} />
          )}
          <span>{t.msg}</span>
          <button onClick={() => remove(t.id)} aria-label="Dismiss">
            <X size={14} />
          </button>
        </div>
      ))}
    </div>
  );
}

function useToast() {
  const [toasts, setToasts] = useState([]);
  const add = useCallback((msg, type = "success") => {
    const id = Date.now();
    setToasts((p) => [...p, { id, msg, type }]);
    setTimeout(() => setToasts((p) => p.filter((t) => t.id !== id)), 4000);
  }, []);
  const remove = useCallback(
    (id) => setToasts((p) => p.filter((t) => t.id !== id)),
    [],
  );
  return { toasts, add, remove };
}

// ── Logo ──────────────────────────────────────────────────────────────────────
function Logo() {
  return (
    <strong className="logo">
      <Asterisk size={38} strokeWidth={4} />
      encore
    </strong>
  );
}

// ── Password field ────────────────────────────────────────────────────────────
function PasswordInput({ name, autoComplete }) {
  const [show, setShow] = useState(false);
  return (
    <div className="password">
      <input
        required
        type={show ? "text" : "password"}
        minLength={8}
        maxLength={128}
        name={name}
        autoComplete={autoComplete}
        placeholder="At least 8 characters"
      />
      <button
        type="button"
        aria-label={show ? "Hide" : "Show"}
        onClick={() => setShow(!show)}
      >
        {show ? <EyeOff size={16} /> : <Eye size={16} />}
      </button>
    </div>
  );
}

// ── Auth page ─────────────────────────────────────────────────────────────────
function Auth({ submit, busy, error }) {
  const [newUser, toggle] = useState(false);
  const [portal, setPortal] = useState("customer");
  const isAdmin = portal === "admin";

  return (
    <main className={`login${isAdmin ? " backstage" : ""}`}>
      <div className="poster">
        <Logo />
        <div>
          <small>{isAdmin ? "Event operations" : "Live events in India"}</small>
          <h1>
            {isAdmin ? (
              <>
                The box <br />
                office.
              </>
            ) : (
              <>
                Find your <br />
                next show.
              </>
            )}
          </h1>
        </div>
      </div>
      <form
        className="access"
        onSubmit={(e) => {
          e.preventDefault();
          submit(newUser && !isAdmin ? "register" : "login", {
            ...fields(e.target),
            portal,
          });
        }}
      >
        <Logo />
        <div className="portal">
          <button
            type="button"
            aria-pressed={!isAdmin}
            onClick={() => {
              setPortal("customer");
              toggle(false);
            }}
          >
            <User size={15} /> Customer
          </button>
          <button
            type="button"
            aria-pressed={isAdmin}
            onClick={() => {
              setPortal("admin");
              toggle(false);
            }}
          >
            <ShieldCheck size={15} /> Administrator
          </button>
        </div>
        <h2>
          {isAdmin ? "Admin portal" : newUser ? "Join Encore" : "Welcome back"}
        </h2>
        <p>
          {isAdmin
            ? "Sign in with your administrator credentials."
            : newUser
              ? "Create an account to book live events."
              : "Sign in to explore events and manage your tickets."}
        </p>
        <label>
          Email
          <input
            required
            type="email"
            name="email"
            autoComplete="email"
            placeholder="you@example.com"
          />
        </label>
        <label>
          Password
          <PasswordInput
            name="password"
            autoComplete={
              newUser && !isAdmin ? "new-password" : "current-password"
            }
          />
        </label>
        {error && (
          <p role="alert" className="alert-box">
            <AlertCircle size={15} />
            {error}
          </p>
        )}
        <button disabled={busy} className="primary btn-lg">
          {busy ? (
            <>
              <RefreshCw size={16} className="spin" /> Please wait…
            </>
          ) : isAdmin ? (
            <>
              Sign in as admin <ArrowRight size={16} />
            </>
          ) : newUser ? (
            <>
              Create account <ArrowRight size={16} />
            </>
          ) : (
            <>
              Sign in <ArrowRight size={16} />
            </>
          )}
        </button>
        {!isAdmin && (
          <button
            type="button"
            className="link"
            onClick={() => toggle(!newUser)}
          >
            {newUser ? "Already a member? Sign in" : "New here? Create account"}
          </button>
        )}
        {isAdmin && (
          <p className="restricted">
            <ShieldCheck size={13} /> Restricted to authorised staff only
          </p>
        )}
      </form>
    </main>
  );
}

// ── Save / heart button ───────────────────────────────────────────────────────
function SaveButton({ event, saved, onToggle }) {
  const on = saved.includes(event.id);
  return (
    <button
      className={`heart${on ? " on" : ""}`}
      aria-label={on ? "Unsave" : "Save " + event.name}
      aria-pressed={on}
      onClick={(e) => {
        e.stopPropagation();
        onToggle(event.id);
      }}
    >
      <Heart size={16} />
    </button>
  );
}

// ── Seat availability badge ───────────────────────────────────────────────────
function SeatBadge({ seats }) {
  if (!seats) return <span className="badge badge-sold">Sold out</span>;
  if (seats < 10)
    return (
      <span className="badge badge-low">
        <Zap size={11} />
        {seats} left
      </span>
    );
  return <span className="badge badge-ok">{seats} left</span>;
}

// ── Status badge ──────────────────────────────────────────────────────────────
function StatusBadge({ status }) {
  if (status === "valid")
    return <span className="badge badge-ok">Valid admission</span>;
  if (status === "confirmed")
    return (
      <span className="badge badge-ok">
        <CheckCircle2 size={11} />
        Confirmed
      </span>
    );
  return (
    <span className="badge badge-sold">
      <XCircle size={11} />
      Cancelled
    </span>
  );
}

// ── Book button ───────────────────────────────────────────────────────────────
function saleState(item) {
  const now = Date.now() / 1000;
  if (item.starts <= now) return "ended";
  if (!item.seats) return "soldout";
  if (item.sale_opens && item.sale_opens > now) return "upcoming";
  return "open";
}

function Book({ item, open, label = "Book" }) {
  const state = saleState(item);
  if (state === "ended")
    return (
      <button className="primary" disabled>
        <Clock size={14} /> Closed
      </button>
    );
  if (state === "soldout")
    return (
      <button className="primary" disabled>
        <XCircle size={14} /> Sold out
      </button>
    );
  if (state === "upcoming")
    return (
      <button className="btn-release" disabled>
        <Clock size={14} /> Opens{" "}
        {date(item.sale_opens, { day: "numeric", month: "short" })}
      </button>
    );
  return (
    <button className="primary" onClick={() => open("Book tickets", item)}>
      {label} <ArrowUpRight size={15} />
    </button>
  );
}

// ── Hero carousel ─────────────────────────────────────────────────────────────
function Hero({ events, open, saved, onToggle }) {
  const [index, set] = useState(0);
  const list = [...events]
    .sort((a, b) => Number(b.picture === "dj") - Number(a.picture === "dj"))
    .slice(0, 4);
  const item = list[index % list.length];
  if (!item) return null;
  return (
    <section className="hero" aria-label="Featured events">
      <img className="headliner-photo" src={photo(item)} alt="" />
      <div className="hero-cat">
        {categoryIcon(item.category)}
        <span>{item.category}</span>
      </div>
      <h1>{item.name}</h1>
      <p className="hero-meta">
        <CalendarDays size={15} />
        {date(item.starts)} IST
        <span className="dot">·</span>
        <MapPin size={15} />
        {item.venue}
      </p>
      <div className="hero-actions">
        <Book
          item={item}
          open={open}
          label={"Get tickets · " + money(item.price)}
        />
        <SaveButton event={item} saved={saved} onToggle={onToggle} />
      </div>
      {list.length > 1 && (
        <div className="cycle">
          <button
            aria-label="Previous featured event"
            onClick={() => set((index + list.length - 1) % list.length)}
          >
            <ChevronLeft />
          </button>
          <div className="dots">
            {list.map((_, i) => (
              <span
                key={i}
                className={i === index % list.length ? "dot-active" : ""}
              />
            ))}
          </div>
          <button
            aria-label="Next featured event"
            onClick={() => set(index + 1)}
          >
            <ChevronRight />
          </button>
        </div>
      )}
    </section>
  );
}

// ── Upcoming months section ──────────────────────────────────────────────────
function UpcomingMonths({ events, open, saved, onToggle }) {
  const now = Date.now() / 1000;
  const future = events.filter((e) => e.starts > now);

  // Group by "Month YYYY"
  const groups = {};
  for (const e of future) {
    const key = new Date(e.starts * 1000).toLocaleString("en-IN", {
      month: "long",
      year: "numeric",
      timeZone: "Asia/Kolkata",
    });
    (groups[key] = groups[key] || []).push(e);
  }
  const months = Object.keys(groups);
  const [active, setActive] = useState(months[0] || "");

  // Keep active in sync when months change
  useEffect(() => {
    if (!groups[active] && months[0]) setActive(months[0]);
  }, [months.join()]);

  if (!months.length) return null;

  const listed = groups[active] || [];

  return (
    <section className="upcoming-months">
      <div className="bar" style={{ marginTop: 48 }}>
        <h2>Upcoming by month</h2>
      </div>
      <div className="month-tabs">
        {months.map((m) => (
          <button
            key={m}
            className={active === m ? "month-tab active" : "month-tab"}
            onClick={() => setActive(m)}
          >
            {m}
          </button>
        ))}
      </div>
      <div className="month-list">
        {listed.map((e) => {
          const state = saleState(e);
          return (
            <article key={e.id} className="release-row">
              <div className="release-date">
                <b>{date(e.starts, { day: "2-digit" })}</b>
                <small>{date(e.starts, { month: "short" })}</small>
              </div>
              <div className="release-info">
                <div className="release-top">
                  <span className="cat-chip">
                    {categoryIcon(e.category)}
                    {e.category}
                  </span>
                  {state === "soldout" && (
                    <span className="badge badge-sold">Sold out</span>
                  )}
                  {state === "upcoming" && (
                    <span className="badge badge-upcoming">
                      <Clock size={10} />
                      Opens{" "}
                      {date(e.sale_opens, { day: "numeric", month: "short" })}
                    </span>
                  )}
                  {state === "open" && (
                    <span className="badge badge-ok">On sale</span>
                  )}
                </div>
                <h3>{e.name}</h3>
                <p className="release-meta">
                  <MapPin size={13} />
                  {e.venue}
                  <span className="dot">·</span>
                  <CalendarDays size={13} />
                  {date(e.starts, { timeStyle: "short" })} IST
                </p>
                {e.sale_opens && (
                  <p className="release-opens">
                    <Clock size={12} /> Tickets on sale {date(e.sale_opens)} IST
                  </p>
                )}
              </div>
              <div className="release-right">
                <SeatBadge seats={e.seats} />
                <strong className="price">{money(e.price)}</strong>
                <Book item={e} open={open} />
                <SaveButton event={e} saved={saved} onToggle={onToggle} />
              </div>
            </article>
          );
        })}
      </div>
    </section>
  );
}

// ── Explore page ──────────────────────────────────────────────────────────────
function Explore({
  events,
  results,
  open,
  filter,
  query,
  saved,
  onToggle,
  savedOnly,
}) {
  const [expanded, setExpanded] = useState(false);
  const [sort, setSort] = useState("date");
  const [layout, setLayout] = useState("grid");
  const showSaved = savedOnly;

  function search(form) {
    const params = fields(form);
    for (const key of Object.keys(params)) {
      if (!params[key]) delete params[key];
      else if (key.includes("price"))
        params[key] = Math.round(params[key] * 100);
      else if (key.includes("date"))
        params[key] =
          Date.parse(
            params[key] +
              (key === "date_from" ? "T00:00:00+05:30" : "T23:59:59+05:30"),
          ) / 1000;
    }
    filter(new URLSearchParams(params).toString());
  }

  const matching = showSaved
    ? results.filter((e) => saved.includes(e.id))
    : results;
  const displayed = [...matching].sort((a, b) =>
    sort === "price"
      ? a.price - b.price || a.starts - b.starts
      : sort === "name"
        ? a.name.localeCompare(b.name)
        : a.starts - b.starts,
  );
  const categories = ["", ...new Set(events.map((e) => e.category))];

  return (
    <>
      {!savedOnly && (
        <Hero events={events} open={open} saved={saved} onToggle={onToggle} />
      )}
      <form
        onSubmit={(e) => {
          e.preventDefault();
          search(e.target);
        }}
        onChange={(e) => search(e.currentTarget)}
      >
        <div className="bar">
          <h2>{savedOnly ? "Saved events" : "Event listings"}</h2>
          <div className="tools">
            <label className="search">
              <Search size={17} />
              <input
                aria-label="Search events"
                placeholder="Search events…"
                name="name"
              />
            </label>
            <button
              type="button"
              className={expanded ? "active-filter" : ""}
              onClick={() => setExpanded(!expanded)}
            >
              <Filter size={15} /> Filters{query ? " •" : ""}
            </button>
          </div>
        </div>
        {expanded && (
          <div className="filters-panel">
            <label>
              Venue
              <input name="venue" placeholder="City or venue" />
            </label>
            <label>
              From (IST)
              <input type="date" name="date_from" />
            </label>
            <label>
              Through (IST)
              <input type="date" name="date_to" />
            </label>
            <label>
              Min ₹<input name="min_price" type="number" min="0" step=".01" />
            </label>
            <label>
              Max ₹<input name="max_price" type="number" min="0" step=".01" />
            </label>
            <button
              type="reset"
              className="clear-btn"
              onClick={() => filter("")}
            >
              Clear all
            </button>
          </div>
        )}
        <div className="chips">
          {categories.map((c) => (
            <label key={c}>
              <input
                className="sr-only"
                defaultChecked={!c}
                type="radio"
                name="category"
                value={c}
              />
              {categoryIcon(c)}
              {c || "All events"}
            </label>
          ))}
        </div>
      </form>
      <div className="events-count">
        <div className="view-controls">
          <select
            aria-label="Sort events"
            value={sort}
            onChange={(e) => setSort(e.target.value)}
          >
            <option value="date">Soonest first</option>
            <option value="price">Lowest price</option>
            <option value="name">Alphabetical</option>
          </select>
          <button
            aria-label="Grid view"
            aria-pressed={layout === "grid"}
            onClick={() => setLayout("grid")}
          >
            <LayoutGrid size={17} />
          </button>
          <button
            aria-label="List view"
            aria-pressed={layout === "list"}
            onClick={() => setLayout("list")}
          >
            <List size={18} />
          </button>
        </div>
        <span>
          {displayed.length} event{displayed.length !== 1 ? "s" : ""}
        </span>
      </div>
      <div
        className={
          layout === "list"
            ? "list-layout"
            : "grid gap-x-6 gap-y-10 sm:grid-cols-2 lg:grid-cols-3"
        }
      >
        {displayed.map((e) => (
          <article key={e.id} className="event-card">
            <div className="cover">
              <img src={photo(e)} alt="" loading="lazy" />
              <div className="cover-date">
                <b>{date(e.starts, { day: "2-digit" })}</b>
                <small>{date(e.starts, { month: "short" })}</small>
              </div>
              <SaveButton event={e} saved={saved} onToggle={onToggle} />
              {started(e) && <div className="cover-overlay">Ended</div>}
            </div>
            <div className="card-body">
              <div className="card-meta">
                <span className="cat-chip">
                  {categoryIcon(e.category)}
                  {e.category}
                </span>
                <SeatBadge seats={e.seats} />
              </div>
              <h3>{e.name}</h3>
              <p className="card-venue">
                <MapPin size={14} />
                {e.venue}
              </p>
              <p className="card-time">
                <CalendarDays size={14} />
                {date(e.starts)} IST
              </p>
              <div className="card-footer">
                <strong className="price">{money(e.price)}</strong>
                <Book item={e} open={open} />
              </div>
            </div>
          </article>
        ))}
      </div>
      {!displayed.length && (
        <div className="empty-state">
          <Search size={40} />
          <p>
            {showSaved
              ? "No saved events yet. Click the heart on any event."
              : "No events match your filters."}
          </p>
          {query && (
            <button className="primary" onClick={() => filter("")}>
              Clear filters
            </button>
          )}
        </div>
      )}
      {!query && !showSaved && (
        <UpcomingMonths
          events={events}
          open={open}
          saved={saved}
          onToggle={onToggle}
        />
      )}
    </>
  );
}

// ── My Bookings ───────────────────────────────────────────────────────────────
function Records({ items, open, explore }) {
  const [status, setStatus] = useState("all");
  const shown = items.filter((e) => status === "all" || e.status === status);
  if (!items.length)
    return (
      <div className="empty-state">
        <Ticket size={40} />
        <h2>Your ticket wallet</h2>
        <p>Your tickets will appear here after you book.</p>
        <button className="primary" onClick={explore}>
          Explore events <ArrowRight size={16} />
        </button>
      </div>
    );
  return (
    <>
      <div className="bar">
        <h2>Ticket wallet</h2>
      </div>
      <div className="wallet-tabs">
        {["all", "confirmed", "cancelled"].map((v) => (
          <button
            key={v}
            aria-pressed={status === v}
            onClick={() => setStatus(v)}
          >
            {v}{" "}
            <b>{items.filter((e) => v === "all" || e.status === v).length}</b>
          </button>
        ))}
      </div>
      {!shown.length && <p className="empty-state">No {status} bookings.</p>}
      {shown.map((e) => (
        <article className="record booking" key={e.id}>
          <img alt="" src={photo(e)} />
          <div className="flex-1">
            <div className="record-top">
              <small className="ref-num">
                #EN-{String(e.id).padStart(5, "0")}
              </small>
              <StatusBadge status={e.status} />
            </div>
            <h3>{e.name}</h3>
            <p>
              <CalendarDays size={14} />
              {date(e.starts)} IST
            </p>
            <p>
              <MapPin size={14} />
              {e.venue}
            </p>
            <div className="record-price">
              <Ticket size={14} />
              {e.tickets} ticket{e.tickets > 1 ? "s" : ""}
              <span className="dot">·</span>
              <IndianRupee size={13} />
              <strong>{money(e.total)}</strong>
            </div>
          </div>
          <div className="tools">
            <button
              className="btn-outline"
              onClick={() => open("View ticket", e)}
            >
              <Ticket size={15} /> View ticket
            </button>
            {e.status === "confirmed" && !started(e) && (
              <button
                className="btn-danger"
                onClick={() => open("Cancel booking", e)}
              >
                <XCircle size={15} /> Cancel
              </button>
            )}
          </div>
        </article>
      ))}
    </>
  );
}

// ── Admin dashboard ───────────────────────────────────────────────────────────
function useLiveData(load, dependencies) {
  useEffect(() => {
    const controller = new AbortController();
    let running = false;
    async function refresh() {
      if (running || controller.signal.aborted) return;
      running = true;
      try {
        await load(controller.signal);
      } finally {
        running = false;
      }
    }
    refresh();
    const tick = setInterval(refresh, 2000);
    const visible = () => {
      if (!document.hidden) refresh();
    };
    window.addEventListener("focus", refresh);
    window.addEventListener("online", refresh);
    document.addEventListener("visibilitychange", visible);
    return () => {
      controller.abort();
      clearInterval(tick);
      window.removeEventListener("focus", refresh);
      window.removeEventListener("online", refresh);
      document.removeEventListener("visibilitychange", visible);
    };
  }, dependencies);
}

function AdminDashboard({ request, open, revision }) {
  const [data, setData] = useState(null);
  const [search, setSearch] = useState("");
  const [loading, setLoading] = useState(true);
  const soldOutRef = useRef(null);
  const [queueOpen, setQueueOpen] = useState(true);

  const [status, setStatus] = useState("All");
  const [order, setOrder] = useState("date");
  const [error, setError] = useState("");
  const [reload, setReload] = useState(0);
  useLiveData(
    async (signal) => {
      try {
        const result = await request("admin/events", undefined, "GET", signal);
        if (!signal.aborted) {
          setData(result);
          setError("");
          setLoading(false);
        }
      } catch (e) {
        if (!signal.aborted) {
          setError(e.message);
          setLoading(false);
        }
      }
    },
    [revision, reload],
  );

  if (!data && loading)
    return (
      <div className="loading-state">
        <RefreshCw size={28} className="spin" />
        <p>Loading dashboard…</p>
      </div>
    );
  if (!data) return <p role="alert">{error}</p>;

  const { summary, events } = data;
  const now = Date.now() / 1000;
  const soldOut = events.filter((e) => e.seats === 0 && e.starts > now);
  const allEvents = events.filter(
    (e) =>
      [e.name, e.code, e.venue]
        .join(" ")
        .toLowerCase()
        .includes(search.trim().toLowerCase()) &&
      (status === "All" || saleState(e) === status),
  );

  if (order === "capacity") allEvents.sort((a, b) => a.seats - b.seats);
  if (order === "value")
    allEvents.sort((a, b) => b.confirmed_revenue - a.confirmed_revenue);
  function scrollToSoldOut() {
    setQueueOpen(true);
    soldOutRef.current?.scrollIntoView({ behavior: "smooth", block: "start" });
  }

  function renderEvent(e) {
    const total = e.seats + e.confirmed_tickets;
    const pct = total > 0 ? Math.round((e.confirmed_tickets / total) * 100) : 0;
    return (
      <article className="record admin-record" key={e.id}>
        <img alt="" src={photo(e)} />
        <div className="flex-1">
          <div className="record-top">
            <span className="cat-chip">
              {categoryIcon(e.category)}
              {e.category}
            </span>
            <span className="code-badge">{e.code}</span>
            <span className="badge">
              {
                {
                  open: "On sale",
                  ended: "Event started",
                  soldout: "Sold out",
                  upcoming: "Opens " + (e.sale_opens ? date(e.sale_opens) : ""),
                }[saleState(e)]
              }
            </span>
          </div>
          <h3>{e.name}</h3>
          <p>
            <CalendarDays size={14} />
            {date(e.starts)} IST
          </p>
          <p>
            <MapPin size={14} />
            {e.venue}
          </p>
          <div className="admin-stats">
            <span>
              <Ticket size={13} />
              {e.seats} seats left
            </span>
            <span>
              <Users size={13} />
              {e.confirmed_tickets} booked
            </span>
            <span>
              <IndianRupee size={13} />
              {money(e.confirmed_revenue)} revenue
            </span>
          </div>
          {total > 0 && (
            <div className="fill-bar">
              <div className="fill-bar-track">
                <div className="fill-bar-inner" style={{ width: pct + "%" }} />
              </div>
              <small>{pct}% sold</small>
            </div>
          )}
        </div>
        <div className="tools">
          {["Add seats", "Edit event", "Delete event"].map((action, i) => (
            <button
              key={action}
              className={
                action === "Delete event" ? "btn-danger" : "btn-outline"
              }
              onClick={() => open(action, e)}
            >
              {
                [
                  <Plus size={14} />,
                  <Pencil size={14} />,
                  <Trash2 size={14} />,
                ][i]
              }
              {action}
            </button>
          ))}
        </div>
      </article>
    );
  }

  return (
    <>
      <div className="bar">
        <h2>Box office</h2>
        <div className="tools">
          <button className="primary" onClick={() => open("Create event")}>
            <Plus size={16} /> Create event
          </button>
          <button onClick={() => setReload((v) => v + 1)} title="Refresh">
            <RefreshCw size={15} />
          </button>
        </div>
      </div>

      <div className="metrics">
        <div className="metric-card">
          <div className="metric-icon" style={{ background: "#fff3ee" }}>
            <Tag size={20} style={{ color: "#ff602e" }} />
          </div>
          <small>TOTAL EVENTS</small>
          <b>{summary.total_events}</b>
        </div>
        <div className="metric-card">
          <div className="metric-icon" style={{ background: "#eef6ff" }}>
            <CalendarDays size={20} style={{ color: "#3b82f6" }} />
          </div>
          <small>UPCOMING</small>
          <b>{summary.upcoming}</b>
        </div>
        <div className="metric-card">
          <div className="metric-icon">
            <Ticket size={20} />
          </div>
          <small>CONFIRMED TICKETS</small>
          <b>{summary.confirmed_tickets}</b>
        </div>
        <div className="metric-card metric-highlight">
          <div className="metric-icon" style={{ background: "#ffffff22" }}>
            <TrendingUp size={20} style={{ color: "#e2caff" }} />
          </div>
          <small>BOOKING VALUE</small>
          <b>{money(summary.booking_value)}</b>
        </div>
        <button
          type="button"
          className="metric-card metric-clickable"
          onClick={scrollToSoldOut}
          title="Jump to sold-out events"
        >
          <div className="metric-icon" style={{ background: "#fff0f0" }}>
            <Users size={20} style={{ color: "#ef4444" }} />
          </div>
          <small>SOLD OUT</small>
          <b>{summary.sold_out}</b>
        </button>
      </div>

      <p className="scope">
        Event counts cover active listings. Confirmed tickets and booking value
        include archived events and exclude cancellations.
      </p>
      {error && <p role="alert">{error}</p>}
      {/* Sold-out section */}
      <div ref={soldOutRef} className="sold-out-section">
        <button
          type="button"
          className="sold-out-header"
          aria-expanded={queueOpen}
          aria-controls="capacity-queue"
          onClick={() => setQueueOpen((v) => !v)}
        >
          <span>
            <XCircle size={16} /> Sold-out upcoming events
          </span>
          <small>
            {soldOut.length} event{soldOut.length !== 1 ? "s" : ""}
          </small>
        </button>
        <div id="capacity-queue" hidden={!queueOpen}>
          {soldOut.length === 0 ? (
            <div className="empty-state" style={{ padding: "28px 0" }}>
              <CheckCircle2
                size={32}
                style={{ color: "#16a34a", opacity: 1 }}
              />
              <p>All upcoming events have seats available.</p>
            </div>
          ) : (
            soldOut.map((e) => (
              <article className="record sold-out-record" key={e.id}>
                <img alt="" src={photo(e)} />
                <div className="flex-1">
                  <h3>{e.name}</h3>
                  <p>
                    <CalendarDays size={14} />
                    {date(e.starts)} IST
                  </p>
                  <p>
                    <MapPin size={14} />
                    {e.venue}
                  </p>
                </div>
                <div className="tools">
                  <button
                    className="btn-outline"
                    onClick={() => open("Add seats", e)}
                  >
                    <Plus size={14} /> Add seats
                  </button>
                </div>
              </article>
            ))
          )}
        </div>
      </div>
      <div className="inventory-heading">
        <h2>Event inventory</h2>
        <span>{allEvents.length} listings</span>
      </div>
      <div className="managebar">
        <select
          aria-label="Order inventory"
          value={order}
          onChange={(e) => setOrder(e.target.value)}
        >
          <option value="date">Event date</option>
          <option value="capacity">Fewest seats</option>
          <option value="value">Highest booking value</option>
        </select>
        <select
          aria-label="Event status"
          value={status}
          onChange={(e) => setStatus(e.target.value)}
        >
          {[
            ["All", "All listings"],
            ["open", "On sale"],
            ["soldout", "Sold out"],
            ["upcoming", "Awaiting release"],
            ["ended", "Event started"],
          ].map(([v, t]) => (
            <option key={v} value={v}>
              {t}
            </option>
          ))}
        </select>
        <label className="search" style={{ flex: 1 }}>
          <Search size={16} />
          <input
            placeholder="Search by name, venue or code…"
            value={search}
            onChange={(e) => setSearch(e.target.value)}
          />
        </label>
      </div>

      {!allEvents.length && (
        <div className="empty-state">
          <Tag size={36} />
          <p>No events found.</p>
        </div>
      )}
      {allEvents.map(renderEvent)}
    </>
  );
}

// ── Event editor ──────────────────────────────────────────────────────────────
function toLocalDT(ts) {
  if (!ts) return "";
  return new Date((ts + 19800) * 1000).toISOString().slice(0, 16);
}

function Editor({ item }) {
  return (
    <div className="editor-grid">
      {["name", "code", "venue", "category"].map((key) => (
        <label key={key} className="capitalize">
          {key}
          <input name={key} required maxLength={120} defaultValue={item[key]} />
        </label>
      ))}
      <label className="col-span-2">
        Event start (IST)
        <input
          name="starts"
          type="datetime-local"
          required
          defaultValue={toLocalDT(item.starts)}
        />
      </label>
      <label className="col-span-2">
        Ticket sale opens (IST){" "}
        <span style={{ fontWeight: 400, color: "var(--text-muted)" }}>
          — leave blank to open immediately
        </span>
        <input
          name="sale_opens"
          type="datetime-local"
          defaultValue={toLocalDT(item.sale_opens)}
        />
      </label>
      <label>
        Price (₹)
        <input
          name="price"
          type="number"
          step=".01"
          min="0"
          required
          defaultValue={item.id ? item.price / 100 : ""}
        />
      </label>
      {!item.id && (
        <label>
          Seats
          <input name="seats" type="number" required min="0" />
        </label>
      )}
      <label>
        Poster
        <select name="picture" defaultValue={item.picture || "gig"}>
          {[
            "dj",
            "gig",
            "stage",
            "jazz",
            "sport",
            "theatre",
            "art",
            "talk",
          ].map((p) => (
            <option key={p}>{p}</option>
          ))}
        </select>
      </label>
    </div>
  );
}

// ── Printable ticket ──────────────────────────────────────────────────────────
function TicketPass({ booking: initialBooking, close, request }) {
  const ref = useRef();
  const [data, setData] = useState(null);
  const [ticketError, setTicketError] = useState("");
  const [idx, setIdx] = useState(0);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    ref.current.showModal();
    request(`bookings/${initialBooking.id}/ticket`, undefined, "GET")
      .then((d) => {
        setData(d);
        setLoading(false);
      })
      .catch((e) => {
        setTicketError(e.message);
        setLoading(false);
      });
  }, []);

  const booking = data || initialBooking;
  const items = data?.ticket_items || [];
  const current_ticket = items[idx];
  const total = items.length;
  const refNum = "#EN-" + String(booking.id).padStart(5, "0");

  return (
    <dialog
      ref={ref}
      className="pass"
      onCancel={close}
      aria-label="View ticket"
    >
      <div className="pass-header">
        <Logo />
        <button type="button" aria-label="Close" onClick={close}>
          <X size={18} />
        </button>
      </div>
      <img src={photo(booking)} alt="" />
      <div className="pass-cat">
        {categoryIcon(booking.category)}
        {booking.category}
      </div>
      <h2>{booking.name}</h2>
      <p>
        <MapPin size={14} /> {booking.venue}
      </p>
      <p>
        <CalendarDays size={14} /> {date(booking.starts)} IST
      </p>

      {ticketError && <p role="alert">{ticketError}</p>}
      {loading && (
        <p style={{ textAlign: "center", padding: "12px 0" }}>
          Loading tickets…
        </p>
      )}

      {total > 1 && (
        <div className="ticket-switcher">
          <button
            type="button"
            aria-label="Previous ticket"
            disabled={idx === 0}
            onClick={() => setIdx(idx - 1)}
          >
            <ChevronLeft size={16} />
          </button>
          <span>
            Ticket {idx + 1} of {total}
          </span>
          <button
            type="button"
            aria-label="Next ticket"
            disabled={idx === total - 1}
            onClick={() => setIdx(idx + 1)}
          >
            <ChevronRight size={16} />
          </button>
        </div>
      )}

      {current_ticket && (
        <div className="qr-block">
          <img src={current_ticket.qr} alt="QR code" className="qr-img" />
          <div className="qr-meta">
            <small>ADMISSION QR</small>
            <div className="qr-id">
              TKT-{String(current_ticket.ticket_id).padStart(6, "0")}
            </div>
            <StatusBadge status={current_ticket.status} />
            <a
              href={current_ticket.verify_url}
              target="_blank"
              rel="noreferrer"
              className="verify-link"
            >
              Verify ticket ↗
            </a>
          </div>
        </div>
      )}

      <div className="stub">
        <div>
          <small>REF</small>
          <b>{refNum}</b>
        </div>
        <div>
          <small>TICKETS</small>
          <b>{booking.tickets}</b>
        </div>
        <div>
          <small>TOTAL</small>
          <b>{money(booking.total)}</b>
        </div>
        <div>
          <small>STATUS</small>
          <b
            style={{
              textTransform: "capitalize",
              color: booking.status === "confirmed" ? "#16a34a" : "#dc2626",
            }}
          >
            {booking.status}
          </b>
        </div>
      </div>
      <button
        className="primary"
        style={{ width: "100%" }}
        disabled={!total}
        onClick={() => window.print()}
      >
        <Printer size={16} /> Print all tickets
      </button>
      {createPortal(
        <div className="print-tickets">
          {items.map((t, i) => (
            <section key={t.ticket_id}>
              <Logo />
              <small>ADMISSION · {t.status.toUpperCase()}</small>
              <h1>{booking.name}</h1>
              <p>
                {booking.venue} · {date(booking.starts)} IST
              </p>
              <img src={t.qr} alt="Admission QR" />
              <h2>TKT-{String(t.ticket_id).padStart(6, "0")}</h2>
              <p>
                {refNum} · Ticket {i + 1} of {total}
              </p>
            </section>
          ))}
        </div>,
        document.body,
      )}
      <button style={{ width: "100%", marginTop: 8 }} onClick={close}>
        Close
      </button>
    </dialog>
  );
}

// ── Checkout (3-step: qty → payment QR → done) ──────────────────────────────
function Checkout({ item, close, request, onDone }) {
  const ref = useRef();
  const [step, setStep] = useState("qty");
  const [n, setN] = useState(1);
  const [order, setOrder] = useState(null);
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState("");
  const [secondsLeft, setSecondsLeft] = useState(0);
  const timerRef = useRef(null);

  useEffect(() => {
    ref.current.showModal();
    return () => clearInterval(timerRef.current);
  }, []);

  useLiveData(
    async (signal) => {
      if (step !== "pay" || !order) return;
      try {
        const d = await request(
          "orders/" + order.order_token,
          undefined,
          "GET",
          signal,
        );
        if (!signal.aborted && d.status === "confirmed") onDone();
      } catch (e) {
        if (!signal.aborted) setError(e.message);
      }
    },
    [step, order?.order_token],
  );

  function startTimer(expires) {
    clearInterval(timerRef.current);
    timerRef.current = setInterval(() => {
      const s = Math.max(0, expires - Math.floor(Date.now() / 1000));
      setSecondsLeft(s);
      if (s === 0) {
        clearInterval(timerRef.current);
        setError("Order expired. Please start again.");
      }
    }, 1000);
  }

  async function createOrder() {
    setBusy(true);
    setError("");
    try {
      const d = await request(`events/${item.id}/order`, {
        tickets: n,
        expected_price: item.price,
      });
      setOrder(d);
      setSecondsLeft(Math.max(0, d.expires - Math.floor(Date.now() / 1000)));
      startTimer(d.expires);
      setStep("pay");
    } catch (e) {
      setError(e.message);
    } finally {
      setBusy(false);
    }
  }

  async function confirmPayment() {
    if (!order) return;
    setBusy(true);
    setError("");
    try {
      await request(`orders/${order.order_token}/confirm`, {});
      clearInterval(timerRef.current);
      setStep("done");
      onDone();
    } catch (e) {
      setError(e.message);
    } finally {
      setBusy(false);
    }
  }

  const mins = String(Math.floor(secondsLeft / 60)).padStart(2, "0");
  const secs = String(secondsLeft % 60).padStart(2, "0");
  const urgent = secondsLeft > 0 && secondsLeft < 60;

  return (
    <dialog ref={ref} onCancel={close} aria-label="Book tickets">
      <ol className="checkout-steps" aria-label="Booking progress">
        {["Quantity", "Payment", "Tickets"].map((name, i) => (
          <li
            key={name}
            aria-current={
              i === ["qty", "pay", "done"].indexOf(step) ? "step" : undefined
            }
          >
            {name}
          </li>
        ))}
      </ol>
      {step === "qty" && (
        <>
          <div className="modal-header">
            <h3>Book tickets</h3>
            <button type="button" aria-label="Close" onClick={close}>
              <X size={18} />
            </button>
          </div>
          <div className="modal-body">
            <div className="modal-event-preview">
              <img src={photo(item)} alt="" />
              <div>
                <strong>{item.name}</strong>
                <p>
                  <CalendarDays size={13} />
                  {date(item.starts)} IST
                </p>
                <p>
                  <MapPin size={13} />
                  {item.venue}
                </p>
              </div>
            </div>
            <div className="ticket-picker">
              <div className="picker-row">
                <span className="price-label">
                  {money(item.price)} <small>per ticket</small>
                </span>
                <div className="qty-control">
                  <button
                    type="button"
                    aria-label="Fewer"
                    disabled={n <= 1}
                    onClick={() => setN(n - 1)}
                  >
                    <Minus size={16} />
                  </button>
                  <span className="qty-num">{n}</span>
                  <button
                    type="button"
                    aria-label="More"
                    disabled={n >= item.seats}
                    onClick={() => setN(n + 1)}
                  >
                    <Plus size={16} />
                  </button>
                </div>
              </div>
              <div className="total-row">
                <span>Total</span>
                <strong>{money(n * item.price)}</strong>
              </div>
              <div className="seats-note">
                <Zap size={13} />
                {item.seats} seat{item.seats !== 1 ? "s" : ""} remaining
              </div>
            </div>
          </div>
          {error && (
            <p role="alert" className="alert-box">
              <AlertCircle size={14} />
              {error}
            </p>
          )}
          <button
            className="primary btn-lg"
            disabled={busy || saleState(item) !== "open" || n > item.seats}
            onClick={createOrder}
          >
            {busy ? (
              <>
                <RefreshCw size={15} className="spin" /> Creating order…
              </>
            ) : (
              <>
                Continue to payment <ArrowRight size={15} />
              </>
            )}
          </button>
        </>
      )}

      {step === "pay" && order && (
        <>
          <div className="modal-header">
            <h3>Complete payment</h3>
            <button type="button" aria-label="Close" onClick={close}>
              <X size={18} />
            </button>
          </div>
          <div className="demo-notice">
            ⚠️ DEMO — No real money will be charged
          </div>
          <div className="checkout-summary">
            <div className="checkout-row">
              <span>{item.name}</span>
            </div>
            <div className="checkout-row">
              <span>
                {n} ticket{n > 1 ? "s" : ""} × {money(order.unit_price)}
              </span>
              <strong>{money(order.total)}</strong>
            </div>
          </div>
          <div className="qr-section">
            <div className="qr-card pay-qr">
              <div className="qr-label">
                <IndianRupee size={14} /> Payment QR — scan on another device
              </div>
              <img
                src={order.pay_qr}
                alt="Payment QR code"
                className="qr-img-lg"
              />
              <small>Opens the demo payment page on your phone</small>
            </div>
          </div>
          <div className={`order-timer${urgent ? " urgent" : ""}`}>
            <Clock size={14} /> Expires in {mins}:{secs}
          </div>
          {error && (
            <p role="alert" className="alert-box">
              <AlertCircle size={14} />
              {error}
            </p>
          )}
          <button
            className="primary btn-lg"
            disabled={
              busy ||
              secondsLeft === 0 ||
              n > item.seats ||
              saleState(item) !== "open"
            }
            onClick={confirmPayment}
          >
            {busy ? (
              <>
                <RefreshCw size={15} className="spin" /> Confirming…
              </>
            ) : (
              <>
                <CheckCircle2 size={15} /> Confirm payment on this device
              </>
            )}
          </button>
          <p className="same-device-note">
            Reviewing on one device? Use the button above to complete the demo.
          </p>
        </>
      )}

      {step === "done" && (
        <div className="checkout-done">
          <div className="done-icon">🎉</div>
          <h3>Booking confirmed!</h3>
          <p>Your tickets are ready in My bookings.</p>
          <button className="primary btn-lg" onClick={close}>
            View my bookings
          </button>
        </div>
      )}
    </dialog>
  );
}

// ── Modal ─────────────────────────────────────────────────────────────────────
function Modal({ modal, close, submit, busy, error, request }) {
  const { action, item } = modal;
  const [n, set] = useState(1);
  const ref = useRef();
  useEffect(() => {
    ref.current?.showModal();
  }, []);

  if (action === "View ticket")
    return <TicketPass booking={item} close={close} request={request} />;

  return (
    <dialog ref={ref} onCancel={close} aria-label={action}>
      <form
        onSubmit={(e) => {
          e.preventDefault();
          submit(fields(e.target), n);
        }}
      >
        <div className="modal-header">
          <h3>{action}</h3>
          <button
            type="button"
            aria-label="Close"
            disabled={busy}
            onClick={close}
          >
            <X size={18} />
          </button>
        </div>

        {action === "Edit event" || action === "Create event" ? (
          <Editor item={item} />
        ) : (
          <div className="modal-body">
            {item.name && (
              <div className="modal-event-preview">
                <img src={photo(item)} alt="" />
                <div>
                  <strong>{item.name}</strong>
                  <p>
                    <CalendarDays size={13} />
                    {date(item.starts)} IST
                  </p>
                  <p>
                    <MapPin size={13} />
                    {item.venue}
                  </p>
                </div>
              </div>
            )}
            {action === "Add seats" && (
              <label>
                Additional seats
                <input
                  required
                  type="number"
                  name="seats"
                  min="1"
                  placeholder="e.g. 50"
                />
              </label>
            )}
            {action === "Delete event" && (
              <div className="warning-box">
                <AlertCircle size={16} />
                Remove this listing? Existing tickets remain in booking history.
              </div>
            )}
            {action === "Cancel booking" && (
              <div className="warning-box">
                <AlertCircle size={16} />
                Release all {item.tickets} ticket{item.tickets > 1 ? "s" : ""}?
                This cannot be undone.
              </div>
            )}
          </div>
        )}

        {error && (
          <p role="alert" className="alert-box">
            <AlertCircle size={14} />
            {error}
          </p>
        )}

        <button
          className={
            action === "Delete event" || action === "Cancel booking"
              ? "btn-danger btn-lg"
              : "primary btn-lg"
          }
          disabled={busy}
        >
          {busy ? (
            <>
              <RefreshCw size={15} className="spin" /> Saving…
            </>
          ) : action === "Book tickets" ? (
            <>
              <CheckCircle2 size={15} /> Confirm booking
            </>
          ) : action === "Cancel booking" ? (
            <>
              <XCircle size={15} /> Confirm cancellation
            </>
          ) : action === "Delete event" ? (
            <>
              <Trash2 size={15} /> Delete event
            </>
          ) : (
            action
          )}
        </button>
      </form>
    </dialog>
  );
}

// ── Root App ──────────────────────────────────────────────────────────────────
function App() {
  const [user, setUser] = useState(() =>
    JSON.parse(sessionStorage.getItem("encore")),
  );
  const [page, setPage] = useState(user?.admin ? "Manage" : "Explore");
  const [query, filter] = useState("");
  const [events, setEvents] = useState([]);
  const [items, setItems] = useState(null);
  const [modal, setModal] = useState(null);
  const [busy, setBusy] = useState(false);
  const [error, fail] = useState("");
  const [revision, refresh] = useState(0);
  const { toasts, add: toast, remove: removeToast } = useToast();
  const savedKey = (email) => "encore_saved:" + email;
  const readSaved = (email) => {
    try {
      return JSON.parse(localStorage.getItem(savedKey(email)) || "[]");
    } catch {
      return [];
    }
  };
  const [saved, setSaved] = useState(() => readSaved(user?.email));

  function toggleSave(id) {
    setSaved((prev) => {
      const next = prev.includes(id)
        ? prev.filter((x) => x !== id)
        : [...prev, id];
      localStorage.setItem(savedKey(user.email), JSON.stringify(next));
      toast(
        next.includes(id) ? "Event saved!" : "Event removed from saved.",
        "success",
      );
      return next;
    });
  }

  function navigate(name) {
    setPage(name);
    filter("");
    setItems(null);
    fail("");
    refresh((x) => x + 1);
    window.scrollTo(0, 0);
  }

  function account(next) {
    sessionStorage.setItem("encore", JSON.stringify(next));
    setSaved(readSaved(next?.email));
    setUser(next);
    setModal(null);
    setEvents([]);
    navigate(next?.admin ? "Manage" : "Explore");
  }

  async function request(path, body, method = body ? "POST" : "GET", signal) {
    const res = await fetch("/api/" + path, {
      method,
      signal,
      headers: {
        "Content-Type": "application/json",
        Authorization: "Bearer " + user?.token,
      },
      body: JSON.stringify(body),
    });
    const data = await res.json();
    if (!res.ok) {
      if (res.status === 401 && user) account(null);
      throw Error(
        Array.isArray(data.detail)
          ? data.detail[0].loc.at(-1) + " · " + data.detail[0].msg
          : data.detail,
      );
    }
    return data;
  }

  useLiveData(
    async (signal) => {
      if (!user || page === "Manage") return;
      try {
        const get = (p) => request(p, undefined, "GET", signal);
        const all = await get("events");
        const list =
          page === "My bookings"
            ? await get("bookings/me")
            : query
              ? await get("events/search?" + query)
              : all;
        if (!signal.aborted) {
          setEvents(all);
          setItems(list);
        }
      } catch (e) {
        if (!signal.aborted) fail(e.message);
      }
    },
    [user, page, query, revision],
  );

  async function run(work) {
    if (busy) return;
    setBusy(true);
    fail("");
    try {
      await work();
    } catch (e) {
      fail(e.message);
      refresh((x) => x + 1);
    } finally {
      setBusy(false);
    }
  }

  if (!user)
    return (
      <Auth
        submit={(action, data) =>
          run(async () => account(await request("auth/" + action, data)))
        }
        busy={busy}
        error={error}
      />
    );

  function open(action, item = {}) {
    setModal({ action, item });
    fail("");
  }

  function submit(data, n) {
    run(async () => {
      const { action, item } = modal;
      const ev = "events/" + item.id;
      if (action === "Cancel booking")
        await request("bookings/" + item.id + "/cancel", {});
      else if (action === "Delete event")
        await request(ev, undefined, "DELETE");
      else if (action === "Add seats")
        await request(ev + "/add-seats", { seats: Number(data.seats) });
      else {
        data.starts += ":00+05:30";
        data.sale_opens = data.sale_opens
          ? data.sale_opens + ":00+05:30"
          : null;
        data.price = Math.round(data.price * 100);
        if (!item.id) data.seats = Number(data.seats);
        await request(item.id ? ev : "events", data, item.id ? "PUT" : "POST");
      }
      setModal(null);
      refresh((v) => v + 1);
      toast(
        action === "Cancel booking"
          ? "Booking cancelled. Seats released."
          : action === "Delete event"
            ? "Event deleted."
            : "Changes saved.",
      );
    });
  }

  const pages = [
    "Explore",
    "Saved",
    "My bookings",
    ...(user.admin ? ["Manage"] : []),
  ];

  return (
    <>
      <Toast toasts={toasts} remove={removeToast} />
      <header className="app-rail">
        <nav>
          <Logo />
          <div className="tools">
            {pages.map((p) => (
              <button
                key={p}
                aria-current={page === p ? "page" : undefined}
                className={page === p ? "active" : ""}
                onClick={() => navigate(p)}
              >
                {p === "Explore" && <Compass size={17} />}{" "}
                {p === "Saved" && <Heart size={17} />}{" "}
                {p === "My bookings" && <Ticket size={16} />}
                {p === "Manage" && <BarChart3 size={16} />}
                {p}
              </button>
            ))}
          </div>
          <button
            title={user.email}
            aria-label="Sign out"
            onClick={() => account(null)}
          >
            <LogOut size={16} />{" "}
            <span className="hidden sm:inline">Sign out</span>
          </button>
        </nav>
      </header>
      <main className="wrap">
        <div className="workspace-bar">
          <span>
            <Layers size={15} />
            {user.admin ? "Administrator" : "Customer"}{" "}
            <span aria-hidden="true">/</span> <strong>{page}</strong>
          </span>
          <span className="identity" title={user.email}>
            {user.email}
          </span>
        </div>
        {error && !modal && <p role="alert">{error}</p>}
        {page === "Manage" ? (
          <AdminDashboard request={request} open={open} revision={revision} />
        ) : !items ? (
          <div className="loading-state">
            <RefreshCw size={28} className="spin" />
            <p>Loading…</p>
          </div>
        ) : page === "Explore" || page === "Saved" ? (
          <Explore
            key={page}
            savedOnly={page === "Saved"}
            events={events}
            results={items}
            open={open}
            filter={filter}
            query={query}
            saved={saved}
            onToggle={toggleSave}
          />
        ) : (
          <Records
            items={items}
            open={open}
            explore={() => navigate("Explore")}
          />
        )}
      </main>
      {modal && modal.action === "Book tickets" && (
        <Checkout
          item={
            events.find((e) => e.id === modal.item.id) || {
              ...modal.item,
              seats: 0,
            }
          }
          request={request}
          onDone={() => {
            setModal(null);
            navigate("My bookings");
            toast("Booking confirmed! Your tickets are ready.");
          }}
          close={() => {
            setModal(null);
          }}
        />
      )}
      {modal && modal.action !== "Book tickets" && (
        <Modal
          modal={modal}
          busy={busy}
          error={error}
          submit={submit}
          request={request}
          close={(e) => {
            if (busy) return e?.preventDefault();
            fail("");
            setModal(null);
          }}
        />
      )}
    </>
  );
}

createRoot(document.getElementById("root")).render(<App />);
