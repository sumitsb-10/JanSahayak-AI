export interface CitizenProfileInput {
  full_name?: string;
  age?: number;
  gender?: string;
  category?: string;
  state?: string;
  area_type?: string;
  household_size?: number;
  occupation?: string;
  annual_income?: string;
  education_level?: string;
  has_aadhaar?: boolean;
  has_bank_account?: boolean;
  available_documents: string[];
  circumstances: string[];
}

export interface QueryRequest {
  description: string;
  profile?: CitizenProfileInput;
  save_case?: boolean;
  case_title?: string;
}

export interface CriterionEvidence {
  criterion_id: string;
  citizen_info: string;
  scheme_requirement: string;
  status: 'matched' | 'unmatched' | 'needs_info' | string;
  source_quotation: string;
  document_name: string;
  page_number?: number | null;
  section_heading: string;
}

export interface EligibilityResult {
  scheme_id: string;
  scheme_title: string;
  ministry: string;
  eligible: boolean;
  confidence: 'high' | 'medium' | 'low' | string;
  matched_criteria: string[];
  disqualifiers: string[];
  notes: string;
  needs_more_info: boolean;
  data_completeness: number;
  official_url: string;
  document_name: string;
  criteria_evidence: CriterionEvidence[];
}

export interface ApplicationGuide {
  scheme_id: string;
  scheme_title: string;
  ministry: string;
  required_documents: string[];
  application_steps: string[];
  apply_url: string;
  helpline: string;
  estimated_time: string;
  tips: string[];
  matched_criteria: string[];
  notes: string;
}

export interface NavigatorResponse {
  plain_summary: string;
  eligible_scheme_count: number;
  scheme_titles: string[];
  application_guides: ApplicationGuide[];
  eligibility_results: EligibilityResult[];
  case_id?: string | null;
}

export interface HealthResponse {
  status: string;
  version: string;
  indexed_schemes: number | null;
}

export interface SchemeDetail {
  id: string;
  title: string;
  ministry: string;
  tags: string;
  category: string;
  jurisdiction: 'Central' | 'State' | string;
  official_url: string;
  helpline: string;
  overview: string;
  eligibility_criteria: string[];
  required_documents: string[];
  application_steps: string[];
  content: string;
}

export interface SchemesListResponse {
  count: number;
  schemes: SchemeDetail[];
}

export interface CaseSummary {
  id: string;
  created_at: string;
  updated_at: string;
  title: string;
  status: string;
  description: string;
  citizen_profile?: CitizenProfileInput | null;
  eligible_scheme_count: number;
}

export interface CaseDetail extends CaseSummary {
  result: NavigatorResponse;
}
