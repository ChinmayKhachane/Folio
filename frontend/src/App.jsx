import { useState, useEffect, useCallback, useRef } from "react";
import { LineChart, Line, BarChart, Bar, PieChart, Pie, Cell, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer, Treemap } from "recharts";
import { Upload, TrendingUp, TrendingDown, DollarSign, BarChart3, PieChart as PieIcon, Layers, RefreshCw, Trash2, Download, ChevronDown, ChevronUp, AlertTriangle, CheckCircle, X, Database, ArrowUpRight, ArrowDownRight, Minus } from "lucide-react";

const API = "http://localhost:8000";

const BROKERAGE_META = {
  fidelity: { label: "Fidelity", color: "#4CAF50", accent: "#81C784", gradient: "from-emerald-500/20 to-emerald-700/10" },
  wellstrade: { label: "WellsTrade", color: "#FF9800", accent: "#FFB74D", gradient: "from-amber-500/20 to-amber-700/10" },
  robinhood: { label: "Robinhood", color: "#00E676", accent: "#69F0AE", gradient: "from-lime-500/20 to-lime-700/10" },
};

const ASSET_COLORS = {
  stock: "#60A5FA", etf: "#A78BFA", mutual_fund: "#F472B6",
  bond: "#FBBF24", cash: "#9CA3AF", option: "#FB923C",
  crypto: "#34D399", other: "#CBD5E1",
};

const fmt = (n, decimals = 2) => {
  if (n === undefined || n === null || isNaN(n)) return "$0.00";
  return new Intl.NumberFormat("en-US", { style: "currency", currency: "USD", minimumFractionDigits: decimals, maximumFractionDigits: decimals }).format(n);
};

const fmtPct = (n) => {
  if (n === undefined || n === null || isNaN(n)) return "0.00%";
  return `${n >= 0 ? "+" : ""}${n.toFixed(2)}%`;
};

const fmtCompact = (n) => {
  if (Math.abs(n) >= 1e6) return `$${(n / 1e6).toFixed(1)}M`;
  if (Math.abs(n) >= 1e3) return `$${(n / 1e3).toFixed(1)}K`;
  return fmt(n);
};

const GainIndicator = ({ value, percent, size = "md" }) => {
  const isPositive = value > 0;
  const isZero = value === 0;
  const textSize = size === "lg" ? "text-2xl" : size === "sm" ? "text-xs" : "text-sm";
  const iconSize = size === "lg" ? 20 : size === "sm" ? 12 : 16;
  return (
    <div className={`flex items-center gap-1 ${textSize} font-mono ${isZero ? "text-zinc-500" : isPositive ? "text-emerald-400" : "text-red-400"}`}>
      {isZero ? <Minus size={iconSize} /> : isPositive ? <ArrowUpRight size={iconSize} /> : <ArrowDownRight size={iconSize} />}
      <span>{fmt(Math.abs(value))}</span>
      {percent !== undefined && <span className="opacity-70">({fmtPct(percent)})</span>}
    </div>
  );
};

