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
    <div className="overflow-hidden rounded-lg border border-zinc-800 bg-[#111113]">
      {/* Window Header */}
      <div className="flex flex-wrap items-center justify-between gap-2 border-b border-zinc-800 bg-zinc-900/50 px-3 py-2">
        <div className="flex items-center gap-1">
          {TRACE_CASES.map((tc, i) => (
            <button
              key={tc.id}
              type="button"
              onClick={() => setIdx(i)}
              className={`rounded px-2.5 py-1 text-[11px] font-medium transition-colors ${
                i === idx
                  ? 'bg-zinc-800 text-zinc-100'
                  : 'text-zinc-400 hover:bg-zinc-900 hover:text-zinc-200'
              }`}
            >
              {tc.label}
            </button>
          ))}
        </div>
        <span
          className={`inline-flex items-center gap-1.5 rounded border px-2 py-0.5 font-mono text-[11px] tabular-nums ${
            isMatch
              ? 'border-emerald-500/30 bg-emerald-500/10 text-emerald-400'
              : 'border-rose-500/30 bg-rose-500/10 text-rose-400'
          }`}
        >
          <span className={`h-1.5 w-1.5 rounded-full ${isMatch ? 'bg-emerald-400' : 'bg-rose-400'}`} />
          {item.decision} · {item.prob}
        </span>
      </div>

      {/* Record Diff */}
      <div className="grid grid-cols-2 divide-x divide-zinc-800 border-b border-zinc-800 text-xs">
        <div className="p-3.5">
          <div className="mb-2 font-mono text-[10px] uppercase tracking-wider text-zinc-500">Record A</div>
          <dl className="space-y-1.5 font-mono text-[11px]">
            {Object.entries(item.a).map(([k, v]) => (
              <div key={k} className="flex justify-between gap-2">
                <dt className="text-zinc-500">{k}</dt>
                <dd className="truncate text-zinc-200">{v}</dd>
              </div>
            ))}
          </dl>
        </div>
        <div className="p-3.5">
          <div className="mb-2 font-mono text-[10px] uppercase tracking-wider text-zinc-500">Record B</div>
          <dl className="space-y-1.5 font-mono text-[11px]">
            {Object.entries(item.b).map(([k, v]) => (
              <div key={k} className="flex justify-between gap-2">
                <dt className="text-zinc-500">{k}</dt>
                <dd className={`truncate ${v === '—' ? 'text-zinc-600' : 'text-zinc-200'}`}>{v}</dd>
              </div>
            ))}
          </dl>
        </div>
      </div>

      {/* Normalized Key Trace */}
      <div className="border-b border-zinc-800 bg-[#0c0c0e] px-3.5 py-2.5 font-mono text-[11px]">
        <div className="truncate text-zinc-500">
          norm(A): <span className="text-zinc-300">{item.normA}</span>
        </div>
        <div className="mt-0.5 truncate text-zinc-500">
          norm(B): <span className="text-zinc-300">{item.normB}</span>
        </div>
      </div>

      {/* Feature Vector Slice */}
      <div className="grid grid-cols-2 gap-x-4 gap-y-2 p-3.5 font-mono text-[11px] tabular-nums">
        {item.features.map(([k, v]) => (
          <div key={k} className="flex items-center justify-between border-b border-zinc-800/60 pb-1">
            <span className="text-zinc-400">{k}</span>
            <span className="text-zinc-100">{v}</span>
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
      className={`rounded-lg border bg-[#111113] p-5 transition-colors ${
        dragging ? 'border-emerald-500/60 bg-zinc-900' : 'border-zinc-800'
      }`}
    >
      <div className="mb-3 flex items-center justify-between">
        <div>
          <div className="font-mono text-[11px] uppercase tracking-wider text-zinc-500">{sideLabel}</div>
          <h3 className="text-sm font-semibold text-zinc-100">{label}</h3>
        </div>
        {file && (
          <button
            type="button"
            onClick={onClear}
            className="rounded p-1 text-zinc-500 hover:bg-zinc-800 hover:text-zinc-200"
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
        className={`flex cursor-pointer items-center justify-between rounded-md border border-dashed px-4 py-5 transition-colors ${
          file
            ? 'border-emerald-500/40 bg-emerald-500/[0.04]'
            : 'border-zinc-700 bg-[#09090B] hover:border-zinc-500'
        }`}
      >
        {file ? (
          <div className="flex items-center gap-3 min-w-0">
            <FileSpreadsheet className="h-5 w-5 shrink-0 text-emerald-400" />
            <div className="min-w-0">
              <div className="truncate font-mono text-xs font-medium text-zinc-100">{file.name}</div>
              <div className="font-mono text-[11px] text-zinc-400 tabular-nums">
                {formatBytes(file.size)}
                {meta?.cols ? ` · ${meta.cols} columns` : ''}
              </div>
            </div>
          </div>
        ) : (
          <div className="flex items-center gap-3">
            <Upload className="h-4 w-4 text-zinc-400" />
            <div>
              <div className="text-xs font-medium text-zinc-200">Drop CSV file or click to browse</div>
              <div className="font-mono text-[11px] text-zinc-500">UTF-8 / Latin-1 · auto delimiter</div>
            </div>
          </div>
        )}
        <span className="shrink-0 rounded border border-zinc-700 bg-zinc-900 px-2.5 py-1 font-mono text-[11px] text-zinc-300">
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
      <div className="min-h-screen bg-[#09090B] text-zinc-100">
        <header className="sticky top-0 z-40 h-12 border-b border-zinc-800 bg-[#09090B]/95 backdrop-blur-sm">
          <div className="mx-auto flex h-full max-w-6xl items-center justify-between px-4 sm:px-6">
            <div className="flex items-center gap-2">
              <span className="flex h-6 w-6 items-center justify-center rounded border border-zinc-700 bg-zinc-900">
                <GitMerge className="h-3.5 w-3.5 text-emerald-400" />
              </span>
              <span className="text-sm font-semibold tracking-tight">MatchIQ</span>
            </div>

            <nav className="hidden items-center gap-6 text-xs text-zinc-400 sm:flex">
              <a href="#benchmarks" className="hover:text-zinc-100">Benchmarks</a>
              <a href="#pipeline" className="hover:text-zinc-100">Pipeline</a>
            </nav>

            <button
              type="button"
              onClick={() => setView('workspace')}
              className="inline-flex items-center gap-1.5 rounded-md bg-zinc-100 px-3 py-1.5 text-xs font-medium text-zinc-950 transition-colors hover:bg-zinc-200"
            >
              Open Workbench <ArrowRight className="h-3.5 w-3.5" />
            </button>
          </div>
        </header>

        <main>
          {/* Split Hero */}
          <section className="bg-hairline-grid border-b border-zinc-800">
            <div className="mx-auto grid max-w-6xl grid-cols-1 items-center gap-10 px-4 py-16 sm:px-6 lg:grid-cols-12 lg:py-20">
              <div className="lg:col-span-6">
                <div className="mb-4 inline-flex items-center gap-2 rounded border border-zinc-800 bg-zinc-900/90 px-2.5 py-1 font-mono text-[11px] text-zinc-400">
                  <span className="h-1.5 w-1.5 rounded-full bg-emerald-400" />
                  Record Linkage · LightGBM + Isotonic Calibration
                </div>
                <h1 className="text-3xl font-semibold tracking-[-0.03em] text-zinc-50 sm:text-5xl sm:leading-[1.08]">
                  Link messy datasets with calibrated confidence.
                </h1>
                <p className="mt-4 max-w-xl text-sm leading-relaxed text-zinc-400 sm:text-base">
                  Schema-agnostic entity resolution running entirely locally. Normalizes Indian and international formats, blocks candidate pairs, scores 28 similarity features, and routes borderline matches to a human review queue.
                </p>

                <div className="mt-7 flex flex-wrap items-center gap-3">
                  <button
                    type="button"
                    onClick={() => setView('workspace')}
                    className="inline-flex items-center gap-2 rounded-md bg-zinc-100 px-4 py-2.5 text-xs font-semibold text-zinc-950 transition-colors hover:bg-zinc-200"
                  >
                    Open Workbench <ArrowRight className="h-3.5 w-3.5" />
                  </button>
                  <button
                    type="button"
                    onClick={() => {
                      setView('workspace');
                      handleLoadDemo('quick_demo');
                    }}
                    className="inline-flex items-center gap-2 rounded-md border border-zinc-700 bg-zinc-900 px-4 py-2.5 text-xs font-medium text-zinc-200 transition-colors hover:border-zinc-500 hover:bg-zinc-800"
                  >
                    <Play className="h-3.5 w-3.5 text-emerald-400" /> Run Quick Demo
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
            <div className="grid grid-cols-2 divide-y divide-zinc-800 rounded-lg border border-zinc-800 bg-[#111113] lg:grid-cols-4 lg:divide-x lg:divide-y-0">
              <div className="p-5">
                <div className="font-mono text-[11px] uppercase tracking-wider text-zinc-500">Blocking Reduction</div>
                <div className="mt-1.5 font-mono text-2xl font-semibold text-zinc-100 tabular-nums">98.85%</div>
                <div className="mt-1 text-xs text-zinc-500">Febrl4 25M grid · 100% completeness</div>
              </div>
              <div className="p-5">
                <div className="font-mono text-[11px] uppercase tracking-wider text-zinc-500">5-Fold CV F1</div>
                <div className="mt-1.5 font-mono text-2xl font-semibold text-emerald-400 tabular-nums">0.9960</div>
                <div className="mt-1 text-xs text-zinc-500">LightGBM on Synthetic-India (E1)</div>
              </div>
              <div className="p-5">
                <div className="font-mono text-[11px] uppercase tracking-wider text-zinc-500">Hard-Mode F1</div>
                <div className="mt-1.5 font-mono text-2xl font-semibold text-zinc-100 tabular-nums">0.9823</div>
                <div className="mt-1 text-xs text-zinc-500">Phone/email dropped · 20% field dropout</div>
              </div>
              <div className="p-5">
                <div className="font-mono text-[11px] uppercase tracking-wider text-zinc-500">Brier Score</div>
                <div className="mt-1.5 font-mono text-2xl font-semibold text-zinc-100 tabular-nums">0.00021</div>
                <div className="mt-1 text-xs text-zinc-500">Isotonic calibration · T=0.29 / 0.80</div>
              </div>
            </div>

            {/* Benchmarks Table */}
            <div className="mt-8 overflow-hidden rounded-lg border border-zinc-800 bg-[#111113]">
              <div className="flex items-center justify-between border-b border-zinc-800 px-4 py-3">
                <h2 className="text-xs font-semibold uppercase tracking-wider text-zinc-300">
                  Measured Baseline vs. ML Comparison (E1 · 5-Fold Entity Split)
                </h2>
                <span className="font-mono text-[11px] text-zinc-500">experiments/results/e01_*.csv</span>
              </div>
              <div className="overflow-x-auto">
                <table className="w-full text-left text-xs">
                  <thead>
                    <tr className="border-b border-zinc-800 bg-zinc-900/50 font-mono text-[11px] text-zinc-400">
                      <th className="px-4 py-2.5 font-medium">Model</th>
                      <th className="px-4 py-2.5 font-medium">Synthetic-India F1</th>
                      <th className="px-4 py-2.5 font-medium">Hard-Mode F1</th>
                      <th className="px-4 py-2.5 font-medium">Febrl4 F1</th>
                      <th className="px-4 py-2.5 text-right font-medium">Inference</th>
                    </tr>
                  </thead>
                  <tbody className="divide-y divide-zinc-800/70 font-mono tabular-nums">
                    {BENCHMARK_ROWS.map((r) => (
                      <tr key={r.model} className={r.active ? 'bg-emerald-500/[0.06]' : 'hover:bg-zinc-900/40'}>
                        <td className={`px-4 py-2.5 font-sans text-xs font-medium ${r.active ? 'text-emerald-300' : 'text-zinc-200'}`}>
                          {r.model}
                        </td>
                        <td className="px-4 py-2.5 text-zinc-300">{r.india}</td>
                        <td className="px-4 py-2.5 text-zinc-300">{r.hard}</td>
                        <td className="px-4 py-2.5 text-zinc-300">{r.febrl}</td>
                        <td className="px-4 py-2.5 text-right text-zinc-400">{r.latency}</td>
                      </tr>
                    ))}
                  </tbody>
                </table>
              </div>
            </div>
          </section>

          {/* Pipeline Stages */}
          <section id="pipeline" className="mx-auto max-w-6xl px-4 pb-20 sm:px-6">
            <div className="grid grid-cols-1 divide-y divide-zinc-800 rounded-lg border border-zinc-800 bg-[#111113] md:grid-cols-4 md:divide-x md:divide-y-0">
              {[
                ['01 / Normalize', 'City alias tables, +91 phone parsing, address abbreviations, honorific removal, and ISO dates.'],
                ['02 / Block', 'Union of exact contact keys, Metaphone name-keys, and capped token blocking (max size 1,000).'],
                ['03 / Score', '28 schema-agnostic similarity features with native NaN + missingness flags via LightGBM.'],
                ['04 / Resolve', 'Greedy 1-to-1 conflict resolution, human triage queue, and side-by-side CSV export.'],
              ].map(([title, desc]) => (
                <div key={title} className="p-5">
                  <div className="font-mono text-xs font-semibold text-zinc-200">{title}</div>
                  <p className="mt-2 text-xs leading-relaxed text-zinc-400">{desc}</p>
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
      <div className="min-h-screen bg-[#09090B] text-zinc-100">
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
          <div className="mb-6 flex flex-col justify-between gap-2 border-b border-zinc-800 pb-5 sm:flex-row sm:items-end">
            <div>
              <h1 className="text-xl font-semibold tracking-tight text-zinc-100">Dataset Ingestion</h1>
              <p className="mt-1 text-xs text-zinc-400">
                Mount two CSV files to profile schemas and detect delimiters, or load a benchmark preset.
              </p>
            </div>
            <span className="font-mono text-[11px] text-zinc-500">CSV · UTF-8 / Latin-1</span>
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
            <div className="mt-4 rounded-md border border-rose-500/40 bg-rose-500/10 px-4 py-2.5 font-mono text-xs text-rose-300">
              {uploadError}
            </div>
          )}

          <div className="mt-5 flex items-center justify-between">
            <span className="font-mono text-xs text-zinc-500">
              {fileA && fileB ? 'Ready to upload and profile.' : 'Select both CSV files to continue.'}
            </span>
            <button
              type="button"
              disabled={!fileA || !fileB || uploading}
              onClick={handleUpload}
              className="inline-flex items-center gap-2 rounded-md bg-zinc-100 px-4 py-2 text-xs font-semibold text-zinc-950 transition-colors hover:bg-zinc-200 disabled:cursor-not-allowed disabled:opacity-40"
            >
              {uploading ? 'Uploading & Profiling...' : <>Continue to Schema Mapping <ArrowRight className="h-3.5 w-3.5" /></>}
            </button>
          </div>

          {/* Benchmark Presets Table */}
          <div className="mt-10 overflow-hidden rounded-lg border border-zinc-800 bg-[#111113]">
            <div className="flex items-center justify-between border-b border-zinc-800 px-4 py-2.5">
              <div className="flex items-center gap-2 text-xs font-medium text-zinc-300">
                <Database className="h-3.5 w-3.5 text-zinc-400" />
                Built-in Benchmark Presets
              </div>
              <span className="font-mono text-[11px] text-zinc-500">data/test_datasets/</span>
            </div>
            <table className="w-full text-left text-xs">
              <tbody className="divide-y divide-zinc-800/80">
                {DEMO_PRESETS.map((preset) => {
                  const busy = loadingPreset === preset.id;
                  return (
                    <tr key={preset.id} className="hover:bg-zinc-900/40">
                      <td className="px-4 py-3 font-mono text-xs font-medium text-zinc-200">{preset.name}</td>
                      <td className="px-4 py-3 font-mono text-[11px] text-zinc-400 tabular-nums">{preset.rows}</td>
                      <td className="hidden px-4 py-3 text-xs text-zinc-400 sm:table-cell">{preset.desc}</td>
                      <td className="px-4 py-3 text-right">
                        <button
                          type="button"
                          disabled={Boolean(loadingPreset)}
                          onClick={() => handleLoadDemo(preset.id)}
                          className="inline-flex items-center gap-1.5 rounded border border-zinc-700 bg-zinc-900 px-3 py-1 font-mono text-[11px] text-zinc-200 transition-colors hover:border-zinc-500 hover:bg-zinc-800 disabled:opacity-40"
                        >
                          {busy ? 'Loading...' : <><Check className="h-3 w-3 text-emerald-400" /> Load</>}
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
