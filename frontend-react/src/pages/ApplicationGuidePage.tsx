import { Link } from 'react-router-dom';
import {
  AlertTriangle,
  BookOpen,
  Clock,
  ExternalLink,
  Phone,
  ShieldCheck,
} from 'lucide-react';
import { useAppState } from '../context/AppStateContext';
import { Badge, Button, Card, CardContent, CardHeader } from '../components/ui';

export function ApplicationGuidePage() {
  const { activeResult } = useAppState();

  if (!activeResult) {
    return (
      <Card>
        <CardContent className="py-12 text-center">
          <BookOpen className="mx-auto h-10 w-10 text-slate-400" />
          <h1 className="mt-3 text-xl font-bold text-[#0f2744]">Application Guide</h1>
          <p className="mx-auto mt-2 max-w-md text-sm text-slate-600">
            Run an eligibility assessment first to generate step-by-step application
            instructions for qualifying schemes.
          </p>
          <Link to="/profile" className="mt-5 inline-block">
            <Button variant="primary">Start Assessment</Button>
          </Link>
        </CardContent>
      </Card>
    );
  }

  const guides = activeResult.application_guides;

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-[#0f2744]">Application Guide</h1>
        <p className="mt-1 text-sm text-slate-600">
          Step-by-step submission instructions, official portal links, and human verification requirements.
        </p>
      </div>

      {/* Human Verification & Warnings */}
      <div className="grid gap-4 md:grid-cols-2">
        <div className="flex items-start gap-3 rounded-xl border border-amber-200 bg-amber-50 p-4 text-sm text-amber-900">
          <AlertTriangle className="mt-0.5 h-5 w-5 shrink-0 text-amber-700" />
          <div>
            <strong>Important Warnings:</strong> Never pay unauthorised middlemen or share
            Aadhaar OTPs with unverified individuals. Use only official `.gov.in` / `.nic.in`
            portals or authorised Common Service Centres (CSC).
          </div>
        </div>
        <div className="flex items-start gap-3 rounded-xl border border-teal-200 bg-teal-50 p-4 text-sm text-teal-900">
          <ShieldCheck className="mt-0.5 h-5 w-5 shrink-0 text-[#0d9488]" />
          <div>
            <strong>Human Verification Required:</strong> Final eligibility, Aadhaar e-KYC,
            and field verification (Gram Sabha / Patwari / Anganwadi / Bank) are always
            completed by designated government officials.
          </div>
        </div>
      </div>

      {guides.length === 0 ? (
        <Card>
          <CardContent className="py-10 text-center text-sm text-slate-600">
            No eligible schemes were found in this assessment. Review Eligibility Results or browse Scheme Discovery.
          </CardContent>
        </Card>
      ) : (
        <div className="space-y-6">
          {guides.map((g) => {
            const hasValidUrl = g.apply_url && g.apply_url.startsWith('http');
            return (
              <Card key={g.scheme_id}>
                <CardHeader className="flex flex-col justify-between gap-3 sm:flex-row sm:items-center">
                  <div>
                    <h2 className="text-lg font-bold text-[#0f2744]">
                      {g.scheme_title}
                    </h2>
                    <p className="text-xs text-slate-500">{g.ministry}</p>
                  </div>
                  <div className="flex flex-wrap items-center gap-2">
                    {g.estimated_time && (
                      <Badge variant="default">
                        <Clock className="h-3 w-3" />
                        {g.estimated_time}
                      </Badge>
                    )}
                    {g.helpline && (
                      <Badge variant="teal">
                        <Phone className="h-3 w-3" />
                        {g.helpline}
                      </Badge>
                    )}
                  </div>
                </CardHeader>

                <CardContent className="space-y-5">
                  <div className="grid gap-6 lg:grid-cols-3">
                    {/* Steps */}
                    <div className="lg:col-span-2">
                      <h3 className="text-xs font-semibold uppercase tracking-wider text-slate-500">
                        Step-by-Step Application Process
                      </h3>
                      <ol className="mt-2.5 space-y-2.5">
                        {g.application_steps.map((step, idx) => (
                          <li
                            key={idx}
                            className="flex items-start gap-3 rounded-lg border border-slate-200 bg-slate-50 p-3 text-sm text-slate-800"
                          >
                            <span className="flex h-6 w-6 shrink-0 items-center justify-center rounded-full bg-[#0f2744] text-xs font-bold text-white">
                              {idx + 1}
                            </span>
                            <span>{step}</span>
                          </li>
                        ))}
                      </ol>
                    </div>

                    {/* Required Docs & Portal */}
                    <div className="space-y-4">
                      <div>
                        <h3 className="text-xs font-semibold uppercase tracking-wider text-slate-500">
                          Required Documents
                        </h3>
                        <ul className="mt-2 list-disc space-y-1 pl-4 text-sm text-slate-700">
                          {g.required_documents.map((doc, idx) => (
                            <li key={idx}>{doc}</li>
                          ))}
                        </ul>
                      </div>

                      {g.tips.length > 0 && (
                        <div className="rounded-lg border border-slate-200 bg-slate-50 p-3">
                          <h4 className="text-xs font-semibold text-[#0f2744]">
                            Practical Tips
                          </h4>
                          <ul className="mt-1.5 space-y-1 text-xs text-slate-600">
                            {g.tips.map((t, idx) => (
                              <li key={idx}>• {t}</li>
                            ))}
                          </ul>
                        </div>
                      )}

                      {hasValidUrl ? (
                        <a
                          href={g.apply_url}
                          target="_blank"
                          rel="noreferrer"
                          className="inline-flex w-full items-center justify-center gap-2 rounded-lg bg-[#0d9488] px-4 py-2.5 text-sm font-medium text-white hover:bg-[#0f766e]"
                        >
                          Open Official Portal
                          <ExternalLink className="h-4 w-4" />
                        </a>
                      ) : (
                        <div className="rounded-lg border border-slate-200 bg-slate-50 p-3 text-xs text-slate-600">
                          <strong>Application Channel:</strong>{' '}
                          {g.apply_url || 'Visit your nearest Common Service Centre (CSC) or local government office.'}
                        </div>
                      )}
                    </div>
                  </div>
                </CardContent>
              </Card>
            );
          })}
        </div>
      )}
    </div>
  );
}
