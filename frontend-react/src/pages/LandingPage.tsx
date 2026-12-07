import { Link } from 'react-router-dom';
import {
  ArrowRight,
  Compass,
  FileCheck2,
  FileSearch,
  Lock,
  Scale,
  Search,
  ShieldAlert,
  Sparkles,
  Users,
} from 'lucide-react';
import { Button, Card, CardContent, Badge } from '../components/ui';

export function LandingPage() {
  return (
    <div className="min-h-screen bg-slate-50 text-slate-900">
      {/* Top Bar */}
      <header className="border-b border-slate-200 bg-white">
        <div className="mx-auto flex max-w-6xl items-center justify-between px-4 py-4 sm:px-6">
          <div className="flex items-center gap-3">
            <div className="flex h-9 w-9 items-center justify-center rounded-lg bg-[#0f2744] text-white">
              <Compass className="h-5 w-5 text-[#2dd4bf]" />
            </div>
            <div>
              <span className="text-base font-bold tracking-tight text-[#0f2744]">
                JanSahayak AI
              </span>
              <span className="ml-2 hidden rounded-md bg-teal-50 px-2 py-0.5 text-xs font-medium text-teal-800 sm:inline-block">
                Benefits Intelligence
              </span>
            </div>
          </div>
          <nav className="flex items-center gap-3">
            <Link
              to="/schemes"
              className="hidden text-sm font-medium text-slate-600 hover:text-[#0f2744] sm:inline-block"
            >
              Scheme Catalogue
            </Link>
            <Link
              to="/dashboard"
              className="text-sm font-medium text-slate-600 hover:text-[#0f2744]"
            >
              Dashboard
            </Link>
            <Link to="/profile">
              <Button size="sm" variant="primary">
                Start Assessment
                <ArrowRight className="h-4 w-4" />
              </Button>
            </Link>
          </nav>
        </div>
      </header>

      {/* Hero */}
      <section className="border-b border-slate-200 bg-white py-16 sm:py-24">
        <div className="mx-auto max-w-6xl px-4 sm:px-6">
          <div className="max-w-3xl">
            <Badge variant="teal" className="mb-4">
              Civic-Tech Eligibility &amp; Application Intelligence
            </Badge>
            <h1 className="text-3xl font-bold tracking-tight text-[#0f2744] sm:text-5xl">
              Find the government welfare schemes you qualify for — with verifiable evidence.
            </h1>
            <p className="mt-5 text-lg leading-relaxed text-slate-600">
              JanSahayak AI translates complex public-scheme guidelines into structured
              eligibility assessments, source-backed criterion checks, document readiness
              checklists, and step-by-step application guidance.
            </p>
            <div className="mt-8 flex flex-wrap items-center gap-4">
              <Link to="/profile">
                <Button size="lg" variant="primary">
                  Start Eligibility Assessment
                  <ArrowRight className="h-4 w-4" />
                </Button>
              </Link>
              <Link to="/schemes">
                <Button size="lg" variant="outline">
                  <Search className="h-4 w-4" />
                  Browse Scheme Catalogue
                </Button>
              </Link>
            </div>
            <p className="mt-4 text-xs text-slate-500">
              Independent civic-tech assistant. Always verify final eligibility on official portals or at a Common Service Centre (CSC).
            </p>
          </div>
        </div>
      </section>

      {/* Problem & Solution */}
      <section className="py-16">
        <div className="mx-auto max-w-6xl px-4 sm:px-6">
          <div className="grid gap-6 md:grid-cols-2">
            <Card>
              <CardContent>
                <div className="mb-3 inline-flex rounded-lg bg-rose-50 p-2.5 text-rose-700">
                  <ShieldAlert className="h-5 w-5" />
                </div>
                <h2 className="text-xl font-semibold text-[#0f2744]">The Problem</h2>
                <p className="mt-2 text-sm leading-relaxed text-slate-600">
                  Millions of eligible citizens miss out on healthcare, housing, education,
                  and livelihood benefits because scheme rules are scattered across dense
                  policy PDFs, fragmented portals, and inconsistent local interpretations.
                </p>
              </CardContent>
            </Card>
            <Card>
              <CardContent>
                <div className="mb-3 inline-flex rounded-lg bg-teal-50 p-2.5 text-[#0d9488]">
                  <Sparkles className="h-5 w-5" />
                </div>
                <h2 className="text-xl font-semibold text-[#0f2744]">The JanSahayak Solution</h2>
                <p className="mt-2 text-sm leading-relaxed text-slate-600">
                  A structured multi-agent RAG pipeline evaluates your household profile
                  against indexed scheme guidelines, explains exactly why each criterion
                  matched or failed, and prepares an actionable document &amp; application plan.
                </p>
              </CardContent>
            </Card>
          </div>
        </div>
      </section>

      {/* How It Works / Assessment Process */}
      <section className="border-y border-slate-200 bg-white py-16">
        <div className="mx-auto max-w-6xl px-4 sm:px-6">
          <div className="mb-10 max-w-2xl">
            <h2 className="text-2xl font-bold text-[#0f2744]">How the Assessment Process Works</h2>
            <p className="mt-2 text-sm text-slate-600">
              Every assessment runs through four deterministic stages orchestrated by LangGraph.
            </p>
          </div>
          <div className="grid gap-6 sm:grid-cols-2 lg:grid-cols-4">
            {[
              {
                step: '01',
                title: 'Structured Intake',
                desc: 'Capture demographics, location, occupation, income, and available documents in a guided 4-step form.',
                icon: Users,
              },
              {
                step: '02',
                title: 'Guideline Retrieval',
                desc: 'Semantic search retrieves the most relevant Central & State scheme guidelines from ChromaDB.',
                icon: Search,
              },
              {
                step: '03',
                title: 'Criterion Evaluation',
                desc: 'Each scheme rule is checked against your profile with confidence scoring and disqualifier detection.',
                icon: Scale,
              },
              {
                step: '04',
                title: 'Readiness & Action',
                desc: 'Get a personalised document checklist, official portal links, and step-by-step application instructions.',
                icon: FileCheck2,
              },
            ].map((item) => {
              const Icon = item.icon;
              return (
                <Card key={item.step} className="border-slate-200">
                  <CardContent>
                    <div className="flex items-center justify-between">
                      <span className="text-xs font-bold tracking-wider text-[#0d9488]">
                        STEP {item.step}
                      </span>
                      <Icon className="h-4 w-4 text-slate-400" />
                    </div>
                    <h3 className="mt-3 text-base font-semibold text-[#0f2744]">
                      {item.title}
                    </h3>
                    <p className="mt-1.5 text-sm leading-relaxed text-slate-600">
                      {item.desc}
                    </p>
                  </CardContent>
                </Card>
              );
            })}
          </div>
        </div>
      </section>

      {/* Features */}
      <section className="py-16">
        <div className="mx-auto max-w-6xl px-4 sm:px-6">
          <h2 className="text-2xl font-bold text-[#0f2744]">Platform Capabilities</h2>
          <div className="mt-8 grid gap-6 md:grid-cols-3">
            <Card>
              <CardContent>
                <FileSearch className="h-5 w-5 text-[#0d9488]" />
                <h3 className="mt-3 text-base font-semibold text-[#0f2744]">
                  Evidence Explorer
                </h3>
                <p className="mt-1.5 text-sm text-slate-600">
                  Inspect side-by-side citizen details, scheme requirements, and verbatim
                  guideline quotations before relying on any result.
                </p>
              </CardContent>
            </Card>
            <Card>
              <CardContent>
                <FileCheck2 className="h-5 w-5 text-[#0d9488]" />
                <h3 className="mt-3 text-base font-semibold text-[#0f2744]">
                  Document Readiness
                </h3>
                <p className="mt-1.5 text-sm text-slate-600">
                  Track which documents you already hold, identify missing paperwork, and
                  follow practical instructions to obtain them.
                </p>
              </CardContent>
            </Card>
            <Card>
              <CardContent>
                <Compass className="h-5 w-5 text-[#0d9488]" />
                <h3 className="mt-3 text-base font-semibold text-[#0f2744]">
                  Case History &amp; Continuity
                </h3>
                <p className="mt-1.5 text-sm text-slate-600">
                  Save assessments to your local case workspace and reopen any prior
                  evaluation, evidence table, or application guide anytime.
                </p>
              </CardContent>
            </Card>
          </div>
        </div>
      </section>

      {/* Privacy & Responsible AI */}
      <section className="border-t border-slate-200 bg-white py-14">
        <div className="mx-auto max-w-6xl px-4 sm:px-6">
          <div className="rounded-xl border border-slate-200 bg-slate-50 p-6 sm:p-8">
            <div className="flex items-start gap-4">
              <div className="rounded-lg bg-[#0f2744] p-2.5 text-white">
                <Lock className="h-5 w-5 text-[#2dd4bf]" />
              </div>
              <div>
                <h2 className="text-lg font-semibold text-[#0f2744]">
                  Privacy &amp; Responsible AI Commitment
                </h2>
                <ul className="mt-3 space-y-1.5 text-sm text-slate-600">
                  <li>
                    • <strong>Minimal data collection:</strong> Only fields required for eligibility matching are requested.
                  </li>
                  <li>
                    • <strong>Human verification required:</strong> AI assessments are advisory only; document authenticity and final approval rest with official authorities.
                  </li>
                  <li>
                    • <strong>No government impersonation:</strong> JanSahayak AI is an independent civic-tech platform linking directly to official portals.
                  </li>
                </ul>
                <div className="mt-6">
                  <Link to="/profile">
                    <Button variant="secondary">
                      Begin Your Assessment
                      <ArrowRight className="h-4 w-4" />
                    </Button>
                  </Link>
                </div>
              </div>
            </div>
          </div>
        </div>
      </section>
    </div>
  );
}