// ─────────────────────────────────────────────
// UPLOAD PANEL
// ─────────────────────────────────────────────
const UploadPanel = ({ onUploadComplete }) => {
  const [uploading, setUploading] = useState(null);
  const [message, setMessage] = useState(null);
  const fileInputs = useRef({});
  const [rhModal, setRhModal] = useState(false);
  const [rhForm, setRhForm] = useState({ username: "", password: "" });
  const [uploadHistory, setUploadHistory] = useState({});
  const [expandedBrokerage, setExpandedBrokerage] = useState(null);

  const fetchUploadHistory = useCallback(async () => {
    const history = {};
    for (const brokerage of ["fidelity", "wellstrade"]) {
      try {
        const res = await fetch(`${API}/uploads/by-brokerage/${brokerage}`);
        if (res.ok) history[brokerage] = await res.json();
      } catch {}
    }
    setUploadHistory(history);
  }, []);

  useEffect(() => { fetchUploadHistory(); }, [fetchUploadHistory]);

  const handleUpload = async (brokerage, file) => {
    if (!file) return;
    setUploading(brokerage);
    setMessage(null);
    try {
      const fd = new FormData();
      fd.append("file", file);
      const res = await fetch(`${API}/uploads/${brokerage}`, { method: "POST", body: fd });
      const data = await res.json();
      if (!res.ok) throw new Error(data.detail || "Upload failed");
      setMessage({ type: "success", text: data.message });
      await fetchUploadHistory();
      onUploadComplete();
    } catch (err) {
      setMessage({ type: "error", text: err.message });
    } finally {
      setUploading(null);
    }
  };

  const handleActivate = async (uploadId) => {
    setMessage(null);
    try {
      const res = await fetch(`${API}/uploads/${uploadId}/activate`, { method: "PUT" });
      const data = await res.json();
      if (!res.ok) throw new Error(data.detail || "Activation failed");
      setMessage({ type: "success", text: data.message });
      await fetchUploadHistory();
      onUploadComplete();
    } catch (err) {
      setMessage({ type: "error", text: err.message });
    }
  };

  const handleDeleteUpload = async (uploadId) => {
    setMessage(null);
    try {
      const res = await fetch(`${API}/uploads/${uploadId}`, { method: "DELETE" });
      const data = await res.json();
      if (!res.ok) throw new Error(data.detail || "Delete failed");
      setMessage({ type: "success", text: data.message });
      await fetchUploadHistory();
      onUploadComplete();
    } catch (err) {
      setMessage({ type: "error", text: err.message });
    }
  };

  const handleRobinhoodImport = async () => {
    setUploading("robinhood");
    setMessage(null);
    try {
      const res = await fetch(`${API}/robinhood/import`, {
        method: "POST",
        headers: { "Content-Type": "application/json" },
        body: JSON.stringify({
          username: rhForm.username,
          password: rhForm.password,
        }),
      });
      const data = await res.json();
      if (!res.ok) throw new Error(data.detail || "Import failed");
      setMessage({ type: "success", text: data.message });
      setRhModal(false);
      setRhForm({ username: "", password: "" });
      onUploadComplete();
    } catch (err) {
      setMessage({ type: "error", text: err.message });
    } finally {
      setUploading(null);
    }
  };

  const loadSamples = async () => {
    setUploading("samples");
    try {
      await fetch(`${API}/samples/generate`, { method: "POST" });
      const res = await fetch(`${API}/samples/load`, { method: "POST" });
      const data = await res.json();
      setMessage({ type: "success", text: data.message });
      await fetchUploadHistory();
      onUploadComplete();
    } catch (err) {
      setMessage({ type: "error", text: err.message });
    } finally {
      setUploading(null);
    }
  };

  const formatDate = (iso) => {
    if (!iso) return "";
    const d = new Date(iso);
    return d.toLocaleDateString("en-US", { month: "short", day: "numeric", hour: "numeric", minute: "2-digit" });
  };

  return (
    <div className="space-y-4">
      <div className="grid grid-cols-1 md:grid-cols-3 gap-3">
        {Object.entries(BROKERAGE_META).map(([key, meta]) => {
          const uploads = uploadHistory[key] || [];
          const hasUploads = uploads.length > 0;
          const isExpanded = expandedBrokerage === key;

          return (
            <div key={key} className={`relative border border-zinc-800 rounded-xl p-5 bg-gradient-to-br ${meta.gradient} hover:border-zinc-600 transition-all group`}>
              {key !== "robinhood" && (
                <input type="file" accept=".csv" ref={(el) => (fileInputs.current[key] = el)} className="hidden"
                  onChange={(e) => { handleUpload(key, e.target.files[0]); e.target.value = ""; }} />
              )}
              <div className="flex items-center gap-3 mb-3">
                <div className="w-3 h-3 rounded-full" style={{ backgroundColor: meta.color }} />
                <span className="font-semibold text-zinc-200 tracking-wide">{meta.label}</span>
              </div>
              <p className="text-xs text-zinc-500 mb-4 leading-relaxed">
                {key === "fidelity" && "Positions → Download CSV from your Fidelity portfolio page"}
                {key === "wellstrade" && "Holdings → Export CSV from your Wells Fargo brokerage"}
                {key === "robinhood" && "Sign in to import positions directly from your Robinhood account"}
              </p>
              {key === "robinhood" ? (
                <button onClick={() => setRhModal(true)} disabled={uploading === "robinhood"}
                  className="w-full flex items-center justify-center gap-2 px-4 py-2.5 rounded-lg text-sm font-medium transition-all"
                  style={{ backgroundColor: `${meta.color}22`, color: meta.color, border: `1px solid ${meta.color}44` }}>
                  {uploading === "robinhood" ? <RefreshCw size={14} className="animate-spin" /> : <ArrowUpRight size={14} />}
                  {uploading === "robinhood" ? "Importing..." : "Connect & Import"}
                </button>
              ) : (
                <button onClick={() => fileInputs.current[key]?.click()} disabled={uploading === key}
                  className="w-full flex items-center justify-center gap-2 px-4 py-2.5 rounded-lg text-sm font-medium transition-all"
                  style={{ backgroundColor: `${meta.color}22`, color: meta.color, border: `1px solid ${meta.color}44` }}>
                  {uploading === key ? <RefreshCw size={14} className="animate-spin" /> : <Upload size={14} />}
                  {uploading === key ? "Parsing..." : "Upload CSV"}
                </button>
              )}

              {/* Upload history toggle for CSV brokerages */}
              {key !== "robinhood" && hasUploads && (
                <button onClick={() => setExpandedBrokerage(isExpanded ? null : key)}
                  className="w-full flex items-center justify-center gap-1 mt-3 px-2 py-1.5 text-[11px] text-zinc-500 hover:text-zinc-300 transition-colors">
                  {isExpanded ? <ChevronUp size={12} /> : <ChevronDown size={12} />}
                  {uploads.length} upload{uploads.length !== 1 ? "s" : ""} — {isExpanded ? "hide" : "manage"}
                </button>
              )}

              {/* Upload history list */}
              {key !== "robinhood" && isExpanded && (
                <div className="mt-2 space-y-1.5 border-t border-zinc-800/50 pt-3">
                  {uploads.map((u) => (
                    <div key={u.id}
                      className={`flex items-center gap-2 px-3 py-2 rounded-lg text-xs transition-all ${
                        u.status === "active"
                          ? "bg-zinc-800/60 border border-zinc-700"
                          : "bg-zinc-900/30 border border-transparent hover:border-zinc-800"
                      }`}>
                      {/* Active indicator */}
                      <div className={`w-1.5 h-1.5 rounded-full flex-shrink-0 ${u.status === "active" ? "bg-emerald-400" : "bg-zinc-600"}`} />

                      {/* Info */}
                      <div className="flex-1 min-w-0">
                        <div className="flex items-center gap-1.5">
                          <span className="text-zinc-300 truncate font-medium">{u.filename}</span>
                          {u.status === "active" && (
                            <span className="text-[9px] px-1.5 py-0.5 rounded bg-emerald-500/15 text-emerald-400 font-semibold uppercase tracking-wider flex-shrink-0">Active</span>
                          )}
                          {u.is_demo && (
                            <span className="text-[9px] px-1.5 py-0.5 rounded bg-blue-500/15 text-blue-400 font-semibold uppercase tracking-wider flex-shrink-0">Demo</span>
                          )}
                        </div>
                        <div className="text-[10px] text-zinc-600 mt-0.5">
                          {u.holdings_count} holdings · {fmtCompact(u.total_value)} · {formatDate(u.created_at)}
                        </div>
                      </div>

                      {/* Actions */}
                      <div className="flex items-center gap-1 flex-shrink-0">
                        {u.status !== "active" && (
                          <button onClick={() => handleActivate(u.id)}
                            title="Set as active"
                            className="px-2 py-1 rounded text-[10px] font-medium text-zinc-400 hover:text-emerald-400 hover:bg-emerald-500/10 transition-all">
                            Use
                          </button>
                        )}
                        <button onClick={() => handleDeleteUpload(u.id)}
                          title="Delete this upload"
                          className="p-1 rounded text-zinc-600 hover:text-red-400 hover:bg-red-500/10 transition-all">
                          <Trash2 size={11} />
                        </button>
                      </div>
                    </div>
                  ))}
                </div>
              )}
            </div>
          );
        })}
      </div>

      {/* Robinhood Login Modal */}
      {rhModal && (
        <div className="fixed inset-0 z-[100] flex items-center justify-center bg-black/60 backdrop-blur-sm" onClick={() => setRhModal(false)}>
          <div className="bg-zinc-900 border border-zinc-700 rounded-2xl p-6 w-full max-w-md shadow-2xl" onClick={(e) => e.stopPropagation()}>
            <div className="flex items-center justify-between mb-5">
              <div className="flex items-center gap-2">
                <div className="w-3 h-3 rounded-full" style={{ backgroundColor: BROKERAGE_META.robinhood.color }} />
                <h3 className="text-lg font-semibold text-zinc-100">Connect Robinhood</h3>
              </div>
              <button onClick={() => setRhModal(false)} className="text-zinc-500 hover:text-zinc-300 transition-colors"><X size={18} /></button>
            </div>
            <p className="text-xs text-zinc-500 mb-5 leading-relaxed">
              Your credentials are sent directly to Robinhood's API and are never stored. We only read your current positions.
            </p>
            <div className="bg-blue-500/10 border border-blue-500/20 rounded-lg p-3 mb-4">
              <p className="text-xs text-blue-400 leading-relaxed">
                <strong>MFA Enabled?</strong> After clicking "Import Holdings", approve the push notification on your Robinhood app within 30 seconds.
              </p>
            </div>
            <div className="space-y-3">
              <input type="email" placeholder="Robinhood email" value={rhForm.username}
                onChange={(e) => setRhForm({ ...rhForm, username: e.target.value })}
                className="w-full px-4 py-2.5 bg-zinc-800 border border-zinc-700 rounded-lg text-sm text-zinc-200 placeholder-zinc-500 focus:outline-none focus:border-zinc-500 transition-colors" />
              <input type="password" placeholder="Password" value={rhForm.password}
                onChange={(e) => setRhForm({ ...rhForm, password: e.target.value })}
                className="w-full px-4 py-2.5 bg-zinc-800 border border-zinc-700 rounded-lg text-sm text-zinc-200 placeholder-zinc-500 focus:outline-none focus:border-zinc-500 transition-colors" />
              <button onClick={handleRobinhoodImport}
                disabled={!rhForm.username || !rhForm.password || uploading === "robinhood"}
                className="w-full flex items-center justify-center gap-2 px-4 py-3 rounded-lg text-sm font-semibold transition-all disabled:opacity-40 disabled:cursor-not-allowed"
                style={{ backgroundColor: BROKERAGE_META.robinhood.color, color: "#000" }}>
                {uploading === "robinhood" ? <RefreshCw size={14} className="animate-spin" /> : <ArrowUpRight size={14} />}
                {uploading === "robinhood" ? "Waiting for MFA..." : "Import Holdings"}
              </button>
            </div>
          </div>
        </div>
      )}

      <div className="flex items-center gap-3">
        <div className="flex-1 border-t border-zinc-800" />
        <span className="text-xs text-zinc-600 uppercase tracking-widest">or</span>
        <div className="flex-1 border-t border-zinc-800" />
      </div>

      <button onClick={loadSamples} disabled={!!uploading}
        className="w-full flex items-center justify-center gap-2 px-4 py-3 rounded-xl bg-zinc-800/50 border border-zinc-700 text-zinc-300 hover:bg-zinc-700/50 hover:border-zinc-600 transition-all text-sm">
        {uploading === "samples" ? <RefreshCw size={14} className="animate-spin" /> : <Database size={14} />}
        Load Sample Data (Demo)
      </button>

      {message && (
        <div className={`flex items-center gap-2 px-4 py-3 rounded-lg text-sm ${message.type === "success" ? "bg-emerald-500/10 text-emerald-400 border border-emerald-500/20" : "bg-red-500/10 text-red-400 border border-red-500/20"}`}>
          {message.type === "success" ? <CheckCircle size={14} /> : <AlertTriangle size={14} />}
          {message.text}
          <button onClick={() => setMessage(null)} className="ml-auto opacity-50 hover:opacity-100"><X size={14} /></button>
        </div>
      )}
    </div>
  );
};


