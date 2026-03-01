/**
 * src/lib/api.ts
 *
 * Typed API client for the ConclaveAI FastAPI backend.
 * All backend communication goes through here — no raw fetch calls in components.
 *
 * Backend base URL is read from NEXT_PUBLIC_API_URL env var.
 * Falls back to localhost:8000 for local dev.
 */

export const API_BASE =
  process.env.NEXT_PUBLIC_API_URL ?? 'http://localhost:8000';

// ─── Shared Types ─────────────────────────────────────────────────────────────

export type SuspicionLevel = 'MINIMAL' | 'LOW' | 'MODERATE' | 'HIGH' | 'CRITICAL';
export type Recommendation  = 'DISMISS' | 'MONITOR' | 'ESCALATE' | 'URGENT' | 'MANUAL REVIEW REQUIRED';
export type AgentKey        = 'INV-1' | 'COMP-2' | 'BEH-3' | 'ADV-4' | 'ARB-5';
export type Severity        = 'CRITICAL' | 'HIGH' | 'MEDIUM';
export type VerificationStatus = 'verified' | 'pending';

// ─── SSE Stream Event Types ────────────────────────────────────────────────────

export type StreamEvent =
  | { event: 'status';      message: string }
  | { event: 'agent_start'; agent: AgentKey; agent_key: string; message: string }
  | { event: 'agent_done';  agent: AgentKey; agent_key: string; findings: string; status: string }
  | { event: 'agent_error'; agent: AgentKey; error: string }
  | { event: 'complete';    investigator_findings: string; compliance_findings: string;
      behavioral_findings: string; devil_advocate_findings: string; final_summary: string;
      risk_score: number; confidence_level: number; suspicion_level: SuspicionLevel;
      recommendation: Recommendation; counter_explanation: string; errors: string[] };

// ─── API Response Types ────────────────────────────────────────────────────────

export interface HealthResponse {
  status: 'ok' | 'degraded';
  ollama: 'connected' | 'unreachable';
  models: string[];
}

export interface PdfUploadResponse {
  filename:   string;
  text:       string;
  char_count: number;
  word_count: number;
}

export interface EntityNode {
  id:    string;
  label: string;
  type:  'PERSON' | 'ORGANIZATION' | 'ACCOUNT' | 'JURISDICTION' | 'AMOUNT';
  color: string;
  risk:  'high' | 'medium' | 'low';
  size:  number;
}

export interface EntityEdge {
  id:           string;
  source:       string;
  target:       string;
  label:        string;
  color:        string;
  risk:         string;
  width:        number;
}

export interface EntityResponse {
  entities: {
    persons:       string[];
    organizations: string[];
    accounts:      string[];
    amounts:       string[];
    jurisdictions: string[];
    dates:         string[];
    relationships: Array<{
      source: string; source_type: string;
      target: string; target_type: string;
      relationship: string; risk: string;
    }>;
  };
  graph_data: {
    nodes: EntityNode[];
    edges: EntityEdge[];
    stats: { total_nodes: number; total_edges: number; high_risk_nodes: number; jurisdictions: number };
  };
}

export interface Case {
  id:          string;
  caseId:      string;
  title:       string;
  description: string;
  severity:    Severity;
  participants: number;
  lastUpdated: string;
  status:      'pending' | 'confirmed' | 'overridden' | 'escalated';
  risk_score?: number;
  recommendation?: Recommendation;
}

export interface AuditLogEntry {
  id:           string;
  timestamp:    string;
  actor:        string;
  actorType:    'system' | 'analyst' | 'admin';
  action:       string;
  target:       string;
  merkleHash:   string;
  verification: VerificationStatus;
}

export interface GovernanceMetric {
  iconType:    'bias' | 'fact' | 'regulatory' | 'stress';
  score:       number | string;
  label:       string;
  description: string;
  status:      'pass' | 'low' | 'high' | 'info';
}

export interface GovernanceEvent {
  type:        'bias' | 'fact' | 'regulatory' | 'stress';
  title:       string;
  caseId?:     string;
  description: string;
  timestamp:   string;
  severity:    'high' | 'medium' | 'low' | 'info';
}

export interface GovernanceResponse {
  metrics: GovernanceMetric[];
  events:  GovernanceEvent[];
}

