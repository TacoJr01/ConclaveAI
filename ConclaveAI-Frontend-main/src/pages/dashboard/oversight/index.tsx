'use client';

/**
 * src/pages/dashboard/oversight/index.tsx
 *
 * Wired: fetches real governance metrics + events from GET /api/governance.
 * Falls back to sample data if backend is offline.
 */

import React, { useState, useEffect } from 'react';
import DashboardLayout from '../layout';
import MainContent from '@/components/dashboard/oversight/MainContent';
import OversightHeader from '@/components/dashboard/oversight/OversightHeader';
import MetricsRow from '@/components/dashboard/oversight/MetricRow';
import GovernanceFeedCard from '@/components/dashboard/oversight/GovernanceFeedCard';
import { GovernanceEventProps } from '@/components/dashboard/oversight/GovernanceEvent';
import { fetchGovernance, GovernanceMetric, GovernanceEvent } from '@/lib/api';

// ─── Fallback data ─────────────────────────────────────────────────────────────

const FALLBACK_METRICS: GovernanceMetric[] = [
  { iconType:'bias', score:98, label:'Bias Audit',
    description:'No systemic demographic bias detected in last 100 cases.', status:'pass' },
  { iconType:'fact', score:'0.02%', label:'Factual Consistency',
    description:'Hallucination/Inconsistency rate below critical threshold.', status:'low' },
  { iconType:'regulatory', score:95, label:'Regulatory Adherence',
    description:'Alignment with latest FATF guidelines verified.', status:'high' },
];

const FALLBACK_EVENTS: GovernanceEventProps[] = [
  { type:'bias', title:'Bias Correction', caseId:'2048',
    description:'Suggest localized context adjustment for regional compliance.',
    timestamp:'10:42 AM', severity:'medium' },
  { type:'fact', title:'Fact Verification', caseId:'2042',
    description:'Auto-corrected mismatch in transaction amount.',
    timestamp:'09:15 AM', severity:'low' },
  { type:'regulatory', title:'Regulatory Block', caseId:'2039',
    description:'Missing beneficial ownership data - SAR filing required.',
    timestamp:'08:30 AM', severity:'high' },
  { type:'stress', title:'Logic Stress Test',
    description:'Red team simulation results: 98% resilience against adversarial patterns.',
    timestamp:'Yesterday', severity:'info' },
  { type:'bias', title:'Demographic Parity Check', caseId:'2035',
    description:'Automated review passed with 99.5% confidence.',
    timestamp:'Yesterday', severity:'low' },
  { type:'regulatory', title:'SAR Quality Review', caseId:'2028',
    description:'Narrative meets FinCEN requirements.',
    timestamp:'Yesterday', severity:'info' },
];

// ─── Map backend → component types ────────────────────────────────────────────

function mapEvent(e: GovernanceEvent): GovernanceEventProps {
  return {
    type:        e.type,
    title:       e.title,
    caseId:      e.caseId,
    description: e.description,
    timestamp:   e.timestamp,
    severity:    e.severity,
  };
}

// ─── Page ─────────────────────────────────────────────────────────────────────

export default function OversightPage() {
  const [metrics, setMetrics] = useState<GovernanceMetric[]>(FALLBACK_METRICS);
  const [events,  setEvents]  = useState<GovernanceEventProps[]>(FALLBACK_EVENTS);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    fetchGovernance()
      .then(data => {
        if (data.metrics?.length) setMetrics(data.metrics);
        if (data.events?.length)  setEvents(data.events.map(mapEvent));
      })
      .catch(() => { /* backend offline — fallback already set */ })
      .finally(() => setLoading(false));
  }, []);

  return (
    <DashboardLayout contextLabel="Adversarial Red Team" variant="default" showSearch={false} showNotifications={true}>
      <MainContent>
        <OversightHeader />
        {loading ? (
          <div className="flex items-center justify-center py-8 text-muted-foreground text-sm animate-pulse">
            Loading governance data…
          </div>
        ) : (
          <>
            <MetricsRow metrics={metrics} />
            <GovernanceFeedCard events={events} />
          </>
        )}
      </MainContent>
    </DashboardLayout>
  );
}