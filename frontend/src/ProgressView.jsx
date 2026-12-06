import { useEffect, useState } from 'react';
import { Check, Circle, Loader2, XCircle } from 'lucide-react';
import TopBar from './components/TopBar';

const STAGES = [
  { id: 'initializing', label: 'Ingest & index datasets', threshold: 5 },
  { id: 'normalizing', label: 'Normalize canonical fields', threshold: 25 },
  { id: 'blocking', label: 'Generate blocked candidate pairs', threshold: 45 },
  { id: 'features', label: 'Compute 28 similarity features', threshold: 65 },
  { id: 'scoring', label: 'Run calibrated LightGBM scoring', threshold: 80 },
  { id: 'resolution', label: 'Resolve 1-to-1 entity conflicts', threshold: 90 },
];

export default function ProgressView({ jobId, canMap, setView, onReset }) {
  const [job, setJob] = useState(null);
  const [elapsed, setElapsed] = useState(0);

  useEffect(() => {
    const start = Date.now();
    const timer = setInterval(() => setElapsed((Date.now() - start) / 1000), 100);
    return () => clearInterval(timer);
  }, [jobId]);

  useEffect(() => {
    if (!jobId) return;

    let active = true;
    const poll = async () => {
      try {
        const res = await fetch(`/api/jobs/${jobId}`);
        if (!res.ok || !active) return;
        const data = await res.json();
        setJob(data);
        if (data.status === 'COMPLETED') {
          clearInterval(interval);
          setTimeout(() => {
            if (active) setView('results', { jobId });
          }, 400);
        } else if (data.status === 'FAILED') {
          clearInterval(interval);
        }
      } catch (err) {
        console.error(err);
      }
    };

    poll();
    const interval = setInterval(poll, 600);
    return () => {
      active = false;
      clearInterval(interval);
    };
  }, [jobId, setView]);

  const rawProgress = job?.progress || 0;
  const progress = rawProgress > 0 && rawProgress <= 1 ? rawProgress * 100 : rawProgress;

  return (
    <div className="min-h-screen bg-[var(--paper)] text-[var(--text-primary)]">
      <TopBar
        currentView="progress"
        canMap={canMap}
        hasJob={Boolean(jobId)}
        jobCompleted={job?.status === 'COMPLETED'}
        jobId={jobId}
        onNavigate={(target) => setView(target, target === 'results' ? { jobId } : {})}
        onReset={onReset}
      />

      <main className="mx-auto flex max-w-2xl flex-col px-4 py-16 sm:px-6">
        <div className="overflow-hidden rounded-lg border border-[var(--line)] bg-[var(--paper)] shadow-[var(--shadow-sm)]">
          <div className="flex items-center justify-between border-b border-[var(--line)] bg-[var(--paper-muted)] px-5 py-3.5">
            <div>
              <div className="font-semibold text-[var(--text-primary)]">
                Pipeline Execution
              </div>
              <div className="mt-0.5 font-mono text-xs text-[var(--text-secondary)]">{jobId}</div>
            </div>
            <div className="flex items-center gap-3 text-xs tabular-nums">
              <span className="font-mono text-[var(--text-secondary)]">{elapsed.toFixed(1)}s</span>
              <span
                className={`rounded border px-2 py-0.5 font-mono text-[11px] font-medium ${
                  job?.status === 'FAILED'
                    ? 'border-[var(--noise)] bg-[var(--noise-soft)] text-[var(--noise)]'
                    : job?.status === 'COMPLETED'
                    ? 'border-[var(--signal)] bg-[var(--signal-soft)] text-[var(--signal-ink)]'
                    : 'border-[var(--line)] bg-[var(--paper)] text-[var(--text-secondary)]'
                }`}
              >
                {job?.status || 'PENDING'}
              </span>
            </div>
          </div>

          {/* Crisp 2px Progress Bar */}
          <div className="h-1 w-full bg-[var(--paper-muted)]">
            <div
              className={`h-full transition-all duration-300 ${
                job?.status === 'FAILED' ? 'bg-[var(--noise)]' : 'bg-[var(--signal)]'
              }`}
              style={{ width: `${Math.min(100, progress)}%` }}
            />
          </div>

          {job?.status === 'FAILED' ? (
            <div className="p-5">
              <div className="flex items-center gap-2 text-sm font-medium text-[var(--noise)]">
                <XCircle className="h-4 w-4" /> Job Failed
              </div>
              <pre className="mt-3 max-h-48 overflow-auto rounded border border-[var(--line)] bg-[var(--paper-muted)] p-3 font-sans text-xs text-[var(--text-secondary)]">
                {job.error || 'Unknown error occurred.'}
              </pre>
              <button
                type="button"
                onClick={() => setView('workspace')}
                className="mt-4 rounded-md border border-[var(--line)] bg-[var(--paper-muted)] px-3 py-1.5 text-xs font-medium text-[var(--text-secondary)] hover:bg-[var(--paper)] hover:text-[var(--text-primary)]"
              >
                Return to Ingestion
              </button>
            </div>
          ) : (
            <div className="divide-y divide-[var(--line)]/70">
              {STAGES.map((stage) => {
                const done = progress > stage.threshold + 12 || job?.status === 'COMPLETED';
                const active = !done && progress >= stage.threshold;
                return (
                  <div key={stage.id} className="flex items-center justify-between px-5 py-3 text-xs">
                    <div className="flex items-center gap-3">
                      {done ? (
                        <Check className="h-3.5 w-3.5 text-[var(--signal)]" />
                      ) : active ? (
                        <Loader2 className="h-3.5 w-3.5 animate-spin text-[var(--noise)]" />
                      ) : (
                        <Circle className="h-3.5 w-3.5 text-[var(--noise)]" />
                      )}
                      <span className={done || active ? 'font-medium text-[var(--text-primary)]' : 'text-[var(--text-muted)]'}>
                        {stage.label}
                      </span>
                    </div>
                    <span className="font-mono text-[11px] text-[var(--text-muted)] tabular-nums">
                      {done ? 'done' : active ? 'running' : 'queued'}
                    </span>
                  </div>
                );
              })}
            </div>
          )}
        </div>
      </main>
    </div>
  );
}
