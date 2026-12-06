import { useCallback, useEffect, useState } from 'react';
import {
  ArrowRight,
  ChevronDown,
  ChevronUp,
  Eye,
  Trash2,
  Wand2,
} from 'lucide-react';
import TopBar from './components/TopBar';

const CANONICAL_FIELDS = [
  { id: 'name', label: 'name', hint: 'Full name or given + surname' },
  { id: 'phone', label: 'phone', hint: '10-digit / +91 mobile' },
  { id: 'email', label: 'email', hint: 'Normalized email' },
  { id: 'address', label: 'address', hint: 'Street lines & house number' },
  { id: 'city', label: 'city', hint: 'City / suburb (alias map)' },
  { id: 'state', label: 'state', hint: 'State / province' },
  { id: 'postcode', label: 'postcode', hint: '6-digit PIN / postal code' },
  { id: 'dob', label: 'dob', hint: 'Birth date (ISO)' },
  { id: 'company', label: 'company', hint: 'Organization name' },
];

function guessColumns(columns) {
  const guesses = { name: [], phone: [], email: [], address: [], city: [], state: [], postcode: [], dob: [], company: [] };
  columns.forEach((col) => {
    const c = col.toLowerCase().replace(/[^a-z0-9]/g, '');
    if (c.includes('name') && !c.includes('company')) guesses.name.push(col);
    else if (c.includes('phone') || c.includes('mobile') || c.includes('contact')) guesses.phone.push(col);
    else if (c.includes('email') || c.includes('mail')) guesses.email.push(col);
    else if (c.includes('address') || c.includes('street')) guesses.address.push(col);
    else if (c.includes('city') || c.includes('suburb') || c.includes('town')) guesses.city.push(col);
    else if (c.includes('state') || c.includes('province')) guesses.state.push(col);
    else if (c.includes('postcode') || c.includes('zip') || c.includes('pin')) guesses.postcode.push(col);
    else if (c.includes('dob') || c.includes('birth')) guesses.dob.push(col);
    else if (c.includes('company') || c.includes('org') || c.includes('business')) guesses.company.push(col);
  });
  return guesses;
}

function sampleConcat(sampleRow, selectedCols) {
  if (!sampleRow || !selectedCols?.length) return null;
  const parts = selectedCols
    .map((c) => sampleRow[c])
    .filter((v) => v !== null && v !== undefined && String(v).trim() !== '');
  return parts.length ? parts.join(' ') : null;
}

