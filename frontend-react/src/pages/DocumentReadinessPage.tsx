import { useMemo } from 'react';
import { Link } from 'react-router-dom';
import {
  AlertCircle,
  CheckSquare,
  ClipboardCheck,
  Info,
  Square,
} from 'lucide-react';
import { useAppState } from '../context/AppStateContext';
import { Badge, Button, Card, CardContent, CardHeader, ProgressBar } from '../components/ui';

function getObtainInstructions(docName: string): string {
  const lower = docName.toLowerCase();
  if (lower.includes('aadhaar')) {
    return 'Visit your nearest Aadhaar Seva Kendra or Common Service Centre (CSC) with proof of identity and address, or download e-Aadhaar at myaadhaar.uidai.gov.in.';
  }
  if (lower.includes('bank') || lower.includes('passbook')) {
    return 'Open a zero-balance Jan Dhan (PMJDY) or savings account at any nationalised bank or India Post Payments Bank with your Aadhaar card.';
  }
  if (lower.includes('income')) {
    return 'Apply online through your State e-District portal or at a Tehsildar / Taluka office / CSC with salary or self-declaration proof.';
  }
  if (lower.includes('caste') || lower.includes('sc/st') || lower.includes('obc')) {
    return 'Apply via your State e-District portal or Revenue Department (SDM / Tehsildar) with residence and family lineage proof.';
  }
  if (lower.includes('land') || lower.includes('ror') || lower.includes('khatian')) {
    return 'Obtain a certified Record of Rights (ROR / Khatauni) from your State Bhulekh portal or local Patwari / Revenue Officer.';
  }
  if (lower.includes('ration') || lower.includes('bpl')) {
    return 'Apply or update family details through your State Food & Civil Supplies (PDS) portal or local Rationing Office / CSC.';
  }
  if (lower.includes('birth')) {
    return 'Request a birth certificate from the Municipal Corporation (urban) or Gram Panchayat / PHC (rural) registrar.';
  }
  if (lower.includes('electricity')) {
    return 'Download your latest consumer bill from your electricity distribution company (DISCOM) portal or request a printed copy at the local office.';
  }
  return 'Check with your nearest Common Service Centre (CSC / Jan Seva Kendra) or the scheme issuing department for the prescribed format.';
}

