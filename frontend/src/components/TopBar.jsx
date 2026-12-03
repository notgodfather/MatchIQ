import { GitMerge, RotateCcw } from 'lucide-react';

const STEPS = [
  { id: 'workspace', num: '1', label: 'Ingest' },
  { id: 'mapping', num: '2', label: 'Schema' },
  { id: 'progress', num: '3', label: 'Pipeline' },
  { id: 'results', num: '4', label: 'Results' },
];

export default function TopBar({
  currentView,
  canMap = false,
  hasJob = false,
  jobCompleted = false,
  jobId = null,
  onNavigate,
  onReset,
}) {
  const isEnabled = (stepId) => {
    if (stepId === 'workspace') return true;
    if (stepId === 'mapping') return canMap;
    if (stepId === 'progress') return hasJob && !jobCompleted;
    if (stepId === 'results') return hasJob && jobCompleted;
    return false;
  };

  return (
    <header className="sticky top-0 z-40 h-12 border-b border-zinc-800 bg-[#09090B]/95 backdrop-blur-sm">
      <div className="mx-auto flex h-full max-w-[1440px] items-center justify-between px-4 sm:px-6">
        <div className="flex items-center gap-4">
          <button
            type="button"
            onClick={() => onNavigate('landing')}
            className="flex items-center gap-2 text-left text-zinc-100 transition-colors hover:text-white"
          >
            <span className="flex h-6 w-6 items-center justify-center rounded border border-zinc-700 bg-zinc-900">
              <GitMerge className="h-3.5 w-3.5 text-emerald-400" />
            </span>
            <span className="text-sm font-semibold tracking-tight">MatchIQ</span>
          </button>

          <span className="hidden text-zinc-700 sm:inline">/</span>

          <nav aria-label="Pipeline Steps" className="hidden items-center gap-1 sm:flex">
            {STEPS.map((step) => {
              const active = step.id === currentView;
              const enabled = isEnabled(step.id);
              return (
                <button
                  key={step.id}
                  type="button"
                  disabled={!enabled}
                  onClick={() => enabled && onNavigate(step.id)}
                  className={`flex items-center gap-1.5 rounded-md px-2.5 py-1 text-xs font-medium transition-colors ${
                    active
                      ? 'bg-zinc-800 text-zinc-100'
                      : enabled
                      ? 'text-zinc-400 hover:bg-zinc-900 hover:text-zinc-200'
                      : 'cursor-not-allowed text-zinc-600'
                  }`}
                >
                  <span className="font-mono text-[10px] text-zinc-500">{step.num}.</span>
                  {step.label}
                </button>
              );
            })}
          </nav>
        </div>

        <div className="flex items-center gap-3">
          {jobId && (
            <span className="hidden rounded border border-zinc-800 bg-zinc-900/80 px-2 py-0.5 font-mono text-[11px] text-zinc-400 md:inline">
              job:{jobId.slice(0, 8)}
            </span>
          )}
          <span className="hidden rounded border border-zinc-800 bg-zinc-900/60 px-2 py-0.5 font-mono text-[11px] text-zinc-400 lg:inline">
            lgbm_v2 · 0.29 / 0.80
          </span>
          {onReset && (
            <button
              type="button"
              onClick={onReset}
              className="inline-flex items-center gap-1.5 rounded-md border border-zinc-800 bg-zinc-900 px-2.5 py-1 text-xs font-medium text-zinc-300 transition-colors hover:border-zinc-700 hover:bg-zinc-800 hover:text-white"
            >
              <RotateCcw className="h-3 w-3" />
              New Run
            </button>
          )}
        </div>
      </div>
    </header>
  );
}
