import { useEffect, useState } from 'react';
import { Link, useNavigate } from 'react-router-dom';
import { Clock, FolderKanban, Trash2, ArrowUpRight } from 'lucide-react';
import { apiClient } from '../api/client';
import { useAppState } from '../context/AppStateContext';
import type { CaseSummary } from '../types/api';
import { Badge, Button, Card, CardContent } from '../components/ui';

export function MyCasesPage() {
  const navigate = useNavigate();
  const {
    setActiveResult,
    setActiveProfile,
    setActiveDescription,
    setActiveCaseId,
  } = useAppState();

  const [cases, setCases] = useState<CaseSummary[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const fetchCases = () => {
    setLoading(true);
    apiClient
      .listCases()
      .then((list) => {
        setCases(list || []);
        setError(null);
      })
      .catch((err) => {
        setError(err instanceof Error ? err.message : 'Unable to load saved cases.');
      })
      .finally(() => setLoading(false));
  };

  useEffect(() => {
    fetchCases();
  }, []);

  const handleReopen = async (caseId: string) => {
    try {
      const detail = await apiClient.getCase(caseId);
      setActiveResult(detail.result);
      setActiveProfile(detail.citizen_profile || null);
      setActiveDescription(detail.description);
      setActiveCaseId(detail.id);
      navigate('/results');
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to reopen case.');
    }
  };

  const handleDelete = async (caseId: string) => {
    try {
      await apiClient.deleteCase(caseId);
      setCases((prev) => prev.filter((c) => c.id !== caseId));
    } catch (err) {
      setError(err instanceof Error ? err.message : 'Failed to delete case.');
    }
  };

  return (
    <div className="space-y-6">
      <div className="flex flex-col justify-between gap-4 sm:flex-row sm:items-center">
        <div>
          <h1 className="text-2xl font-bold text-[#0f2744]">My Cases</h1>
          <p className="mt-1 text-sm text-slate-600">
            Saved citizen eligibility assessments stored in your backend workspace.
          </p>
        </div>
        <Link to="/profile">
          <Button variant="primary">New Assessment</Button>
        </Link>
      </div>

      {error && (
        <div className="rounded-lg border border-rose-200 bg-rose-50 px-4 py-3 text-sm text-rose-800">
          {error}
        </div>
      )}

      {loading ? (
        <Card>
          <CardContent className="py-10 text-center text-sm text-slate-500">
            Loading saved cases...
          </CardContent>
        </Card>
      ) : cases.length === 0 ? (
        <Card>
          <CardContent className="py-12 text-center">
            <FolderKanban className="mx-auto h-10 w-10 text-slate-400" />
            <h2 className="mt-3 text-lg font-semibold text-[#0f2744]">
              No Saved Cases
            </h2>
            <p className="mx-auto mt-1 max-w-md text-sm text-slate-600">
              Completed Citizen Profile assessments are automatically saved here so you can reopen them anytime.
            </p>
            <Link to="/profile" className="mt-5 inline-block">
              <Button variant="primary">Start Citizen Profile</Button>
            </Link>
          </CardContent>
        </Card>
      ) : (
        <div className="space-y-3">
          {cases.map((c) => (
            <Card key={c.id}>
              <CardContent className="flex flex-col justify-between gap-4 sm:flex-row sm:items-center">
                <div className="min-w-0 space-y-1">
                  <div className="flex flex-wrap items-center gap-2">
                    <h2 className="text-base font-semibold text-[#0f2744]">
                      {c.title}
                    </h2>
                    <Badge variant={c.eligible_scheme_count > 0 ? 'success' : 'warning'}>
                      {c.eligible_scheme_count} eligible
                    </Badge>
                    <Badge variant="default">{c.status}</Badge>
                  </div>
                  <p className="line-clamp-2 text-sm text-slate-600">
                    {c.description}
                  </p>
                  <p className="flex items-center gap-1.5 text-xs text-slate-400">
                    <Clock className="h-3.5 w-3.5" />
                    Assessed on {new Date(c.created_at).toLocaleString()} · Case ID: {c.id}
                  </p>
                </div>

                <div className="flex shrink-0 items-center gap-2">
                  <Button
                    size="sm"
                    variant="secondary"
                    onClick={() => handleReopen(c.id)}
                  >
                    Reopen
                    <ArrowUpRight className="h-3.5 w-3.5" />
                  </Button>
                  <Button
                    size="sm"
                    variant="outline"
                    aria-label={`Delete case ${c.title}`}
                    onClick={() => handleDelete(c.id)}
                  >
                    <Trash2 className="h-3.5 w-3.5 text-rose-600" />
                  </Button>
                </div>
              </CardContent>
            </Card>
          ))}
        </div>
      )}
    </div>
  );
}
