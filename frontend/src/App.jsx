import { useState } from 'react';
import {
  ArrowRight,
  Check,
  Database,
  FileSpreadsheet,
  GitMerge,
  Play,
  Upload,
  X,
} from 'lucide-react';
import MappingView from './MappingView';
import ProgressView from './ProgressView';
import ResultsView from './ResultsView';
import TopBar from './components/TopBar';

const TRACE_CASES = [
  {
    id: 'alias',
    label: 'Typo + Alias',
    decision: 'MATCH',
    prob: '0.994',
    a: { name: 'Rahul Kumar', phone: '9876543210', city: 'Bangalore', address: '12 MG Rd' },
    b: { name: 'R. Kumaar', phone: '+91 98765 43210', city: 'Bengaluru', address: '12 M.G. Road' },
    normA: 'rahul kumar · 9876543210 · bengaluru',
    normB: 'r kumaar · 9876543210 · bengaluru',
    features: [
      ['phone_exact', '1.00'],
      ['name_initial_comp', '1.00'],
      ['city_exact', '1.00'],
      ['address_token_set', '0.94'],
    ],
  },
  {
    id: 'hard',
    label: 'No Phone (Hard Mode)',
    decision: 'MATCH',
    prob: '0.968',
    a: { name: 'Priya Nair', phone: '—', city: 'Cochin', address: '45 Marine Drive' },
    b: { name: 'P. Nair', phone: '—', city: 'Kochi', address: '45 Marine Dr' },
    normA: 'priya nair · kochi · 45 marine drive',
    normB: 'p nair · kochi · 45 marine drive',
    features: [
      ['name_initial_comp', '1.00'],
      ['city_exact', '1.00'],
      ['address_house_num', '1.00'],
      ['phone_missing', '1'],
    ],
  },
  {
    id: 'hardneg',
    label: 'Hard Negative',
    decision: 'NON_MATCH',
    prob: '0.042',
    a: { name: 'Rahul Sharma', phone: '9811100011', city: 'Bengaluru', address: '18 Indiranagar' },
    b: { name: 'Rohit Sharma', phone: '—', city: 'Bengaluru', address: '18 Indiranagar' },
    normA: 'rahul sharma · 9811100011 · bengaluru',
    normB: 'rohit sharma · — · bengaluru',
    features: [
      ['name_jaro', '0.81'],
      ['name_exact', '0.00'],
      ['address_token_set', '1.00'],
      ['phone_missing', '1'],
    ],
  },
];

const BENCHMARK_ROWS = [
  { model: 'B1 · Fuzzy Name (>= 0.92)', india: '0.9180 ± 0.0215', hard: '0.9180 ± 0.0215', febrl: '0.7820 ± 0.0165', latency: '0.995s' },
  { model: 'B2 · Weighted Field Avg', india: '0.3377 ± 0.0094', hard: '0.1107 ± 0.0032', febrl: '0.0546 ± 0.0018', latency: '2.149s' },
  { model: 'Logistic Regression', india: '0.9742 ± 0.0084', hard: '0.9656 ± 0.0065', febrl: '0.9968 ± 0.0016', latency: '0.021s' },
  { model: 'Random Forest', india: '0.9971 ± 0.0048', hard: '0.9913 ± 0.0047', febrl: '0.9957 ± 0.0025', latency: '0.182s' },
  { model: 'XGBoost', india: '0.9978 ± 0.0039', hard: '0.9936 ± 0.0038', febrl: '0.9980 ± 0.0009', latency: '0.060s' },
  { model: 'LightGBM (Calibrated)', india: '0.9960 ± 0.0051', hard: '0.9935 ± 0.0046', febrl: '0.9977 ± 0.0014', latency: '0.101s', active: true },
];

const DEMO_PRESETS = [
  {
    id: 'quick_demo',
    name: '01_quick_demo_india',
    rows: '200 × 220',
    desc: 'Indian customer records with typos, aliases, and contact fields',
  },
  {
    id: 'hard_mode',
    name: '03_synthetic_india_hard_mode',
    rows: '500 × 550',
    desc: 'Phone and email stripped; tests name, address, and city linkage',
  },
  {
    id: 'febrl1',
    name: '05_febrl1_australia',
    rows: '500 × 500',
    desc: 'Classic Australian record linkage benchmark (multi-part addresses)',
  },
];

