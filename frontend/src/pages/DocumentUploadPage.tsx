import { useEffect, useRef, useState, type ChangeEvent } from 'react';
import { useNavigate } from 'react-router-dom';
import axios from 'axios';
import { getKYCStatus, uploadDocument, deleteDocument } from '../lib/api';
import type { DocumentChecklistItem, DocumentUploadResult, VerificationStatus } from '../lib/types';

const STATUS_META: Record<VerificationStatus, { label: string; color: string; icon: string; badge: string | null }> = {
  not_uploaded: { label: 'Not uploaded', color: 'rgba(196,199,200,0.5)', icon: 'upload_file', badge: null },
  pending: { label: 'Processing…', color: '#ffb77d', icon: 'hourglass_top', badge: 'amber' },
  low_risk: { label: 'Low Risk', color: '#34d399', icon: 'verified', badge: 'emerald' },
  medium_risk: { label: 'Medium Risk', color: '#ffb77d', icon: 'error_outline', badge: 'amber' },
  high_risk: { label: 'High Risk', color: '#ff6b6b', icon: 'report', badge: 'red' },
  requires_human_review: { label: 'Requires Human Review', color: '#ff6b6b', icon: 'fact_check', badge: 'red' },
};

const CATEGORY_LABELS: Record<string, string> = {
  identity: 'Identity / Business KYC',
  address: 'Address',
  financial: 'Financial',
  credit: 'Credit / Loan',
};

