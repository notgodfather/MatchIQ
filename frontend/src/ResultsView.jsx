import { useCallback, useEffect, useMemo, useState } from 'react';
import {
  BarChart2,
  Check,
  ChevronDown,
  ChevronLeft,
  ChevronRight,
  ChevronUp,
  Download,
  Keyboard,
  LayoutList,
  Search,
  X,
} from 'lucide-react';
import TopBar from './components/TopBar';

const PAGE_SIZE = 50;

function formatFeatureName(key) {
  return key.replace(/_/g, ' ');
}

function summarizeRecord(rec) {
  if (!rec) return null;
  const keys = Object.keys(rec).filter((k) => rec[k] !== null && rec[k] !== '');
  const priority = ['name', 'full_name', 'given_name', 'phone', 'email', 'city', 'suburb', 'address'];
  const picked = [];
  priority.forEach((p) => {
    const match = keys.find((k) => k.toLowerCase().includes(p));
    if (match && !picked.includes(match)) picked.push(match);
  });
  if (picked.length === 0) picked.push(...keys.slice(0, 3));
  return picked
    .slice(0, 3)
    .map((k) => rec[k])
    .join(' · ');
}

function StatusBadge({ decision }) {
  const styles =
    decision === 'MATCH'
      ? 'border-emerald-500/30 bg-emerald-500/10 text-emerald-400'
      : decision === 'REVIEW'
      ? 'border-amber-500/30 bg-amber-500/10 text-amber-400'
      : 'border-rose-500/30 bg-rose-500/10 text-rose-400';
  const dot =
    decision === 'MATCH' ? 'bg-emerald-400' : decision === 'REVIEW' ? 'bg-amber-400' : 'bg-rose-400';

  return (
    <span className={`inline-flex items-center gap-1.5 rounded border px-2 py-0.5 font-mono text-[10px] ${styles}`}>
      <span className={`h-1.5 w-1.5 rounded-full ${dot}`} />
      {decision}
    </span>
  );
}