// ─────────────────────────────────────────────
// STAT CARD
// ─────────────────────────────────────────────
const StatCard = ({ label, value, subValue, icon: Icon, color = "#60A5FA" }) => (
    <div className="bg-zinc-900/60 border border-zinc-800 rounded-xl p-5 hover:border-zinc-700 transition-all">
      <div className="flex items-center justify-between mb-2">
        <span className="text-xs text-zinc-500 uppercase tracking-widest font-medium">{label}</span>
        {Icon && <Icon size={16} style={{ color }} className="opacity-50" />}
      </div>
      <div className="text-2xl font-bold text-zinc-100 font-mono tracking-tight">{value}</div>
      {subValue && <div className="mt-1">{subValue}</div>}
    </div>
  );


  
  // ─────────────────────────────────────────────
  // HOLDINGS TABLE
  // ─────────────────────────────────────────────
  const HoldingsTable = ({ holdings, showBrokerage = true }) => {
    const [sortKey, setSortKey] = useState("market_value");
    const [sortDir, setSortDir] = useState("desc");
    const [filter, setFilter] = useState("");
  
    const toggleSort = (key) => {
      if (sortKey === key) setSortDir(sortDir === "desc" ? "asc" : "desc");
      else { setSortKey(key); setSortDir("desc"); }
    };
  
    const filtered = holdings.filter((h) => {
      const q = filter.toLowerCase();
      return !q || h.symbol.toLowerCase().includes(q) || h.description.toLowerCase().includes(q) || h.brokerage.toLowerCase().includes(q);
    });
  
    const sorted = [...filtered].sort((a, b) => {
      const av = a[sortKey] ?? 0, bv = b[sortKey] ?? 0;
    return sortDir === "desc" ? (bv > av ? 1 : -1) : (av > bv ? 1 : -1);
  });

  const SortHeader = ({ label, field }) => (
    <th onClick={() => toggleSort(field)}
      className="px-3 py-3 text-left text-xs font-semibold text-zinc-500 uppercase tracking-wider cursor-pointer hover:text-zinc-300 transition-colors select-none whitespace-nowrap">
      <div className="flex items-center gap-1">
        {label}
        {sortKey === field && (sortDir === "desc" ? <ChevronDown size={12} /> : <ChevronUp size={12} />)}
      </div>
    </th>
  );

  return (
    <div className="space-y-3">
      <input type="text" placeholder="Filter by symbol, name, or brokerage..." value={filter} onChange={(e) => setFilter(e.target.value)}
        className="w-full md:w-80 px-4 py-2.5 bg-zinc-900 border border-zinc-800 rounded-lg text-sm text-zinc-300 placeholder-zinc-600 focus:outline-none focus:border-zinc-600 transition-colors" />
      <div className="overflow-x-auto rounded-xl border border-zinc-800">
        <table className="w-full">
          <thead className="bg-zinc-900/80">
            <tr>
              {showBrokerage && <SortHeader label="Brokerage" field="brokerage" />}
              <SortHeader label="Symbol" field="symbol" />
              <th className="px-3 py-3 text-left text-xs font-semibold text-zinc-500 uppercase tracking-wider">Description</th>
              <SortHeader label="Qty" field="quantity" />
              <SortHeader label="Price" field="current_price" />
              <SortHeader label="Mkt Value" field="market_value" />
              <SortHeader label="Cost Basis" field="cost_basis_total" />
              <SortHeader label="Gain/Loss" field="gain_loss_dollar" />
              <SortHeader label="Type" field="asset_type" />
            </tr>
          </thead>
          <tbody className="divide-y divide-zinc-800/50">
            {sorted.map((h) => (
              <tr key={h.id} className="hover:bg-zinc-800/30 transition-colors">
                {showBrokerage && (
                  <td className="px-3 py-3">
                    <div className="flex items-center gap-2">
                      <div className="w-2 h-2 rounded-full" style={{ backgroundColor: BROKERAGE_META[h.brokerage]?.color }} />
                      <span className="text-xs text-zinc-400 capitalize">{h.brokerage}</span>
                    </div>
                  </td>
                )}
                <td className="px-3 py-3 font-mono font-bold text-sm text-zinc-100">{h.symbol}</td>
                <td className="px-3 py-3 text-xs text-zinc-500 max-w-[200px] truncate">{h.description}</td>
                <td className="px-3 py-3 font-mono text-sm text-zinc-300">{h.quantity.toLocaleString(undefined, { maximumFractionDigits: 4 })}</td>
                <td className="px-3 py-3 font-mono text-sm text-zinc-300">{fmt(h.current_price)}</td>
                <td className="px-3 py-3 font-mono text-sm text-zinc-100 font-semibold">{fmt(h.market_value)}</td>
                <td className="px-3 py-3 font-mono text-sm text-zinc-400">{fmt(h.cost_basis_total)}</td>
                <td className="px-3 py-3"><GainIndicator value={h.gain_loss_dollar} percent={h.gain_loss_percent} size="sm" /></td>
                <td className="px-3 py-3">
                  <span className="inline-flex items-center gap-1 px-2 py-0.5 rounded-full text-[10px] font-semibold uppercase tracking-wider"
                    style={{ backgroundColor: `${ASSET_COLORS[h.asset_type] || ASSET_COLORS.other}22`, color: ASSET_COLORS[h.asset_type] || ASSET_COLORS.other }}>
                    {h.asset_type.replace("_", " ")}
                  </span>
                </td>
              </tr>
            ))}
          </tbody>
        </table>
        {sorted.length === 0 && <div className="text-center py-12 text-zinc-600 text-sm">No holdings match your filter</div>}
      </div>
      <div className="text-xs text-zinc-600">{sorted.length} of {holdings.length} holdings</div>
    </div>
  );
};

