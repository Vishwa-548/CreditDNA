import { useState } from 'react';
import { useNavigate } from 'react-router-dom';
import axios from 'axios';
import { submitMSMEProfile } from '../lib/api';
import { useAuth } from '../contexts/AuthContext';
import Select from '../components/Select';
import type { MSMEProfileForm } from '../lib/types';

const INDUSTRIES = [
  { value: 'retail', label: 'Retail Trade' },
  { value: 'manufacturing', label: 'Manufacturing' },
  { value: 'food_beverage', label: 'Food & Beverage' },
  { value: 'construction', label: 'Construction' },
  { value: 'technology', label: 'Technology' },
  { value: 'professional_services', label: 'Professional Services' },
  { value: 'healthcare', label: 'Healthcare' },
  { value: 'transportation', label: 'Transportation' },
  { value: 'wholesale_trade', label: 'Wholesale Trade' },
  { value: 'agriculture', label: 'Agriculture' },
  { value: 'hospitality', label: 'Hospitality' },
  { value: 'other_services', label: 'Other Services' },
];

const BUSINESS_TYPES = [
  { value: 'Sole Proprietorship', label: 'Sole Proprietorship' },
  { value: 'Partnership', label: 'Partnership' },
  { value: 'Private Limited', label: 'Private Limited Company' },
  { value: 'LLP', label: 'Limited Liability Partnership (LLP)' },
  { value: 'One Person Company', label: 'One Person Company (OPC)' },
  { value: 'Public Limited', label: 'Public Limited Company' },
  { value: 'Other', label: 'Other' },
];

// Editable demo presets (Business Info + Financial Information steps) — the
// user reviews and updates these with their actual details before submitting.
const DEFAULT_FORM: MSMEProfileForm = {
  business_name: 'Sri Lakshmi Tea Stall', business_type: 'Sole Proprietorship',
  business_registration_number: 'DEMO-TN-BIZ-2026-00128',
  pan: 'ABCDE1234F', gstin: '33ABCDE1234F1Z5', address_line: 'No. 24, Market Street, Alwarpet',
  state: 'Tamil Nadu', city: 'Chennai', pincode: '600018',
  industry: 'food_beverage', year_established: 2025, employee_count: 3,
  owner_name: 'R. Kumar', contact_number: '+919840012345', email: '',

  annual_revenue: 2500000,
  monthly_revenue: 200000,
  monthly_expenses: 120000,
  monthly_profit: 80000,
  existing_loan_amount: 500000,
  monthly_emi: 25000,
  outstanding_debt: 500000,
  avg_bank_balance: 200000,
  requested_loan_amount: 1000000,
  loan_term_months: 36,
};

type Step = 'business' | 'financial' | 'review';
const STEPS: { id: Step; label: string }[] = [
  { id: 'business', label: 'Business Info' },
  { id: 'financial', label: 'Financial Info' },
  { id: 'review', label: 'Review' },
];

function NumberField({ label, value, onChange, prefix, suffix, min = 0, max }: {
  label: string; value: number; onChange: (v: number) => void; prefix?: string; suffix?: string; min?: number; max?: number;
}) {
  return (
    <div style={{ marginBottom: 16 }}>
      <label className="field-label">{label}{suffix ? ` (${suffix})` : ''}</label>
      <div style={{ position: 'relative' }}>
        {prefix && (
          <span style={{ position: 'absolute', left: 14, top: '50%', transform: 'translateY(-50%)', color: 'rgba(196,199,200,0.5)', fontSize: 15 }}>{prefix}</span>
        )}
        <input
          type="number"
          className="ghost-input"
          style={{ paddingLeft: prefix ? 28 : 14 }}
          value={value}
          min={min}
          max={max}
          onChange={(e) => {
            const n = Number(e.target.value);
            const bounded = max != null ? Math.min(n, max) : n;
            onChange(Math.max(bounded, min));
          }}
        />
      </div>
    </div>
  );
}

function TextField({ label, value, onChange, placeholder, hint, uppercase, type = 'text' }: {
  label: string; value: string; onChange: (v: string) => void; placeholder?: string; hint?: string; uppercase?: boolean; type?: string;
}) {
  return (
    <div style={{ marginBottom: 16 }}>
      <label className="field-label">{label}</label>
      <input
        type={type}
        className="ghost-input"
        style={{ paddingLeft: 14, textTransform: uppercase ? 'uppercase' : 'none' }}
        value={value}
        placeholder={placeholder}
        onChange={(e) => onChange(uppercase ? e.target.value.toUpperCase() : e.target.value)}
      />
      {hint && <p className="font-label" style={{ fontSize: 10, color: 'rgba(196,199,200,0.4)', marginTop: 6, textTransform: 'none', letterSpacing: 0 }}>{hint}</p>}
    </div>
  );
}

