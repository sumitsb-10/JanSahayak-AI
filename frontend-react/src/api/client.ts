import type {
  CaseDetail,
  CaseSummary,
  HealthResponse,
  NavigatorResponse,
  QueryRequest,
  SchemeDetail,
  SchemesListResponse,
} from '../types/api';

export const API_BASE_URL =
  import.meta.env.VITE_API_BASE_URL?.replace(/\/+$/, '') || 'http://localhost:8000';

export class ApiError extends Error {
  status: number;
  constructor(message: string, status: number) {
    super(message);
    this.name = 'ApiError';
    this.status = status;
  }
}

async function request<T>(
  path: string,
  options: RequestInit & { timeoutMs?: number } = {}
): Promise<T> {
  const { timeoutMs = 120000, ...fetchOptions } = options;
  const controller = new AbortController();
  const timer = setTimeout(() => controller.abort(), timeoutMs);

  try {
    const res = await fetch(`${API_BASE_URL}${path}`, {
      ...fetchOptions,
      signal: controller.signal,
      headers: {
        'Content-Type': 'application/json',
        ...(fetchOptions.headers || {}),
      },
    });

    if (!res.ok) {
      let detail = `Request failed with status ${res.status}`;
      try {
        const body = await res.json();
        if (body?.detail) {
          detail = typeof body.detail === 'string' ? body.detail : JSON.stringify(body.detail);
        }
      } catch {
        // ignore JSON parse errors
      }
      throw new ApiError(detail, res.status);
    }

    return (await res.json()) as T;
  } catch (err) {
    if (err instanceof ApiError) throw err;
    if (err instanceof DOMException && err.name === 'AbortError') {
      throw new ApiError('Request timed out. The AI pipeline is taking longer than expected.', 408);
    }
    throw new ApiError(
      err instanceof Error ? err.message : 'Unable to reach JanSahayak backend service.',
      0
    );
  } finally {
    clearTimeout(timer);
  }
}

export const apiClient = {
  getHealth: () => request<HealthResponse>('/health', { timeoutMs: 10000 }),

  getSchemes: () => request<SchemesListResponse>('/schemes', { timeoutMs: 15000 }),

  getSchemeById: (id: string) =>
    request<SchemeDetail>(`/schemes/${encodeURIComponent(id)}`, { timeoutMs: 15000 }),

  runAssessment: (payload: QueryRequest) =>
    request<NavigatorResponse>('/query', {
      method: 'POST',
      body: JSON.stringify(payload),
      timeoutMs: 180000,
    }),

  listCases: () => request<CaseSummary[]>('/cases', { timeoutMs: 15000 }),

  getCase: (caseId: string) =>
    request<CaseDetail>(`/cases/${encodeURIComponent(caseId)}`, { timeoutMs: 15000 }),

  deleteCase: (caseId: string) =>
    request<{ deleted: boolean; id: string }>(`/cases/${encodeURIComponent(caseId)}`, {
      method: 'DELETE',
      timeoutMs: 15000,
    }),
};