export default function DocumentUploadPage() {
  const navigate = useNavigate();
  const [checklist, setChecklist] = useState<DocumentChecklistItem[]>([]);
  const [documentsComplete, setDocumentsComplete] = useState(false);
  const [loading, setLoading] = useState(true);
  const [uploadingType, setUploadingType] = useState<string | null>(null);
  const [error, setError] = useState('');
  const [expanded, setExpanded] = useState<Record<string, DocumentUploadResult>>({});
  const fileInputRef = useRef<HTMLInputElement>(null);
  const pendingTypeRef = useRef<string | null>(null);

  const load = async () => {
    setLoading(true);
    setError('');
    try {
      const status = await getKYCStatus();
      setChecklist(status.checklist);
      setDocumentsComplete(status.documents_complete);
    } catch {
      setError('Could not load your document checklist.');
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => { load(); }, []);

  const triggerUpload = (documentType: string) => {
    pendingTypeRef.current = documentType;
    fileInputRef.current?.click();
  };

  const handleFileSelected = async (e: ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0];
    const documentType = pendingTypeRef.current;
    e.target.value = '';
    if (!file || !documentType) return;

    if (!['application/pdf', 'image/jpeg', 'image/png'].includes(file.type)) {
      setError('Only PDF, JPG, or PNG files are supported.');
      return;
    }
    if (file.size > 500 * 1024) {
      setError('File is too large — maximum size is 500KB (documents are stored directly in Firestore, not Firebase Storage).');
      return;
    }

    setUploadingType(documentType);
    setError('');
    try {
      const result = await uploadDocument(documentType, file);
      setExpanded((prev) => ({ ...prev, [documentType]: result }));
      await load();
    } catch (err) {
      const detail = axios.isAxiosError(err) ? (err.response?.data as { detail?: string })?.detail : undefined;
      setError(detail || 'Document upload failed. Please try again.');
    } finally {
      setUploadingType(null);
    }
  };

  const handleRemove = async (docId: string | null) => {
    if (!docId) return;
    try {
      await deleteDocument(docId);
      await load();
    } catch {
      setError('Could not remove the document.');
    }
  };

  const grouped = checklist.reduce<Record<string, DocumentChecklistItem[]>>((acc, item) => {
    (acc[item.category] ||= []).push(item);
    return acc;
  }, {});

  return (
    <div className="page-root" style={{ background: '#0B0C10' }}>
      <div className="env-glow" />
      <link href="https://fonts.googleapis.com/css2?family=Material+Symbols+Outlined:wght,FILL@100..700,0..1&display=swap" rel="stylesheet" />
      <input ref={fileInputRef} type="file" accept=".pdf,.jpg,.jpeg,.png" style={{ display: 'none' }} onChange={handleFileSelected} />

      <header className="top-bar">
        <div style={{ textAlign: 'center', width: '100%' }}>
          <h1 className="font-headline-sm" style={{ color: '#ffffff', fontSize: 16 }}>Document Verification</h1>
          <p className="font-label" style={{ color: 'rgba(196,199,200,0.45)', fontSize: 10 }}>Step 2 of 3 — KYC documents</p>
        </div>
      </header>

      <main className="page-content" style={{ paddingTop: 88 }}>
        {error && (
          <div className="anim-slide-down" style={{
            background: 'rgba(255,180,171,0.08)', border: '1px solid rgba(255,180,171,0.2)',
            borderRadius: 10, padding: '10px 14px', color: '#ffb4ab', fontFamily: 'Manrope,sans-serif',
            fontSize: 13, marginBottom: 16,
          }}>
            {error}
          </div>
        )}

        {loading && (
          <div style={{ display: 'flex', justifyContent: 'center', padding: 40 }}>
            <div style={{ width: 28, height: 28, border: '2px solid rgba(255,255,255,0.2)', borderTopColor: '#ffffff', borderRadius: '50%', animation: 'spin 0.8s linear infinite' }} />
          </div>
        )}

        {!loading && Object.entries(grouped).map(([category, items]: [string, DocumentChecklistItem[]]) => (
          <section key={category} className="anim-fade-up" style={{ marginBottom: 24 }}>
            <p className="font-label" style={{ color: 'rgba(196,199,200,0.45)', marginBottom: 12 }}>
              {CATEGORY_LABELS[category] || category}
            </p>
            <div style={{ display: 'flex', flexDirection: 'column', gap: 10 }}>
              {items.map((item) => {
                const meta = STATUS_META[item.verification_status];
                const isUploading = uploadingType === item.document_type;
                const detail = expanded[item.document_type];
                return (
                  <div
                    key={item.document_type}
                    className="glass-panel"
                    style={{
                      padding: '16px 18px',
                      ...(item.verification_status === 'low_risk'
                        ? { borderColor: 'rgba(52,211,153,0.35)', background: 'rgba(52,211,153,0.04)' }
                        : {}),
                    }}
                  >
                    <div style={{ display: 'flex', alignItems: 'flex-start', justifyContent: 'space-between', gap: 12 }}>
                      <div style={{ flex: 1, minWidth: 0 }}>
                        <div style={{ display: 'flex', alignItems: 'center', gap: 8, marginBottom: 4 }}>
                          <p className="font-body" style={{ color: '#ffffff', fontWeight: 600, fontSize: 14 }}>{item.label}</p>
                          {item.required ? (
                            <span className="score-badge amber" style={{ fontSize: 9, padding: '3px 8px' }}>Required</span>
                          ) : (
                            <span className="score-badge engine" style={{ fontSize: 9, padding: '3px 8px' }}>Optional</span>
                          )}
                        </div>
                        <div style={{ display: 'flex', alignItems: 'center', gap: 6, flexWrap: 'wrap' }}>
                          {meta.badge ? (
                            <span className={`score-badge ${meta.badge}`} style={{ fontSize: 10, padding: '4px 10px' }}>
                              <span className="material-symbols-outlined" style={{ fontSize: 13 }}>{meta.icon}</span>
                              {meta.label}
                            </span>
                          ) : (
                            <>
                              <span className="material-symbols-outlined" style={{ fontSize: 15, color: meta.color }}>{meta.icon}</span>
                              <span className="font-label" style={{ fontSize: 11, color: meta.color, textTransform: 'none', letterSpacing: 0 }}>{meta.label}</span>
                            </>
                          )}
                          {item.confidence != null && (
                            <span className="font-label" style={{ fontSize: 11, color: 'rgba(196,199,200,0.4)', textTransform: 'none', letterSpacing: 0 }}>
                              · confidence {(item.confidence * 100).toFixed(0)}%
                            </span>
                          )}
                        </div>
                        {item.issues_detected.length > 0 && (
                          <ul style={{ margin: '8px 0 0', paddingLeft: 18 }}>
                            {item.issues_detected.map((issue, i) => (
                              <li key={i} className="font-body" style={{ color: 'rgba(255,183,125,0.85)', fontSize: 12 }}>{issue}</li>
                            ))}
                          </ul>
                        )}
                      </div>
                      <div style={{ display: 'flex', flexDirection: 'column', gap: 6, flexShrink: 0 }}>
                        <button
                          id={`upload-${item.document_type}-btn`}
                          className="btn-glass"
                          style={{ padding: '6px 12px', fontSize: 12 }}
                          disabled={isUploading}
                          onClick={() => triggerUpload(item.document_type)}
                        >
                          {isUploading ? (
                            <span style={{ width: 12, height: 12, border: '2px solid rgba(255,255,255,0.3)', borderTopColor: '#fff', borderRadius: '50%', animation: 'spin 0.7s linear infinite' }} />
                          ) : (
                            <span className="material-symbols-outlined" style={{ fontSize: 14 }}>{item.upload_status === 'uploaded' ? 'sync' : 'upload'}</span>
                          )}
                          {item.upload_status === 'uploaded' ? 'Replace' : 'Upload'}
                        </button>
                        {item.doc_id && (
                          <button className="btn-glass" style={{ padding: '6px 12px', fontSize: 12 }} onClick={() => handleRemove(item.doc_id)}>
                            <span className="material-symbols-outlined" style={{ fontSize: 14 }}>delete</span>
                            Remove
                          </button>
                        )}
                      </div>
                    </div>

                    {detail && (
                      <div className="anim-slide-down" style={{ marginTop: 12, paddingTop: 12, borderTop: '1px solid rgba(255,255,255,0.06)' }}>
                        {detail.extraction_available ? (
                          <>
                            <p className="font-label" style={{ fontSize: 10, color: 'rgba(196,199,200,0.4)', marginBottom: 6 }}>Extracted fields</p>
                            {detail.fields.map((f, i) => (
                              <p key={i} className="font-body" style={{ fontSize: 12, color: 'rgba(227,226,232,0.8)', marginBottom: 3 }}>
                                {f.field}: <strong style={{ color: '#fff' }}>{String(f.value)}</strong>{' '}
                                <span style={{ color: 'rgba(196,199,200,0.4)' }}>({(f.confidence * 100).toFixed(0)}% confidence)</span>
                              </p>
                            ))}
                          </>
                        ) : (
                          <p className="font-body" style={{ fontSize: 12, color: 'rgba(196,199,200,0.5)' }}>
                            Extraction unavailable{detail.extraction_notes ? `: ${detail.extraction_notes}` : ' — flagged for manual review.'}
                          </p>
                        )}
                        {detail.authenticity.detected_signals.length > 0 && (
                          <>
                            <p className="font-label" style={{ fontSize: 10, color: 'rgba(196,199,200,0.4)', margin: '10px 0 6px' }}>Authenticity signals</p>
                            {detail.authenticity.detected_signals.map((s, i) => (
                              <p key={i} className="font-body" style={{ fontSize: 12, color: 'rgba(255,183,125,0.85)', marginBottom: 3 }}>⚠ {s}</p>
                            ))}
                          </>
                        )}
                      </div>
                    )}
                  </div>
                );
              })}
            </div>
          </section>
        ))}

        <button
          id="continue-to-email-btn"
          onClick={() => navigate('/kyc/email')}
          className="btn-primary"
          disabled={!documentsComplete}
          style={{ width: '100%', height: 50, marginTop: 8, opacity: documentsComplete ? 1 : 0.5 }}
        >
          <span className="material-symbols-outlined material-fill" style={{ fontSize: 18 }}>arrow_forward</span>
          {documentsComplete ? 'Continue to Email Verification' : 'Upload all required documents to continue'}
        </button>
      </main>
    </div>
  );
}