// ─── API Functions ─────────────────────────────────────────────────────────────

/** Check if the backend + Ollama are reachable */
export async function checkHealth(): Promise<HealthResponse> {
  const res = await fetch(`${API_BASE}/api/health`);
  return res.json();
}

/** Upload a PDF and get extracted text back */
export async function uploadPdf(file: File): Promise<PdfUploadResponse> {
  const form = new FormData();
  form.append('file', file);
  const res = await fetch(`${API_BASE}/api/upload-pdf`, { method: 'POST', body: form });
  if (!res.ok) {
    const err = await res.json();
    throw new Error(err.detail ?? 'PDF upload failed');
  }
  return res.json();
}

/** Extract entities + build graph data from SAR text */
export async function extractEntities(sarText: string): Promise<EntityResponse> {
  const res = await fetch(`${API_BASE}/api/extract-entities`, {
    method:  'POST',
    headers: { 'Content-Type': 'application/json' },
    body:    JSON.stringify({ sar_text: sarText }),
  });
  if (!res.ok) throw new Error('Entity extraction failed');
  return res.json();
}

/**
 * Stream multi-agent SAR analysis.
 * Calls onEvent for each SSE event received.
 * Returns a function to abort the stream.
 */
export function streamAnalysis(
  sarText:   string,
  scenario:  string,
  onEvent:   (event: StreamEvent) => void,
  onError?:  (err: Error) => void,
): () => void {
  const controller = new AbortController();

  (async () => {
    try {
      const res = await fetch(`${API_BASE}/api/analyze`, {
        method:  'POST',
        headers: { 'Content-Type': 'application/json' },
        body:    JSON.stringify({ sar_text: sarText, scenario }),
        signal:  controller.signal,
      });

      if (!res.ok) throw new Error(`Backend error: ${res.status}`);
      if (!res.body) throw new Error('No response body');

      const reader  = res.body.getReader();
      const decoder = new TextDecoder();
      let   buffer  = '';

      while (true) {
        const { value, done } = await reader.read();
        if (done) break;

        buffer += decoder.decode(value, { stream: true });
        const lines = buffer.split('\n');
        buffer = lines.pop() ?? '';

        for (const line of lines) {
          if (!line.startsWith('data: ')) continue;
          try {
            const parsed = JSON.parse(line.slice(6)) as StreamEvent;
            onEvent(parsed);
          } catch {
            // skip malformed lines
          }
        }
      }
    } catch (err) {
      if ((err as Error).name !== 'AbortError') {
        onError?.(err as Error);
      }
    }
  })();

  return () => controller.abort();
}

/** Fetch all cases for the Case Files page */
export async function fetchCases(): Promise<Case[]> {
  const res = await fetch(`${API_BASE}/api/cases`);
  if (!res.ok) throw new Error('Failed to fetch cases');
  return res.json();
}

/** Fetch audit log entries */
export async function fetchAuditLog(): Promise<AuditLogEntry[]> {
  const res = await fetch(`${API_BASE}/api/audit-log`);
  if (!res.ok) throw new Error('Failed to fetch audit log');
  return res.json();
}

/** Fetch governance metrics + events for the Oversight page */
export async function fetchGovernance(): Promise<GovernanceResponse> {
  const res = await fetch(`${API_BASE}/api/governance`);
  if (!res.ok) throw new Error('Failed to fetch governance data');
  return res.json();
}

/** Save a completed case to the backend */
export async function saveCase(caseData: Omit<Case, 'id'>): Promise<Case> {
  const res = await fetch(`${API_BASE}/api/cases`, {
    method:  'POST',
    headers: { 'Content-Type': 'application/json' },
    body:    JSON.stringify(caseData),
  });
  if (!res.ok) throw new Error('Failed to save case');
  return res.json();
}

/** Update a case status (confirm / override / escalate) */
export async function updateCaseStatus(
  caseId: string,
  status: 'confirmed' | 'overridden' | 'escalated',
): Promise<void> {
  await fetch(`${API_BASE}/api/cases/${caseId}/status`, {
    method:  'PATCH',
    headers: { 'Content-Type': 'application/json' },
    body:    JSON.stringify({ status }),
  });
}