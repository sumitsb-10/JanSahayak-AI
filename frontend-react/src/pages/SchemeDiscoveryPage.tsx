import { useEffect, useMemo, useState } from 'react';
import { useSearchParams } from 'react-router-dom';
import {
  Building2,
  ExternalLink,
  Phone,
  Search,
  X,
} from 'lucide-react';
import { apiClient } from '../api/client';
import { useAppState } from '../context/AppStateContext';
import type { SchemeDetail } from '../types/api';
import { Badge, Button, Card, CardContent, CardHeader } from '../components/ui';

export function SchemeDiscoveryPage() {
  const [searchParams, setSearchParams] = useSearchParams();
  const { recordViewedScheme } = useAppState();

  const [schemes, setSchemes] = useState<SchemeDetail[]>([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState<string | null>(null);

  const [query, setQuery] = useState('');
  const [selectedCategory, setSelectedCategory] = useState('All');
  const [selectedJurisdiction, setSelectedJurisdiction] = useState('All');
  const [activeScheme, setActiveScheme] = useState<SchemeDetail | null>(null);

  useEffect(() => {
    let mounted = true;
    setLoading(true);
    apiClient
      .getSchemes()
      .then((res) => {
        if (!mounted) return;
        const list = res.schemes || [];
        setSchemes(list);
        const preselected = searchParams.get('selected');
        if (preselected) {
          const found = list.find((s) => s.id === preselected);
          if (found) setActiveScheme(found);
        }
        setError(null);
      })
      .catch((err) => {
        if (!mounted) return;
        setError(err instanceof Error ? err.message : 'Unable to load schemes.');
      })
      .finally(() => {
        if (mounted) setLoading(false);
      });
    return () => {
      mounted = false;
    };
  }, [searchParams]);

  const categories = useMemo(() => {
    const set = new Set<string>(schemes.map((s) => s.category || 'Social Welfare'));
    return ['All', ...Array.from(set).sort()];
  }, [schemes]);

  const filtered = useMemo(() => {
    const q = query.trim().toLowerCase();
    return schemes.filter((s) => {
      const matchesCat = selectedCategory === 'All' || s.category === selectedCategory;
      const matchesJur =
        selectedJurisdiction === 'All' || s.jurisdiction === selectedJurisdiction;
      const matchesQuery =
        !q ||
        s.title.toLowerCase().includes(q) ||
        s.ministry.toLowerCase().includes(q) ||
        s.tags.toLowerCase().includes(q) ||
        s.overview.toLowerCase().includes(q);
      return matchesCat && matchesJur && matchesQuery;
    });
  }, [schemes, query, selectedCategory, selectedJurisdiction]);

  const handleSelectScheme = (scheme: SchemeDetail) => {
    setActiveScheme(scheme);
    recordViewedScheme(scheme);
    setSearchParams({ selected: scheme.id });
  };

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-[#0f2744]">Scheme Discovery</h1>
        <p className="mt-1 text-sm text-slate-600">
          Explore indexed Central and State welfare schemes, eligibility rules, and official portals.
        </p>
      </div>

      {/* Search & Filters */}
      <Card>
        <CardContent className="space-y-4">
          <div className="grid gap-3 md:grid-cols-4">
            <div className="relative md:col-span-2">
              <Search className="pointer-events-none absolute top-2.5 left-3 h-4 w-4 text-slate-400" />
              <input
                type="text"
                value={query}
                onChange={(e) => setQuery(e.target.value)}
                placeholder="Search by scheme name, ministry, keyword..."
                aria-label="Search schemes"
                className="w-full rounded-lg border border-slate-300 py-2 pr-3 pl-9 text-sm focus:border-[#0d9488] focus:outline-none focus:ring-2 focus:ring-[#0d9488]/20"
              />
            </div>
            <div>
              <select
                value={selectedCategory}
                onChange={(e) => setSelectedCategory(e.target.value)}
                aria-label="Filter by category"
                className="w-full rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm focus:border-[#0d9488] focus:outline-none"
              >
                {categories.map((cat) => (
                  <option key={cat} value={cat}>
                    {cat === 'All' ? 'All Categories' : cat}
                  </option>
                ))}
              </select>
            </div>
            <div>
              <select
                value={selectedJurisdiction}
                onChange={(e) => setSelectedJurisdiction(e.target.value)}
                aria-label="Filter by jurisdiction"
                className="w-full rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm focus:border-[#0d9488] focus:outline-none"
              >
                <option value="All">All Jurisdictions</option>
                <option value="Central">Central Schemes</option>
                <option value="State">State Schemes</option>
              </select>
            </div>
          </div>
          <div className="text-xs text-slate-500">
            Showing {filtered.length} of {schemes.length} indexed schemes
          </div>
        </CardContent>
      </Card>

      {error && (
        <div className="rounded-lg border border-rose-200 bg-rose-50 px-4 py-3 text-sm text-rose-800">
          {error}
        </div>
      )}

      {loading ? (
        <div className="grid gap-4 sm:grid-cols-2 lg:grid-cols-3">
          {[1, 2, 3, 4, 5, 6].map((n) => (
            <Card key={n} className="h-44 animate-pulse bg-slate-100" />
          ))}
        </div>
      ) : filtered.length === 0 ? (
        <Card>
          <CardContent className="py-12 text-center">
            <p className="text-sm font-medium text-slate-700">
              No schemes match your current filters.
            </p>
            <Button
              size="sm"
              variant="outline"
              className="mt-3"
              onClick={() => {
                setQuery('');
                setSelectedCategory('All');
                setSelectedJurisdiction('All');
              }}
            >
              Reset Filters
            </Button>
          </CardContent>
        </Card>
      ) : (
        <div className="grid gap-6 lg:grid-cols-3">
          {/* Scheme Cards */}
          <div className={activeScheme ? 'space-y-4 lg:col-span-2' : 'grid gap-4 sm:grid-cols-2 lg:col-span-3 lg:grid-cols-3'}>
            {filtered.map((s) => {
              const isSelected = activeScheme?.id === s.id;
              return (
                <Card
                  key={s.id}
                  className={`flex flex-col justify-between transition-all ${
                    isSelected ? 'border-[#0d9488] ring-2 ring-[#0d9488]/20' : 'hover:border-slate-300'
                  }`}
                >
                  <CardContent className="flex h-full flex-col justify-between space-y-4">
                    <div>
                      <div className="flex flex-wrap items-center gap-2">
                        <Badge variant={s.jurisdiction === 'Central' ? 'navy' : 'teal'}>
                          {s.jurisdiction}
                        </Badge>
                        <Badge variant="default">{s.category}</Badge>
                      </div>
                      <h2 className="mt-3 text-base font-semibold text-[#0f2744]">
                        {s.title}
                      </h2>
                      <p className="mt-1 flex items-center gap-1.5 text-xs text-slate-500">
                        <Building2 className="h-3.5 w-3.5 shrink-0" />
                        <span>{s.ministry}</span>
                      </p>
                      <p className="mt-2.5 line-clamp-3 text-sm text-slate-600">
                        {s.overview}
                      </p>
                    </div>

                    <div className="flex items-center justify-between border-t border-slate-100 pt-3">
                      <Button
                        size="sm"
                        variant={isSelected ? 'secondary' : 'outline'}
                        onClick={() => handleSelectScheme(s)}
                      >
                        {isSelected ? 'Viewing Details' : 'View Details'}
                      </Button>
                      {s.official_url && (
                        <a
                          href={s.official_url}
                          target="_blank"
                          rel="noreferrer"
                          className="inline-flex items-center gap-1 text-xs font-medium text-[#0d9488] hover:underline"
                        >
                          Official Portal
                          <ExternalLink className="h-3 w-3" />
                        </a>
                      )}
                    </div>
                  </CardContent>
                </Card>
              );
            })}
          </div>

          {/* Selected Scheme Detail Panel */}
          {activeScheme && (
            <Card className="h-fit lg:sticky lg:top-6">
              <CardHeader className="flex items-start justify-between gap-2">
                <div>
                  <Badge variant="navy">{activeScheme.jurisdiction}</Badge>
                  <h2 className="mt-2 text-lg font-bold text-[#0f2744]">
                    {activeScheme.title}
                  </h2>
                  <p className="text-xs text-slate-500">{activeScheme.ministry}</p>
                </div>
                <button
                  type="button"
                  onClick={() => {
                    setActiveScheme(null);
                    setSearchParams({});
                  }}
                  aria-label="Close scheme details"
                  className="rounded-lg p-1 text-slate-400 hover:bg-slate-100 hover:text-slate-700"
                >
                  <X className="h-4 w-4" />
                </button>
              </CardHeader>
              <CardContent className="space-y-4 text-sm">
                <div>
                  <h3 className="text-xs font-semibold uppercase tracking-wider text-slate-500">
                    Overview
                  </h3>
                  <p className="mt-1 text-slate-700">{activeScheme.overview}</p>
                </div>

                {activeScheme.eligibility_criteria.length > 0 && (
                  <div>
                    <h3 className="text-xs font-semibold uppercase tracking-wider text-slate-500">
                      Key Eligibility Criteria
                    </h3>
                    <ul className="mt-1.5 list-disc space-y-1 pl-4 text-xs text-slate-700">
                      {activeScheme.eligibility_criteria.slice(0, 6).map((c, idx) => (
                        <li key={idx}>{c}</li>
                      ))}
                    </ul>
                  </div>
                )}

                {activeScheme.required_documents.length > 0 && (
                  <div>
                    <h3 className="text-xs font-semibold uppercase tracking-wider text-slate-500">
                      Required Documents
                    </h3>
                    <ul className="mt-1.5 list-disc space-y-1 pl-4 text-xs text-slate-700">
                      {activeScheme.required_documents.map((d, idx) => (
                        <li key={idx}>{d}</li>
                      ))}
                    </ul>
                  </div>
                )}

                <div className="space-y-2 border-t border-slate-100 pt-3">
                  {activeScheme.helpline && (
                    <div className="flex items-center gap-2 text-xs text-slate-600">
                      <Phone className="h-3.5 w-3.5 text-[#0d9488]" />
                      <span>Helpline: {activeScheme.helpline}</span>
                    </div>
                  )}
                  {activeScheme.official_url && (
                    <a
                      href={activeScheme.official_url}
                      target="_blank"
                      rel="noreferrer"
                      className="inline-flex w-full items-center justify-center gap-2 rounded-lg bg-[#0f2744] px-4 py-2 text-xs font-medium text-white hover:bg-[#173a64]"
                    >
                      Visit Official Source
                      <ExternalLink className="h-3.5 w-3.5" />
                    </a>
                  )}
                </div>
              </CardContent>
            </Card>
          )}
        </div>
      )}
    </div>
  );
}
