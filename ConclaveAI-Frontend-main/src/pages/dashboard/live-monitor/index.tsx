'use client';

/**
 * src/pages/dashboard/live-monitor/index.tsx
 * Fully wired — connects to FastAPI backend via useLiveMonitor hook.
 */

import React, { useCallback } from 'react';
import { useRouter } from 'next/navigation';
import DashboardLayout from '../layout';
import CaseContextBar from '@/components/dashboard/live-monitor/CaseContextBar';
import LiveMonitorWorkspace from '@/components/dashboard/live-monitor/LiveMonitorWorkspace';
import { useLiveMonitor } from '@/hooks/useLiveMonitor';
import { AgentKey } from '@/lib/api';

const AGENT_INFO: Record<AgentKey, { label: string; color: string }> = {
  'INV-1':  { label: 'Investigator', color: 'bg-cyan-500'   },
  'COMP-2': { label: 'Compliance',   color: 'bg-yellow-500' },
  'BEH-3':  { label: 'Behavioral',   color: 'bg-violet-500' },
  'ADV-4':  { label: 'Advocate',     color: 'bg-red-500'    },
  'ARB-5':  { label: 'Arbiter',      color: 'bg-green-500'  },
};

const SCENARIOS = [
  { value: 'structuring', label: '🏦 Structuring' },
  { value: 'layering',    label: '🔄 Layering'    },
  { value: 'insider',     label: '🕵️ Insider'      },
];

