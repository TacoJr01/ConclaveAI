/**
 * src/hooks/useLiveMonitor.ts
 *
 * Central state machine for the Live Monitor page.
 * Handles:
 *   - SAR text input + PDF upload
 *   - Streaming agent analysis
 *   - Building LogEntry list as agents complete
 *   - Building graph nodes/edges from entity extractor
 *   - Building DraftSarCard sections from arbiter output
 *   - Agent status tracking (idle → analyzing → done)
 */

import { useState, useCallback, useRef } from 'react';
import {
  streamAnalysis,
  extractEntities,
  uploadPdf,
  StreamEvent,
  AgentKey,
} from '@/lib/api';
import { LogEntry } from '@/components/dashboard/live-monitor/InvestigationLogCard';
import { GraphNode, GraphEdge } from '@/components/dashboard/live-monitor/TransactionGraph';
import { DraftSarCardProps } from '@/components/dashboard/live-monitor/DraftSarCard';

// ─── Agent metadata ────────────────────────────────────────────────────────────

const AGENT_META: Record<AgentKey, { role: LogEntry['role']; label: string }> = {
  'INV-1':  { role: 'Investigator', label: 'Financial Investigator' },
  'COMP-2': { role: 'Compliance',   label: 'Compliance Officer'     },
  'BEH-3':  { role: 'Behavioral',   label: 'Behavioral Analyst'     },
  'ADV-4':  { role: 'Advocate',     label: "Devil's Advocate"       },
  'ARB-5':  { role: 'Arbiter',      label: 'Risk Arbiter'           },
};

const AGENT_ORDER: AgentKey[] = ['INV-1', 'COMP-2', 'BEH-3', 'ADV-4', 'ARB-5'];

// ─── State types ───────────────────────────────────────────────────────────────

export type AgentStatus = 'idle' | 'analyzing' | 'done' | 'error';

export interface AgentState {
  id:       AgentKey;
  status:   AgentStatus;
  findings: string;
}

export interface LiveMonitorState {
  // Input
  sarText:      string;
  scenario:     string;
  isRunning:    boolean;
  uploadStatus: 'idle' | 'uploading' | 'done' | 'error';
  uploadError:  string | null;

  // Agent progress
  agents:       Record<AgentKey, AgentState>;
  activeAgent:  AgentKey | null;

  // Outputs fed to components
  logEntries:   LogEntry[];
  graphNodes:   GraphNode[];
  graphEdges:   GraphEdge[];
  draftProps:   DraftSarCardProps | null;
  overallConfidence: number;

  // Final verdict
  riskScore:        number | null;
  confidenceLevel:  number | null;
  suspicionLevel:   string | null;
  recommendation:   string | null;

  // Error
  error: string | null;
}

// ─── Initial state ─────────────────────────────────────────────────────────────

function makeInitialAgents(): Record<AgentKey, AgentState> {
  return Object.fromEntries(
    AGENT_ORDER.map(id => [id, { id, status: 'idle', findings: '' }])
  ) as Record<AgentKey, AgentState>;
}

function initialState(): LiveMonitorState {
  return {
    sarText:      '',
    scenario:     'structuring',
    isRunning:    false,
    uploadStatus: 'idle',
    uploadError:  null,
    agents:       makeInitialAgents(),
    activeAgent:  null,
    logEntries:   [],
    graphNodes:   [],
    graphEdges:   [],
    draftProps:   null,
    overallConfidence: 0,
    riskScore:        null,
    confidenceLevel:  null,
    suspicionLevel:   null,
    recommendation:   null,
    error:            null,
  };
}

// ─── Hook ──────────────────────────────────────────────────────────────────────

