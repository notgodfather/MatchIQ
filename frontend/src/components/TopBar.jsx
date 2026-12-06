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
    <header className="sticky top-0 z-40 h-14 border-b border-line bg-paper/95 backdrop-blur-sm">
      <div className="mx-auto flex h-full max-w-[1440px] items-center justify-between px-4 sm:px-6">
        <div className="flex items-center gap-4">
          <button
            type="button"
            onClick={() => onNavigate('landing')}
            className="flex items-center gap-2 text-left text-[var(--ink)] transition-colors hover:text-[var(--text-primary)]"
          >
            <span className="flex h-7 w-7 items-center justify-center rounded-md border border-[var(--line)] bg-[var(--paper-muted)]">
              <GitMerge className="h-4 w-4 text-[var(--signal)]" />
            </span>
            <span className="text-sm font-semibold tracking-tight font-display">MatchIQ</span>
          </button>

          <span className="hidden text-muted sm:inline">/</span>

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
                  className={`flex items-center gap-1.5 rounded-md px-3 py-1.5 text-sm font-medium transition-colors ${
                    active
                      ? 'bg-signal-soft text-signal border border-signal/30'
                      : enabled
                      ? 'text-secondary hover:bg-paper-muted hover:text-primary'
                      : 'cursor-not-allowed text-muted'
                  }`}
                >
                  {step.label}
                </button>
              );
            })}
          </nav>
        </div>

        <div className="flex items-center gap-3">
          {jobId && (
            <span className="hidden rounded-md border border-[var(--line)] bg-[var(--paper-muted)] px-2.5 py-1 text-xs font-mono text-[var(--text-secondary)] md:inline">
              job:{jobId.slice(0, 8)}
            </span>
          )}
          <span className="hidden rounded-md border border-[var(--line)] bg-[var(--paper-muted)] px-2.5 py-1 text-xs font-mono text-[var(--text-muted)] lg:inline">
            lgbm_v2 · 0.29 / 0.80
          </span>
          {onReset && (
            <button
              type="button"
              onClick={onReset}
              className="btn btn-secondary btn-sm"
            >
              <RotateCcw className="h-3.5 w-3.5" />
              New Run
            </button>
          )}
        </div>
      </div>
    </header>
  );
}