function TraceInspector() {
  const [idx, setIdx] = useState(0);
  const item = TRACE_CASES[idx];
  const isMatch = item.decision === 'MATCH';

  return (
    <div className="overflow-hidden rounded-lg border border-[var(--line)] bg-[var(--paper)] shadow-[var(--shadow-md)]">
      {/* Window Header */}
      <div className="flex flex-wrap items-center justify-between gap-2 border-b border-[var(--line)] bg-[var(--paper-muted)] px-3 py-2">
        <div className="flex items-center gap-1">
          {TRACE_CASES.map((tc, i) => (
            <button
              key={tc.id}
              type="button"
              onClick={() => setIdx(i)}
              className={`rounded px-2.5 py-1 text-[11px] font-medium transition-colors ${
                i === idx
                  ? 'bg-[var(--ink)] text-[var(--paper)]'
                  : 'text-[var(--text-secondary)] hover:bg-[var(--paper)] hover:text-[var(--text-primary)]'
              }`}
            >
              {tc.label}
            </button>
          ))}
        </div>
        <span
          className={`inline-flex items-center gap-1.5 rounded border px-2 py-0.5 font-mono text-[11px] font-medium tabular-nums ${
            isMatch
              ? 'border-[var(--signal)]/40 bg-[var(--signal-soft)] text-[var(--signal-ink)]'
              : 'border-[var(--noise)]/30 bg-[var(--noise-soft)] text-[var(--noise)]'
          }`}
        >
          <span className={`h-1.5 w-1.5 rounded-full ${isMatch ? 'bg-[var(--signal)]' : 'bg-[var(--noise)]'}`} />
          {item.decision} · {item.prob}
        </span>
      </div>

      {/* Record Diff */}
      <div className="grid grid-cols-2 divide-x divide-[var(--line)] border-b border-[var(--line)] text-xs">
        <div className="p-3.5">
          <div className="mb-2 font-mono text-[10px] uppercase tracking-wider text-[var(--text-muted)]">Record A</div>
          <dl className="space-y-1.5 font-mono text-[11px]">
            {Object.entries(item.a).map(([k, v]) => (
              <div key={k} className="flex justify-between gap-2">
                <dt className="text-[var(--text-muted)]">{k}</dt>
                <dd className="truncate font-medium text-[var(--text-primary)]">{v}</dd>
              </div>
            ))}
          </dl>
        </div>
        <div className="p-3.5">
          <div className="mb-2 font-mono text-[10px] uppercase tracking-wider text-[var(--text-muted)]">Record B</div>
          <dl className="space-y-1.5 font-mono text-[11px]">
            {Object.entries(item.b).map(([k, v]) => (
              <div key={k} className="flex justify-between gap-2">
                <dt className="text-[var(--text-muted)]">{k}</dt>
                <dd className={`${v === '—' ? 'text-[var(--text-muted)]' : 'font-medium text-[var(--text-primary)]'} truncate`}>{v}</dd>
              </div>
            ))}
          </dl>
        </div>
      </div>

      {/* Normalized Key Trace */}
      <div className="border-b border-[var(--line)] bg-[var(--paper-muted)] px-3.5 py-2.5 font-mono text-[11px]">
        <div className="truncate text-[var(--text-muted)]">
          norm(A): <span className="text-[var(--text-primary)]">{item.normA}</span>
        </div>
        <div className="mt-0.5 truncate text-[var(--text-muted)]">
          norm(B): <span className="text-[var(--text-primary)]">{item.normB}</span>
        </div>
      </div>

      {/* Feature Vector Slice */}
      <div className="grid grid-cols-2 gap-x-4 gap-y-2 p-3.5 font-mono text-[11px] tabular-nums">
        {item.features.map(([k, v]) => (
          <div key={k} className="flex items-center justify-between border-b border-[var(--line)]/70 pb-1">
            <span className="text-[var(--text-secondary)]">{k}</span>
            <span className="font-semibold text-[var(--text-primary)]">{v}</span>
          </div>
        ))}
      </div>
    </div>
  );
}