export default function LiveMonitorPage() {
  const router  = useRouter();
  const monitor = useLiveMonitor();
  const { state } = monitor;

  const handleBack = useCallback(() => router.push('/dashboard/case-files'), [router]);

  const handleFileChange = useCallback((e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0];
    if (file) monitor.handlePdfUpload(file);
  }, [monitor]);

  const draftProps = state.draftProps ?? {
    draftId:  'SAR-NEW',
    status:   'draft' as const,
    sections: [{
      title:   'Awaiting Analysis',
      content: 'Submit a SAR narrative to begin multi-agent analysis.',
    }],
  };

  return (
    <DashboardLayout contextLabel="Live Monitor" variant="default" showSearch={false} showNotifications={true}>
      <CaseContextBar
        caseId={state.logEntries.length > 0 ? 'LIVE' : '—'}
        caseLabel="Live Investigation"
        onBack={handleBack}
        onRunScenario={monitor.runAnalysis}
        showThemeSwitcher={true}
      />

      {/* Agent status strip */}
      <div className="mt-3 px-1 flex items-center gap-4 flex-wrap">
        <span className="text-xs text-muted-foreground font-medium">Agents:</span>
        {(Object.entries(AGENT_INFO) as [AgentKey, typeof AGENT_INFO[AgentKey]][]).map(([id, info]) => {
          const status = state.agents[id]?.status ?? 'idle';
          return (
            <div key={id} className="flex items-center gap-1.5 text-xs">
              <span className={[
                'w-2 h-2 rounded-full transition-all',
                status === 'done'      ? info.color : '',
                status === 'analyzing' ? `${info.color} animate-pulse` : '',
                status === 'idle'      ? 'bg-muted-foreground/30' : '',
                status === 'error'     ? 'bg-destructive' : '',
              ].join(' ')} />
              <span className={status !== 'idle' ? 'text-foreground' : 'text-muted-foreground'}>
                {info.label}
              </span>
            </div>
          );
        })}
        {state.isRunning && (
          <span className="text-xs text-primary animate-pulse ml-auto">
            ● {state.activeAgent ? AGENT_INFO[state.activeAgent]?.label : 'Starting'}…
          </span>
        )}
        {state.riskScore !== null && !state.isRunning && (
          <span className="text-xs text-muted-foreground ml-auto">
            Risk: <strong className="text-foreground">{state.riskScore}/100</strong>
            {' · '}<strong className="text-foreground">{state.suspicionLevel}</strong>
            {' · '}<strong className="text-foreground">{state.recommendation}</strong>
          </span>
        )}
        {state.error && (
          <span className="text-xs text-destructive ml-auto">⚠ {state.error}</span>
        )}
      </div>

      {/* SAR Input Panel */}
      <div className="mt-3 bg-card border border-border rounded-xl p-4 space-y-3">
        <div className="flex items-center justify-between">
          <h3 className="font-semibold text-sm">SAR Input</h3>
          <button onClick={monitor.reset} className="text-xs text-muted-foreground hover:text-foreground">Clear</button>
        </div>

        {/* PDF upload */}
        <label className="block cursor-pointer">
          <div className={[
            'flex items-center justify-center gap-2 px-3 py-2 rounded-lg border border-dashed text-xs transition-colors',
            state.uploadStatus === 'uploading' ? 'border-primary/50 text-primary' :
            state.uploadStatus === 'done'      ? 'border-green-500/50 text-green-600 dark:text-green-400' :
            state.uploadStatus === 'error'     ? 'border-destructive/50 text-destructive' :
            'border-border text-muted-foreground hover:border-primary/30 hover:text-foreground',
          ].join(' ')}>
            {state.uploadStatus === 'uploading' && '⏳ Extracting PDF…'}
            {state.uploadStatus === 'done'      && '✅ PDF loaded'}
            {state.uploadStatus === 'error'     && `❌ ${state.uploadError}`}
            {state.uploadStatus === 'idle'      && '📄 Upload SAR PDF (or paste below)'}
          </div>
          <input type="file" accept=".pdf,.txt" className="hidden" onChange={handleFileChange} disabled={state.isRunning} />
        </label>

        {/* Textarea */}
        <textarea
          value={state.sarText}
          onChange={e => monitor.setSarText(e.target.value)}
          placeholder="Paste SAR narrative here…"
          disabled={state.isRunning}
          rows={5}
          className="w-full rounded-lg border border-border bg-muted/30 px-3 py-2 text-sm text-foreground placeholder:text-muted-foreground resize-none outline-none focus:border-primary/50 transition-colors disabled:opacity-50"
        />

        {/* Scenario pills */}
        <div className="flex gap-2">
          {SCENARIOS.map(s => (
            <button key={s.value} onClick={() => monitor.setScenario(s.value)} disabled={state.isRunning}
              className={[
                'flex-1 px-2 py-1.5 rounded-lg border text-xs font-medium transition-colors',
                state.scenario === s.value ? 'border-primary bg-primary/10 text-primary' : 'border-border text-muted-foreground hover:border-primary/30',
                state.isRunning ? 'opacity-50 cursor-not-allowed' : '',
              ].join(' ')}>
              {s.label}
            </button>
          ))}
        </div>

        {/* Run / Stop */}
        {state.isRunning ? (
          <button onClick={monitor.stopAnalysis}
            className="w-full px-4 py-2 rounded-lg bg-destructive/10 border border-destructive/30 text-destructive text-sm font-medium hover:bg-destructive/20 transition-colors">
            ⏹ Stop Analysis
          </button>
        ) : (
          <button onClick={monitor.runAnalysis} disabled={!state.sarText.trim()}
            className="w-full px-4 py-2 rounded-lg bg-primary text-primary-foreground text-sm font-semibold hover:opacity-90 transition-all disabled:opacity-40 disabled:cursor-not-allowed">
            ▶ Run AI Committee Analysis
          </button>
        )}
      </div>

      {/* Main workspace */}
      <div className="mt-4">
        <LiveMonitorWorkspace
          nodes={state.graphNodes}
          edges={state.graphEdges}
          centerNodeId={state.graphNodes[0]?.id}
          logEntries={state.logEntries}
          draftProps={draftProps}
          overallConfidence={state.overallConfidence}
        />
      </div>
    </DashboardLayout>
  );
}