export function DocumentReadinessPage() {
  const { activeResult, checkedDocuments, toggleDocument } = useAppState();

  const requiredDocs = useMemo(() => {
    if (!activeResult) return [];
    const map = new Map<string, string[]>();
    for (const guide of activeResult.application_guides) {
      for (const doc of guide.required_documents) {
        const clean = doc.trim();
        if (!clean) continue;
        const existing = map.get(clean) || [];
        if (!existing.includes(guide.scheme_title)) {
          existing.push(guide.scheme_title);
        }
        map.set(clean, existing);
      }
    }
    return Array.from(map.entries()).map(([name, schemes]) => ({
      name,
      schemes,
      available: !!checkedDocuments[name],
    }));
  }, [activeResult, checkedDocuments]);

  if (!activeResult) {
    return (
      <Card>
        <CardContent className="py-12 text-center">
          <ClipboardCheck className="mx-auto h-10 w-10 text-slate-400" />
          <h1 className="mt-3 text-xl font-bold text-[#0f2744]">Document Readiness</h1>
          <p className="mx-auto mt-2 max-w-md text-sm text-slate-600">
            Complete an eligibility assessment to generate a personalised required-documents checklist.
          </p>
          <Link to="/profile" className="mt-5 inline-block">
            <Button variant="primary">Start Assessment</Button>
          </Link>
        </CardContent>
      </Card>
    );
  }

  const availableDocs = requiredDocs.filter((d) => d.available);
  const missingDocs = requiredDocs.filter((d) => !d.available);
  const readinessPct =
    requiredDocs.length > 0
      ? Math.round((availableDocs.length / requiredDocs.length) * 100)
      : 0;

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-[#0f2744]">Document Readiness</h1>
        <p className="mt-1 text-sm text-slate-600">
          Track documents you already hold and review instructions for missing paperwork.
        </p>
      </div>

      {/* Verification Disclaimer */}
      <div className="flex items-start gap-3 rounded-xl border border-amber-200 bg-amber-50 p-4 text-sm text-amber-900">
        <Info className="mt-0.5 h-5 w-5 shrink-0 text-amber-700" />
        <div>
          <strong>Self-Reported Checklist Only:</strong> Marking a document here tracks your
          personal readiness. JanSahayak AI does not verify document authenticity — official
          verification is performed only by the respective government portal, bank, or CSC officer.
        </div>
      </div>

      {/* Readiness Summary */}
      <Card>
        <CardContent className="space-y-3">
          <div className="flex flex-wrap items-center justify-between gap-2">
            <span className="text-sm font-semibold text-[#0f2744]">
              Checklist Completion: {availableDocs.length} of {requiredDocs.length} documents marked available
            </span>
            <Badge variant={readinessPct === 100 ? 'success' : 'teal'}>
              {readinessPct}% Ready
            </Badge>
          </div>
          <ProgressBar value={readinessPct} />
        </CardContent>
      </Card>

      {requiredDocs.length === 0 ? (
        <Card>
          <CardContent className="py-10 text-center text-sm text-slate-600">
            No eligible scheme application guides in the current assessment. Check Eligibility Results or run a new assessment.
          </CardContent>
        </Card>
      ) : (
        <div className="grid gap-6 lg:grid-cols-2">
          {/* Interactive Required & Available List */}
          <Card>
            <CardHeader>
              <h2 className="text-base font-semibold text-[#0f2744]">
                Required Documents Checklist ({requiredDocs.length})
              </h2>
              <p className="text-xs text-slate-500">
                Click any item to mark it as available in your possession.
              </p>
            </CardHeader>
            <CardContent className="space-y-2.5">
              {requiredDocs.map((doc) => (
                <button
                  key={doc.name}
                  type="button"
                  onClick={() => toggleDocument(doc.name)}
                  className={`flex w-full items-start gap-3 rounded-lg border p-3 text-left transition-colors ${
                    doc.available
                      ? 'border-emerald-200 bg-emerald-50/50'
                      : 'border-slate-200 bg-white hover:bg-slate-50'
                  }`}
                >
                  {doc.available ? (
                    <CheckSquare className="mt-0.5 h-5 w-5 shrink-0 text-emerald-600" />
                  ) : (
                    <Square className="mt-0.5 h-5 w-5 shrink-0 text-slate-400" />
                  )}
                  <div className="min-w-0 flex-1">
                    <div className="text-sm font-medium text-[#0f2744]">
                      {doc.name}
                    </div>
                    <div className="mt-1 text-xs text-slate-500">
                      Required for: {doc.schemes.join(', ')}
                    </div>
                  </div>
                  <Badge variant={doc.available ? 'success' : 'warning'}>
                    {doc.available ? 'Available' : 'Missing'}
                  </Badge>
                </button>
              ))}
            </CardContent>
          </Card>

          {/* Missing Documents & How to Obtain */}
          <Card>
            <CardHeader>
              <h2 className="text-base font-semibold text-[#0f2744]">
                Missing Documents &amp; How to Obtain ({missingDocs.length})
              </h2>
              <p className="text-xs text-slate-500">
                Actionable steps for documents not yet marked available.
              </p>
            </CardHeader>
            <CardContent className="space-y-3">
              {missingDocs.length === 0 ? (
                <div className="rounded-lg border border-emerald-200 bg-emerald-50 p-4 text-sm text-emerald-800">
                  All required documents are marked as available. Proceed to the Application Guide to submit your applications.
                </div>
              ) : (
                missingDocs.map((doc) => (
                  <div
                    key={doc.name}
                    className="rounded-lg border border-slate-200 bg-slate-50 p-3.5"
                  >
                    <div className="flex items-center gap-2 text-sm font-semibold text-[#0f2744]">
                      <AlertCircle className="h-4 w-4 text-amber-600" />
                      <span>{doc.name}</span>
                    </div>
                    <p className="mt-1.5 text-xs leading-relaxed text-slate-600">
                      {getObtainInstructions(doc.name)}
                    </p>
                  </div>
                ))
              )}
            </CardContent>
          </Card>
        </div>
      )}
    </div>
  );
}
