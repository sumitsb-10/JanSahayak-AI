import { useState } from 'react';
import { Link } from 'react-router-dom';
import {
  AlertTriangle,
  BookOpen,
  CheckCircle2,
  ChevronDown,
  ChevronUp,
  ClipboardCheck,
  FileSearch,
  HelpCircle,
  UserCheck,
  XCircle,
} from 'lucide-react';
import { useAppState } from '../context/AppStateContext';
import type { EligibilityResult } from '../types/api';
import { Badge, Button, Card, CardContent, CardHeader, ProgressBar } from '../components/ui';

export function EligibilityResultsPage() {
  const { activeResult, activeDescription } = useAppState();
  const [expandedEvidence, setExpandedEvidence] = useState<Record<string, boolean>>({});

  if (!activeResult) {
    return (
      <Card>
        <CardContent className="py-12 text-center">
          <UserCheck className="mx-auto h-10 w-10 text-slate-400" />
          <h1 className="mt-3 text-xl font-bold text-[#0f2744]">
            No Active Assessment
          </h1>
          <p className="mx-auto mt-2 max-w-md text-sm text-slate-600">
            Complete a Citizen Profile assessment or reopen a saved case to view
            scheme eligibility verdicts, confidence scores, and evidence.
          </p>
          <div className="mt-6 flex justify-center gap-3">
            <Link to="/profile">
              <Button variant="primary">Start Citizen Assessment</Button>
            </Link>
            <Link to="/cases">
              <Button variant="outline">Open Saved Cases</Button>
            </Link>
          </div>
        </CardContent>
      </Card>
    );
  }

  const eligibleSchemes = activeResult.eligibility_results.filter((r) => r.eligible);
  const needsInfoSchemes = activeResult.eligibility_results.filter(
    (r) => !r.eligible && (r.needs_more_info || r.confidence === 'low')
  );
  const ineligibleSchemes = activeResult.eligibility_results.filter(
    (r) => !r.eligible && !r.needs_more_info && r.confidence !== 'low'
  );

  const toggleEvidence = (id: string) => {
    setExpandedEvidence((prev) => ({ ...prev, [id]: !prev[id] }));
  };

  const renderSchemeRow = (r: EligibilityResult, bucket: 'eligible' | 'needs_info' | 'ineligible') => {
    const isExpanded = !!expandedEvidence[r.scheme_id];
    const badgeMap = {
      eligible: <Badge variant="success">Potentially Eligible</Badge>,
      needs_info: <Badge variant="warning">Needs More Information</Badge>,
      ineligible: <Badge variant="danger">Not Eligible</Badge>,
    };

    return (
      <Card key={r.scheme_id}>
        <CardContent className="space-y-4">
          <div className="flex flex-col justify-between gap-3 sm:flex-row sm:items-start">
            <div>
              <div className="flex flex-wrap items-center gap-2">
                {badgeMap[bucket]}
                <Badge variant="default">Confidence: {r.confidence}</Badge>
              </div>
              <h3 className="mt-2 text-lg font-semibold text-[#0f2744]">
                {r.scheme_title}
              </h3>
              <p className="text-xs text-slate-500">{r.ministry}</p>
            </div>

            <div className="w-full sm:w-48">
              <div className="mb-1 flex items-center justify-between text-xs text-slate-600">
                <span>Data Completeness</span>
                <span className="font-semibold">{r.data_completeness ?? 80}%</span>
              </div>
              <ProgressBar value={r.data_completeness ?? 80} />
            </div>
          </div>

          {r.notes && (
            <p className="rounded-lg bg-slate-50 p-3 text-sm text-slate-700">
              {r.notes}
            </p>
          )}

          <div className="grid gap-4 md:grid-cols-2">
            <div>
              <h4 className="text-xs font-semibold uppercase tracking-wider text-emerald-700">
                Matched Criteria
              </h4>
              {r.matched_criteria.length === 0 ? (
                <p className="mt-1 text-xs text-slate-500">None identified</p>
              ) : (
                <ul className="mt-1.5 space-y-1 text-sm text-slate-700">
                  {r.matched_criteria.map((c, idx) => (
                    <li key={idx} className="flex items-start gap-2">
                      <CheckCircle2 className="mt-0.5 h-4 w-4 shrink-0 text-emerald-600" />
                      <span>{c}</span>
                    </li>
                  ))}
                </ul>
              )}
            </div>

            <div>
              <h4 className="text-xs font-semibold uppercase tracking-wider text-rose-700">
                Disqualifiers / Gaps
              </h4>
              {r.disqualifiers.length === 0 ? (
                <p className="mt-1 text-xs text-slate-500">No disqualifiers found</p>
              ) : (
                <ul className="mt-1.5 space-y-1 text-sm text-slate-700">
                  {r.disqualifiers.map((d, idx) => (
                    <li key={idx} className="flex items-start gap-2">
                      <XCircle className="mt-0.5 h-4 w-4 shrink-0 text-rose-600" />
                      <span>{d}</span>
                    </li>
                  ))}
                </ul>
              )}
            </div>
          </div>

          {/* Evidence Expansion Panel */}
          <div className="border-t border-slate-100 pt-3">
            <button
              type="button"
              onClick={() => toggleEvidence(r.scheme_id)}
              className="inline-flex items-center gap-1.5 text-xs font-semibold text-[#0d9488] hover:underline"
            >
              <FileSearch className="h-3.5 w-3.5" />
              {isExpanded ? 'Hide Evidence & Source Citations' : 'Inspect Evidence & Source Citations'}
              {isExpanded ? <ChevronUp className="h-3.5 w-3.5" /> : <ChevronDown className="h-3.5 w-3.5" />}
            </button>

            {isExpanded && (
              <div className="mt-3 space-y-2 rounded-lg border border-slate-200 bg-slate-50 p-3 text-xs">
                {r.criteria_evidence && r.criteria_evidence.length > 0 ? (
                  r.criteria_evidence.map((ev) => (
                    <div
                      key={ev.criterion_id}
                      className="rounded border border-slate-200 bg-white p-2.5"
                    >
                      <div className="flex items-center justify-between gap-2">
                        <span className="font-semibold text-[#0f2744]">
                          {ev.scheme_requirement}
                        </span>
                        <Badge
                          variant={
                            ev.status === 'matched'
                              ? 'success'
                              : ev.status === 'needs_info'
                              ? 'warning'
                              : 'danger'
                          }
                        >
                          {ev.status}
                        </Badge>
                      </div>
                      <p className="mt-1 italic text-slate-600">
                        “{ev.source_quotation}”
                      </p>
                      <p className="mt-1 text-[11px] text-slate-500">
                        Source: {ev.document_name} · Section: {ev.section_heading}
                        {ev.page_number ? ` · Page ${ev.page_number}` : ''}
                      </p>
                    </div>
                  ))
                ) : (
                  <p className="text-slate-600">
                    Document: {r.document_name || r.scheme_title}. Open Evidence Explorer for full breakdown.
                  </p>
                )}
              </div>
            )}
          </div>
        </CardContent>
      </Card>
    );
  };

  return (
    <div className="space-y-6">
      <div className="flex flex-col justify-between gap-4 sm:flex-row sm:items-center">
        <div>
          <h1 className="text-2xl font-bold text-[#0f2744]">Eligibility Results</h1>
          <p className="mt-1 text-sm text-slate-600">
            Evaluated {activeResult.eligibility_results.length} retrieved schemes against your citizen profile.
          </p>
        </div>
        <div className="flex flex-wrap gap-2">
          <Link to="/evidence">
            <Button size="sm" variant="outline">
              <FileSearch className="h-4 w-4" />
              Evidence Explorer
            </Button>
          </Link>
          <Link to="/documents">
            <Button size="sm" variant="outline">
              <ClipboardCheck className="h-4 w-4" />
              Document Readiness
            </Button>
          </Link>
          <Link to="/guide">
            <Button size="sm" variant="secondary">
              <BookOpen className="h-4 w-4" />
              Application Guide
            </Button>
          </Link>
        </div>
      </div>

      {/* Plain-Language Summary */}
      <Card className="border-l-4 border-l-[#0d9488]">
        <CardHeader>
          <h2 className="text-base font-semibold text-[#0f2744]">
            Plain-Language Assessment Summary
          </h2>
          {activeDescription && (
            <p className="mt-1 text-xs text-slate-500">
              Profile evaluated: {activeDescription}
            </p>
          )}
        </CardHeader>
        <CardContent>
          <p className="whitespace-pre-line text-sm leading-relaxed text-slate-700">
            {activeResult.plain_summary}
          </p>
        </CardContent>
      </Card>

      {/* Potentially Eligible */}
      <section className="space-y-3">
        <div className="flex items-center gap-2">
          <CheckCircle2 className="h-5 w-5 text-emerald-600" />
          <h2 className="text-lg font-bold text-[#0f2744]">
            Potentially Eligible ({eligibleSchemes.length})
          </h2>
        </div>
        {eligibleSchemes.length === 0 ? (
          <Card>
            <CardContent className="text-sm text-slate-600">
              No schemes met all core criteria with high certainty. Review “Needs More Information” below or refine your Citizen Profile.
            </CardContent>
          </Card>
        ) : (
          <div className="space-y-4">
            {eligibleSchemes.map((r) => renderSchemeRow(r, 'eligible'))}
          </div>
        )}
      </section>

      {/* Needs More Info */}
      {needsInfoSchemes.length > 0 && (
        <section className="space-y-3">
          <div className="flex items-center gap-2">
            <HelpCircle className="h-5 w-5 text-amber-600" />
            <h2 className="text-lg font-bold text-[#0f2744]">
              Needs More Information ({needsInfoSchemes.length})
            </h2>
          </div>
          <div className="space-y-4">
            {needsInfoSchemes.map((r) => renderSchemeRow(r, 'needs_info'))}
          </div>
        </section>
      )}

      {/* Not Eligible */}
      {ineligibleSchemes.length > 0 && (
        <section className="space-y-3">
          <div className="flex items-center gap-2">
            <AlertTriangle className="h-5 w-5 text-rose-600" />
            <h2 className="text-lg font-bold text-[#0f2744]">
              Not Eligible ({ineligibleSchemes.length})
            </h2>
          </div>
          <div className="space-y-4">
            {ineligibleSchemes.map((r) => renderSchemeRow(r, 'ineligible'))}
          </div>
        </section>
      )}
    </div>
  );
}
