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
      ? 'border-[var(--signal)]/50 bg-[var(--signal-soft)] text-[var(--signal-ink)]'
      : decision === 'REVIEW'
      ? 'border-[var(--uncertain)]/50 bg-[var(--uncertain-soft)] text-[var(--uncertain-ink)]'
      : 'border-[var(--noise)]/40 bg-[var(--noise-soft)] text-[var(--noise)]';
  const dot =
    decision === 'MATCH' ? 'bg-[var(--signal)]' : decision === 'REVIEW' ? 'bg-[var(--uncertain)]' : 'bg-[var(--noise)]';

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
      <div className="flex h-full min-h-[420px] items-center justify-center p-8 text-xs text-[var(--text-muted)]">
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
      <div className="flex flex-wrap items-center justify-between gap-2 border-b border-[var(--line)] bg-[var(--paper-muted)]/50 px-4 py-3">
        <div>
          <div className="flex items-center gap-2 font-mono text-xs text-[var(--text-primary)]">
            <span>{pair.record_a_id}</span>
            <span className="text-[var(--text-muted)]">↔</span>
            <span>{pair.record_b_id}</span>
          </div>
          <div className="mt-1 flex items-center gap-2 font-mono text-[11px] text-[var(--text-muted)] tabular-nums">
            <span>p = {(pair.probability * 100).toFixed(1)}%</span>
            <StatusBadge decision={pair.decision} />
          </div>
        </div>

        <div className="flex items-center gap-1.5">
          {pair.decision !== 'MATCH' && (
            <button
              type="button"
              onClick={() => onReviewAction(pair.id, 'MATCH')}
              className="inline-flex items-center gap-1 rounded border border-[var(--signal)]/40 bg-[var(--signal-soft)] px-2.5 py-1 font-mono text-[11px] font-medium text-[var(--signal-ink)] hover:bg-[var(--paper)]"
            >
              <Check className="h-3 w-3" /> Match
            </button>
          )}
          {pair.decision !== 'NON_MATCH' && (
            <button
              type="button"
              onClick={() => onReviewAction(pair.id, 'NON_MATCH')}
              className="inline-flex items-center gap-1 rounded border border-[var(--noise)]/30 bg-[var(--noise-soft)] px-2.5 py-1 font-mono text-[11px] font-medium text-[var(--noise)] hover:bg-[var(--paper)]"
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
          <div className="mb-2 flex items-center justify-between font-mono text-[10px] uppercase tracking-wider text-[var(--text-muted)]">
            <span>Attribute Diff</span>
            <span>green = exact · amber = variation</span>
          </div>
          {allCols.length === 0 ? (
            <div className="rounded border border-[var(--line)] bg-[var(--paper)] p-3 font-mono text-xs text-[var(--text-muted)]">
              Original CSV rows unavailable.
            </div>
          ) : (
            <div className="overflow-hidden rounded border border-[var(--line)] bg-[var(--paper)]">
              <table className="w-full text-left font-mono text-[11px]">
                <thead>
                  <tr className="border-b border-[var(--line)] bg-[var(--paper-muted)] text-[var(--text-secondary)]">
                    <th className="px-2.5 py-1.5 font-normal">Field</th>
                    <th className="px-2.5 py-1.5 font-normal">Primary (A)</th>
                    <th className="px-2.5 py-1.5 font-normal">Candidate (B)</th>
                  </tr>
                </thead>
                <tbody className="divide-y divide-[var(--line)]/60">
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
                          exact ? 'bg-emerald-50/75' : diff ? 'bg-[var(--uncertain-soft)]/70' : ''
                        }
                      >
                        <td className="px-2.5 py-1.5 text-[var(--text-secondary)]">{col}</td>
                        <td className="px-2.5 py-1.5 text-[var(--text-primary)]">
                          {valA ?? <span className="text-[var(--noise)]">NULL</span>}
                        </td>
                        <td
                          className={`px-2.5 py-1.5 font-medium ${
                            exact ? 'text-emerald-700' : diff ? 'text-[var(--uncertain-ink)]' : 'text-[var(--text-muted)]'
                          }`}
                        >
                          {valB ?? <span className="text-[var(--noise)]">NULL</span>}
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
            <span className="font-mono text-[10px] uppercase tracking-wider text-[var(--text-muted)]">
              Similarity Vector ({featureEntries.length})
            </span>
            {missingFields.length > 0 && (
              <span className="font-mono text-[10px] text-[var(--text-muted)]">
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
                <div key={key} className="rounded border border-[var(--line)] bg-[var(--paper)] px-2.5 py-1.5">
                  <div className="mb-1 flex justify-between font-mono text-[10px] tabular-nums">
                    <span className="truncate text-[var(--text-secondary)]">{formatFeatureName(key)}</span>
                    <span className={isNull ? 'text-[var(--noise)]' : 'text-[var(--text-primary)]'}>
                      {isNull ? 'N/A' : isLenDiff ? Number(val).toFixed(0) : Number(val).toFixed(2)}
                    </span>
                  </div>
                  <div className="h-1 w-full overflow-hidden rounded-sm bg-[var(--paper-muted)]">
                    <div
                      className={`h-full ${
                        isNull
                          ? 'bg-[var(--noise)]'
                          : pct >= 80
                          ? 'bg-[var(--signal)]'
                          : pct >= 45
                          ? 'bg-[var(--uncertain)]'
                          : 'bg-[var(--noise)]'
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
    <div className="min-h-screen bg-[var(--paper)] text-[var(--text-primary)]">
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
            <h1 className="font-display text-2xl font-semibold text-[var(--text-primary)]">Resolution Results</h1>
            <p className="text-xs text-[var(--text-secondary)]">
              1-to-1 resolved candidate pairs · inspect attribute diffs, similarity vectors, and triage review items.
            </p>
          </div>
          <div className="flex flex-wrap items-center gap-2">
            <button
              type="button"
              onClick={() => setShowHistogram((v) => !v)}
              className="inline-flex items-center gap-1.5 rounded-md border border-[var(--line)] bg-[var(--paper)] px-3 py-1.5 font-mono text-[11px] font-medium text-[var(--text-primary)] hover:bg-[var(--paper-muted)]"
            >
              <BarChart2 className="h-3.5 w-3.5 text-[var(--text-secondary)]" />
              Distribution
              {showHistogram ? <ChevronUp className="h-3 w-3" /> : <ChevronDown className="h-3 w-3" />}
            </button>
            <button
              type="button"
              onClick={() => handleExport('matches')}
              className="inline-flex items-center gap-1.5 rounded-md border border-[var(--signal)]/50 bg-[var(--signal-soft)] px-3 py-1.5 font-mono text-[11px] font-medium text-[var(--signal-ink)] hover:bg-[var(--paper-muted)]"
            >
              <Download className="h-3 w-3" /> Matches CSV
            </button>
            <button
              type="button"
              onClick={() => handleExport('review')}
              className="inline-flex items-center gap-1.5 rounded-md border border-[var(--uncertain)]/50 bg-[var(--uncertain-soft)] px-3 py-1.5 font-mono text-[11px] font-medium text-[var(--uncertain-ink)] hover:bg-[var(--paper-muted)]"
            >
              <Download className="h-3 w-3" /> Review CSV
            </button>
            <button
              type="button"
              onClick={() => handleExport('all')}
              className="inline-flex items-center gap-1.5 rounded-md bg-[var(--ink)] px-3 py-1.5 font-mono text-[11px] font-semibold text-[var(--paper)] hover:bg-[#1E293B]"
            >
              <Download className="h-3 w-3" /> Export All
            </button>
          </div>
        </div>

        {/* Hairline KPI Strip */}
        <div className="mb-4 grid grid-cols-2 divide-y divide-[var(--line)] rounded-lg border border-[var(--line)] bg-[var(--paper)] shadow-[var(--shadow-sm)] lg:grid-cols-5 lg:divide-x lg:divide-y-0">
          <div className="px-4 py-3">
            <div className="font-mono text-[10px] text-[var(--text-secondary)]">Resolved Pairs</div>
            <div className="mt-1 font-display text-2xl font-semibold text-[var(--text-primary)] tabular-nums">
              {analytics?.total_candidates?.toLocaleString() ?? '—'}
            </div>
          </div>
          <div className="px-4 py-3">
            <div className="font-mono text-[10px] text-[var(--text-secondary)]">Auto-Matched</div>
            <div className="mt-1 flex items-baseline gap-2 font-display tabular-nums">
              <span className="text-2xl font-semibold text-[var(--signal-ink)]">
                {analytics?.auto_matches?.toLocaleString() ?? '—'}
              </span>
              <span className="font-mono text-[11px] text-[var(--text-muted)]">{matchShare}%</span>
            </div>
          </div>
          <div className="px-4 py-3">
            <div className="font-mono text-[10px] text-[var(--text-secondary)]">Review Queue</div>
            <div className="mt-1 flex items-baseline gap-2 font-display tabular-nums">
              <span className="text-2xl font-semibold text-[var(--uncertain-ink)]">
                {analytics?.reviews_needed?.toLocaleString() ?? '—'}
              </span>
              {analytics?.reviewed_count > 0 && (
                <span className="font-mono text-[11px] text-[var(--text-muted)]">{analytics.reviewed_count} triaged</span>
              )}
            </div>
          </div>
          <div className="px-4 py-3">
            <div className="font-mono text-[10px] text-[var(--text-secondary)]">Mean Confidence</div>
            <div className="mt-1 font-display text-2xl font-semibold text-[var(--text-primary)] tabular-nums">
              {analytics ? `${(analytics.mean_confidence * 100).toFixed(1)}%` : '—'}
            </div>
          </div>
          <div className="px-4 py-3">
            <div className="font-mono text-[10px] text-[var(--text-secondary)]">Runtime</div>
            <div className="mt-1 font-display text-2xl font-semibold text-[var(--text-primary)] tabular-nums">
              {analytics?.processing_time_s != null ? `${analytics.processing_time_s}s` : '—'}
            </div>
          </div>
        </div>

        {/* Compact Confidence Histogram */}
        {showHistogram && histogram.length > 0 && (
          <div className="mb-4 rounded-lg border border-[var(--line)] bg-[var(--paper)] px-4 py-3 shadow-[var(--shadow-sm)]">
            <div className="mb-2 flex items-center justify-between font-mono text-[11px]">
              <span className="text-[var(--text-secondary)]">
                Probability Histogram · <span className="text-[var(--text-muted)]">T_review 29% · T_match 80%</span>
              </span>
              <span className="text-[var(--text-muted)] tabular-nums">
                {hoveredBin ? `${hoveredBin.bin}: ${hoveredBin.count.toLocaleString()} pairs` : 'Hover bin to inspect'}
              </span>
            </div>
            <div className="grid h-16 grid-cols-10 items-end gap-1.5">
              {histogram.map((b) => {
                const heightPct = Math.max(6, Math.round((b.count / maxBinCount) * 100));
                const color =
                  b.min >= 0.8 ? 'bg-[var(--signal)]' : b.min >= 0.3 ? 'bg-[var(--uncertain)]' : 'bg-[var(--noise)]';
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
                    <span className="font-mono text-[9px] text-[var(--text-muted)] tabular-nums">
                      {b.bin.replace('%', '')}
                    </span>
                  </div>
                );
              })}
            </div>
          </div>
        )}

        {/* Main Split-Pane Workbench */}
        <div className="overflow-hidden rounded-lg border border-[var(--line)] bg-[var(--paper)] shadow-[var(--shadow-sm)]">
          {/* Filter Bar */}
          <div className="flex flex-wrap items-center justify-between gap-3 border-b border-[var(--line)] bg-[var(--paper-muted)]/60 px-4">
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
                      ? 'border-[var(--ink)] text-[var(--ink)] font-semibold'
                      : 'border-transparent text-[var(--text-secondary)] hover:text-[var(--text-primary)]'
                  }`}
                >
                  {t.label}
                  {t.badge > 0 && (
                    <span className="rounded bg-[var(--uncertain-soft)] px-1.5 py-0.5 font-mono text-[10px] font-semibold text-[var(--uncertain-ink)] tabular-nums">
                      {t.badge}
                    </span>
                  )}
                </button>
              ))}
            </div>

            <div className="flex flex-wrap items-center gap-2.5 py-2">
              {activeTab === 'REVIEW' && (
                <div className="inline-flex rounded border border-[var(--line)] bg-[var(--paper)] p-0.5 font-mono text-[11px]">
                  <button
                    type="button"
                    onClick={() => setReviewMode('table')}
                    className={`inline-flex items-center gap-1 rounded px-2 py-0.5 ${
                      reviewMode === 'table' ? 'bg-[var(--ink)] text-[var(--paper)]' : 'text-[var(--text-secondary)]'
                    }`}
                  >
                    <LayoutList className="h-3 w-3" /> Split
                  </button>
                  <button
                    type="button"
                    onClick={() => setReviewMode('focus')}
                    className={`inline-flex items-center gap-1 rounded px-2 py-0.5 ${
                      reviewMode === 'focus' ? 'bg-[var(--uncertain-soft)] text-[var(--uncertain-ink)] font-semibold' : 'text-[var(--text-secondary)]'
                    }`}
                  >
                    <Keyboard className="h-3 w-3" /> Triage
                  </button>
                </div>
              )}

              <div className="relative">
                <Search className="pointer-events-none absolute left-2.5 top-1/2 h-3.5 w-3.5 -translate-y-1/2 text-[var(--text-muted)]" />
                <input
                  id="pair-search"
                  name="pair-search"
                  type="text"
                  value={searchQuery}
                  onChange={(e) => setSearchQuery(e.target.value)}
                  placeholder="Filter ID or field..."
                  className="w-48 rounded-md border border-[var(--line)] bg-[var(--paper)] py-1 pl-8 pr-2.5 font-mono text-xs text-[var(--text-primary)] placeholder:text-[var(--text-muted)] focus:border-[var(--signal)] focus:outline-none"
                />
              </div>

              <div className="flex items-center gap-1.5 font-mono text-[11px] text-[var(--text-muted)] tabular-nums">
                <span>
                  {page}/{totalPages} ({totalCount})
                </span>
                <button
                  type="button"
                  disabled={page <= 1}
                  onClick={() => setPage((p) => Math.max(1, p - 1))}
                  className="rounded border border-[var(--line)] p-1 hover:bg-[var(--paper-muted)] disabled:opacity-30"
                >
                  <ChevronLeft className="h-3.5 w-3.5" />
                </button>
                <button
                  type="button"
                  disabled={page >= totalPages}
                  onClick={() => setPage((p) => Math.min(totalPages, p + 1))}
                  className="rounded border border-[var(--line)] p-1 hover:bg-[var(--paper-muted)] disabled:opacity-30"
                >
                  <ChevronRight className="h-3.5 w-3.5" />
                </button>
              </div>
            </div>
          </div>

          {loading ? (
            <div className="flex h-80 items-center justify-center font-mono text-xs text-[var(--text-muted)]">
              Loading resolved pairs...
            </div>
          ) : filteredResults.length === 0 ? (
            <div className="flex h-80 items-center justify-center font-mono text-xs text-[var(--text-muted)]">
              No records in this view.
            </div>
          ) : activeTab === 'REVIEW' && reviewMode === 'focus' && activeFocusPair ? (
            /* Linear-Style Triage Mode */
            <div className="p-5">
              <div className="mx-auto max-w-4xl">
                <div className="mb-3 flex flex-wrap items-center justify-between gap-2 rounded border border-[var(--line)] bg-[var(--paper-muted)] px-3.5 py-2 font-mono text-xs">
                  <span className="text-[var(--text-muted)] tabular-nums">
                    Item {Math.min(focusIdx + 1, filteredResults.length)} of {filteredResults.length}
                  </span>
                  <div className="flex items-center gap-3 text-[11px] text-[var(--text-secondary)]">
                    <span><kbd className="rounded border border-[var(--line)] bg-[var(--paper)] px-1 font-semibold text-[var(--signal-ink)]">A</kbd> Match</span>
                    <span><kbd className="rounded border border-[var(--line)] bg-[var(--paper)] px-1 font-semibold text-[var(--uncertain-ink)]">R</kbd> Reject</span>
                    <span><kbd className="rounded border border-[var(--line)] bg-[var(--paper)] px-1 text-[var(--noise)]">N / →</kbd> Skip</span>
                  </div>
                </div>

                <div className="overflow-hidden rounded border border-[var(--line)] bg-[var(--paper)]">
                  <PairInspector pair={activeFocusPair} onReviewAction={handleReviewAction} />
                </div>

                <div className="mt-4 flex items-center justify-center gap-3">
                  <button
                    type="button"
                    onClick={() => handleReviewAction(activeFocusPair.id, 'NON_MATCH')}
                    className="inline-flex items-center gap-1.5 rounded-md border border-[var(--noise)]/40 bg-[var(--noise-soft)] px-4 py-2 font-mono text-xs font-medium text-[var(--noise)] hover:bg-[var(--paper-muted)]"
                  >
                    <X className="h-3.5 w-3.5" /> Reject (R)
                  </button>
                  <button
                    type="button"
                    onClick={() =>
                      setFocusIdx((i) => (filteredResults.length ? (i + 1) % filteredResults.length : 0))
                    }
                    className="rounded-md border border-[var(--line)] bg-[var(--paper)] px-4 py-2 font-mono text-xs text-[var(--text-primary)] hover:bg-[var(--paper-muted)]"
                  >
                    Skip &rarr;
                  </button>
                  <button
                    type="button"
                    onClick={() => handleReviewAction(activeFocusPair.id, 'MATCH')}
                    className="inline-flex items-center gap-1.5 rounded-md border border-[var(--signal)]/50 bg-[var(--signal-soft)] px-4 py-2 font-mono text-xs font-semibold text-[var(--signal-ink)] hover:bg-[var(--paper-muted)]"
                  >
                    <Check className="h-3.5 w-3.5" /> Match (A)
                  </button>
                </div>
              </div>
            </div>
          ) : (
            /* Split-Pane Table + Docked Right Inspector */
            <div className="grid grid-cols-1 divide-y divide-[var(--line)] lg:grid-cols-12 lg:divide-x lg:divide-y-0">
              <div className="max-h-[640px] overflow-auto lg:col-span-7">
                <table className="w-full border-collapse text-left text-xs">
                  <thead className="sticky top-0 z-10 bg-[var(--paper-muted)]/95 backdrop-blur-sm">
                    <tr className="border-b border-[var(--line)] font-mono text-[10px] uppercase tracking-wider text-[var(--text-secondary)]">
                      <th className="px-3.5 py-2.5 font-medium">Primary (A)</th>
                      <th className="px-3.5 py-2.5 font-medium">Candidate (B)</th>
                      <th className="px-3.5 py-2.5 font-medium">Score</th>
                      <th className="px-3.5 py-2.5 font-medium">Decision</th>
                      <th className="px-3.5 py-2.5 text-right font-medium">Action</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-[var(--line)]/60">
                    {filteredResults.map((r) => {
                      const isSelected = selectedPair?.id === r.id;
                      return (
                        <tr
                          key={r.id}
                          onClick={() => setSelectedPairId(r.id)}
                          className={`cursor-pointer transition-colors ${
                            isSelected
                              ? 'bg-[var(--signal-soft)]/55 shadow-[inset_3px_0_0_0_#C8962E]'
                              : 'hover:bg-[var(--paper-muted)]/60'
                          }`}
                        >
                          <td className="px-3.5 py-2.5">
                            <div className="font-mono text-[11px] font-medium text-[var(--text-primary)]">{r.record_a_id}</div>
                            {r.record_a_data && (
                              <div className="max-w-[190px] truncate text-[11px] text-[var(--text-secondary)]">
                                {summarizeRecord(r.record_a_data)}
                              </div>
                            )}
                          </td>
                          <td className="px-3.5 py-2.5">
                            <div className="font-mono text-[11px] font-medium text-[var(--text-primary)]">{r.record_b_id}</div>
                            {r.record_b_data && (
                              <div className="max-w-[190px] truncate text-[11px] text-[var(--text-secondary)]">
                                {summarizeRecord(r.record_b_data)}
                              </div>
                            )}
                          </td>
                          <td className="px-3.5 py-2.5 font-mono text-xs font-medium text-[var(--text-primary)] tabular-nums">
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
                                  className="rounded border border-[var(--signal)]/50 bg-[var(--signal-soft)] p-1 text-[var(--signal-ink)] hover:bg-[var(--paper)]"
                                >
                                  <Check className="h-3 w-3" />
                                </button>
                                <button
                                  type="button"
                                  title="Reject as Non-Match"
                                  onClick={() => handleReviewAction(r.id, 'NON_MATCH')}
                                  className="rounded border border-[var(--noise)]/40 bg-[var(--noise-soft)] p-1 text-[var(--noise)] hover:bg-[var(--paper)]"
                                >
                                  <X className="h-3 w-3" />
                                </button>
                              </div>
                            ) : (
                              <span className="font-mono text-[10px] text-[var(--text-muted)]">inspect</span>
                            )}
                          </td>
                        </tr>
                      );
                    })}
                  </tbody>
                </table>
              </div>

              {/* Docked Right Inspector */}
              <div className="max-h-[640px] overflow-hidden bg-[var(--paper-muted)]/30 lg:col-span-5">
                <PairInspector pair={selectedPair} onReviewAction={handleReviewAction} />
              </div>
            </div>
          )}
        </div>
      </main>
    </div>
  );
}
