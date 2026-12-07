import React, { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { ArrowLeft, ArrowRight, CheckCircle2, Loader2 } from 'lucide-react';
import { apiClient } from '../api/client';
import { useAppState } from '../context/AppStateContext';
import type { CitizenProfileInput } from '../types/api';
import { Button, Card, CardContent, ProgressBar } from '../components/ui';

const STEPS = [
  'Basic Information',
  'Location & Household',
  'Occupation & Income',
  'Education & Circumstances',
];

const INDIAN_STATES = [
  'Andhra Pradesh', 'Assam', 'Bihar', 'Chhattisgarh', 'Delhi', 'Gujarat',
  'Haryana', 'Himachal Pradesh', 'Jharkhand', 'Karnataka', 'Kerala',
  'Madhya Pradesh', 'Maharashtra', 'Odisha', 'Punjab', 'Rajasthan',
  'Tamil Nadu', 'Telangana', 'Uttar Pradesh', 'Uttarakhand', 'West Bengal', 'Other',
];

const COMMON_DOCUMENTS = [
  'Aadhaar Card',
  'Bank Passbook / Account',
  'Ration Card / BPL Card',
  'Income Certificate',
  'Caste Certificate',
  'Land Ownership Records',
  'Birth Certificate',
  'Electricity Bill',
];

const CIRCUMSTANCES = [
  'Kutcha or dilapidated house',
  'No LPG gas connection',
  'Pregnant or lactating mother in household',
  'Girl child under 10 years old',
  'Senior citizen (60+) in household',
  'Looking to start or grow a micro-business',
  'Student pursuing higher education',
  'Unorganised sector / daily wage worker',
];

export function CitizenProfilePage() {
  const navigate = useNavigate();
  const {
    setActiveResult,
    setActiveProfile,
    setActiveDescription,
    setActiveCaseId,
    setCheckedDocumentsMap,
  } = useAppState();

  const [step, setStep] = useState(0);
  const [submitting, setSubmitting] = useState(false);
  const [error, setError] = useState<string | null>(null);
  const [validationError, setValidationError] = useState<string | null>(null);

  const [form, setForm] = useState<CitizenProfileInput>({
    full_name: '',
    age: undefined,
    gender: '',
    category: '',
    state: '',
    area_type: '',
    household_size: undefined,
    occupation: '',
    annual_income: '',
    education_level: '',
    has_aadhaar: true,
    has_bank_account: true,
    available_documents: ['Aadhaar Card', 'Bank Passbook / Account'],
    circumstances: [],
  });

  const [additionalNotes, setAdditionalNotes] = useState('');

  const toggleArrayValue = (field: 'available_documents' | 'circumstances', val: string) => {
    setForm((prev) => {
      const exists = prev[field].includes(val);
      return {
        ...prev,
        [field]: exists
          ? prev[field].filter((item) => item !== val)
          : [...prev[field], val],
      };
    });
  };

  const validateStep = (currentStep: number): string | null => {
    if (currentStep === 0) {
      if (!form.age || form.age < 1 || form.age > 120) {
        return 'Please enter a valid age between 1 and 120.';
      }
      if (!form.gender) return 'Please select a gender.';
      if (!form.category) return 'Please select a social category.';
    }
    if (currentStep === 1) {
      if (!form.state) return 'Please select your State or UT.';
      if (!form.area_type) return 'Please select Rural or Urban area.';
    }
    if (currentStep === 2) {
      if (!form.occupation?.trim()) return 'Please enter your primary occupation.';
      if (!form.annual_income) return 'Please select your annual household income range.';
    }
    return null;
  };

  const handleNext = () => {
    const err = validateStep(step);
    if (err) {
      setValidationError(err);
      return;
    }
    setValidationError(null);
    setStep((s) => Math.min(STEPS.length - 1, s + 1));
  };

  const handleBack = () => {
    setValidationError(null);
    setStep((s) => Math.max(0, s - 1));
  };

  const buildDescription = (): string => {
    const parts = [
      `I am a ${form.age}-year-old ${form.gender} from a ${form.area_type?.toLowerCase()} area in ${form.state}, belonging to the ${form.category} category.`,
      `My occupation is ${form.occupation} and my annual household income is ${form.annual_income}.`,
    ];
    if (form.household_size) {
      parts.push(`Household size: ${form.household_size} members.`);
    }
    if (form.education_level) {
      parts.push(`Education level: ${form.education_level}.`);
    }
    if (form.available_documents.length > 0) {
      parts.push(`Available documents: ${form.available_documents.join(', ')}.`);
    }
    if (form.circumstances.length > 0) {
      parts.push(`Relevant circumstances: ${form.circumstances.join('; ')}.`);
    }
    if (additionalNotes.trim()) {
      parts.push(additionalNotes.trim());
    }
    return parts.join(' ');
  };

  const handleSubmit = async (e: React.SyntheticEvent) => {
    e.preventDefault();
    const err = validateStep(step);
    if (err) {
      setValidationError(err);
      return;
    }

    setValidationError(null);
    setError(null);
    setSubmitting(true);

    const description = buildDescription();
    const docMap: Record<string, boolean> = {};
    for (const d of form.available_documents) {
      docMap[d] = true;
    }

    try {
      const response = await apiClient.runAssessment({
        description,
        profile: form,
        save_case: true,
        case_title: form.full_name?.trim()
          ? `${form.full_name.trim()} — ${form.occupation}`
          : `${form.occupation} (${form.state})`,
      });

      setActiveProfile(form);
      setActiveDescription(description);
      setActiveResult(response);
      setActiveCaseId(response.case_id || null);
      setCheckedDocumentsMap(docMap);
      navigate('/results');
    } catch (err) {
      setError(
        err instanceof Error
          ? err.message
          : 'Failed to run eligibility assessment. Ensure the backend server is running.'
      );
    } finally {
      setSubmitting(false);
    }
  };

  const progressPct = ((step + 1) / STEPS.length) * 100;

  return (
    <div className="mx-auto max-w-3xl space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-[#0f2744]">Citizen Profile Assessment</h1>
        <p className="mt-1 text-sm text-slate-600">
          Provide only the required eligibility details. Your profile is evaluated against indexed government scheme rules.
        </p>
      </div>

      {/* Progress Header */}
      <Card>
        <CardContent className="py-4">
          <div className="mb-2 flex items-center justify-between text-xs font-medium text-slate-600">
            <span>
              Step {step + 1} of {STEPS.length}: <strong className="text-[#0f2744]">{STEPS[step]}</strong>
            </span>
            <span>{Math.round(progressPct)}%</span>
          </div>
          <ProgressBar value={progressPct} />
          <div className="mt-3 grid grid-cols-4 gap-2">
            {STEPS.map((label, idx) => (
              <button
                key={label}
                type="button"
                onClick={() => {
                  if (idx < step) setStep(idx);
                }}
                disabled={idx > step}
                className={`text-left text-[11px] font-medium transition-colors ${
                  idx === step
                    ? 'text-[#0f2744]'
                    : idx < step
                    ? 'text-[#0d9488] hover:underline'
                    : 'text-slate-400'
                }`}
              >
                {idx + 1}. {label}
              </button>
            ))}
          </div>
        </CardContent>
      </Card>

      {validationError && (
        <div className="rounded-lg border border-amber-200 bg-amber-50 px-4 py-3 text-sm text-amber-800">
          {validationError}
        </div>
      )}

      {error && (
        <div className="rounded-lg border border-rose-200 bg-rose-50 px-4 py-3 text-sm text-rose-800">
          {error}
        </div>
      )}

      <form onSubmit={handleSubmit}>
        <Card>
          <CardContent className="space-y-5">
            {step === 0 && (
              <>
                <div className="grid gap-4 sm:grid-cols-2">
                  <div>
                    <label className="block text-sm font-medium text-slate-700">
                      Applicant Name <span className="text-xs text-slate-400">(Optional, for case label)</span>
                    </label>
                    <input
                      type="text"
                      value={form.full_name || ''}
                      onChange={(e) => setForm({ ...form, full_name: e.target.value })}
                      placeholder="e.g. Sunita Devi"
                      className="mt-1.5 w-full rounded-lg border border-slate-300 px-3 py-2 text-sm focus:border-[#0d9488] focus:outline-none focus:ring-2 focus:ring-[#0d9488]/20"
                    />
                  </div>
                  <div>
                    <label className="block text-sm font-medium text-slate-700">
                      Age <span className="text-rose-600">*</span>
                    </label>
                    <input
                      type="number"
                      min={1}
                      max={120}
                      required
                      value={form.age ?? ''}
                      onChange={(e) =>
                        setForm({ ...form, age: e.target.value ? Number(e.target.value) : undefined })
                      }
                      placeholder="e.g. 34"
                      className="mt-1.5 w-full rounded-lg border border-slate-300 px-3 py-2 text-sm focus:border-[#0d9488] focus:outline-none focus:ring-2 focus:ring-[#0d9488]/20"
                    />
                  </div>
                </div>

                <div className="grid gap-4 sm:grid-cols-2">
                  <div>
                    <label className="block text-sm font-medium text-slate-700">
                      Gender <span className="text-rose-600">*</span>
                    </label>
                    <select
                      value={form.gender || ''}
                      onChange={(e) => setForm({ ...form, gender: e.target.value })}
                      className="mt-1.5 w-full rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm focus:border-[#0d9488] focus:outline-none focus:ring-2 focus:ring-[#0d9488]/20"
                    >
                      <option value="">Select gender</option>
                      <option value="Woman">Woman</option>
                      <option value="Man">Man</option>
                      <option value="Other">Other</option>
                    </select>
                  </div>

                  <div>
                    <label className="block text-sm font-medium text-slate-700">
                      Social Category <span className="text-rose-600">*</span>
                    </label>
                    <select
                      value={form.category || ''}
                      onChange={(e) => setForm({ ...form, category: e.target.value })}
                      className="mt-1.5 w-full rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm focus:border-[#0d9488] focus:outline-none focus:ring-2 focus:ring-[#0d9488]/20"
                    >
                      <option value="">Select category</option>
                      <option value="General">General</option>
                      <option value="OBC">OBC</option>
                      <option value="SC">SC</option>
                      <option value="ST">ST</option>
                      <option value="EWS">EWS</option>
                    </select>
                  </div>
                </div>
              </>
            )}

            {step === 1 && (
              <>
                <div className="grid gap-4 sm:grid-cols-2">
                  <div>
                    <label className="block text-sm font-medium text-slate-700">
                      State / Union Territory <span className="text-rose-600">*</span>
                    </label>
                    <select
                      value={form.state || ''}
                      onChange={(e) => setForm({ ...form, state: e.target.value })}
                      className="mt-1.5 w-full rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm focus:border-[#0d9488] focus:outline-none focus:ring-2 focus:ring-[#0d9488]/20"
                    >
                      <option value="">Select State / UT</option>
                      {INDIAN_STATES.map((st) => (
                        <option key={st} value={st}>
                          {st}
                        </option>
                      ))}
                    </select>
                  </div>

                  <div>
                    <label className="block text-sm font-medium text-slate-700">
                      Residence Area <span className="text-rose-600">*</span>
                    </label>
                    <div className="mt-1.5 grid grid-cols-2 gap-3">
                      {['Rural', 'Urban'].map((area) => (
                        <button
                          key={area}
                          type="button"
                          onClick={() => setForm({ ...form, area_type: area })}
                          className={`rounded-lg border px-4 py-2 text-sm font-medium transition-colors ${
                            form.area_type === area
                              ? 'border-[#0f2744] bg-[#0f2744] text-white'
                              : 'border-slate-300 bg-white text-slate-700 hover:bg-slate-50'
                          }`}
                        >
                          {area}
                        </button>
                      ))}
                    </div>
                  </div>
                </div>

                <div className="sm:w-1/2">
                  <label className="block text-sm font-medium text-slate-700">
                    Household Size <span className="text-xs text-slate-400">(Optional)</span>
                  </label>
                  <input
                    type="number"
                    min={1}
                    max={25}
                    value={form.household_size ?? ''}
                    onChange={(e) =>
                      setForm({
                        ...form,
                        household_size: e.target.value ? Number(e.target.value) : undefined,
                      })
                    }
                    placeholder="e.g. 4"
                    className="mt-1.5 w-full rounded-lg border border-slate-300 px-3 py-2 text-sm focus:border-[#0d9488] focus:outline-none focus:ring-2 focus:ring-[#0d9488]/20"
                  />
                </div>
              </>
            )}

            {step === 2 && (
              <>
                <div className="grid gap-4 sm:grid-cols-2">
                  <div>
                    <label className="block text-sm font-medium text-slate-700">
                      Primary Occupation <span className="text-rose-600">*</span>
                    </label>
                    <input
                      type="text"
                      value={form.occupation || ''}
                      onChange={(e) => setForm({ ...form, occupation: e.target.value })}
                      placeholder="e.g. Small farmer, Street vendor, Student, Carpenter"
                      className="mt-1.5 w-full rounded-lg border border-slate-300 px-3 py-2 text-sm focus:border-[#0d9488] focus:outline-none focus:ring-2 focus:ring-[#0d9488]/20"
                    />
                  </div>

                  <div>
                    <label className="block text-sm font-medium text-slate-700">
                      Annual Household Income <span className="text-rose-600">*</span>
                    </label>
                    <select
                      value={form.annual_income || ''}
                      onChange={(e) => setForm({ ...form, annual_income: e.target.value })}
                      className="mt-1.5 w-full rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm focus:border-[#0d9488] focus:outline-none focus:ring-2 focus:ring-[#0d9488]/20"
                    >
                      <option value="">Select income range</option>
                      <option value="Below Rs. 1 lakh (BPL)">Below Rs. 1 lakh (BPL)</option>
                      <option value="Rs. 1 lakh – Rs. 2.5 lakh">Rs. 1 lakh – Rs. 2.5 lakh</option>
                      <option value="Rs. 2.5 lakh – Rs. 5 lakh">Rs. 2.5 lakh – Rs. 5 lakh</option>
                      <option value="Rs. 5 lakh – Rs. 8 lakh">Rs. 5 lakh – Rs. 8 lakh</option>
                      <option value="Above Rs. 8 lakh">Above Rs. 8 lakh</option>
                    </select>
                  </div>
                </div>
              </>
            )}

            {step === 3 && (
              <>
                <div>
                  <label className="block text-sm font-medium text-slate-700">
                    Education Level <span className="text-xs text-slate-400">(Optional)</span>
                  </label>
                  <select
                    value={form.education_level || ''}
                    onChange={(e) => setForm({ ...form, education_level: e.target.value })}
                    className="mt-1.5 w-full rounded-lg border border-slate-300 bg-white px-3 py-2 text-sm focus:border-[#0d9488] focus:outline-none focus:ring-2 focus:ring-[#0d9488]/20 sm:w-1/2"
                  >
                    <option value="">Select education level</option>
                    <option value="No formal schooling">No formal schooling</option>
                    <option value="Up to Class 10">Up to Class 10</option>
                    <option value="Class 12 passed">Class 12 passed</option>
                    <option value="Undergraduate / Diploma">Undergraduate / Diploma</option>
                    <option value="Postgraduate or higher">Postgraduate or higher</option>
                  </select>
                </div>

                <div>
                  <label className="block text-sm font-medium text-slate-700">
                    Documents Currently Available
                  </label>
                  <div className="mt-2 grid gap-2 sm:grid-cols-2">
                    {COMMON_DOCUMENTS.map((doc) => {
                      const checked = form.available_documents.includes(doc);
                      return (
                        <label
                          key={doc}
                          className={`flex cursor-pointer items-center gap-2.5 rounded-lg border px-3 py-2 text-sm transition-colors ${
                            checked
                              ? 'border-[#0d9488] bg-teal-50/60 text-[#0f2744]'
                              : 'border-slate-200 bg-white text-slate-700 hover:bg-slate-50'
                          }`}
                        >
                          <input
                            type="checkbox"
                            checked={checked}
                            onChange={() => toggleArrayValue('available_documents', doc)}
                            className="h-4 w-4 rounded border-slate-300 text-[#0d9488]"
                          />
                          <span>{doc}</span>
                        </label>
                      );
                    })}
                  </div>
                </div>

                <div>
                  <label className="block text-sm font-medium text-slate-700">
                    Relevant Household Circumstances
                  </label>
                  <div className="mt-2 grid gap-2 sm:grid-cols-2">
                    {CIRCUMSTANCES.map((circ) => {
                      const checked = form.circumstances.includes(circ);
                      return (
                        <label
                          key={circ}
                          className={`flex cursor-pointer items-center gap-2.5 rounded-lg border px-3 py-2 text-sm transition-colors ${
                            checked
                              ? 'border-[#0f2744] bg-slate-100 text-[#0f2744]'
                              : 'border-slate-200 bg-white text-slate-700 hover:bg-slate-50'
                          }`}
                        >
                          <input
                            type="checkbox"
                            checked={checked}
                            onChange={() => toggleArrayValue('circumstances', circ)}
                            className="h-4 w-4 rounded border-slate-300 text-[#0f2744]"
                          />
                          <span>{circ}</span>
                        </label>
                      );
                    })}
                  </div>
                </div>

                <div>
                  <label className="block text-sm font-medium text-slate-700">
                    Additional Context <span className="text-xs text-slate-400">(Optional)</span>
                  </label>
                  <textarea
                    rows={3}
                    value={additionalNotes}
                    onChange={(e) => setAdditionalNotes(e.target.value)}
                    placeholder="e.g. Owns 2 acres of agricultural land, or has a municipality vending ID card..."
                    className="mt-1.5 w-full rounded-lg border border-slate-300 px-3 py-2 text-sm focus:border-[#0d9488] focus:outline-none focus:ring-2 focus:ring-[#0d9488]/20"
                  />
                </div>
              </>
            )}

            {/* Navigation Footer */}
            <div className="flex items-center justify-between border-t border-slate-100 pt-4">
              <Button
                type="button"
                variant="outline"
                onClick={handleBack}
                disabled={step === 0 || submitting}
              >
                <ArrowLeft className="h-4 w-4" />
                Back
              </Button>

              {step < STEPS.length - 1 ? (
                <Button type="button" variant="primary" onClick={handleNext}>
                  Continue
                  <ArrowRight className="h-4 w-4" />
                </Button>
              ) : (
                <Button
                  type="button"
                  variant="secondary"
                  disabled={submitting}
                  onClick={handleSubmit}
                >
                  {submitting ? (
                    <>
                      <Loader2 className="h-4 w-4 animate-spin" />
                      Running AI Assessment...
                    </>
                  ) : (
                    <>
                      <CheckCircle2 className="h-4 w-4" />
                      Run Eligibility Assessment
                    </>
                  )}
                </Button>
              )}
            </div>
          </CardContent>
        </Card>
      </form>
    </div>
  );
}
