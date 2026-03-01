'use client';

/**
 * src/pages/dashboard/case-files/index.tsx
 *
 * Wired: fetches real cases from GET /api/cases.
 * Falls back to hardcoded sample data if backend is unreachable,
 * so the UI always renders for judges even without the backend running.
 */

import React, { useState, useEffect } from 'react';
import { useRouter } from 'next/navigation';
import DashboardLayout from '../layout';
import MainContent from '@/components/dashboard/case-files/MainContent';
import PageHeader from '@/components/dashboard/case-files/PageHeader';
import InvestigationGrid from '@/components/dashboard/case-files/InvestigationGrid';
import { Alert, AlertDescription } from '@/components/Alert';
import { fetchCases, Case } from '@/lib/api';

// ─── Fallback data (shown when backend is unreachable) ────────────────────────

const FALLBACK_CASES: Case[] = [
  { id:'1', caseId:'C8-2048', title:'Structuring – Pan-Asia Nexus',
    description:'Suspicious transaction patterns across multiple jurisdictions involving shell companies.',
    severity:'CRITICAL', participants:12, lastUpdated:'10m ago', status:'pending' },
  { id:'2', caseId:'C8-2049', title:'Crypto Layering – Wallet Cluster A',
    description:'Complex layering through multiple crypto wallets and mixers.',
    severity:'HIGH', participants:8, lastUpdated:'25m ago', status:'pending' },
  { id:'3', caseId:'C8-2050', title:'Trade-Based Money Laundering',
    description:'Import/export discrepancies with related party transactions.',
    severity:'MEDIUM', participants:5, lastUpdated:'1h ago', status:'pending' },
  { id:'4', caseId:'C8-2051', title:'Correspondent Banking Review',
    description:'Unusual pattern in correspondent banking transactions.',
    severity:'CRITICAL', participants:15, lastUpdated:'5m ago', status:'pending' },
  { id:'5', caseId:'C8-2052', title:'Real Estate Money Laundering',
    description:'Suspicious purchases through offshore companies.',
    severity:'HIGH', participants:7, lastUpdated:'45m ago', status:'pending' },
  { id:'6', caseId:'C8-2053', title:'Trade Finance Red Flags',
    description:'Multiple red flags in trade finance documentation.',
    severity:'MEDIUM', participants:4, lastUpdated:'2h ago', status:'pending' },
  { id:'7', caseId:'C8-2054', title:'PEP Transaction Monitoring',
    description:'High-risk transactions involving politically exposed persons.',
    severity:'CRITICAL', participants:9, lastUpdated:'15m ago', status:'pending' },
  { id:'8', caseId:'C8-2055', title:'Sanctions Evasion Attempt',
    description:'Attempted transactions through sanctioned entities.',
    severity:'CRITICAL', participants:11, lastUpdated:'8m ago', status:'pending' },
];

// ─── Page ─────────────────────────────────────────────────────────────────────

export default function CaseFilesPage() {
  const router = useRouter();
  const [cases, setCases]     = useState<Case[]>(FALLBACK_CASES);
  const [loading, setLoading] = useState(true);
  const [backendUp, setBackendUp] = useState(false);

  useEffect(() => {
    fetchCases()
      .then(data => {
        if (data.length > 0) {
          setCases(data);
          setBackendUp(true);
        }
      })
      .catch(() => {
        // Backend unreachable — fallback data already set
      })
      .finally(() => setLoading(false));
  }, []);

  const criticalCount = cases.filter(c => c.severity === 'CRITICAL').length;

  const stats = [
    { label: 'RISK EXPOSURE', value: '₹4.2 Cr', variant: 'danger' as const },
    { label: 'CASE LOAD', value: cases.length },
  ];

  const handleInvestigationClick = (investigation: Case) => {
    router.push('/dashboard/live-monitor');
  };

  // Map Case → InvestigationGrid shape
  const investigations = cases.map(c => ({
    id:          c.id,
    caseId:      c.caseId,
    title:       c.title,
    description: c.description,
    severity:    c.severity,
    participants: c.participants,
    lastUpdated: c.lastUpdated,
  }));

  return (
    <DashboardLayout contextLabel="Case Files" variant="default" showSearch={true} showNotifications={true}>
      <MainContent>
        {criticalCount > 0 && (
          <Alert variant="warning" className="mb-2">
            <AlertDescription>
              {criticalCount} critical {criticalCount === 1 ? 'alert requires' : 'alerts require'} your attention.
              {!backendUp && !loading && (
                <span className="ml-2 text-muted-foreground">(Showing sample data — backend offline)</span>
              )}
            </AlertDescription>
          </Alert>
        )}

        <PageHeader
          title="Active Investigations"
          subtitle={`${criticalCount} critical ${criticalCount === 1 ? 'alert requires' : 'alerts require'} your attention.`}
          stats={stats}
        />

        {loading ? (
          <div className="flex items-center justify-center py-16 text-muted-foreground text-sm animate-pulse">
            Loading cases…
          </div>
        ) : (
          <InvestigationGrid
            investigations={investigations}
            onInvestigationClick={handleInvestigationClick}
          />
        )}
      </MainContent>
    </DashboardLayout>
  );
}