export default function Dashboard({ stats, filters, setFilters }) {
  const statusCards = [
    { label: "Total", value: stats.total, color: "#6366f1" },
    { label: "Applied", value: stats.by_status.applied || 0, color: "#3b82f6" },
    { label: "Interviewing", value: stats.by_status.interviewing || 0, color: "#f59e0b" },
    { label: "Offered", value: stats.by_status.offered || 0, color: "#16a34a" },
    { label: "Rejected", value: stats.by_status.rejected || 0, color: "#ef4444" },
  ];

  return (
    <div style={{ marginBottom: 32 }}>
      {/* Stat Cards */}
      <div style={{ display: "flex", gap: 16, marginBottom: 24, flexWrap: "wrap" }}>
        {statusCards.map((card) => (
          <div
            key={card.label}
            style={{
              flex: "1 1 160px",
              background: "#fff",
              borderRadius: 12,
              padding: "20px 24px",
              boxShadow: "0 1px 3px rgba(0,0,0,0.08)",
              borderLeft: `4px solid ${card.color}`,
            }}
          >
            <div style={{ fontSize: 13, color: "#6b7280", marginBottom: 4 }}>{card.label}</div>
            <div style={{ fontSize: 28, fontWeight: 700, color: card.color }}>{card.value}</div>
          </div>
        ))}
      </div>

      {/* Source Breakdown */}
      {Object.keys(stats.by_source).length > 0 && (
        <div
          style={{
            background: "#fff",
            borderRadius: 12,
            padding: "16px 24px",
            boxShadow: "0 1px 3px rgba(0,0,0,0.08)",
            marginBottom: 24,
          }}
        >
          <div style={{ fontSize: 14, fontWeight: 600, marginBottom: 8 }}>Sources</div>
          <div style={{ display: "flex", gap: 16, flexWrap: "wrap" }}>
            {Object.entries(stats.by_source).map(([src, count]) => (
              <span
                key={src}
                style={{
                  padding: "4px 12px",
                  background: "#f3f4f6",
                  borderRadius: 20,
                  fontSize: 13,
                  cursor: "pointer",
                  fontWeight: filters.source === src ? 700 : 400,
                  border: filters.source === src ? "2px solid #6366f1" : "2px solid transparent",
                }}
                onClick={() => setFilters((f) => ({ ...f, source: f.source === src ? "" : src }))}
              >
                {src}: {count}
              </span>
            ))}
          </div>
        </div>
      )}

      {/* Filters */}
      <div style={{ display: "flex", gap: 12, flexWrap: "wrap" }}>
        <input
          type="text"
          placeholder="Search company or role..."
          value={filters.search}
          onChange={(e) => setFilters((f) => ({ ...f, search: e.target.value }))}
          style={inputStyle}
        />
        <select
          value={filters.status}
          onChange={(e) => setFilters((f) => ({ ...f, status: e.target.value }))}
          style={inputStyle}
        >
          <option value="">All Statuses</option>
          <option value="applied">Applied</option>
          <option value="interviewing">Interviewing</option>
          <option value="offered">Offered</option>
          <option value="rejected">Rejected</option>
        </select>
      </div>
    </div>
  );
}

const inputStyle = {
  padding: "10px 16px",
  border: "1px solid #d1d5db",
  borderRadius: 8,
  fontSize: 14,
  outline: "none",
  background: "#fff",
};