function formatBytes(bytes) {
  if (!bytes) return '0 B';
  if (bytes < 1024) return `${bytes} B`;
  if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} KB`;
  return `${(bytes / (1024 * 1024)).toFixed(2)} MB`;
}

function CsvUploadPanel({ id, label, sideLabel, file, meta, onFileSelected, onClear }) {
  const [dragging, setDragging] = useState(false);

  return (
    <div
      onDragOver={(e) => {
        e.preventDefault();
        setDragging(true);
      }}
      onDragLeave={() => setDragging(false)}
      onDrop={(e) => {
        e.preventDefault();
        setDragging(false);
        const f = e.dataTransfer?.files?.[0];
        if (f) onFileSelected(f);
      }}
      className={`rounded-lg border bg-[var(--paper)] p-5 shadow-[var(--shadow-sm)] transition-colors ${
        dragging ? 'border-[var(--signal)]' : 'border-[var(--line)]'
      }`}
    >
      <div className="mb-3 flex items-center justify-between">
        <div>
          <div className="font-sans text-xs font-medium text-[var(--text-secondary)] uppercase tracking-wider">{sideLabel}</div>
          <h3 className="text-sm font-semibold text-[var(--text-primary)]">{label}</h3>
        </div>
        {file && (
          <button
            type="button"
            onClick={onClear}
            className="rounded p-1 text-[var(--text-muted)] hover:bg-[var(--paper-muted)] hover:text-[var(--text-primary)]"
            title="Clear file"
          >
            <X className="h-3.5 w-3.5" />
          </button>
        )}
      </div>

      <input
        type="file"
        id={id}
        accept=".csv"
        className="hidden"
        onChange={(e) => e.target.files?.[0] && onFileSelected(e.target.files[0])}
      />

      <label
        htmlFor={id}
        className={`flex cursor-pointer items-center justify-between rounded-md border border-dashed border-[var(--line)] px-4 py-5 transition-colors ${
          file
            ? 'border-[var(--signal)] bg-[var(--signal-soft)]'
            : 'border-[var(--line)] bg-[var(--paper-muted)] hover:border-[var(--text-muted)]'
        }`}
      >
        {file ? (
          <div className="flex items-center gap-3 min-w-0">
            <FileSpreadsheet className="h-5 w-5 shrink-0 text-[var(--signal)]" />
            <div className="min-w-0">
              <div className="truncate font-sans text-xs font-medium text-[var(--text-primary)]">{file.name}</div>
              <div className="font-sans text-[11px] text-[var(--text-muted)] tabular-nums">
                {formatBytes(file.size)}
                {meta?.cols ? ` · ${meta.cols} columns` : ''}
              </div>
            </div>
          </div>
        ) : (
          <div className="flex items-center gap-3">
            <Upload className="h-4 w-4 text-[var(--text-muted)]" />
            <div>
              <div className="text-xs font-medium text-[var(--text-secondary)]">Drop CSV file or click to browse</div>
              <div className="font-sans text-[11px] text-[var(--text-muted)]">UTF-8 / Latin-1 · auto delimiter</div>
            </div>
          </div>
        )}
        <span className="shrink-0 rounded border border-[var(--line)] bg-[var(--paper)] px-2.5 py-1 font-sans text-xs font-medium text-[var(--text-primary)]">
          {file ? 'Replace' : 'Select'}
        </span>
      </label>
    </div>
  );
}

function App() {
  const [viewState, setViewState] = useState({ name: 'landing', params: {} });
  const [fileA, setFileA] = useState(null);
  const [fileB, setFileB] = useState(null);
  const [metaA, setMetaA] = useState(null);
  const [metaB, setMetaB] = useState(null);
  const [datasetA, setDatasetA] = useState(null);
  const [datasetB, setDatasetB] = useState(null);
  const [lastJobId, setLastJobId] = useState(null);
  const [jobCompleted, setJobCompleted] = useState(false);
  const [uploading, setUploading] = useState(false);
  const [loadingPreset, setLoadingPreset] = useState(null);
  const [uploadError, setUploadError] = useState(null);

  const setView = (name, params = {}) => {
    if (params.jobId) {
      setLastJobId(params.jobId);
      setJobCompleted(name === 'results');
    } else if (name === 'results') {
      setJobCompleted(true);
    }
    setViewState({ name, params });
  };

  const resetWorkspace = () => {
    setFileA(null);
    setFileB(null);
    setMetaA(null);
    setMetaB(null);
    setDatasetA(null);
    setDatasetB(null);
    setLastJobId(null);
    setJobCompleted(false);
    setUploadError(null);
    setView('workspace');
  };

  const sniffHeaders = (file, setter) => {
    const reader = new FileReader();
    reader.onload = (ev) => {
      const text = String(ev.target?.result || '');
      const firstLine = text.split(/\r?\n/)[0] || '';
      const cols = firstLine ? firstLine.split(/[,;\t|]/).length : 0;
      setter({ cols });
    };
    reader.readAsText(file.slice(0, 4096));
  };

  const handleUpload = async () => {
    if (!fileA || !fileB) return;
    setUploading(true);
    setUploadError(null);
    try {
      const uploadFile = async (file) => {
        const formData = new FormData();
        formData.append('file', file);
        const res = await fetch('/api/datasets', { method: 'POST', body: formData });
        if (!res.ok) {
          const errorData = await res.json().catch(() => ({}));
          throw new Error(errorData.detail || `Failed to upload ${file.name}`);
        }
        return await res.json();
      };

      const [resA, resB] = await Promise.all([uploadFile(fileA), uploadFile(fileB)]);
      setDatasetA(resA);
      setDatasetB(resB);
      setLastJobId(null);
      setJobCompleted(false);
      setView('mapping');
    } catch (err) {
      console.error(err);
      setUploadError(err.message);
    } finally {
      setUploading(false);
    }
  };

  const handleLoadDemo = async (presetId) => {
    setLoadingPreset(presetId);
    setUploadError(null);
    try {
      const res = await fetch(`/api/datasets/demo/${presetId}`, { method: 'POST' });
      if (!res.ok) {
        const err = await res.json().catch(() => ({}));
        throw new Error(err.detail || 'Failed to load demo dataset');
      }
      const data = await res.json();
      setDatasetA(data.dataset_a);
      setDatasetB(data.dataset_b);
      setLastJobId(null);
      setJobCompleted(false);
      setView('mapping');
    } catch (err) {
      console.error(err);
      setUploadError(err.message);
    } finally {
      setLoadingPreset(null);
    }
  };

  const view = viewState.name;

  if (view === 'landing') {
    return (
      <div className="min-h-screen bg-[var(--paper)] text-[var(--text-primary)]">
        <header className="sticky top-0 z-40 h-13 border-b border-[var(--line)] bg-[var(--paper)]/95 backdrop-blur-sm">
          <div className="mx-auto flex h-full max-w-6xl items-center justify-between px-4 sm:px-6">
            <div className="flex items-center gap-2">
              <span className="flex h-7 w-7 items-center justify-center rounded border border-[var(--line)] bg-[var(--paper-muted)]">
                <GitMerge className="h-3.5 w-3.5 text-[var(--signal)]" />
              </span>
              <span className="font-display text-base font-semibold tracking-tight text-[var(--ink)]">MatchIQ</span>
            </div>

            <nav className="hidden items-center gap-6 text-xs font-medium text-[var(--text-secondary)] sm:flex">
              <a href="#benchmarks" className="hover:text-[var(--ink)]">Benchmarks</a>
              <a href="#pipeline" className="hover:text-[var(--ink)]">Pipeline</a>
            </nav>

            <button
              type="button"
              onClick={() => setView('workspace')}
              className="inline-flex items-center gap-1.5 rounded-md bg-[var(--ink)] px-3.5 py-1.5 text-xs font-medium text-[var(--paper)] transition-colors hover:bg-[#1E293B]"
            >
              Open Workbench <ArrowRight className="h-3.5 w-3.5" />
            </button>
          </div>
        </header>

        <main>
          {/* Split Hero */}
          <section className="border-b border-[var(--line)] bg-[var(--paper-muted)]">
            <div className="mx-auto grid max-w-6xl grid-cols-1 items-center gap-10 px-4 py-14 sm:px-6 lg:grid-cols-12 lg:py-20">
              <div className="lg:col-span-6">
                <div className="mb-4 inline-flex items-center gap-2 rounded border border-[var(--line)] bg-[var(--paper)] px-2.5 py-1 font-sans text-xs font-medium text-[var(--text-secondary)]">
                  <span className="h-2 w-2 rounded-full bg-[var(--signal)]" />
                  Record Linkage · LightGBM + Isotonic Calibration
                </div>
                <h1 className="text-display font-semibold tracking-[-0.03em] text-[var(--ink)] sm:text-5xl sm:leading-[1.08]">
                  Link messy datasets with calibrated confidence.
                </h1>
                <p className="mt-4 max-w-xl text-sm leading-relaxed text-[var(--text-secondary)] sm:text-base">
                  Schema-agnostic entity resolution running entirely locally. Normalizes Indian and international formats, blocks candidate pairs, scores 28 similarity features, and routes borderline matches to a human review queue.
                </p>

                <div className="mt-7 flex flex-wrap items-center gap-3">
                  <button
                    type="button"
                    onClick={() => setView('workspace')}
                    className="inline-flex items-center gap-2 rounded-md bg-[var(--ink)] px-4 py-2.5 text-xs font-semibold text-[var(--paper)] shadow-[var(--shadow-sm)] transition-colors hover:bg-[#1E293B]"
                  >
                    Open Workbench <ArrowRight className="h-3.5 w-3.5" />
                  </button>
                  <button
                    type="button"
                    onClick={() => {
                      setView('workspace');
                      handleLoadDemo('quick_demo');
                    }}
                    className="inline-flex items-center gap-2 rounded-md border border-[var(--line)] bg-[var(--paper)] px-4 py-2.5 text-xs font-medium text-[var(--ink)] transition-colors hover:border-[var(--signal)] hover:bg-[var(--signal-soft)]"
                  >
                    <Play className="h-3.5 w-3.5 text-[var(--signal)]" /> Run Quick Demo
                  </button>
                </div>
              </div>

              <div className="lg:col-span-6">
                <TraceInspector />
              </div>
            </div>
          </section>

          {/* Metrics Strip */}
          <section id="benchmarks" className="mx-auto max-w-6xl px-4 py-14 sm:px-6">
            <div className="grid grid-cols-2 divide-y divide-[var(--line)] rounded-lg border border-[var(--line)] bg-[var(--paper)] shadow-[var(--shadow-sm)] lg:grid-cols-4 lg:divide-x lg:divide-y-0">
              <div className="p-5">
                <div className="font-sans text-xs font-medium text-[var(--text-secondary)]">Blocking Reduction</div>
                <div className="mt-1.5 font-display text-2xl font-semibold text-[var(--ink)] tabular-nums">98.85%</div>
                <div className="mt-1 text-xs text-[var(--text-muted)]">Febrl4 25M grid · 100% completeness</div>
              </div>
              <div className="p-5">
                <div className="font-sans text-xs font-medium text-[var(--text-secondary)]">5-Fold CV F1</div>
                <div className="mt-1.5 font-display text-2xl font-semibold text-[var(--signal-ink)] tabular-nums">0.9960</div>
                <div className="mt-1 text-xs text-[var(--text-muted)]">LightGBM on Synthetic-India (E1)</div>
              </div>
              <div className="p-5">
                <div className="font-sans text-xs font-medium text-[var(--text-secondary)]">Hard-Mode F1</div>
                <div className="mt-1.5 font-display text-2xl font-semibold text-[var(--ink)] tabular-nums">0.9823</div>
                <div className="mt-1 text-xs text-[var(--text-muted)]">Phone/email dropped · 20% field dropout</div>
              </div>
              <div className="p-5">
                <div className="font-sans text-xs font-medium text-[var(--text-secondary)]">Brier Score</div>
                <div className="mt-1.5 font-display text-2xl font-semibold text-[var(--ink)] tabular-nums">0.00021</div>
                <div className="mt-1 text-xs text-[var(--text-muted)]">Isotonic calibration · T=0.29 / 0.80</div>
              </div>
            </div>

            {/* Benchmarks Table */}
            <div className="mt-8 overflow-hidden rounded-lg border border-[var(--line)] bg-[var(--paper)] shadow-[var(--shadow-sm)]">
              <div className="flex items-center justify-between border-b border-[var(--line)] bg-[var(--paper-muted)] px-4 py-3">
                <h2 className="text-xs font-semibold text-[var(--text-primary)]">
                  Measured Baseline vs. ML Comparison (E1 · 5-Fold Entity Split)
                </h2>
                <span className="font-mono text-[11px] text-[var(--text-muted)]">experiments/results/e01_*.csv</span>
              </div>
              <div className="overflow-x-auto">
                <table className="w-full text-left text-xs">
                  <thead>
                    <tr className="border-b border-[var(--line)] bg-[var(--paper-muted)]/60 font-sans text-xs text-[var(--text-secondary)]">
                      <th className="px-4 py-2.5 font-medium">Model</th>
                      <th className="px-4 py-2.5 font-medium">Synthetic-India F1</th>
                      <th className="px-4 py-2.5 font-medium">Hard-Mode F1</th>
                      <th className="px-4 py-2.5 font-medium">Febrl4 F1</th>
                      <th className="px-4 py-2.5 text-right font-medium">Inference</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-[var(--line)]/70 font-sans tabular-nums">
                    {BENCHMARK_ROWS.map((r) => (
                      <tr key={r.model} className={r.active ? 'bg-[var(--signal-soft)]/70' : 'hover:bg-[var(--paper-muted)]/50'}>
                        <td className={`px-4 py-2.5 font-sans text-xs font-semibold ${r.active ? 'text-[var(--signal-ink)]' : 'text-[var(--text-primary)]'}`}>
                          {r.model}
                        </td>
                        <td className="px-4 py-2.5 font-mono text-[11px] text-[var(--text-primary)]">{r.india}</td>
                        <td className="px-4 py-2.5 font-mono text-[11px] text-[var(--text-primary)]">{r.hard}</td>
                        <td className="px-4 py-2.5 font-mono text-[11px] text-[var(--text-primary)]">{r.febrl}</td>
                        <td className="px-4 py-2.5 text-right font-mono text-[11px] text-[var(--text-secondary)]">{r.latency}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </div>
          </section>

          {/* Pipeline Stages */}
          <section id="pipeline" className="mx-auto max-w-6xl px-4 pb-20 sm:px-6">
            <div className="grid grid-cols-1 divide-y divide-[var(--line)] rounded-lg border border-[var(--line)] bg-[var(--paper)] shadow-[var(--shadow-sm)] md:grid-cols-4 md:divide-x md:divide-y-0">
              {[
                ['01 / Normalize', 'City alias tables, +91 phone parsing, address abbreviations, honorific removal, and ISO dates.'],
                ['02 / Block', 'Union of exact contact keys, Metaphone name-keys, and capped token blocking (max size 1,000).'],
                ['03 / Score', '28 schema-agnostic similarity features with native NaN + missingness flags via LightGBM.'],
                ['04 / Resolve', 'Greedy 1-to-1 conflict resolution, human triage queue, and side-by-side CSV export.'],
              ].map(([title, desc]) => (
                <div key={title} className="p-5">
                  <div className="font-mono text-xs font-semibold text-[var(--signal-ink)]">{title}</div>
                  <p className="mt-2 text-xs leading-relaxed text-[var(--text-secondary)]">{desc}</p>
                </div>
              ))}
            </div>
          </section>
        </main>
      </div>
    );
  }

  if (view === 'workspace') {
    return (
      <div className="min-h-screen bg-[var(--paper)] text-[var(--text-primary)]">
        <TopBar
          currentView="workspace"
          canMap={Boolean(datasetA && datasetB)}
          hasJob={Boolean(lastJobId)}
          jobCompleted={jobCompleted}
          jobId={lastJobId}
          onNavigate={(target) => setView(target, target === 'results' ? { jobId: lastJobId } : {})}
          onReset={resetWorkspace}
        />

        <main className="mx-auto max-w-5xl px-4 py-10 sm:px-6">
          <div className="mb-6 flex flex-col justify-between gap-2 border-b border-[var(--line)] pb-5 sm:flex-row sm:items-end">
            <div>
              <h1 className="text-xl font-semibold tracking-tight text-[var(--text-primary)]">Dataset Ingestion</h1>
              <p className="mt-1 text-xs text-[var(--text-secondary)]">
                Mount two CSV files to profile schemas and detect delimiters, or load a benchmark preset.
              </p>
            </div>
            <span className="font-mono text-[11px] text-[var(--text-muted)]">CSV · UTF-8 / Latin-1</span>
          </div>

          <div className="grid grid-cols-1 gap-4 md:grid-cols-2">
            <CsvUploadPanel
              id="file-a"
              sideLabel="Primary Source (A)"
              label="Authoritative / Master CSV"
              file={fileA}
              meta={metaA}
              onFileSelected={(f) => {
                setFileA(f);
                sniffHeaders(f, setMetaA);
              }}
              onClear={() => {
                setFileA(null);
                setMetaA(null);
              }}
            />
            <CsvUploadPanel
              id="file-b"
              sideLabel="Candidate Source (B)"
              label="Secondary / Noisy CSV"
              file={fileB}
              meta={metaB}
              onFileSelected={(f) => {
                setFileB(f);
                sniffHeaders(f, setMetaB);
              }}
              onClear={() => {
                setFileB(null);
                setMetaB(null);
              }}
            />
          </div>

          {uploadError && (
            <div className="mt-4 rounded-md border border-[var(--noise)] bg-[var(--noise-soft)] px-4 py-2.5 font-sans text-xs text-[var(--noise)]">
              {uploadError}
            </div>
          )}

          <div className="mt-5 flex items-center justify-between">
            <span className="font-mono text-xs text-[var(--text-secondary)]">
              {fileA && fileB ? 'Ready to upload and profile.' : 'Select both CSV files to continue.'}
            </span>
            <button
              type="button"
              disabled={!fileA || !fileB || uploading}
              onClick={handleUpload}
              className="inline-flex items-center gap-2 rounded-md bg-[var(--ink)] px-4 py-2 text-xs font-semibold text-[var(--paper)] transition-colors hover:bg-[#1E293B] disabled:cursor-not-allowed disabled:opacity-40"
            >
              {uploading ? 'Uploading & Profiling...' : <>Continue to Schema Mapping <ArrowRight className="h-3.5 w-3.5" /></>}
            </button>
          </div>

          {/* Benchmark Presets Table */}
          <div className="mt-10 overflow-hidden rounded-lg border border-[var(--line)] bg-[var(--paper)] shadow-[var(--shadow-sm)]">
            <div className="flex items-center justify-between border-b border-[var(--line)] bg-[var(--paper-muted)] px-4 py-2.5">
              <div className="flex items-center gap-2 text-xs font-semibold text-[var(--text-primary)]">
                <Database className="h-3.5 w-3.5 text-[var(--signal)]" />
                Built-in Benchmark Presets
              </div>
              <span className="font-mono text-[11px] text-[var(--text-muted)]">data/test_datasets/</span>
            </div>
            <table className="w-full text-left text-xs">
              <tbody className="divide-y divide-[var(--line)]/80">
                {DEMO_PRESETS.map((preset) => {
                  const busy = loadingPreset === preset.id;
                  return (
                    <tr key={preset.id} className="hover:bg-[var(--paper-muted)]/50">
                      <td className="px-4 py-3 font-mono text-xs font-medium text-[var(--text-primary)]">{preset.name}</td>
                      <td className="px-4 py-3 font-mono text-[11px] text-[var(--text-secondary)] tabular-nums">{preset.rows}</td>
                      <td className="hidden px-4 py-3 text-xs text-[var(--text-secondary)] sm:table-cell">{preset.desc}</td>
                      <td className="px-4 py-3 text-right">
                        <button
                          type="button"
                          disabled={Boolean(loadingPreset)}
                          onClick={() => handleLoadDemo(preset.id)}
                          className="inline-flex items-center gap-1.5 rounded border border-[var(--line)] bg-[var(--paper)] px-3 py-1 font-sans text-xs font-medium text-[var(--text-primary)] transition-colors hover:border-[var(--signal)] hover:bg-[var(--signal-soft)] disabled:opacity-40"
                        >
                          {busy ? 'Loading...' : <><Check className="h-3 w-3 text-[var(--signal)]" /> Load</>}
                        </button>
                      </td>
                    </tr>
                  );
                })}
              </tbody>
            </table>
          </div>
        </main>
      </div>
    );
  }

  if (view === 'mapping') {
    return (
      <MappingView
        datasetA={datasetA}
        datasetB={datasetB}
        lastJobId={lastJobId}
        jobCompleted={jobCompleted}
        setView={setView}
        onReset={resetWorkspace}
      />
    );
  }

  if (view === 'progress') {
    return (
      <ProgressView
        jobId={viewState.params.jobId}
        canMap={Boolean(datasetA && datasetB)}
        setView={setView}
        onReset={resetWorkspace}
      />
    );
  }

  if (view === 'results') {
    return (
      <ResultsView
        jobId={viewState.params.jobId}
        hasDatasets={Boolean(datasetA && datasetB)}
        setView={setView}
        onReset={resetWorkspace}
      />
    );
  }

  return null;
}

export default App;
