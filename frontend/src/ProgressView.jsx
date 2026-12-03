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
    <div className="min-h-screen bg-[#09090B] text-zinc-100">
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
        <div className="overflow-hidden rounded-lg border border-zinc-800 bg-[#111113]">
          <div className="flex items-center justify-between border-b border-zinc-800 px-5 py-3.5">
            <div>
              <div className="font-mono text-[11px] uppercase tracking-wider text-zinc-500">
                Pipeline Execution
              </div>
              <div className="mt-0.5 font-mono text-xs text-zinc-200">{jobId}</div>
            </div>
            <div className="flex items-center gap-3 font-mono text-xs tabular-nums">
              <span className="text-zinc-400">{elapsed.toFixed(1)}s</span>
              <span
                className={`rounded border px-2 py-0.5 text-[11px] ${
                  job?.status === 'FAILED'
                    ? 'border-rose-500/40 bg-rose-500/10 text-rose-400'
                    : job?.status === 'COMPLETED'
                    ? 'border-emerald-500/40 bg-emerald-500/10 text-emerald-400'
                    : 'border-zinc-700 bg-zinc-900 text-zinc-200'
                }`}
              >
                {job?.status || 'PENDING'}
              </span>
            </div>
          </div>

          {/* Crisp 2px Progress Bar */}
          <div className="h-0.5 w-full bg-zinc-800">
            <div
              className={`h-full transition-all duration-300 ${
                job?.status === 'FAILED' ? 'bg-rose-500' : 'bg-emerald-500'
              }`}
              style={{ width: `${Math.min(100, progress)}%` }}
            />
          </div>

          {job?.status === 'FAILED' ? (
            <div className="p-5">
              <div className="flex items-center gap-2 text-sm font-medium text-rose-400">
                <XCircle className="h-4 w-4" /> Job Failed
              </div>
              <pre className="mt-3 max-h-48 overflow-auto rounded border border-zinc-800 bg-[#09090B] p-3 font-mono text-[11px] text-rose-300">
                {job.error || 'Unknown error occurred.'}
              </pre>
              <button
                type="button"
                onClick={() => setView('workspace')}
                className="mt-4 rounded-md border border-zinc-700 bg-zinc-900 px-3 py-1.5 text-xs font-medium text-zinc-200 hover:bg-zinc-800"
              >
                Return to Ingestion
              </button>
            </div>
          ) : (
            <div className="divide-y divide-zinc-800/70">
              {STAGES.map((stage) => {
                const done = progress > stage.threshold + 12 || job?.status === 'COMPLETED';
                const active = !done && progress >= stage.threshold;
                return (
                  <div key={stage.id} className="flex items-center justify-between px-5 py-3 text-xs">
                    <div className="flex items-center gap-3">
                      {done ? (
                        <Check className="h-3.5 w-3.5 text-emerald-400" />
                      ) : active ? (
                        <Loader2 className="h-3.5 w-3.5 animate-spin text-zinc-200" />
                      ) : (
                        <Circle className="h-3.5 w-3.5 text-zinc-700" />
                      )}
                      <span className={done || active ? 'text-zinc-200' : 'text-zinc-500'}>
                        {stage.label}
                      </span>
                    </div>
                    <span className="font-mono text-[11px] text-zinc-500 tabular-nums">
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