function PairInspector({ pair, onReviewAction }) {
  if (!pair) {
    return (
      <div className="flex h-full min-h-[420px] items-center justify-center p-8 text-xs text-zinc-500">
        Select a record pair from the table to inspect attributes and similarity features.
      </div>
    );
  }

  const recA = pair.record_a_data || {};
  const recB = pair.record_b_data || {};
  const allCols = Array.from(new Set([...Object.keys(recA), ...Object.keys(recB)]));
  const features = pair.features || {};
  const featureEntries = Object.entries(features)
    .filter(([k]) => !k.endsWith('_missing'))
    .sort(([, a], [, b]) => {
      const aNull = a === null || a === undefined || Number.isNaN(a);
      const bNull = b === null || b === undefined || Number.isNaN(b);
      if (aNull !== bNull) return aNull ? 1 : -1;
      return 0;
    });
  const missingFields = Object.entries(features)
    .filter(([k, v]) => k.endsWith('_missing') && v === 1)
    .map(([k]) => k.replace('_missing', ''));

  return (
    <div className="flex h-full flex-col">
      {/* Inspector Header */}
      <div className="flex flex-wrap items-center justify-between gap-2 border-b border-zinc-800 bg-zinc-900/50 px-4 py-3">
        <div>
          <div className="flex items-center gap-2 font-mono text-xs text-zinc-100">
            <span>{pair.record_a_id}</span>
            <span className="text-zinc-600">↔</span>
            <span>{pair.record_b_id}</span>
          </div>
          <div className="mt-1 flex items-center gap-2 font-mono text-[11px] text-zinc-400 tabular-nums">
            <span>p = {(pair.probability * 100).toFixed(1)}%</span>
            <StatusBadge decision={pair.decision} />
          </div>
        </div>

        <div className="flex items-center gap-1.5">
          {pair.decision !== 'MATCH' && (
            <button
              type="button"
              onClick={() => onReviewAction(pair.id, 'MATCH')}
              className="inline-flex items-center gap-1 rounded border border-emerald-500/40 bg-emerald-500/15 px-2.5 py-1 font-mono text-[11px] text-emerald-300 hover:bg-emerald-500/25"
            >
              <Check className="h-3 w-3" /> Match
            </button>
          )}
          {pair.decision !== 'NON_MATCH' && (
            <button
              type="button"
              onClick={() => onReviewAction(pair.id, 'NON_MATCH')}
              className="inline-flex items-center gap-1 rounded border border-rose-500/40 bg-rose-500/10 px-2.5 py-1 font-mono text-[11px] text-rose-300 hover:bg-rose-500/20"
            >
              <X className="h-3 w-3" /> Reject
            </button>
          )}
        </div>
      </div>

      {/* Scrollable Inspector Body */}
      <div className="flex-1 space-y-5 overflow-y-auto p-4">
        {/* Attribute Diff Table */}
        <div>
          <div className="mb-2 flex items-center justify-between font-mono text-[10px] uppercase tracking-wider text-zinc-500">
            <span>Attribute Diff</span>
            <span>green = exact · amber = variation</span>
          </div>
          {allCols.length === 0 ? (
            <div className="rounded border border-zinc-800 bg-[#09090B] p-3 font-mono text-xs text-zinc-500">
              Original CSV rows unavailable.
            </div>
          ) : (
            <div className="overflow-hidden rounded border border-zinc-800 bg-[#09090B]">
              <table className="w-full text-left font-mono text-[11px]">
                <thead>
                  <tr className="border-b border-zinc-800 bg-zinc-900/60 text-zinc-400">
                    <th className="px-2.5 py-1.5 font-normal">Field</th>
                    <th className="px-2.5 py-1.5 font-normal">Primary (A)</th>
                    <th className="px-2.5 py-1.5 font-normal">Candidate (B)</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-zinc-800/60">
                  {allCols.map((col) => {
                    const valA = recA[col];
                    const valB = recB[col];
                    const nA = valA ? String(valA).trim().toLowerCase() : '';
                    const nB = valB ? String(valB).trim().toLowerCase() : '';
                    const both = nA !== '' && nB !== '';
                    const exact = both && nA === nB;
                    const diff = both && nA !== nB;

                    return (
                      <tr
                        key={col}
                        className={
                          exact ? 'bg-emerald-500/[0.04]' : diff ? 'bg-amber-500/[0.04]' : ''
                        }
                      >
                        <td className="px-2.5 py-1.5 text-zinc-500">{col}</td>
                        <td className="px-2.5 py-1.5 text-zinc-200">
                          {valA ?? <span className="text-zinc-600">NULL</span>}
                        </td>
                        <td
                          className={`px-2.5 py-1.5 ${
                            exact ? 'text-emerald-300' : diff ? 'text-amber-200' : 'text-zinc-300'
                          }`}
                        >
                          {valB ?? <span className="text-zinc-600">NULL</span>}
                        </td>
                      </tr>
                    );
                  })}
                </tbody>
              </table>
            </div>
          )}
        </div>

        {/* Similarity Features */}
        <div>
          <div className="mb-2 flex flex-wrap items-center justify-between gap-2">
            <span className="font-mono text-[10px] uppercase tracking-wider text-zinc-500">
              Similarity Vector ({featureEntries.length})
            </span>
            {missingFields.length > 0 && (
              <span className="font-mono text-[10px] text-zinc-500">
                missing: {missingFields.join(', ')}
              </span>
            )}
          </div>
          <div className="grid grid-cols-1 gap-1.5 sm:grid-cols-2">
            {featureEntries.map(([key, val]) => {
              const isNull = val === null || val === undefined || Number.isNaN(val);
              const isLenDiff = key === 'name_len_diff';
              const pct = isNull
                ? 0
                : isLenDiff
                ? Math.max(0, 100 - Number(val) * 10)
                : Math.min(100, Math.max(0, Number(val) * 100));

              return (
                <div key={key} className="rounded border border-zinc-800/80 bg-[#09090B] px-2.5 py-1.5">
                  <div className="mb-1 flex justify-between font-mono text-[10px] tabular-nums">
                    <span className="truncate text-zinc-400">{formatFeatureName(key)}</span>
                    <span className={isNull ? 'text-zinc-600' : 'text-zinc-200'}>
                      {isNull ? 'N/A' : isLenDiff ? Number(val).toFixed(0) : Number(val).toFixed(2)}
                    </span>
                  </div>
                  <div className="h-1 w-full overflow-hidden rounded-sm bg-zinc-800">
                    <div
                      className={`h-full ${
                        isNull
                          ? 'bg-zinc-700'
                          : pct >= 80
                          ? 'bg-emerald-500'
                          : pct >= 45
                          ? 'bg-amber-500'
                          : 'bg-rose-500'
                      }`}
                      style={{ width: `${pct}%` }}
                    />
                  </div>
                </div>
              );
            })}
          </div>
        </div>
      </div>
    </div>
  );
}

