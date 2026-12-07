import { useMemo, useState } from 'react';
import { Link } from 'react-router-dom';
import { FileSearch, FileText, Quote } from 'lucide-react';
import { useAppState } from '../context/AppStateContext';
import { Badge, Button, Card, CardContent } from '../components/ui';

export function EvidenceExplorerPage() {
  const { activeResult } = useAppState();
  const [selectedScheme, setSelectedScheme] = useState('all');
  const [selectedStatus, setSelectedStatus] = useState('all');

  const allEvidence = useMemo(() => {
    if (!activeResult) return [];
    return activeResult.eligibility_results.flatMap((res) =>
      (res.criteria_evidence || []).map((ev) => ({
        ...ev,
        scheme_id: res.scheme_id,
        scheme_title: res.scheme_title,
      }))
    );
  }, [activeResult]);

  const filtered = useMemo(() => {
    return allEvidence.filter((item) => {
      const okScheme = selectedScheme === 'all' || item.scheme_id === selectedScheme;
      const okStatus = selectedStatus === 'all' || item.status === selectedStatus;
      return okScheme && okStatus;
    });
  }, [allEvidence, selectedScheme, selectedStatus]);

  if (!activeResult) {
    return (
      <Card>
        <CardContent className="py-12 text-center">
          <FileSearch className="mx-auto h-10 w-10 text-slate-400" />
          <h1 className="mt-3 text-xl font-bold text-[#0f2744]">Evidence Explorer</h1>
          <p className="mx-auto mt-2 max-w-md text-sm text-slate-600">
            Run an eligibility assessment first to inspect criterion-by-criterion
            source quotations, document names, and section headings.
          </p>
          <Link to="/profile" className="mt-5 inline-block">
            <Button variant="primary">Start Assessment</Button>
          </Link>
        </CardContent>
      </Card>
    );
  }

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-[#0f2744]">Evidence Explorer</h1>
        <p className="mt-1 text-sm text-slate-600">
          Transparent audit trail linking citizen details to verbatim scheme guideline quotations.
        </p>
      </div>

      {/* Filters */}
      <Card>
        <CardContent className="flex flex-wrap items-center gap-4">
          <div className="min-w-[220px] flex-1">
            <label className="block text-xs font-medium text-slate-500">Scheme</label>
            <select
              value={selectedScheme}
              onChange={(e) => setSelectedScheme(e.target.value)}
              className="mt-1 w-full rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm"
            >
              <option value="all">All Evaluated Schemes</option>
              {activeResult.eligibility_results.map((r) => (
                <option key={r.scheme_id} value={r.scheme_id}>
                  {r.scheme_title}
                </option>
              ))}
            </select>
          </div>
          <div className="min-w-[180px]">
            <label className="block text-xs font-medium text-slate-500">Evaluation Status</label>
            <select
              value={selectedStatus}
              onChange={(e) => setSelectedStatus(e.target.value)}
              className="mt-1 w-full rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm"
            >
              <option value="all">All Statuses</option>
              <option value="matched">Matched</option>
              <option value="unmatched">Unmatched</option>
              <option value="needs_info">Needs Info</option>
            </select>
          </div>
        </CardContent>
      </Card>

      {filtered.length === 0 ? (
        <Card>
          <CardContent className="py-10 text-center text-sm text-slate-600">
            No criterion evidence records match the selected filters.
          </CardContent>
        </Card>
      ) : (
        <div className="space-y-4">
          {filtered.map((ev) => (
            <Card key={ev.criterion_id}>
              <CardContent className="space-y-4">
                <div className="flex flex-wrap items-center justify-between gap-2">
                  <span className="text-sm font-bold text-[#0f2744]">
                    {ev.scheme_title}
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
                    {ev.status === 'matched'
                      ? 'Matched'
                      : ev.status === 'needs_info'
                      ? 'Needs More Info'
                      : 'Unmatched'}
                  </Badge>
                </div>

                <div className="grid gap-4 md:grid-cols-2">
                  <div className="rounded-lg border border-slate-200 bg-slate-50 p-3">
                    <div className="text-[11px] font-semibold uppercase tracking-wider text-slate-500">
                      Citizen Information
                    </div>
                    <p className="mt-1 text-sm text-slate-700">{ev.citizen_info}</p>
                  </div>
                  <div className="rounded-lg border border-slate-200 bg-slate-50 p-3">
                    <div className="text-[11px] font-semibold uppercase tracking-wider text-slate-500">
                      Scheme Requirement
                    </div>
                    <p className="mt-1 text-sm font-medium text-[#0f2744]">
                      {ev.scheme_requirement}
                    </p>
                  </div>
                </div>

                <div className="rounded-lg border border-teal-200 bg-teal-50/40 p-3.5">
                  <div className="flex items-center gap-1.5 text-xs font-semibold text-[#0d9488]">
                    <Quote className="h-3.5 w-3.5" />
                    Source Quotation
                  </div>
                  <p className="mt-1 text-sm italic text-slate-800">
                    “{ev.source_quotation}”
                  </p>
                  <div className="mt-2 flex flex-wrap items-center gap-4 text-xs text-slate-600">
                    <span className="inline-flex items-center gap-1">
                      <FileText className="h-3.5 w-3.5 text-slate-400" />
                      <strong>Document:</strong> {ev.document_name}
                    </span>
                    <span>
                      <strong>Section Heading:</strong> {ev.section_heading}
                    </span>
                    <span>
                      <strong>Page:</strong> {ev.page_number ?? 'Web / Structured Guideline'}
                    </span>
                  </div>
                </div>
              </CardContent>
            </Card>
          ))}
        </div>
      )}
    </div>
  );
}
