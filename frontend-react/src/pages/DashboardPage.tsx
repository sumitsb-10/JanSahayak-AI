import { useEffect, useMemo, useState } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import {
  ArrowRight,
  BookOpen,
  CheckCircle2,
  Clock,
  FolderKanban,
  Search,
  UserCheck,
} from 'lucide-react';
import {
  Bar,
  BarChart,
  CartesianGrid,
  ResponsiveContainer,
  Tooltip,
  XAxis,
  YAxis,
} from 'recharts';
import { apiClient } from '../api/client';
import { useAppState } from '../context/AppStateContext';
import type { CaseSummary, SchemeDetail } from '../types/api';
import { Badge, Button, Card, CardContent, CardHeader } from '../components/ui';

export function DashboardPage() {
  const navigate = useNavigate();
  const {
    activeResult,
    recentlyViewedSchemes,
    setActiveResult,
    setActiveProfile,
    setActiveDescription,
    setActiveCaseId,
  } = useAppState();

  const [schemes, setSchemes] = useState<SchemeDetail[]>([]);
  const [cases, setCases] = useState<CaseSummary[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    let mounted = true;
    setLoading(true);
    Promise.all([apiClient.getSchemes(), apiClient.listCases()])
      .then(([schemeRes, caseList]) => {
        if (!mounted) return;
        setSchemes(schemeRes.schemes || []);
        setCases(caseList || []);
        setError(null);
      })
      .catch((err) => {
        if (!mounted) return;
        setError(err instanceof Error ? err.message : 'Failed to load dashboard data.');
      })
      .finally(() => {
        if (mounted) setLoading(false);
      });
    return () => {
      mounted = false;
    };
  }, []);

  const categoryChartData = useMemo(() => {
    const counts: Record<string, number> = {};
    for (const s of schemes) {
      const cat = s.category || 'Other';
      counts[cat] = (counts[cat] || 0) + 1;
    }
    return Object.entries(counts)
      .map(([category, count]) => ({ category, count }))
      .sort((a, b) => b.count - a.count);
  }, [schemes]);

  const handleOpenCase = async (caseId: string) => {
    try {
      const detail = await apiClient.getCase(caseId);
      setActiveResult(detail.result);
      setActiveProfile(detail.citizen_profile || null);
      setActiveDescription(detail.description);
      setActiveCaseId(detail.id);
      navigate('/results');
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Could not reopen case.');
    }
  };

  return (
    <div className="space-y-6">
      {/* Welcome Banner */}
      <div className="flex flex-col justify-between gap-4 rounded-xl border border-slate-200 bg-white p-6 sm:flex-row sm:items-center">
        <div>
          <h1 className="text-2xl font-bold text-[#0f2744]">
            Welcome to JanSahayak AI
          </h1>
          <p className="mt-1 text-sm text-slate-600">
            Manage citizen eligibility assessments, explore verified scheme guidelines, and track document readiness.
          </p>
        </div>
        <div className="flex flex-wrap gap-3">
          {activeResult ? (
            <Link to="/results">
              <Button variant="secondary">
                Continue Assessment
                <ArrowRight className="h-4 w-4" />
              </Button>
            </Link>
          ) : (
            <Link to="/profile">
              <Button variant="primary">
                <UserCheck className="h-4 w-4" />
                Start New Assessment
              </Button>
            </Link>
          )}
        </div>
      </div>

      {error && (
        <div className="rounded-lg border border-rose-200 bg-rose-50 px-4 py-3 text-sm text-rose-800">
          {error}
        </div>
      )}

      {/* Key Metrics */}
      <div className="grid gap-4 sm:grid-cols-3">
        <Card>
          <CardContent className="flex items-center justify-between">
            <div>
              <p className="text-xs font-medium uppercase tracking-wider text-slate-500">
                Indexed Scheme Catalogue
              </p>
              <p className="mt-1 text-3xl font-bold text-[#0f2744]">
                {loading ? '—' : schemes.length}
              </p>
            </div>
            <div className="rounded-lg bg-teal-50 p-3 text-[#0d9488]">
              <BookOpen className="h-6 w-6" />
            </div>
          </CardContent>
        </Card>

        <Card>
          <CardContent className="flex items-center justify-between">
            <div>
              <p className="text-xs font-medium uppercase tracking-wider text-slate-500">
                Saved Assessments
              </p>
              <p className="mt-1 text-3xl font-bold text-[#0f2744]">
                {loading ? '—' : cases.length}
              </p>
            </div>
            <div className="rounded-lg bg-slate-100 p-3 text-[#0f2744]">
              <FolderKanban className="h-6 w-6" />
            </div>
          </CardContent>
        </Card>

        <Card>
          <CardContent className="flex items-center justify-between">
            <div>
              <p className="text-xs font-medium uppercase tracking-wider text-slate-500">
                Active Session Matches
              </p>
              <p className="mt-1 text-3xl font-bold text-[#0f2744]">
                {activeResult ? activeResult.eligible_scheme_count : 0}
              </p>
            </div>
            <div className="rounded-lg bg-emerald-50 p-3 text-emerald-700">
              <CheckCircle2 className="h-6 w-6" />
            </div>
          </CardContent>
        </Card>
      </div>

      {/* Main Content Grid */}
      <div className="grid gap-6 lg:grid-cols-3">
        {/* Recent Cases */}
        <Card className="lg:col-span-2">
          <CardHeader className="flex items-center justify-between">
            <h2 className="text-base font-semibold text-[#0f2744]">Recent Cases</h2>
            <Link to="/cases" className="text-xs font-medium text-[#0d9488] hover:underline">
              View all cases
            </Link>
          </CardHeader>
          <CardContent>
            {loading ? (
              <p className="text-sm text-slate-500">Loading saved cases...</p>
            ) : cases.length === 0 ? (
              <div className="rounded-lg border border-dashed border-slate-200 p-6 text-center">
                <p className="text-sm font-medium text-slate-700">
                  No saved assessments yet
                </p>
                <p className="mt-1 text-xs text-slate-500">
                  Complete a Citizen Profile assessment to store and track real cases here.
                </p>
                <Link to="/profile" className="mt-4 inline-block">
                  <Button size="sm" variant="primary">
                    Start First Assessment
                  </Button>
                </Link>
              </div>
            ) : (
              <div className="divide-y divide-slate-100">
                {cases.slice(0, 5).map((c) => (
                  <div
                    key={c.id}
                    className="flex flex-col justify-between gap-3 py-3 first:pt-0 last:pb-0 sm:flex-row sm:items-center"
                  >
                    <div className="min-w-0">
                      <div className="flex items-center gap-2">
                        <span className="truncate text-sm font-semibold text-[#0f2744]">
                          {c.title}
                        </span>
                        <Badge variant={c.eligible_scheme_count > 0 ? 'success' : 'warning'}>
                          {c.eligible_scheme_count} eligible
                        </Badge>
                      </div>
                      <p className="mt-0.5 truncate text-xs text-slate-500">
                        {c.description}
                      </p>
                      <p className="mt-1 flex items-center gap-1 text-[11px] text-slate-400">
                        <Clock className="h-3 w-3" />
                        {new Date(c.created_at).toLocaleString()}
                      </p>
                    </div>
                    <Button
                      size="sm"
                      variant="outline"
                      onClick={() => handleOpenCase(c.id)}
                    >
                      Reopen
                    </Button>
                  </div>
                ))}
              </div>
            )}
          </CardContent>
        </Card>

        {/* Recently Viewed Schemes */}
        <Card>
          <CardHeader className="flex items-center justify-between">
            <h2 className="text-base font-semibold text-[#0f2744]">Recently Viewed</h2>
            <Link to="/schemes" className="text-xs font-medium text-[#0d9488] hover:underline">
              Explore all
            </Link>
          </CardHeader>
          <CardContent>
            {recentlyViewedSchemes.length === 0 ? (
              <div className="rounded-lg border border-dashed border-slate-200 p-5 text-center">
                <Search className="mx-auto h-5 w-5 text-slate-400" />
                <p className="mt-2 text-xs text-slate-600">
                  Schemes you inspect in Scheme Discovery will appear here.
                </p>
                <Link to="/schemes" className="mt-3 inline-block">
                  <Button size="sm" variant="outline">
                    Browse Schemes
                  </Button>
                </Link>
              </div>
            ) : (
              <ul className="space-y-3">
                {recentlyViewedSchemes.map((s) => (
                  <li
                    key={s.id}
                    className="rounded-lg border border-slate-200 p-3 transition-colors hover:border-slate-300"
                  >
                    <Link to={`/schemes?selected=${s.id}`} className="block">
                      <div className="text-sm font-medium text-[#0f2744]">
                        {s.title}
                      </div>
                      <div className="mt-1 flex items-center justify-between text-xs text-slate-500">
                        <span>{s.category}</span>
                        <span>{s.jurisdiction}</span>
                      </div>
                    </Link>
                  </li>
                ))}
              </ul>
            )}
          </CardContent>
        </Card>
      </div>

      {/* Real Catalogue Breakdown Chart */}
      {categoryChartData.length > 0 && (
        <Card>
          <CardHeader>
            <h2 className="text-base font-semibold text-[#0f2744]">
              Indexed Schemes by Sector
            </h2>
            <p className="text-xs text-slate-500">
              Live distribution across {schemes.length} schemes in the backend catalogue.
            </p>
          </CardHeader>
          <CardContent>
            <div className="h-64 w-full">
              <ResponsiveContainer width="100%" height="100%">
                <BarChart data={categoryChartData} margin={{ top: 8, right: 16, left: 0, bottom: 20 }}>
                  <CartesianGrid strokeDasharray="3 3" stroke="#e2e8f0" />
                  <XAxis
                    dataKey="category"
                    tick={{ fontSize: 11, fill: '#475569' }}
                    angle={-15}
                    textAnchor="end"
                    height={50}
                  />
                  <YAxis allowDecimals={false} tick={{ fontSize: 11, fill: '#475569' }} />
                  <Tooltip />
                  <Bar dataKey="count" name="Schemes" fill="#0d9488" radius={[4, 4, 0, 0]} />
                </BarChart>
              </ResponsiveContainer>
            </div>
          </CardContent>
        </Card>
      )}
    </div>
  );
}
