import { useEffect, useState } from "react";
import Dashboard from "./components/Dashboard";
import ApplicationTable from "./components/ApplicationTable";

const API = "http://localhost:8000";

export default function App() {
  const [apps, setApps] = useState([]);
  const [pagination, setPagination] = useState({ total: 0, page: 1, per_page: 20, total_pages: 0 });
  const [stats, setStats] = useState({ total: 0, by_status: {}, by_source: {} });
  const [authenticated, setAuthenticated] = useState(false);
  const [scanning, setScanning] = useState(false);
  const [filters, setFilters] = useState({ status: "", source: "", search: "" });
  const [page, setPage] = useState(1);

  const fetchApps = async (p = page) => {
    const params = new URLSearchParams();
    if (filters.status) params.set("status", filters.status);
    if (filters.source) params.set("source", filters.source);
    if (filters.search) params.set("search", filters.search);
    params.set("page", p);
    params.set("per_page", 20);
    const res = await fetch(`${API}/applications?${params}`);
    if (res.ok) {
      const json = await res.json();
      setApps(json.data);
      setPagination({ total: json.total, page: json.page, per_page: json.per_page, total_pages: json.total_pages });
    }
  };

  const fetchStats = async () => {
    const res = await fetch(`${API}/applications/stats`);
    if (res.ok) setStats(await res.json());
  };

  const checkAuth = async () => {
    const res = await fetch(`${API}/auth/status`);
    if (res.ok) {
      const data = await res.json();
      setAuthenticated(data.authenticated);
    }
  };

  useEffect(() => {
    checkAuth();
    fetchStats();
  }, []);

  useEffect(() => {
    setPage(1);
  }, [filters]);

  useEffect(() => {
    fetchApps(page);
  }, [filters, page]);

  const handleLogin = async () => {
    const res = await fetch(`${API}/auth/login`);
    if (res.ok) {
      const data = await res.json();
      window.location.href = data.auth_url;
    }
  };

  const handleScan = async () => {
    setScanning(true);
    try {
      const res = await fetch(`${API}/scan`, { method: "POST" });
      if (res.ok) {
        const data = await res.json();
        alert(`Scanned ${data.scanned} emails. Found ${data.new_applications} new applications.`);
        fetchApps(1);
        setPage(1);
        fetchStats();
      } else {
        const err = await res.json();
        alert(err.detail || "Scan failed");
      }
    } finally {
      setScanning(false);
    }
  };

  const handleStatusChange = async (id, newStatus) => {
    const res = await fetch(`${API}/applications/${id}?status=${newStatus}`, { method: "PATCH" });
    if (res.ok) {
      fetchApps();
      fetchStats();
    }
  };

  const handleDelete = async (id) => {
    if (!confirm("Delete this application?")) return;
    const res = await fetch(`${API}/applications/${id}`, { method: "DELETE" });
    if (res.ok) {
      fetchApps();
      fetchStats();
    }
  };

  return (
    <div style={{ maxWidth: 1200, margin: "0 auto", padding: "24px 16px" }}>
      <header style={{ display: "flex", justifyContent: "space-between", alignItems: "center", marginBottom: 32 }}>
        <h1 style={{ fontSize: 24, fontWeight: 700 }}>Job Application Tracker</h1>
        <div style={{ display: "flex", gap: 12 }}>
          {!authenticated && (
            <button onClick={handleLogin} style={btnStyle("#4285f4")}>
              Sign in with Google
            </button>
          )}
          <button onClick={handleScan} disabled={scanning} style={btnStyle("#16a34a")}>
            {scanning ? "Scanning..." : "Scan Gmail"}
          </button>
        </div>
      </header>

      <Dashboard stats={stats} filters={filters} setFilters={setFilters} />
      <ApplicationTable apps={apps} onStatusChange={handleStatusChange} onDelete={handleDelete} />

      {/* Pagination */}
      {pagination.total_pages > 1 && (
        <div style={{ display: "flex", justifyContent: "center", alignItems: "center", gap: 12, marginTop: 24 }}>
          <button
            onClick={() => setPage((p) => Math.max(1, p - 1))}
            disabled={page === 1}
            style={pageBtnStyle(page === 1)}
          >
            Previous
          </button>
          <span style={{ fontSize: 14, color: "#6b7280" }}>
            Page {pagination.page} of {pagination.total_pages} ({pagination.total} total)
          </span>
          <button
            onClick={() => setPage((p) => Math.min(pagination.total_pages, p + 1))}
            disabled={page === pagination.total_pages}
            style={pageBtnStyle(page === pagination.total_pages)}
          >
            Next
          </button>
        </div>
      )}
    </div>
  );
}

const btnStyle = (bg) => ({
  padding: "10px 20px",
  background: bg,
  color: "#fff",
  border: "none",
  borderRadius: 8,
  cursor: "pointer",
  fontWeight: 600,
  fontSize: 14,
});

const pageBtnStyle = (disabled) => ({
  padding: "8px 16px",
  background: disabled ? "#e5e7eb" : "#fff",
  color: disabled ? "#9ca3af" : "#374151",
  border: "1px solid #d1d5db",
  borderRadius: 8,
  cursor: disabled ? "default" : "pointer",
  fontWeight: 500,
  fontSize: 14,
});