export function useLiveMonitor() {
  const [state, setState] = useState<LiveMonitorState>(initialState);
  const abortRef = useRef<(() => void) | null>(null);
  const logIdRef = useRef(0);

  // ── Helpers ──────────────────────────────────────────────────────────────────

  const addLog = useCallback((
    role: LogEntry['role'],
    message: string,
    confidence?: number,
  ) => {
    const entry: LogEntry = {
      id:         String(++logIdRef.current),
      role,
      timestamp:  new Date().toTimeString().slice(0, 8),
      message,
      confidence,
    };
    setState(s => ({ ...s, logEntries: [...s.logEntries, entry] }));
  }, []);

  const setAgentStatus = useCallback((id: AgentKey, status: AgentStatus, findings = '') => {
    setState(s => ({
      ...s,
      agents: {
        ...s.agents,
        [id]: { id, status, findings },
      },
    }));
  }, []);

  // ── PDF Upload ───────────────────────────────────────────────────────────────

  const handlePdfUpload = useCallback(async (file: File) => {
    setState(s => ({ ...s, uploadStatus: 'uploading', uploadError: null }));
    try {
      const result = await uploadPdf(file);
      setState(s => ({
        ...s,
        sarText:      result.text,
        uploadStatus: 'done',
      }));
      addLog('System', `PDF extracted: ${file.name} — ${result.word_count} words`);
    } catch (err) {
      setState(s => ({
        ...s,
        uploadStatus: 'error',
        uploadError:  (err as Error).message,
      }));
    }
  }, [addLog]);

  // ── SAR text setter ──────────────────────────────────────────────────────────

  const setSarText = useCallback((text: string) => {
    setState(s => ({ ...s, sarText: text }));
  }, []);

  const setScenario = useCallback((scenario: string) => {
    setState(s => ({ ...s, scenario }));
  }, []);

  // ── Stream event handler ─────────────────────────────────────────────────────

  const handleStreamEvent = useCallback((event: StreamEvent) => {
    switch (event.event) {
      case 'status':
        addLog('System', event.message);
        break;

      case 'agent_start': {
        const meta = AGENT_META[event.agent];
        setAgentStatus(event.agent, 'analyzing');
        setState(s => ({ ...s, activeAgent: event.agent }));
        addLog(meta?.role ?? 'System', `${meta?.label ?? event.agent}: ${event.message}`);
        break;
      }

      case 'agent_done': {
        const meta = AGENT_META[event.agent];
        setAgentStatus(event.agent, 'done', event.findings);
        // Derive a rough confidence from position in pipeline
        const idx = AGENT_ORDER.indexOf(event.agent);
        const confidence = 40 + idx * 12; // 40 → 88 across 5 agents
        addLog(
          meta?.role ?? 'System',
          truncateFindings(event.findings),
          confidence,
        );
        break;
      }

      case 'agent_error': {
        setAgentStatus(event.agent, 'error');
        addLog('System', `⚠ ${event.agent} error: ${event.error}`);
        break;
      }

      case 'complete': {
        // Build DraftSarCard sections from arbiter output
        const draft = buildDraft(event);

        setState(s => ({
          ...s,
          isRunning:        false,
          activeAgent:      null,
          draftProps:       draft,
          riskScore:        event.risk_score,
          confidenceLevel:  event.confidence_level,
          suspicionLevel:   event.suspicion_level,
          recommendation:   event.recommendation,
          overallConfidence: event.confidence_level ?? 0,
        }));

        addLog(
          'Arbiter',
          `Verdict: ${event.suspicion_level} — ${event.recommendation}`,
          event.confidence_level,
        );

        if (event.errors?.length) {
          event.errors.forEach(e => addLog('System', `Error: ${e}`));
        }
        break;
      }
    }
  }, [addLog, setAgentStatus]);

  // ── Run analysis ─────────────────────────────────────────────────────────────

  const runAnalysis = useCallback(async () => {
    if (!state.sarText.trim()) return;

    // Cancel any in-flight request
    abortRef.current?.();

    // Reset to clean run state
    setState(s => ({
      ...s,
      isRunning:   true,
      logEntries:  [],
      agents:      makeInitialAgents(),
      activeAgent: null,
      draftProps:  null,
      riskScore:   null,
      confidenceLevel: null,
      suspicionLevel:  null,
      recommendation:  null,
      error:           null,
    }));
    logIdRef.current = 0;

    addLog('System', 'Committee convened — analysis started');

    // Kick off entity extraction in parallel (for graph)
    extractEntities(state.sarText)
      .then(result => {
        // Map backend entity nodes/edges → TransactionGraph format
        const nodes: GraphNode[] = result.graph_data.nodes.map(n => ({
          id:    n.id,
          label: n.label,
          risk:  n.risk === 'high' ? 'high' : 'normal',
          type:  n.type === 'PERSON' || n.type === 'ORGANIZATION' ? 'entity' : 'account',
        }));
        const edges: GraphEdge[] = result.graph_data.edges.map(e => ({
          from:   e.source,
          to:     e.target,
          weight: e.risk === 'high' ? 0.9 : 0.4,
        }));
        setState(s => ({ ...s, graphNodes: nodes, graphEdges: edges }));
        addLog('System', `Entity graph: ${nodes.length} nodes, ${result.graph_data.stats.high_risk_nodes} high-risk`);
      })
      .catch(() => {
        // Entity extraction is non-blocking — ignore failures
      });

    // Start streaming agents
    const abort = streamAnalysis(
      state.sarText,
      state.scenario,
      handleStreamEvent,
      (err) => {
        setState(s => ({ ...s, isRunning: false, error: err.message }));
        addLog('System', `Stream error: ${err.message}`);
      },
    );
    abortRef.current = abort;
  }, [state.sarText, state.scenario, addLog, handleStreamEvent]);

  // ── Stop / reset ─────────────────────────────────────────────────────────────

  const stopAnalysis = useCallback(() => {
    abortRef.current?.();
    setState(s => ({ ...s, isRunning: false, activeAgent: null }));
  }, []);

  const reset = useCallback(() => {
    abortRef.current?.();
    setState(initialState());
    logIdRef.current = 0;
  }, []);

  return {
    state,
    setSarText,
    setScenario,
    handlePdfUpload,
    runAnalysis,
    stopAnalysis,
    reset,
  };
}

