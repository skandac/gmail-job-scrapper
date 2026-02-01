import { useState } from "react";

const STATUS_COLORS = {
  applied: "#3b82f6",
  interviewing: "#f59e0b",
  offered: "#16a34a",
  rejected: "#ef4444",
};

export default function ApplicationTable({ apps, onStatusChange, onDelete }) {
  const [sortField, setSortField] = useState("applied_date");
  const [sortDir, setSortDir] = useState("desc");

  const toggleSort = (field) => {
    if (sortField === field) {
      setSortDir((d) => (d === "asc" ? "desc" : "asc"));
    } else {
      setSortField(field);
      setSortDir("asc");
    }
  };

  const sorted = [...apps].sort((a, b) => {
    const aVal = a[sortField] || "";
    const bVal = b[sortField] || "";
    const cmp = aVal < bVal ? -1 : aVal > bVal ? 1 : 0;
    return sortDir === "asc" ? cmp : -cmp;
  });

  const sortIndicator = (field) => {
    if (sortField !== field) return "";
    return sortDir === "asc" ? " \u25b2" : " \u25bc";
  };

  if (apps.length === 0) {
    return (
      <div style={{ textAlign: "center", padding: 48, color: "#9ca3af" }}>
        No applications found. Click "Scan Gmail" to fetch your job applications.
      </div>
    );
  }

  return (
    <div style={{ background: "#fff", borderRadius: 12, boxShadow: "0 1px 3px rgba(0,0,0,0.08)", overflow: "auto" }}>
      <table style={{ width: "100%", borderCollapse: "collapse" }}>
        <thead>
          <tr style={{ borderBottom: "2px solid #e5e7eb" }}>
            {[
              { key: "company_name", label: "Company" },
              { key: "role", label: "Role" },
              { key: "applied_date", label: "Date" },
              { key: "source", label: "Source" },
              { key: "status", label: "Status" },
            ].map((col) => (
              <th
                key={col.key}
                onClick={() => toggleSort(col.key)}
                style={{
                  padding: "14px 16px",
                  textAlign: "left",
                  fontSize: 13,
                  fontWeight: 600,
                  color: "#6b7280",
                  cursor: "pointer",
                  userSelect: "none",
                  whiteSpace: "nowrap",
                }}
              >
                {col.label}
                {sortIndicator(col.key)}
              </th>
            ))}
            <th style={{ padding: "14px 16px", width: 80 }}></th>
          </tr>
        </thead>
        <tbody>
          {sorted.map((app) => (
            <tr key={app.id} style={{ borderBottom: "1px solid #f3f4f6" }}>
              <td style={cellStyle}>{app.company_name}</td>
              <td style={cellStyle}>{app.role}</td>
              <td style={cellStyle}>
                {app.applied_date ? new Date(app.applied_date).toLocaleDateString() : "-"}
              </td>
              <td style={cellStyle}>
                <span style={{ padding: "2px 10px", background: "#f3f4f6", borderRadius: 12, fontSize: 12 }}>
                  {app.source}
                </span>
              </td>
              <td style={cellStyle}>
                <select
                  value={app.status}
                  onChange={(e) => onStatusChange(app.id, e.target.value)}
                  style={{
                    padding: "4px 8px",
                    border: "none",
                    borderRadius: 6,
                    fontSize: 13,
                    fontWeight: 600,
                    color: "#fff",
                    background: STATUS_COLORS[app.status] || "#6b7280",
                    cursor: "pointer",
                  }}
                >
                  <option value="applied">Applied</option>
                  <option value="interviewing">Interviewing</option>
                  <option value="offered">Offered</option>
                  <option value="rejected">Rejected</option>
                </select>
              </td>
              <td style={cellStyle}>
                <button
                  onClick={() => onDelete(app.id)}
                  style={{
                    background: "none",
                    border: "none",
                    color: "#ef4444",
                    cursor: "pointer",
                    fontSize: 16,
                  }}
                  title="Delete"
                >
                  &times;
                </button>
              </td>
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}

const cellStyle = {
  padding: "12px 16px",
  fontSize: 14,
};