function DatasetSummaryCell({ label, dataset, preview }) {
  const [open, setOpen] = useState(false);
  const cols = Object.keys(dataset?.profile_data?.dtypes || {});
  const missingMap = dataset?.profile_data?.missing_pct || {};
  const avgMissing = cols.length
    ? Object.values(missingMap).reduce((a, b) => a + Number(b || 0), 0) / cols.length
    : 0;
  const rows = preview?.rows || dataset?.profile_data?.samples || [];
  const previewCols = preview?.columns || cols;

  return (
    <div className="p-4">
      <div className="flex items-center justify-between gap-3">
        <div className="min-w-0">
          <div className="flex items-center gap-2">
            <span className="font-sans text-xs font-medium text-[var(--text-muted)]">{label}</span>
            <span className="truncate font-sans text-xs font-medium text-[var(--text-primary)]">{dataset?.filename}</span>
          </div>
          <div className="mt-1 flex items-center gap-3 font-sans text-[11px] text-[var(--text-muted)] tabular-nums">
            <span>{dataset?.row_count?.toLocaleString() ?? 0} rows</span>
            <span className="text-[var(--text-muted)]">·</span>
            <span>{dataset?.profile_data?.cols ?? cols.length} cols</span>
            <span className="text-[var(--text-muted)]">·</span>
            <span>{(100 - avgMissing).toFixed(1)}% non-null</span>
          </div>
        </div>
        <button
          type="button"
          onClick={() => setOpen((v) => !v)}
          className="inline-flex shrink-0 items-center gap-1.5 rounded border border-[var(--line)] bg-[var(--paper)] px-2.5 py-1 font-sans text-[11px] font-medium text-[var(--text-secondary)] transition-colors hover:border-[var(--signal)] hover:text-[var(--text-primary)]"
        >
          <Eye className="h-3 w-3" /> Preview {open ? <ChevronUp className="h-3 w-3" /> : <ChevronDown className="h-3 w-3" />}
        </button>
      </div>

      {open && rows.length > 0 && (
        <div className="mt-3 overflow-x-auto rounded border border-[var(--line)] bg-[var(--paper-muted)]">
          <table className="w-full text-left font-sans text-[11px]">
            <thead>
              <tr className="border-b border-[var(--line)] bg-[var(--paper-muted)]/60 text-[var(--text-muted)]">
                {previewCols.map((c) => (
                  <th key={c} className="whitespace-nowrap px-2.5 py-1.5 font-normal">
                    {c}{' '}
                    {missingMap[c] > 0 && (
                      <span className="text-[var(--uncertain)]/80">({missingMap[c]}%)</span>
                    )}
                  </th>
                ))}
              </tr>
            </thead>
            <tbody className="divide-y divide-[var(--line)]/60">
              {rows.slice(0, 5).map((r, idx) => (
                <tr key={idx} className="text-[var(--text-primary)]">
                  {previewCols.map((c) => (
                    <td key={c} className="max-w-[140px] truncate whitespace-nowrap px-2.5 py-1">
                      {r[c] ?? <span className="text-[var(--noise)]">NULL</span>}
                    </td>
                  ))}
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      )}
    </div>
  );
}

export default function MappingView({ datasetA, datasetB, lastJobId, jobCompleted, setView, onReset }) {
  const [mapping, setMapping] = useState({});
  const [starting, setStarting] = useState(false);
  const [errorMsg, setErrorMsg] = useState(null);
  const [previewA, setPreviewA] = useState(null);
  const [previewB, setPreviewB] = useState(null);

  useEffect(() => {
    if (!datasetA?.id || !datasetB?.id) return;
    Promise.all([
      fetch(`/api/datasets/${datasetA.id}/preview?n=5`).then((r) => (r.ok ? r.json() : null)),
      fetch(`/api/datasets/${datasetB.id}/preview?n=5`).then((r) => (r.ok ? r.json() : null)),
    ])
      .then(([pA, pB]) => {
        if (pA) setPreviewA(pA);
        if (pB) setPreviewB(pB);
      })
      .catch((err) => console.error('Preview fetch error:', err));
  }, [datasetA?.id, datasetB?.id]);

  const runAutoMap = useCallback(() => {
    const colsA = Object.keys(datasetA?.profile_data?.dtypes || {});
    const colsB = Object.keys(datasetB?.profile_data?.dtypes || {});
    const gA = guessColumns(colsA);
    const gB = guessColumns(colsB);
    const next = {};
    CANONICAL_FIELDS.forEach((f) => {
      next[f.id] = { a: gA[f.id] || [], b: gB[f.id] || [] };
    });
    setMapping(next);
  }, [datasetA, datasetB]);

  useEffect(() => {
    runAutoMap();
  }, [runAutoMap]);

  const clearMapping = () => {
    const empty = {};
    CANONICAL_FIELDS.forEach((f) => {
      empty[f.id] = { a: [], b: [] };
    });
    setMapping(empty);
  };

  const toggleColumn = (fieldId, side, colName) => {
    setMapping((prev) => {
      const curr = prev[fieldId]?.[side] || [];
      const updated = curr.includes(colName) ? curr.filter((c) => c !== colName) : [...curr, colName];
      return {
        ...prev,
        [fieldId]: {
          ...prev[fieldId],
          [side]: updated,
        },
      };
    });
  };

  const handleStartJob = async () => {
    setStarting(true);
    setErrorMsg(null);
    const cleanMapping = {};
    Object.keys(mapping).forEach((key) => {
      const { a, b } = mapping[key];
      if (a.length > 0 || b.length > 0) {
        cleanMapping[key] = { a, b };
      }
    });

    try {
      const res = await fetch('/api/jobs', {
        method: 'POST',
        headers: { 'Content-Type': 'application/json' },
        body: JSON.stringify({
          dataset_a_id: datasetA.id,
          dataset_b_id: datasetB.id,
          mapping_config: cleanMapping,
          model_id: 'lgbm_calibrated_v2',
        }),
      });
      if (!res.ok) {
        const errorData = await res.json().catch(() => ({}));
        throw new Error(errorData.detail || 'Failed to start job');
      }
      const job = await res.json();
      setView('progress', { jobId: job.id });
    } catch (err) {
      console.error(err);
      setErrorMsg(err.message);
    } finally {
      setStarting(false);
    }
  };

  const colsA = Object.keys(datasetA?.profile_data?.dtypes || {});
  const colsB = Object.keys(datasetB?.profile_data?.dtypes || {});
  const sampleA = (previewA?.rows || datasetA?.profile_data?.samples || [])[0];
  const sampleB = (previewB?.rows || datasetB?.profile_data?.samples || [])[0];
  const linkedCount = CANONICAL_FIELDS.filter(
    (f) => (mapping[f.id]?.a?.length || 0) > 0 && (mapping[f.id]?.b?.length || 0) > 0
  ).length;

  return (
    <div className="min-h-screen bg-[var(--paper)] text-[var(--text-primary)]">
      <TopBar
        currentView="mapping"
        canMap
        hasJob={Boolean(lastJobId)}
        jobCompleted={jobCompleted}
        jobId={lastJobId}
        onNavigate={(target) => setView(target, target === 'results' ? { jobId: lastJobId } : {})}
        onReset={onReset}
      />

      <main className="mx-auto max-w-[1440px] px-4 py-6 sm:px-6">
        {/* Toolbar */}
        <div className="mb-4 flex flex-wrap items-center justify-between gap-3">
          <div>
            <h1 className="font-display text-2xl font-semibold text-[var(--text-primary)]">Schema Mapping</h1>
            <p className="text-xs text-[var(--text-secondary)]">
              Select raw columns per canonical field. Selecting multiple columns concatenates them in numbered order.
            </p>
          </div>
          <div className="flex flex-wrap items-center gap-2">
            <span className="rounded border border-[var(--line)] bg-[var(--paper-muted)] px-2.5 py-1 font-sans text-xs font-medium text-[var(--text-secondary)] tabular-nums">
              {linkedCount}/{CANONICAL_FIELDS.length} linked
            </span>
            <button
              type="button"
              onClick={runAutoMap}
              className="inline-flex items-center gap-1.5 rounded-md border border-[var(--line)] bg-[var(--paper)] px-3 py-1.5 text-xs font-medium text-[var(--text-primary)] hover:bg-[var(--paper-muted)]"
            >
              <Wand2 className="h-3.5 w-3.5 text-[var(--signal)]" /> Auto-map
            </button>
            <button
              type="button"
              onClick={clearMapping}
              className="inline-flex items-center gap-1.5 rounded-md border border-[var(--line)] bg-[var(--paper)] px-3 py-1.5 text-xs font-medium text-[var(--text-secondary)] hover:bg-[var(--paper-muted)] hover:text-[var(--text-primary)]"
            >
              <Trash2 className="h-3.5 w-3.5" /> Clear
            </button>
            <button
              type="button"
              disabled={starting || linkedCount === 0}
              onClick={handleStartJob}
              className="inline-flex items-center gap-1.5 rounded-md bg-[var(--ink)] px-4 py-1.5 text-xs font-semibold text-[var(--paper)] transition-colors hover:bg-[#1E293B] disabled:cursor-not-allowed disabled:opacity-40"
            >
              {starting ? 'Starting...' : <>Run Matching Job <ArrowRight className="h-3.5 w-3.5" /></>}
            </button>
          </div>
        </div>

        {/* Dataset Summary Split Bar */}
        <div className="mb-5 grid grid-cols-1 divide-y divide-[var(--line)] rounded-lg border border-[var(--line)] bg-[var(--paper)] shadow-[var(--shadow-sm)] lg:grid-cols-2 lg:divide-x lg:divide-y-0">
          <DatasetSummaryCell label="Primary (A)" dataset={datasetA} preview={previewA} />
          <DatasetSummaryCell label="Candidate (B)" dataset={datasetB} preview={previewB} />
        </div>

        {errorMsg && (
          <div className="mb-4 rounded-md border border-[var(--noise)] bg-[var(--noise-soft)] px-4 py-2.5 font-sans text-xs text-[var(--noise)]">
            {errorMsg}
          </div>
        )}

        {/* Dense Spreadsheet-Style Mapping Matrix */}
        <div className="overflow-hidden rounded-lg border border-[var(--line)] bg-[var(--paper)] shadow-[var(--shadow-sm)]">
          <div className="overflow-x-auto">
            <table className="w-full border-collapse text-left text-xs">
              <thead>
                <tr className="border-b border-[var(--line)] bg-[var(--paper-muted)] font-sans text-[var(--text-secondary)]">
                  <th className="w-48 px-4 py-2.5 font-medium">Canonical Field</th>
                  <th className="px-4 py-2.5 font-medium">Primary (A) Columns</th>
                  <th className="px-4 py-2.5 font-medium">Candidate (B) Columns</th>
                  <th className="w-64 px-4 py-2.5 font-medium">Row 1 Concat Preview</th>
                  <th className="w-28 px-4 py-2.5 text-right font-medium">State</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-[var(--line)]/80">
                {CANONICAL_FIELDS.map((field) => {
                  const selA = mapping[field.id]?.a || [];
                  const selB = mapping[field.id]?.b || [];
                  const linked = selA.length > 0 && selB.length > 0;
                  const single = (selA.length > 0) !== (selB.length > 0);
                  const liveA = sampleConcat(sampleA, selA);
                  const liveB = sampleConcat(sampleB, selB);

                  return (
                    <tr key={field.id} className="align-top hover:bg-[var(--paper-muted)]">
                      <td className="px-4 py-3">
                        <div className="font-mono text-xs font-semibold text-[var(--text-primary)]">{field.label}</div>
                        <div className="mt-0.5 text-[11px] text-[var(--text-muted)]">{field.hint}</div>
                      </td>

                      <td className="px-4 py-3">
                        <div className="flex flex-wrap gap-1">
                          {colsA.map((col) => {
                            const idx = selA.indexOf(col);
                            const active = idx !== -1;
                            return (
                              <button
                                key={col}
                                type="button"
                                onClick={() => toggleColumn(field.id, 'a', col)}
                                className={`inline-flex items-center gap-1 rounded border px-2 py-0.5 font-sans text-[11px] transition-colors ${
                                  active
                                    ? 'border-[var(--signal)] bg-[var(--signal-soft)] text-[var(--signal-ink)] font-medium'
                                    : 'border-[var(--line)] bg-[var(--paper)] text-[var(--text-secondary)] hover:border-[var(--signal)] hover:text-[var(--text-primary)]'
                                }`}
                              >
                                {active && selA.length > 1 && (
                                  <span className="rounded bg-[var(--signal-soft)] px-1 text-[9px] font-semibold text-[var(--signal)]">
                                    {idx + 1}
                                  </span>
                                )}
                                {col}
                              </button>
                            );
                          })}
                        </div>
                      </td>

                      <td className="px-4 py-3">
                        <div className="flex flex-wrap gap-1">
                          {colsB.map((col) => {
                            const idx = selB.indexOf(col);
                            const active = idx !== -1;
                            return (
                              <button
                                key={col}
                                type="button"
                                onClick={() => toggleColumn(field.id, 'b', col)}
                                className={`inline-flex items-center gap-1 rounded border px-2 py-0.5 font-sans text-[11px] transition-colors ${
                                  active
                                    ? 'border-[var(--uncertain)] bg-[var(--uncertain-soft)] text-[var(--uncertain-ink)] font-medium'
                                    : 'border-[var(--line)] bg-[var(--paper)] text-[var(--text-secondary)] hover:border-[var(--signal)] hover:text-[var(--text-primary)]'
                                }`}
                              >
                                {active && selB.length > 1 && (
                                  <span className="rounded bg-[var(--uncertain-soft)] px-1 text-[9px] font-semibold text-[var(--uncertain)]">
                                    {idx + 1}
                                  </span>
                                )}
                                {col}
                              </button>
                            );
                          })}
                        </div>
                      </td>

                      <td className="px-4 py-3 font-sans text-[11px]">
                        {liveA || liveB ? (
                          <div className="space-y-0.5">
                            <div className="truncate text-[var(--text-primary)]">
                              <span className="text-[var(--text-muted)]">A:</span> {liveA || '—'}
                            </div>
                            <div className="truncate text-[var(--text-primary)]">
                              <span className="text-[var(--text-muted)]">B:</span> {liveB || '—'}
                            </div>
                          </div>
                        ) : (
                          <span className="text-[var(--text-muted)]">—</span>
                        )}
                      </td>

                      <td className="px-4 py-3 text-right font-sans text-[11px] font-medium">
                        <span
                          className={`inline-flex items-center gap-1.5 ${
                            linked ? 'text-[var(--signal-ink)]' : single ? 'text-[var(--uncertain-ink)]' : 'text-[var(--text-muted)]'
                          }`}
                        >
                          <span
                            className={`h-1.5 w-1.5 rounded-full ${
                              linked ? 'bg-[var(--signal)]' : single ? 'bg-[var(--uncertain)]' : 'bg-[var(--noise)]'
                            }`}
                          />
                          {linked ? 'Linked' : single ? '1-sided' : 'Off'}
                        </span>
                      </td>
                    </tr>
                  );
                })}
              </tbody>
            </table>
          </div>
        </div>
      </main>
    </div>
  );
}