// ─── Helpers ──────────────────────────────────────────────────────────────────

/** Truncate raw agent findings for the log display */
function truncateFindings(text: string, maxLen = 180): string {
  if (!text) return 'Analysis complete.';
  const clean = text.replace(/\n+/g, ' ').trim();
  return clean.length > maxLen ? clean.slice(0, maxLen) + '…' : clean;
}

/** Build DraftSarCardProps sections from the complete stream event */
function buildDraft(event: Extract<StreamEvent, { event: 'complete' }>): DraftSarCardProps {
  const sarId = `SAR-${Math.floor(1000 + Math.random() * 9000)}`;

  return {
    draftId: sarId,
    status:  'draft',
    sections: [
      {
        title:   '1. Activity Description',
        content: extractSection(event.investigator_findings, 180) ||
                 'Multi-agent analysis detected suspicious activity patterns.',
      },
      {
        title:   '2. Compliance Assessment',
        content: extractSection(event.compliance_findings, 180) ||
                 'Regulatory compliance review completed.',
      },
      {
        title:   '3. Behavioral Analysis',
        content: extractSection(event.behavioral_findings, 180) ||
                 'Behavioral patterns assessed.',
      },
      {
        title:   '4. Counter Analysis',
        content: event.counter_explanation ||
                 extractSection(event.devil_advocate_findings, 140) ||
                 'Alternative explanations considered.',
      },
      {
        title:   '5. Risk Verdict',
        content: `Suspicion Level: ${event.suspicion_level} | Risk Score: ${event.risk_score}/100 | Confidence: ${event.confidence_level}% | Recommendation: ${event.recommendation}`,
      },
    ],
  };
}

/** Pull first meaningful paragraph from agent output */
function extractSection(text: string, maxLen: number): string {
  if (!text) return '';
  const lines = text.split('\n').filter(l => l.trim() && !l.startsWith('#') && !l.startsWith('='));
  const first = lines.find(l => l.length > 30) ?? '';
  return first.length > maxLen ? first.slice(0, maxLen) + '…' : first;
}