function formatINR(value: number): string {
  return `₹${value.toLocaleString('en-IN')}`;
}

function ReviewRow({ label, value }: { label: string; value: string }) {
  return (
    <div style={{ display: 'flex', justifyContent: 'space-between', padding: '9px 0', borderBottom: '1px solid rgba(255,255,255,0.05)' }}>
      <span className="font-label" style={{ fontSize: 11, color: 'rgba(196,199,200,0.5)' }}>{label}</span>
      <span className="font-body" style={{ fontSize: 13, color: '#ffffff', textAlign: 'right' }}>{value || '—'}</span>
    </div>
  );
}

export default function MSMEProfilePage() {
  const navigate = useNavigate();
  const { user } = useAuth();
  const [step, setStep] = useState<Step>('business');
  const [form, setForm] = useState<MSMEProfileForm>({ ...DEFAULT_FORM, email: user?.email || '' });
  const [busy, setBusy] = useState(false);
  const [error, setError] = useState('');

  const set = <K extends keyof MSMEProfileForm>(key: K, value: MSMEProfileForm[K]) =>
    setForm((f) => ({ ...f, [key]: value }));

  const validateBusiness = (): string | null => {
    if (!form.business_name.trim()) return 'Business name is required.';
    if (!form.business_registration_number.trim()) return 'Business registration number is required.';
    if (!/^[A-Z]{5}[0-9]{4}[A-Z]$/.test(form.pan)) return 'PAN must be in the format ABCDE1234F.';
    if (form.gstin && form.gstin.length !== 15) return 'GSTIN must be 15 characters, or left blank if not applicable.';
    if (!form.address_line.trim() || !form.city.trim() || !form.state.trim() || !form.pincode.trim()) {
      return 'Complete business address is required.';
    }
    if (form.year_established < 1900 || form.year_established > new Date().getFullYear()) {
      return 'Enter a valid year established.';
    }
    if (!form.owner_name.trim()) return "Owner's name is required.";
    if (!form.contact_number.trim()) return 'Contact number is required.';
    if (!/^\S+@\S+\.\S+$/.test(form.email)) return 'Enter a valid email address.';
    return null;
  };

  const goToFinancial = () => {
    const err = validateBusiness();
    if (err) { setError(err); return; }
    setError('');
    setStep('financial');
  };

  const goToReview = () => {
    setError('');
    setStep('review');
  };

  const handleSubmit = async () => {
    setBusy(true);
    setError('');
    try {
      await submitMSMEProfile(form);
      navigate('/dashboard', { replace: true });
    } catch (err) {
      const detail = axios.isAxiosError(err) ? (err.response?.data as { detail?: string })?.detail : undefined;
      setError(
        typeof detail === 'string'
          ? detail
          : 'Could not submit your profile. Please check the values and try again.'
      );
    } finally {
      setBusy(false);
    }
  };

  const stepIndex = STEPS.findIndex((s) => s.id === step);

  return (
    <div className="page-root" style={{ minHeight: '100dvh', padding: '20px' }}>
      <div className="env-glow" />
      <link href="https://fonts.googleapis.com/css2?family=Material+Symbols+Outlined:wght,FILL@100..700,0..1&display=swap" rel="stylesheet" />

      <div style={{ width: '100%', maxWidth: 480, margin: '0 auto', zIndex: 1, position: 'relative', paddingBottom: 60 }}>
        <div className="anim-fade-up" style={{ textAlign: 'center', margin: '20px 0 24px' }}>
          <div style={{
            width: 56, height: 56, background: 'rgba(255,255,255,0.06)',
            border: '1px solid rgba(255,255,255,0.12)', borderRadius: 16,
            display: 'flex', alignItems: 'center', justifyContent: 'center', margin: '0 auto 16px',
          }}>
            <span className="material-symbols-outlined material-fill" style={{ fontSize: 26, color: '#ffb77d' }}>storefront</span>
          </div>
          <h1 className="font-headline" style={{ color: '#ffffff', marginBottom: 8 }}>Complete Your MSME KYC</h1>
          <p className="font-body" style={{ color: 'rgba(196,199,200,0.65)' }}>
            Business details → Financial details → Review → Submit.
          </p>
        </div>

        {/* Step indicator */}
        <div className="anim-fade-up delay-100" style={{ display: 'flex', gap: 8, marginBottom: 24 }}>
          {STEPS.map((s, i) => (
            <div key={s.id} style={{ flex: 1, textAlign: 'center' }}>
              <div style={{
                height: 4, borderRadius: 2, marginBottom: 8,
                background: i <= stepIndex ? '#ffb77d' : 'rgba(255,255,255,0.1)',
                transition: 'background 0.3s ease',
              }} />
              <span className="font-label" style={{ fontSize: 10, color: i <= stepIndex ? '#ffb77d' : 'rgba(196,199,200,0.4)' }}>{s.label}</span>
            </div>
          ))}
        </div>

        {error && (
          <div className="anim-slide-down" style={{
            background: 'rgba(255,180,171,0.08)', border: '1px solid rgba(255,180,171,0.2)',
            borderRadius: 10, padding: '10px 14px', color: '#ffb4ab', fontFamily: 'Manrope,sans-serif',
            fontSize: 13, marginBottom: 16,
          }}>
            {error}
          </div>
        )}

        {/* Step 1: Business Information */}
        {step === 'business' && (
          <div className="anim-fade-up">
            <div className="score-badge amber" style={{ display: 'inline-flex', marginBottom: 16 }}>
              <span className="material-symbols-outlined" style={{ fontSize: 14 }}>info</span>
              Demo values are pre-filled. Please review and update them with your actual information.
            </div>
            <div className="glass-panel" style={{ padding: 18, marginBottom: 20 }}>
              <TextField label="Business Name" value={form.business_name} onChange={(v) => set('business_name', v)} placeholder="e.g. Greenleaf Organic Foods" />
              <div style={{ marginBottom: 16 }}>
                <label className="field-label">Business Type</label>
                <Select value={form.business_type} onChange={(v) => set('business_type', v)} options={BUSINESS_TYPES} />
              </div>
              <TextField label="Registration No." value={form.business_registration_number} onChange={(v) => set('business_registration_number', v)} placeholder="CIN / registration number" />
              <TextField label="PAN" value={form.pan} onChange={(v) => set('pan', v)} placeholder="ABCDE1234F" hint="10-character business/proprietor PAN." uppercase />
              <TextField label="GSTIN" value={form.gstin} onChange={(v) => set('gstin', v)} placeholder="15-character GSTIN" hint="Leave blank if not GST-registered." uppercase />
              <TextField label="Address" value={form.address_line} onChange={(v) => set('address_line', v)} placeholder="Street, area" />
              <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: 12 }}>
                <TextField label="State" value={form.state} onChange={(v) => set('state', v)} />
                <TextField label="City" value={form.city} onChange={(v) => set('city', v)} />
              </div>
              <TextField label="Pincode" value={form.pincode} onChange={(v) => set('pincode', v)} />
              <div style={{ marginBottom: 16 }}>
                <label className="field-label">Industry</label>
                <Select value={form.industry} onChange={(v) => set('industry', v)} options={INDUSTRIES} />
              </div>
              <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: 12 }}>
                <NumberField label="Year Established" value={form.year_established} onChange={(v) => set('year_established', v)} min={1900} max={new Date().getFullYear()} />
                <NumberField label="Employees" value={form.employee_count} onChange={(v) => set('employee_count', v)} max={100000} />
              </div>
              <TextField label="Owner Name" value={form.owner_name} onChange={(v) => set('owner_name', v)} placeholder="Full name" />
              <TextField label="Contact" value={form.contact_number} onChange={(v) => set('contact_number', v)} placeholder="+91 98765 43210" />
              <TextField label="Email" type="email" value={form.email} onChange={(v) => set('email', v)} placeholder="owner@business.com" />
            </div>
            <button id="business-info-next-btn" onClick={goToFinancial} className="btn-primary" style={{ width: '100%', height: 50 }}>
              Continue to Financial Info
              <span className="material-symbols-outlined" style={{ fontSize: 18 }}>arrow_forward</span>
            </button>
          </div>
        )}

        {/* Step 2: Financial Information */}
        {step === 'financial' && (
          <div className="anim-fade-up">
            <div className="score-badge amber" style={{ display: 'inline-flex', marginBottom: 16 }}>
              <span className="material-symbols-outlined" style={{ fontSize: 14 }}>info</span>
              Demo values are pre-filled. Please review and update them with your actual information.
            </div>
            <div className="glass-panel" style={{ padding: 18, marginBottom: 20 }}>
              <NumberField label="Annual Revenue" prefix="₹" value={form.annual_revenue} onChange={(v) => set('annual_revenue', v)} />
              <NumberField label="Monthly Revenue" prefix="₹" value={form.monthly_revenue} onChange={(v) => set('monthly_revenue', v)} />
              <NumberField label="Monthly Expenses" prefix="₹" value={form.monthly_expenses} onChange={(v) => set('monthly_expenses', v)} />
              <NumberField label="Monthly Profit" prefix="₹" value={form.monthly_profit} onChange={(v) => set('monthly_profit', v)} min={-1e12} />
              <NumberField label="Existing Loan" prefix="₹" value={form.existing_loan_amount} onChange={(v) => set('existing_loan_amount', v)} />
              <NumberField label="Monthly EMI" prefix="₹" value={form.monthly_emi} onChange={(v) => set('monthly_emi', v)} />
              <NumberField label="Outstanding Debt" prefix="₹" value={form.outstanding_debt} onChange={(v) => set('outstanding_debt', v)} />
              <NumberField label="Avg. Bank Balance" prefix="₹" value={form.avg_bank_balance} onChange={(v) => set('avg_bank_balance', v)} />
              <NumberField label="Requested Loan" prefix="₹" value={form.requested_loan_amount} onChange={(v) => set('requested_loan_amount', v)} />
              <NumberField label="Tenure" suffix="months" value={form.loan_term_months} onChange={(v) => set('loan_term_months', v)} min={1} max={360} />
            </div>
            <div style={{ display: 'flex', gap: 12 }}>
              <button onClick={() => setStep('business')} className="btn-glass" style={{ flex: 1, height: 46, justifyContent: 'center' }}>Back</button>
              <button id="financial-info-next-btn" onClick={goToReview} className="btn-primary" style={{ flex: 2, height: 46 }}>
                Continue to Review
                <span className="material-symbols-outlined" style={{ fontSize: 18 }}>arrow_forward</span>
              </button>
            </div>
          </div>
        )}

        {/* Step 3: Review */}
        {step === 'review' && (
          <div className="anim-fade-up">
            <p className="font-label" style={{ marginBottom: 10 }}>Business Information</p>
            <div className="glass-panel" style={{ padding: '4px 18px', marginBottom: 20 }}>
              <ReviewRow label="Business Name" value={form.business_name} />
              <ReviewRow label="Business Type" value={form.business_type} />
              <ReviewRow label="Registration No." value={form.business_registration_number} />
              <ReviewRow label="PAN" value={form.pan} />
              <ReviewRow label="GSTIN" value={form.gstin} />
              <ReviewRow label="Address" value={`${form.address_line}, ${form.city}, ${form.state} ${form.pincode}`} />
              <ReviewRow label="Industry" value={INDUSTRIES.find((i) => i.value === form.industry)?.label || form.industry} />
              <ReviewRow label="Year Established" value={String(form.year_established)} />
              <ReviewRow label="Employees" value={String(form.employee_count)} />
              <ReviewRow label="Owner Name" value={form.owner_name} />
              <ReviewRow label="Contact" value={form.contact_number} />
              <ReviewRow label="Email" value={form.email} />
            </div>

            <p className="font-label" style={{ marginBottom: 10 }}>Financial Information</p>
            <div className="glass-panel" style={{ padding: '4px 18px', marginBottom: 24 }}>
              <ReviewRow label="Annual Revenue" value={formatINR(form.annual_revenue)} />
              <ReviewRow label="Monthly Revenue" value={formatINR(form.monthly_revenue)} />
              <ReviewRow label="Monthly Expenses" value={formatINR(form.monthly_expenses)} />
              <ReviewRow label="Monthly Profit" value={formatINR(form.monthly_profit)} />
              <ReviewRow label="Existing Loan" value={formatINR(form.existing_loan_amount)} />
              <ReviewRow label="Monthly EMI" value={formatINR(form.monthly_emi)} />
              <ReviewRow label="Outstanding Debt" value={formatINR(form.outstanding_debt)} />
              <ReviewRow label="Avg. Bank Balance" value={formatINR(form.avg_bank_balance)} />
              <ReviewRow label="Requested Loan" value={formatINR(form.requested_loan_amount)} />
              <ReviewRow label="Tenure" value={`${form.loan_term_months} months`} />
            </div>

            <div style={{ display: 'flex', gap: 12 }}>
              <button onClick={() => setStep('financial')} className="btn-glass" style={{ flex: 1, height: 50, justifyContent: 'center' }} disabled={busy}>Back</button>
              <button id="submit-msme-profile-btn" onClick={handleSubmit} disabled={busy} className="btn-primary" style={{ flex: 2, height: 50 }}>
                {busy ? (
                  <span style={{ width: 18, height: 18, border: '2px solid #1a1c1c', borderTopColor: 'transparent', borderRadius: '50%', animation: 'spin 0.7s linear infinite' }} />
                ) : (
                  <>
                    <span className="material-symbols-outlined material-fill" style={{ fontSize: 18 }}>check_circle</span>
                    Submit
                  </>
                )}
              </button>
            </div>
          </div>
        )}
      </div>
    </div>
  );
}