// ─────────────────────────────────────────────
// MAIN APP
// ─────────────────────────────────────────────
export default function App() {
  const [summary, setSummary] = useState(null);
  const [holdings, setHoldings] = useState([]);
  const [activeTab, setActiveTab] = useState("overview");
  const [loading, setLoading] = useState(false);

  const fetchData = useCallback(async () => {
    setLoading(true);
    try {
      const [sumRes, holdRes] = await Promise.all([
        fetch(`${API}/portfolio/summary`).then((r) => r.json()),
        fetch(`${API}/holdings`).then((r) => r.json()),
      ]);
      setSummary(sumRes);
      setHoldings(holdRes);
    } catch (e) {
      console.error("API error:", e);
    } finally {
      setLoading(false);
    }
  }, []);

  useEffect(() => { fetchData(); }, [fetchData]);

  const clearAll = async () => {
    await fetch(`${API}/holdings`, { method: "DELETE" });
    fetchData();
  };

  const exportCSV = () => { window.open(`${API}/export/csv`, "_blank"); };

  const hasData = summary && summary.holdings_count > 0;

  // Chart data derivations
  const brokerageChartData = summary?.brokerages
    ? Object.entries(summary.brokerages).map(([key, val]) => ({
        name: BROKERAGE_META[key]?.label || key,
        value: val.market_value,
        color: BROKERAGE_META[key]?.color || "#888",
        gain_loss: val.gain_loss,
        gain_loss_percent: val.gain_loss_percent,
      }))
    : [];

  const assetTypeData = summary?.by_asset_type
    ? Object.entries(summary.by_asset_type).map(([key, val]) => ({
        name: key.replace("_", " "),
        value: val.market_value,
        color: ASSET_COLORS[key] || ASSET_COLORS.other,
      }))
    : [];

  const topHoldingsData = summary?.top_holdings?.slice(0, 10).map((h) => ({
    name: h.symbol,
    value: h.total_value,
    gain: h.gain_loss,
    pct: h.allocation_percent,
  })) || [];

  const treemapData = summary?.top_holdings?.map((h) => ({
    name: h.symbol,
    size: h.total_value,
    gain: h.gain_loss,
    color: h.gain_loss >= 0 ? `rgba(52, 211, 153, ${Math.min(0.9, 0.2 + Math.abs(h.gain_loss_percent) / 200)})` :
      `rgba(248, 113, 113, ${Math.min(0.9, 0.2 + Math.abs(h.gain_loss_percent) / 200)})`,
  })) || [];

  const tabs = [
    { id: "overview", label: "Overview" },
    { id: "holdings", label: "All Holdings" },
    ...Object.keys(summary?.brokerages || {}).map((b) => ({ id: b, label: BROKERAGE_META[b]?.label || b })),
  ];

  const CustomTooltip = ({ active, payload }) => {
    if (!active || !payload?.length) return null;
    const d = payload[0];
    return (
      <div className="bg-zinc-900 border border-zinc-700 rounded-lg px-3 py-2 shadow-xl">
        <p className="text-xs text-zinc-400">{d.name || d.payload?.name}</p>
        <p className="text-sm font-mono font-bold text-zinc-100">{fmt(d.value)}</p>
      </div>
    );
  };

  const CustomTreemapContent = ({ x, y, width, height, name, size, color }) => {
    if (width < 30 || height < 20) return null;
    return (
      <g>
        <rect x={x} y={y} width={width} height={height} fill={color} stroke="#18181b" strokeWidth={2} rx={4} />
        {width > 50 && height > 30 && (
          <>
            <text x={x + width / 2} y={y + height / 2 - 6} textAnchor="middle" fill="#fff" fontSize={width > 80 ? 13 : 10} fontWeight="bold" fontFamily="monospace">{name}</text>
            <text x={x + width / 2} y={y + height / 2 + 10} textAnchor="middle" fill="rgba(255,255,255,0.6)" fontSize={9} fontFamily="monospace">{fmtCompact(size)}</text>
          </>
        )}
      </g>
    );
  };

  return (
    <div className="min-h-screen bg-zinc-950 text-zinc-100" style={{ fontFamily: "'DM Sans', 'SF Pro Display', -apple-system, sans-serif" }}>
      <link href="https://fonts.googleapis.com/css2?family=DM+Sans:ital,opsz,wght@0,9..40,300;0,9..40,400;0,9..40,500;0,9..40,700&family=JetBrains+Mono:wght@400;500;700&display=swap" rel="stylesheet" />
      <style>{`
        .font-mono { font-family: 'JetBrains Mono', monospace !important; }
        ::-webkit-scrollbar { width: 6px; height: 6px; }
        ::-webkit-scrollbar-track { background: transparent; }
        ::-webkit-scrollbar-thumb { background: #3f3f46; border-radius: 3px; }
        ::-webkit-scrollbar-thumb:hover { background: #52525b; }
      `}</style>

      {/* HEADER */}
      <header className="border-b border-zinc-800/50 bg-zinc-950/80 backdrop-blur-xl sticky top-0 z-50">
        <div className="max-w-[1440px] mx-auto px-6 py-4 flex items-center justify-between">
          <div className="flex items-center gap-3">
            <div className="w-8 h-8 rounded-lg bg-gradient-to-br from-emerald-400 to-blue-500 flex items-center justify-center">
              <Layers size={16} className="text-white" />
            </div>
            <div>
              <h1 className="text-lg font-bold tracking-tight">Folio</h1>
              <p className="text-[10px] text-zinc-600 uppercase tracking-[0.2em]">Portfolio Aggregator</p>
            </div>
          </div>
          {hasData && (
            <div className="flex items-center gap-2">
              <button onClick={exportCSV} className="flex items-center gap-1.5 px-3 py-1.5 text-xs text-zinc-400 hover:text-zinc-200 bg-zinc-800/50 rounded-lg border border-zinc-800 hover:border-zinc-700 transition-all">
                <Download size={12} /> Export CSV
              </button>
              <button onClick={clearAll} className="flex items-center gap-1.5 px-3 py-1.5 text-xs text-red-400/70 hover:text-red-400 bg-zinc-800/50 rounded-lg border border-zinc-800 hover:border-red-500/30 transition-all">
                <Trash2 size={12} /> Clear
              </button>
              <button onClick={fetchData} className="flex items-center gap-1.5 px-3 py-1.5 text-xs text-zinc-400 hover:text-zinc-200 bg-zinc-800/50 rounded-lg border border-zinc-800 hover:border-zinc-700 transition-all">
                <RefreshCw size={12} className={loading ? "animate-spin" : ""} /> Refresh
              </button>
            </div>
          )}
        </div>
      </header>

      <main className="max-w-[1440px] mx-auto px-6 py-8 space-y-8">

        {/* UPLOAD SECTION */}
        <section>
          <div className="flex items-center justify-between mb-4">
            <h2 className="text-sm font-semibold text-zinc-400 uppercase tracking-widest">Import Holdings</h2>
          </div>
          <UploadPanel onUploadComplete={fetchData} />
        </section>

        {hasData && (
          <>
            {/* SUMMARY CARDS */}
            <section className="grid grid-cols-2 md:grid-cols-4 gap-3">
              <StatCard label="Total Value" value={fmtCompact(summary.total_value)} icon={DollarSign} color="#60A5FA"
                subValue={<GainIndicator value={summary.total_gain_loss} percent={summary.total_gain_loss_percent} />} />
              <StatCard label="Cost Basis" value={fmtCompact(summary.total_cost_basis)} icon={BarChart3} color="#A78BFA" />
              <StatCard label="Total Return" value={fmt(summary.total_gain_loss)} icon={summary.total_gain_loss >= 0 ? TrendingUp : TrendingDown}
                color={summary.total_gain_loss >= 0 ? "#34D399" : "#F87171"}
                subValue={<span className={`text-sm font-mono ${summary.total_gain_loss >= 0 ? "text-emerald-400" : "text-red-400"}`}>{fmtPct(summary.total_gain_loss_percent)}</span>} />
              <StatCard label="Holdings" value={`${summary.unique_symbols} symbols`} icon={Layers} color="#FBBF24"
                subValue={<span className="text-xs text-zinc-500">{summary.holdings_count} positions across {Object.keys(summary.brokerages).length} brokerages</span>} />
            </section>

            {/* TABS */}
            <nav className="flex items-center gap-1 border-b border-zinc-800 overflow-x-auto pb-px">
              {tabs.map((tab) => (
                <button key={tab.id} onClick={() => setActiveTab(tab.id)}
                  className={`px-4 py-2.5 text-sm font-medium whitespace-nowrap transition-all border-b-2 -mb-px ${
                    activeTab === tab.id
                      ? "text-zinc-100 border-emerald-400"
                      : "text-zinc-500 border-transparent hover:text-zinc-300 hover:border-zinc-700"
                  }`}>
                  {BROKERAGE_META[tab.id] && <span className="inline-block w-2 h-2 rounded-full mr-2" style={{ backgroundColor: BROKERAGE_META[tab.id].color }} />}
                  {tab.label}
                </button>
              ))}
            </nav>

            {/* OVERVIEW TAB */}
            {activeTab === "overview" && (
              <div className="space-y-8">
                {/* Charts Row */}
                <div className="grid grid-cols-1 lg:grid-cols-3 gap-4">
                  {/* Brokerage Allocation */}
                  <div className="bg-zinc-900/40 border border-zinc-800 rounded-xl p-5">
                    <h3 className="text-xs font-semibold text-zinc-500 uppercase tracking-widest mb-4">By Brokerage</h3>
                    <ResponsiveContainer width="100%" height={220}>
                      <PieChart>
                        <Pie data={brokerageChartData} dataKey="value" nameKey="name" cx="50%" cy="50%" innerRadius={55} outerRadius={85} strokeWidth={2} stroke="#09090b">
                          {brokerageChartData.map((d, i) => <Cell key={i} fill={d.color} />)}
                        </Pie>
                        <Tooltip content={<CustomTooltip />} />
                      </PieChart>
                    </ResponsiveContainer>
                    <div className="space-y-2 mt-2">
                      {brokerageChartData.map((d) => (
                        <div key={d.name} className="flex items-center justify-between text-xs">
                          <div className="flex items-center gap-2">
                            <div className="w-2.5 h-2.5 rounded-full" style={{ backgroundColor: d.color }} />
                            <span className="text-zinc-400">{d.name}</span>
                          </div>
                          <span className="font-mono text-zinc-300">{fmtCompact(d.value)}</span>
                        </div>
                      ))}
                    </div>
                  </div>

                  {/* Asset Type Allocation */}
                  <div className="bg-zinc-900/40 border border-zinc-800 rounded-xl p-5">
                    <h3 className="text-xs font-semibold text-zinc-500 uppercase tracking-widest mb-4">By Asset Type</h3>
                    <ResponsiveContainer width="100%" height={220}>
                      <PieChart>
                        <Pie data={assetTypeData} dataKey="value" nameKey="name" cx="50%" cy="50%" innerRadius={55} outerRadius={85} strokeWidth={2} stroke="#09090b">
                          {assetTypeData.map((d, i) => <Cell key={i} fill={d.color} />)}
                        </Pie>
                        <Tooltip content={<CustomTooltip />} />
                      </PieChart>
                    </ResponsiveContainer>
                    <div className="space-y-2 mt-2">
                      {assetTypeData.map((d) => (
                        <div key={d.name} className="flex items-center justify-between text-xs">
                          <div className="flex items-center gap-2">
                            <div className="w-2.5 h-2.5 rounded-full" style={{ backgroundColor: d.color }} />
                            <span className="text-zinc-400 capitalize">{d.name}</span>
                          </div>
                          <span className="font-mono text-zinc-300">{fmtCompact(d.value)}</span>
                        </div>
                      ))}
                    </div>
                  </div>

                  {/* Top Holdings Bar Chart */}
                  <div className="bg-zinc-900/40 border border-zinc-800 rounded-xl p-5">
                    <h3 className="text-xs font-semibold text-zinc-500 uppercase tracking-widest mb-4">Top 10 Holdings</h3>
                    <ResponsiveContainer width="100%" height={300}>
                      <BarChart data={topHoldingsData} layout="vertical" margin={{ left: 5, right: 10, top: 0, bottom: 0 }}>
                        <XAxis type="number" hide />
                        <YAxis type="category" dataKey="name" width={50} tick={{ fill: "#a1a1aa", fontSize: 11, fontFamily: "JetBrains Mono" }} />
                        <Tooltip content={<CustomTooltip />} />
                        <Bar dataKey="value" radius={[0, 4, 4, 0]}>
                          {topHoldingsData.map((d, i) => <Cell key={i} fill={d.gain >= 0 ? "#34D399" : "#F87171"} fillOpacity={0.7} />)}
                        </Bar>
                      </BarChart>
                    </ResponsiveContainer>
                  </div>
                </div>

                {/* Treemap */}
                {treemapData.length > 0 && (
                  <div className="bg-zinc-900/40 border border-zinc-800 rounded-xl p-5">
                    <h3 className="text-xs font-semibold text-zinc-500 uppercase tracking-widest mb-4">Portfolio Treemap — Size = Market Value, Color = Gain/Loss</h3>
                    <ResponsiveContainer width="100%" height={300}>
                      <Treemap data={treemapData} dataKey="size" nameKey="name" content={<CustomTreemapContent />} />
                    </ResponsiveContainer>
                  </div>
                )}

                {/* Overlap Detection */}
                {summary.overlapping_holdings?.length > 0 && (
                  <div className="bg-zinc-900/40 border border-zinc-800 rounded-xl p-5">
                    <h3 className="text-xs font-semibold text-zinc-500 uppercase tracking-widest mb-3">
                      <AlertTriangle size={12} className="inline mr-2 text-amber-400" />
                      Overlapping Holdings — Same symbol across brokerages
                    </h3>
                    <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-3">
                      {summary.overlapping_holdings.map((h) => (
                        <div key={h.symbol} className="flex items-center justify-between bg-zinc-800/30 rounded-lg px-4 py-3">
                          <div>
                            <span className="font-mono font-bold text-sm">{h.symbol}</span>
                            <div className="flex items-center gap-1 mt-0.5">
                              {h.brokerages.map((b) => (
                                <span key={b} className="inline-block w-2 h-2 rounded-full" style={{ backgroundColor: BROKERAGE_META[b]?.color }} title={b} />
                              ))}
                              <span className="text-[10px] text-zinc-500 ml-1">{h.brokerages.map((b) => BROKERAGE_META[b]?.label).join(", ")}</span>
                            </div>
                          </div>
                          <div className="text-right">
                            <div className="font-mono text-sm font-bold">{fmtCompact(h.total_value)}</div>
                            <GainIndicator value={h.gain_loss} percent={h.gain_loss_percent} size="sm" />
                          </div>
                        </div>
                      ))}
                    </div>
                  </div>
                )}

                {/* Per-Brokerage Summary Cards */}
                <div className="grid grid-cols-1 md:grid-cols-3 gap-4">
                  {Object.entries(summary.brokerages).map(([key, data]) => (
                    <div key={key} className={`bg-zinc-900/40 border border-zinc-800 rounded-xl p-5 hover:border-zinc-700 transition-all cursor-pointer`}
                      onClick={() => setActiveTab(key)}>
                      <div className="flex items-center gap-2 mb-4">
                        <div className="w-3 h-3 rounded-full" style={{ backgroundColor: BROKERAGE_META[key]?.color }} />
                        <span className="font-semibold text-zinc-200">{BROKERAGE_META[key]?.label}</span>
                        <span className="ml-auto text-xs text-zinc-600">{data.count} positions</span>
                      </div>
                      <div className="text-2xl font-bold font-mono text-zinc-100 mb-1">{fmtCompact(data.market_value)}</div>
                      <GainIndicator value={data.gain_loss} percent={data.gain_loss_percent} size="sm" />
                      <div className="mt-3 w-full bg-zinc-800 rounded-full h-1.5 overflow-hidden">
                        <div className="h-full rounded-full transition-all" style={{
                          width: `${data.allocation_percent}%`,
                          backgroundColor: BROKERAGE_META[key]?.color,
                        }} />
                      </div>
                      <div className="text-[10px] text-zinc-500 mt-1">{data.allocation_percent}% of portfolio</div>
                    </div>
                  ))}
                </div>
              </div>
            )}

            {/* ALL HOLDINGS TAB */}
            {activeTab === "holdings" && (
              <HoldingsTable holdings={holdings} showBrokerage={true} />
            )}

            {/* BROKERAGE-SPECIFIC TABS */}
            {Object.keys(BROKERAGE_META).includes(activeTab) && (
              <div className="space-y-6">
                {(() => {
                  const bData = summary.brokerages[activeTab];
                  const bHoldings = holdings.filter((h) => h.brokerage === activeTab);
                  if (!bData) return <p className="text-zinc-500 text-sm">No data for {activeTab}</p>;
                  return (
                    <>
                      <div className="grid grid-cols-2 md:grid-cols-4 gap-3">
                        <StatCard label={`${BROKERAGE_META[activeTab]?.label} Value`} value={fmtCompact(bData.market_value)}
                          icon={DollarSign} color={BROKERAGE_META[activeTab]?.color}
                          subValue={<span className="text-xs text-zinc-500">{bData.allocation_percent}% of total portfolio</span>} />
                        <StatCard label="Cost Basis" value={fmtCompact(bData.cost_basis)} icon={BarChart3} color="#A78BFA" />
                        <StatCard label="Return" value={fmt(bData.gain_loss)}
                          icon={bData.gain_loss >= 0 ? TrendingUp : TrendingDown}
                          color={bData.gain_loss >= 0 ? "#34D399" : "#F87171"}
                          subValue={<span className={`text-sm font-mono ${bData.gain_loss >= 0 ? "text-emerald-400" : "text-red-400"}`}>{fmtPct(bData.gain_loss_percent)}</span>} />
                        <StatCard label="Positions" value={bData.count} icon={Layers} color="#FBBF24" />
                      </div>
                      <HoldingsTable holdings={bHoldings} showBrokerage={false} />
                    </>
                  );
                })()}
              </div>
            )}
          </>
        )}

        {!hasData && !loading && (
          <div className="text-center py-20">
            <div className="w-16 h-16 rounded-2xl bg-zinc-800/50 flex items-center justify-center mx-auto mb-4">
              <Upload size={24} className="text-zinc-600" />
            </div>
            <h3 className="text-lg font-semibold text-zinc-400 mb-1">No holdings yet</h3>
            <p className="text-sm text-zinc-600 max-w-md mx-auto">Upload CSV exports from your brokerages above, or load the sample data to explore the dashboard.</p>
          </div>
        )}
      </main>

      <footer className="border-t border-zinc-800/30 mt-12 py-6 text-center text-xs text-zinc-700">
        Folio — Portfolio data stays local. Nothing is sent to external services.
      </footer>
    </div>
  );
}