export default function ResultsView({ jobId, hasDatasets, setView, onReset }) {
  const [analytics, setAnalytics] = useState(null);
  const [results, setResults] = useState([]);
  const [totalCount, setTotalCount] = useState(0);
  const [page, setPage] = useState(1);
  const [activeTab, setActiveTab] = useState('all'); // 'all', 'MATCH', 'REVIEW', 'NON_MATCH'
  const [reviewMode, setReviewMode] = useState('table'); // 'table' | 'focus'
  const [focusIdx, setFocusIdx] = useState(0);
  const [selectedPairId, setSelectedPairId] = useState(null);
  const [showHistogram, setShowHistogram] = useState(true);
  const [hoveredBin, setHoveredBin] = useState(null);
  const [searchQuery, setSearchQuery] = useState('');
  const [loading, setLoading] = useState(true);

  const loadData = useCallback(async () => {
    if (!jobId) return;
    setLoading(true);
    try {
      const decisionParam = activeTab === 'all' ? '' : `&decision=${activeTab}`;
      const [analyticsRes, resultsRes] = await Promise.all([
        fetch(`/api/jobs/${jobId}/analytics`),
        fetch(`/api/jobs/${jobId}/results?page=${page}&page_size=${PAGE_SIZE}${decisionParam}`),
      ]);

      if (analyticsRes.ok) {
        setAnalytics(await analyticsRes.json());
      }
      if (resultsRes.ok) {
        const headerTotal = Number(resultsRes.headers.get('X-Total-Count'));
        const rows = (await resultsRes.json()) || [];
        setResults(rows);
        setTotalCount(Number.isFinite(headerTotal) && headerTotal >= 0 ? headerTotal : rows.length);
        setSelectedPairId((prev) => (rows.some((r) => r.id === prev) ? prev : rows[0]?.id || null));
      }
    } catch (err) {
      console.error(err);
    } finally {
      setLoading(false);
    }
  }, [jobId, activeTab, page]);

  useEffect(() => {
    loadData();
  }, [loadData]);

  const filteredResults = useMemo(() => {
    if (!searchQuery.trim()) return results;
    const q = searchQuery.toLowerCase();
    return results.filter((r) => {
      const textA = Object.values(r.record_a_data || {}).join(' ').toLowerCase();
      const textB = Object.values(r.record_b_data || {}).join(' ').toLowerCase();
      return (
        String(r.record_a_id).toLowerCase().includes(q) ||
        String(r.record_b_id).toLowerCase().includes(q) ||
        textA.includes(q) ||
        textB.includes(q)
      );
    });
  }, [results, searchQuery]);

  const selectedPair = useMemo(
    () => filteredResults.find((r) => r.id === selectedPairId) || filteredResults[0] || null,
    [filteredResults, selectedPairId]
  );

  const handleTabChange = (tab) => {
    setActiveTab(tab);
    setPage(1);
    setFocusIdx(0);
    if (tab !== 'REVIEW') setReviewMode('table');
  };

  const handleExport = (type = 'all') => {
    window.location.href = `/api/jobs/${jobId}/export?type=${type}`;
  };

  const handleReviewAction = useCallback(
    async (pairId, label) => {
      try {
        const res = await fetch(`/api/jobs/${jobId}/reviews?pair_id=${pairId}`, {
          method: 'POST',
          headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({ label }),
        });
        if (res.ok) {
          await loadData();
        }
      } catch (err) {
        console.error(err);
      }
    },
    [jobId, loadData]
  );

  const activeFocusPair = filteredResults[focusIdx] || filteredResults[0];
  useEffect(() => {
    if (activeTab !== 'REVIEW' || reviewMode !== 'focus' || !activeFocusPair) return;

    const onKeyDown = (e) => {
      if (e.target.tagName === 'INPUT' || e.target.tagName === 'TEXTAREA') return;
      const key = e.key.toLowerCase();
      if (key === 'a') {
        e.preventDefault();
        handleReviewAction(activeFocusPair.id, 'MATCH');
      } else if (key === 'r') {
        e.preventDefault();
        handleReviewAction(activeFocusPair.id, 'NON_MATCH');
      } else if (key === 'n' || e.key === 'ArrowRight') {
        e.preventDefault();
        setFocusIdx((i) => (filteredResults.length ? (i + 1) % filteredResults.length : 0));
      } else if (e.key === 'ArrowLeft') {
        e.preventDefault();
        setFocusIdx((i) => (filteredResults.length ? (i - 1 + filteredResults.length) % filteredResults.length : 0));
      }
    };

    window.addEventListener('keydown', onKeyDown);
    return () => window.removeEventListener('keydown', onKeyDown);
  }, [activeTab, reviewMode, activeFocusPair, filteredResults.length, handleReviewAction]);

  const histogram = analytics?.confidence_histogram || [];
  const maxBinCount = Math.max(1, ...histogram.map((b) => b.count));
  const totalPages = Math.max(1, Math.ceil(totalCount / PAGE_SIZE));
  const totalResolved = Math.max(1, analytics?.total_candidates || 0);
  const matchShare = analytics ? ((analytics.auto_matches / totalResolved) * 100).toFixed(1) : '0.0';

  return (
    <div className="min-h-screen bg-[#09090B] text-zinc-100">
      <TopBar
        currentView="results"
        canMap={hasDatasets}
        hasJob={Boolean(jobId)}
        jobCompleted
        jobId={jobId}
        onNavigate={(target) => setView(target, target === 'results' ? { jobId } : {})}
        onReset={onReset}
      />

      <main className="mx-auto max-w-[1440px] px-4 py-5 sm:px-6">
        {/* Top Action & Export Strip */}
        <div className="mb-4 flex flex-wrap items-center justify-between gap-3">
          <div>
            <h1 className="text-lg font-semibold tracking-tight text-zinc-100">Resolution Results</h1>
            <p className="text-xs text-zinc-400">
              1-to-1 resolved candidate pairs · inspect attribute diffs, similarity vectors, and triage review items.
            </p>
          </div>
          <div className="flex flex-wrap items-center gap-2">
            <button
              type="button"
              onClick={() => setShowHistogram((v) => !v)}
              className="inline-flex items-center gap-1.5 rounded-md border border-zinc-800 bg-zinc-900 px-3 py-1.5 font-mono text-[11px] text-zinc-300 hover:bg-zinc-800"
            >
              <BarChart2 className="h-3.5 w-3.5 text-zinc-400" />
              Distribution
              {showHistogram ? <ChevronUp className="h-3 w-3" /> : <ChevronDown className="h-3 w-3" />}
            </button>
            <button
              type="button"
              onClick={() => handleExport('matches')}
              className="inline-flex items-center gap-1.5 rounded-md border border-zinc-700 bg-zinc-900 px-3 py-1.5 font-mono text-[11px] text-emerald-300 hover:bg-zinc-800"
            >
              <Download className="h-3 w-3" /> Matches CSV
            </button>
            <button
              type="button"
              onClick={() => handleExport('review')}
              className="inline-flex items-center gap-1.5 rounded-md border border-zinc-700 bg-zinc-900 px-3 py-1.5 font-mono text-[11px] text-amber-300 hover:bg-zinc-800"
            >
              <Download className="h-3 w-3" /> Review CSV
            </button>
            <button
              type="button"
              onClick={() => handleExport('all')}
              className="inline-flex items-center gap-1.5 rounded-md bg-zinc-100 px-3 py-1.5 font-mono text-[11px] font-semibold text-zinc-950 hover:bg-zinc-200"
            >
              <Download className="h-3 w-3" /> Export All
            </button>
          </div>
        </div>

        {/* Hairline KPI Strip */}
        <div className="mb-4 grid grid-cols-2 divide-y divide-zinc-800 rounded-lg border border-zinc-800 bg-[#111113] lg:grid-cols-5 lg:divide-x lg:divide-y-0">
          <div className="px-4 py-3">
            <div className="font-mono text-[10px] uppercase tracking-wider text-zinc-500">Resolved Pairs</div>
            <div className="mt-1 font-mono text-xl font-semibold text-zinc-100 tabular-nums">
              {analytics?.total_candidates?.toLocaleString() ?? '—'}
            </div>
          </div>
          <div className="px-4 py-3">
            <div className="font-mono text-[10px] uppercase tracking-wider text-zinc-500">Auto-Matched</div>
            <div className="mt-1 flex items-baseline gap-2 font-mono tabular-nums">
              <span className="text-xl font-semibold text-emerald-400">
                {analytics?.auto_matches?.toLocaleString() ?? '—'}
              </span>
              <span className="text-[11px] text-zinc-500">{matchShare}%</span>
            </div>
          </div>
          <div className="px-4 py-3">
            <div className="font-mono text-[10px] uppercase tracking-wider text-zinc-500">Review Queue</div>
            <div className="mt-1 flex items-baseline gap-2 font-mono tabular-nums">
              <span className="text-xl font-semibold text-amber-400">
                {analytics?.reviews_needed?.toLocaleString() ?? '—'}
              </span>
              {analytics?.reviewed_count > 0 && (
                <span className="text-[11px] text-zinc-500">{analytics.reviewed_count} triaged</span>
              )}
            </div>
          </div>
          <div className="px-4 py-3">
            <div className="font-mono text-[10px] uppercase tracking-wider text-zinc-500">Mean Confidence</div>
            <div className="mt-1 font-mono text-xl font-semibold text-zinc-100 tabular-nums">
              {analytics ? `${(analytics.mean_confidence * 100).toFixed(1)}%` : '—'}
            </div>
          </div>
          <div className="px-4 py-3">
            <div className="font-mono text-[10px] uppercase tracking-wider text-zinc-500">Runtime</div>
            <div className="mt-1 font-mono text-xl font-semibold text-zinc-100 tabular-nums">
              {analytics?.processing_time_s != null ? `${analytics.processing_time_s}s` : '—'}
            </div>
          </div>
        </div>

        {/* Compact Confidence Histogram */}
        {showHistogram && histogram.length > 0 && (
          <div className="mb-4 rounded-lg border border-zinc-800 bg-[#111113] px-4 py-3">
            <div className="mb-2 flex items-center justify-between font-mono text-[11px]">
              <span className="text-zinc-400">
                Probability Histogram · <span className="text-zinc-500">T_review 29% · T_match 80%</span>
              </span>
              <span className="text-zinc-300 tabular-nums">
                {hoveredBin ? `${hoveredBin.bin}: ${hoveredBin.count.toLocaleString()} pairs` : 'Hover bin to inspect'}
              </span>
            </div>
            <div className="grid h-16 grid-cols-10 items-end gap-1.5">
              {histogram.map((b) => {
                const heightPct = Math.max(6, Math.round((b.count / maxBinCount) * 100));
                const color =
                  b.min >= 0.8 ? 'bg-emerald-500' : b.min >= 0.3 ? 'bg-amber-500' : 'bg-rose-500';
                return (
                  <div
                    key={b.bin}
                    onMouseEnter={() => setHoveredBin(b)}
                    onMouseLeave={() => setHoveredBin(null)}
                    className="flex h-full cursor-pointer flex-col items-center justify-end gap-1"
                  >
                    <div
                      className={`w-full rounded-t-sm ${color} opacity-75 transition-opacity hover:opacity-100`}
                      style={{ height: `${heightPct}%` }}
                    />
                    <span className="font-mono text-[9px] text-zinc-500 tabular-nums">
                      {b.bin.replace('%', '')}
                    </span>
                  </div>
                );
              })}
            </div>
          </div>
        )}

        {/* Main Split-Pane Workbench */}
        <div className="overflow-hidden rounded-lg border border-zinc-800 bg-[#111113]">
          {/* Filter Bar */}
          <div className="flex flex-wrap items-center justify-between gap-3 border-b border-zinc-800 px-4">
            <div className="flex items-center gap-1">
              {[
                { id: 'all', label: 'All Pairs' },
                { id: 'MATCH', label: 'Matches' },
                { id: 'REVIEW', label: 'Review', badge: analytics?.reviews_needed },
                { id: 'NON_MATCH', label: 'Rejected' },
              ].map((t) => (
                <button
                  key={t.id}
                  type="button"
                  onClick={() => handleTabChange(t.id)}
                  className={`flex items-center gap-1.5 border-b-2 px-3 py-2.5 text-xs font-medium transition-colors ${
                    activeTab === t.id
                      ? 'border-zinc-100 text-zinc-100'
                      : 'border-transparent text-zinc-400 hover:text-zinc-200'
                  }`}
                >
                  {t.label}
                  {t.badge > 0 && (
                    <span className="rounded bg-amber-500/15 px-1.5 py-0.5 font-mono text-[10px] text-amber-400 tabular-nums">
                      {t.badge}
                    </span>
                  )}
                </button>
              ))}
            </div>

            <div className="flex flex-wrap items-center gap-2.5 py-2">
              {activeTab === 'REVIEW' && (
                <div className="inline-flex rounded border border-zinc-800 bg-[#09090B] p-0.5 font-mono text-[11px]">
                  <button
                    type="button"
                    onClick={() => setReviewMode('table')}
                    className={`inline-flex items-center gap-1 rounded px-2 py-0.5 ${
                      reviewMode === 'table' ? 'bg-zinc-800 text-zinc-100' : 'text-zinc-400'
                    }`}
                  >
                    <LayoutList className="h-3 w-3" /> Split
                  </button>
                  <button
                    type="button"
                    onClick={() => setReviewMode('focus')}
                    className={`inline-flex items-center gap-1 rounded px-2 py-0.5 ${
                      reviewMode === 'focus' ? 'bg-amber-500/20 text-amber-300' : 'text-zinc-400'
                    }`}
                  >
                    <Keyboard className="h-3 w-3" /> Triage
                  </button>
                </div>
              )}

              <div className="relative">
                <Search className="pointer-events-none absolute left-2.5 top-1/2 h-3.5 w-3.5 -translate-y-1/2 text-zinc-500" />
                <input
                  id="pair-search"
                  name="pair-search"
                  type="text"
                  value={searchQuery}
                  onChange={(e) => setSearchQuery(e.target.value)}
                  placeholder="Filter ID or field..."
                  className="w-48 rounded-md border border-zinc-800 bg-[#09090B] py-1 pl-8 pr-2.5 font-mono text-xs text-zinc-100 placeholder:text-zinc-600 focus:border-zinc-600 focus:outline-none"
                />
              </div>

              <div className="flex items-center gap-1.5 font-mono text-[11px] text-zinc-400 tabular-nums">
                <span>
                  {page}/{totalPages} ({totalCount})
                </span>
                <button
                  type="button"
                  disabled={page <= 1}
                  onClick={() => setPage((p) => Math.max(1, p - 1))}
                  className="rounded border border-zinc-800 p-1 hover:bg-zinc-800 disabled:opacity-30"
                >
                  <ChevronLeft className="h-3.5 w-3.5" />
                </button>
                <button
                  type="button"
                  disabled={page >= totalPages}
                  onClick={() => setPage((p) => Math.min(totalPages, p + 1))}
                  className="rounded border border-zinc-800 p-1 hover:bg-zinc-800 disabled:opacity-30"
                >
                  <ChevronRight className="h-3.5 w-3.5" />
                </button>
              </div>
            </div>
          </div>

          {loading ? (
            <div className="flex h-80 items-center justify-center font-mono text-xs text-zinc-500">
              Loading resolved pairs...
            </div>
          ) : filteredResults.length === 0 ? (
            <div className="flex h-80 items-center justify-center font-mono text-xs text-zinc-500">
              No records in this view.
            </div>
          ) : activeTab === 'REVIEW' && reviewMode === 'focus' && activeFocusPair ? (
            /* Linear-Style Triage Mode */
            <div className="p-5">
              <div className="mx-auto max-w-4xl">
                <div className="mb-3 flex flex-wrap items-center justify-between gap-2 rounded border border-zinc-800 bg-[#09090B] px-3.5 py-2 font-mono text-xs">
                  <span className="text-zinc-300 tabular-nums">
                    Item {Math.min(focusIdx + 1, filteredResults.length)} of {filteredResults.length}
                  </span>
                  <div className="flex items-center gap-3 text-[11px] text-zinc-400">
                    <span><kbd className="rounded border border-zinc-700 px-1 text-emerald-400">A</kbd> Match</span>
                    <span><kbd className="rounded border border-zinc-700 px-1 text-rose-400">R</kbd> Reject</span>
                    <span><kbd className="rounded border border-zinc-700 px-1 text-zinc-200">N / →</kbd> Skip</span>
                  </div>
                </div>

                <div className="overflow-hidden rounded border border-zinc-800">
                  <PairInspector pair={activeFocusPair} onReviewAction={handleReviewAction} />
                </div>

                <div className="mt-4 flex items-center justify-center gap-3">
                  <button
                    type="button"
                    onClick={() => handleReviewAction(activeFocusPair.id, 'NON_MATCH')}
                    className="inline-flex items-center gap-1.5 rounded-md border border-rose-500/40 bg-rose-500/10 px-4 py-2 font-mono text-xs text-rose-300 hover:bg-rose-500/20"
                  >
                    <X className="h-3.5 w-3.5" /> Reject (R)
                  </button>
                  <button
                    type="button"
                    onClick={() =>
                      setFocusIdx((i) => (filteredResults.length ? (i + 1) % filteredResults.length : 0))
                    }
                    className="rounded-md border border-zinc-700 bg-zinc-900 px-4 py-2 font-mono text-xs text-zinc-300 hover:bg-zinc-800"
                  >
                    Skip &rarr;
                  </button>
                  <button
                    type="button"
                    onClick={() => handleReviewAction(activeFocusPair.id, 'MATCH')}
                    className="inline-flex items-center gap-1.5 rounded-md border border-emerald-500/40 bg-emerald-500/15 px-4 py-2 font-mono text-xs text-emerald-300 hover:bg-emerald-500/25"
                  >
                    <Check className="h-3.5 w-3.5" /> Match (A)
                  </button>
                </div>
              </div>
            </div>
          ) : (
            /* Split-Pane Table + Docked Right Inspector */
            <div className="grid grid-cols-1 divide-y divide-zinc-800 lg:grid-cols-12 lg:divide-x lg:divide-y-0">
              <div className="max-h-[640px] overflow-auto lg:col-span-7">
                <table className="w-full border-collapse text-left text-xs">
                  <thead className="sticky top-0 z-10 bg-zinc-900/95 backdrop-blur-sm">
                    <tr className="border-b border-zinc-800 font-mono text-[10px] uppercase tracking-wider text-zinc-500">
                      <th className="px-3.5 py-2.5 font-medium">Primary (A)</th>
                      <th className="px-3.5 py-2.5 font-medium">Candidate (B)</th>
                      <th className="px-3.5 py-2.5 font-medium">Score</th>
                      <th className="px-3.5 py-2.5 font-medium">Decision</th>
                      <th className="px-3.5 py-2.5 text-right font-medium">Action</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-zinc-800/60">
                    {filteredResults.map((r) => {
                      const isSelected = selectedPair?.id === r.id;
                      return (
                        <tr
                          key={r.id}
                          onClick={() => setSelectedPairId(r.id)}
                          className={`cursor-pointer transition-colors ${
                            isSelected
                              ? 'bg-zinc-900/90 shadow-[inset_2px_0_0_0_#10b981]'
                              : 'hover:bg-zinc-900/40'
                          }`}
                        >
                          <td className="px-3.5 py-2.5">
                            <div className="font-mono text-[11px] text-zinc-200">{r.record_a_id}</div>
                            {r.record_a_data && (
                              <div className="max-w-[190px] truncate text-[11px] text-zinc-500">
                                {summarizeRecord(r.record_a_data)}
                              </div>
                            )}
                          </td>
                          <td className="px-3.5 py-2.5">
                            <div className="font-mono text-[11px] text-zinc-200">{r.record_b_id}</div>
                            {r.record_b_data && (
                              <div className="max-w-[190px] truncate text-[11px] text-zinc-500">
                                {summarizeRecord(r.record_b_data)}
                              </div>
                            )}
                          </td>
                          <td className="px-3.5 py-2.5 font-mono text-xs text-zinc-200 tabular-nums">
                            {(r.probability * 100).toFixed(1)}%
                          </td>
                          <td className="px-3.5 py-2.5">
                            <StatusBadge decision={r.decision} />
                          </td>
                          <td
                            className="px-3.5 py-2.5 text-right"
                            onClick={(e) => e.stopPropagation()}
                          >
                            {r.decision === 'REVIEW' ? (
                              <div className="inline-flex items-center gap-1">
                                <button
                                  type="button"
                                  title="Approve as Match"
                                  onClick={() => handleReviewAction(r.id, 'MATCH')}
                                  className="rounded border border-emerald-500/30 bg-emerald-500/10 p-1 text-emerald-400 hover:bg-emerald-500/20"
                                >
                                  <Check className="h-3 w-3" />
                                </button>
                                <button
                                  type="button"
                                  title="Reject as Non-Match"
                                  onClick={() => handleReviewAction(r.id, 'NON_MATCH')}
                                  className="rounded border border-rose-500/30 bg-rose-500/10 p-1 text-rose-400 hover:bg-rose-500/20"
                                >
                                  <X className="h-3 w-3" />
                                </button>
                              </div>
                            ) : (
                              <span className="font-mono text-[10px] text-zinc-600">inspect</span>
                            )}
                          </td>
                        </tr>
                      );
                    })}
                  </tbody>
                </table>
              </div>

              {/* Docked Right Inspector */}
              <div className="max-h-[640px] overflow-hidden bg-[#0c0c0e] lg:col-span-5">
                <PairInspector pair={selectedPair} onReviewAction={handleReviewAction} />
              </div>
            </div>
          )}
        </div>
      </main>
    </div>
  );
}
