import { useState, useEffect } from 'react';
import { useParams, useNavigate } from 'react-router-dom';
import { api, LandRecord } from '../services/api';
import { CheckCircle2, AlertTriangle, ShieldCheck, FileText, MapPin, ArrowLeft, Layers, User, Hash } from 'lucide-react';

const orDash = (value: string | null | undefined) => (value && value.trim() ? value : '—');

export function VerificationStudio() {
  const { recordId } = useParams<{ recordId: string }>();
  const navigate = useNavigate();

  const [record, setRecord] = useState<LandRecord | null>(null);
  const [loading, setLoading] = useState<boolean>(true);
  const [error, setError] = useState<string | null>(null);
  
  const [updatedFields, setUpdatedFields] = useState<Record<string, string>>({});
  const [remarks, setRemarks] = useState<string>('');
  const [submitting, setSubmitting] = useState<boolean>(false);
  const [successMessage, setSuccessMessage] = useState<string | null>(null);
  const [actionError, setActionError] = useState<string | null>(null);
  // Last field the officer focused; machine-read candidates are inserted there.
  const [activeField, setActiveField] = useState<string | null>(null);

  useEffect(() => {
    async function fetchRecordDetails() {
      if (!recordId) return;
      try {
        setLoading(true);
        const data: LandRecord = await api.getRecord(recordId);
        setRecord(data);
        
        // Initialize editable map with all extracted OCR field values
        const initialMap: Record<string, string> = {};
        data.fields?.forEach((f) => {
          initialMap[f.key] = f.value ?? '';
        });
        setUpdatedFields(initialMap);
      } catch (err: unknown) {
        console.error('Failed to load record:', err);
        setError((err as Error).message || 'Failed to fetch record for verification.');
      } finally {
        setLoading(false);
      }
    }

    fetchRecordDetails();
  }, [recordId]);

  const handleFieldChange = (key: string, value: string) => {
    setUpdatedFields(prev => ({ ...prev, [key]: value }));
  };

  const handleVerificationAction = async (action: 'approve' | 'review' | 'reject') => {
    if (!recordId) return;
    try {
      setSubmitting(true);
      const payload = {
        action,
        officer_id: 'OFFICER-7749',
        role: 'tehsildar' as const,
        updated_fields: updatedFields,
        remarks: remarks || 'Verified via AI Verification Studio'
      };

      await api.submitVerification(recordId, payload);
      setSuccessMessage(`Record successfully ${action}ed and saved.`);
      setTimeout(() => {
        navigate('/dashboard/records');
      }, 1500);
    } catch (err: unknown) {
      console.error('Verification submission failed:', err);
      let message = (err as Error).message || 'Failed to submit verification review.';
      try {
        const body = JSON.parse(message.replace(/^API \d+ on \S+: /, ''));
        const detail = body?.detail;
        if (detail?.missingFields?.length) {
          message = `${detail.message}: ${detail.missingFields.join(', ')}`;
        } else if (detail?.message) {
          message = detail.message;
        }
      } catch {
        // Non-JSON error body: show it as received.
      }
      setActionError(message);
    } finally {
      setSubmitting(false);
    }
  };

  if (loading) {
    return <div className="page-container" style={{ textAlign: 'center', padding: '4rem' }}>Loading Verification Studio...</div>;
  }

  if (error || !record) {
    return (
      <div className="page-container" style={{ padding: '2rem' }}>
        <button onClick={() => navigate(-1)} className="btn btn-secondary" style={{ marginBottom: '1rem', display: 'flex', alignItems: 'center', gap: '0.5rem' }}>
          <ArrowLeft size={16} /> Back
        </button>
        <div style={{ padding: '1rem', background: 'rgba(244,63,94,0.1)', color: 'var(--error-color)', borderRadius: 'var(--radius-md)' }}>
          {error || 'Record not found.'}
        </div>
      </div>
    );
  }

  const missingRequired = (record.requiredFields ?? []).filter(
    (key) => (updatedFields[key] ?? '').trim() === '',
  );
  const missingRequiredLabels = missingRequired.map(
    (key) => record.fields?.find((field) => field.key === key)?.label ?? key,
  );
  const candidates = record.handwriting?.candidates ?? [];

  return (
    <div className="page-container animate-fade-in" style={{ paddingBottom: '3rem' }}>
      <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '1.5rem' }}>
        <button onClick={() => navigate(-1)} className="btn btn-secondary" style={{ display: 'flex', alignItems: 'center', gap: '0.5rem' }}>
          <ArrowLeft size={16} /> Back to Records
        </button>
        <div style={{ display: 'flex', gap: '0.75rem', alignItems: 'center' }}>
          <span className="badge badge-info">Record ID: {record.id}</span>
          <span className={`badge ${(record.confidenceScore ?? 0) > 85 ? 'badge-success' : 'badge-warning'}`}>
            Pipeline Confidence: {record.confidenceScore === null ? 'not available' : `${record.confidenceScore}%`}
          </span>
        </div>
      </div>

      {successMessage && (
        <div style={{ marginBottom: '1.5rem', padding: '1rem', background: 'rgba(16,185,129,0.1)', color: 'var(--success-color)', borderRadius: 'var(--radius-md)', fontWeight: 600 }}>
          {successMessage}
        </div>
      )}

      {record.handwriting?.detected && (
        <div style={{ marginBottom: '1.5rem', padding: '1rem', background: 'rgba(245,158,11,0.12)', border: '1px solid rgba(245,158,11,0.35)', color: 'var(--warning-color)', borderRadius: 'var(--radius-md)', fontSize: '0.85rem' }}>
          <strong style={{ display: 'flex', alignItems: 'center', gap: '0.4rem', marginBottom: '0.35rem' }}>
            <AlertTriangle size={16} /> Handwritten regions detected
          </strong>
          Pages{' '}
          {[...record.handwriting.pagesWithHandwriting, ...record.handwriting.mixedPages]
            .filter((page, index, all) => all.indexOf(page) === index)
            .join(', ') || '—'}
          {record.handwriting.mixedPages.length > 0
            ? ` (mixed print/handwriting on page(s) ${record.handwriting.mixedPages.join(', ')})`
            : ''}
          {record.handwriting.handwrittenLines > 0
            ? ` · ${record.handwriting.handwrittenLines} OCR line(s) flagged as handwritten.`
            : ''}
          {' '}Flagged entries are left blank for human transcription, never filled from the printed-text OCR.
          <div style={{ marginTop: '0.35rem', opacity: 0.9 }}>
            Detection method: {record.handwriting.method ?? 'not run'} · threshold {record.handwriting.threshold ?? '—'} ·{' '}
            {record.handwriting.calibrated ? 'calibrated model' : 'geometric heuristic, not calibrated or validated'}
          </div>
        </div>
      )}

      {candidates.length > 0 && (
        <div className="card" style={{ marginBottom: '1.5rem' }}>
          <h3 style={{ fontSize: '1.05rem', marginBottom: '0.5rem' }}>
            Machine reading of handwritten regions ({candidates.length})
          </h3>
          <p style={{ fontSize: '0.8rem', color: 'var(--text-muted)', marginBottom: '0.75rem' }}>
            Raw OCR output for lines the detector flagged as handwritten. It is unverified text, not a
            field value: click a token to place it in the field you last clicked into, then check it
            against the page.
          </p>
          <div style={{ display: 'flex', flexWrap: 'wrap', gap: '0.5rem' }}>
            {candidates.map((candidate, index) => (
              <button
                key={`${candidate.page}-${index}`}
                type="button"
                onClick={() => {
                  if (!activeField) {
                    setActionError('Click into a field first, then click the machine reading to place it.');
                    return;
                  }
                  handleFieldChange(activeField, candidate.text);
                  setActionError(null);
                }}
                title={`Page ${candidate.page ?? '—'} · OCR confidence ${
                  candidate.ocrConfidence === null ? 'not reported' : `${Math.round(candidate.ocrConfidence * 100)}%`
                } · handwriting score ${candidate.handwritingScore ?? '—'}`}
                style={{
                  padding: '0.35rem 0.6rem',
                  fontSize: '0.78rem',
                  borderRadius: 'var(--radius-sm)',
                  border: '1px solid var(--border-color)',
                  background: 'var(--bg-main)',
                  color: 'var(--text-muted)',
                  cursor: 'pointer',
                  maxWidth: '100%',
                  textAlign: 'left',
                }}
              >
                <span style={{ opacity: 0.65, marginRight: '0.35rem' }}>p{candidate.page}</span>
                {candidate.text}
              </button>
            ))}
          </div>
        </div>
      )}

      {/* Top Summary Banner */}
      <div className="card" style={{ marginBottom: '1.5rem', display: 'grid', gridTemplateColumns: 'repeat(4, 1fr)', gap: '1rem', background: 'var(--bg-main)' }}>
        <div>
          <span style={{ fontSize: '0.75rem', color: 'var(--text-muted)', display: 'flex', alignItems: 'center', gap: '0.25rem' }}><Hash size={14}/> Survey Number</span>
          <strong style={{ fontSize: '1.1rem' }}>{orDash(record.surveyNumber)}</strong>
        </div>
        <div>
          <span style={{ fontSize: '0.75rem', color: 'var(--text-muted)', display: 'flex', alignItems: 'center', gap: '0.25rem' }}><User size={14}/> Primary Landowner</span>
          <strong style={{ fontSize: '1.1rem' }}>{orDash(record.ownerName)}</strong>
        </div>
        <div>
          <span style={{ fontSize: '0.75rem', color: 'var(--text-muted)', display: 'flex', alignItems: 'center', gap: '0.25rem' }}><Layers size={14}/> Total Extent / Area</span>
          <strong style={{ fontSize: '1.1rem' }}>{orDash(record.area)}</strong>
        </div>
        <div>
          <span style={{ fontSize: '0.75rem', color: 'var(--text-muted)', display: 'flex', alignItems: 'center', gap: '0.25rem' }}><MapPin size={14}/> Jurisdiction</span>
          <strong style={{ fontSize: '1.1rem' }}>{orDash(record.district)}, {record.state}</strong>
        </div>
      </div>

      <div style={{ display: 'grid', gridTemplateColumns: '1.2fr 1fr', gap: '1.5rem' }}>
        {/* Left Column: All Itemized Extracted Fields & OCR Tokens */}
        <div className="card" style={{ display: 'flex', flexDirection: 'column', gap: '1rem' }}>
          <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center' }}>
            <h3 style={{ display: 'flex', alignItems: 'center', gap: '0.5rem', fontSize: '1.1rem' }}>
              <FileText size={20} className="text-primary" /> Itemized AI Extracted Fields ({record.fields?.length || 0})
            </h3>
            <span style={{ fontSize: '0.75rem', color: 'var(--text-muted)' }}>Review &amp; correct OCR tokens</span>
          </div>

          <div style={{ display: 'flex', flexDirection: 'column', gap: '0.75rem', maxHeight: '520px', overflowY: 'auto', paddingRight: '0.5rem' }}>
            {record.fields?.map((field) => (
              <div key={field.key} style={{ padding: '0.85rem', background: 'var(--bg-main)', border: '1px solid var(--border-color)', borderRadius: 'var(--radius-md)' }}>
                <div style={{ display: 'flex', justifyContent: 'space-between', alignItems: 'center', marginBottom: '0.35rem' }}>
                  <span style={{ fontSize: '0.8rem', fontWeight: 600, color: 'var(--text-muted)' }}>
                    {field.label} <span className="badge badge-secondary" style={{ fontSize: '0.65rem' }}>{field.category}</span>
                    {field.requires_transcription &&
                      (updatedFields[field.key] ?? '').trim() === '' && (
                        <span className="badge badge-warning" style={{ fontSize: '0.65rem', marginLeft: '0.35rem' }}>
                          handwritten · needs transcription
                        </span>
                      )}
                    {field.warnings?.includes('human_transcribed') && (
                      <span className="badge badge-success" style={{ fontSize: '0.65rem', marginLeft: '0.35rem' }}>
                        human transcription
                      </span>
                    )}
                  </span>
                  <span style={{ fontSize: '0.75rem', fontWeight: 600, color: (field.confidence ?? 0) > 85 ? 'var(--success-color)' : 'var(--warning-color)' }}>
                    {field.confidence === null ? 'no OCR confidence' : `${field.confidence}% OCR`}
                  </span>
                </div>
                <input 
                  type="text"
                  value={updatedFields[field.key] !== undefined ? updatedFields[field.key] : (field.value ?? '')}
                  onChange={(e) => handleFieldChange(field.key, e.target.value)}
                  onFocus={() => setActiveField(field.key)}
                  className="input-field"
                  style={{ width: '100%', padding: '0.5rem', fontSize: '0.9rem' }}
                />
                <div style={{ display: 'flex', justifyContent: 'space-between', gap: '0.75rem', marginTop: '0.3rem', fontSize: '0.72rem', color: 'var(--text-dim)' }}>
                  <span>Original text: {field.original_text ?? 'not read'}</span>
                  <span>
                    {field.validation_status.replace('_', ' ')} · {field.verification_status}
                    {field.source.bbox ? ` · page ${field.source.page}` : ''}
                  </span>
                </div>
              </div>
            ))}
          </div>
        </div>

        {/* Right Column: Validation, GIS & Tehsildar Actions */}
        <div style={{ display: 'flex', flexDirection: 'column', gap: '1.5rem' }}>
          {/* Validation Summary Card */}
          <div className="card">
            <h3 style={{ fontSize: '1.05rem', marginBottom: '0.75rem', display: 'flex', alignItems: 'center', gap: '0.5rem' }}>
              <ShieldCheck size={18} className="text-success" /> Field Validation &amp; Cross-Database Checks
            </h3>
            <div style={{ fontSize: '0.85rem', color: 'var(--text-muted)', display: 'flex', flexDirection: 'column', gap: '0.5rem' }}>
              <div style={{ display: 'flex', justifyContent: 'space-between', gap: '1rem' }}>
                <span>External registry check:</span>
                <strong style={{ color: 'var(--text-muted)', textAlign: 'right' }}>
                  {record.validation?.crossDatabaseChecks?.[0]?.status?.replace('_', ' ') ?? 'not configured'}
                </strong>
              </div>
              <div style={{ display: 'flex', justifyContent: 'space-between' }}>
                <span>Duplicate Check:</span>
                <strong style={{ color: 'var(--success-color)' }}>{record.validation?.duplicateCheck?.message || 'Unique Record'}</strong>
              </div>
              <div style={{ display: 'flex', justifyContent: 'space-between' }}>
                <span>GIS Spatial Coordinates:</span>
                <strong style={{ color: 'var(--primary-color)' }}>{record.coordinates?.length || 0} Polygon Vertices</strong>
              </div>
            </div>
          </div>

          {/* Officer Remarks & Action Buttons Card */}
          <div className="card" style={{ display: 'flex', flexDirection: 'column', gap: '1rem', marginTop: 'auto' }}>
            <h3 style={{ fontSize: '1.05rem' }}>Tehsildar Certification &amp; Review</h3>
            
            <div className="input-group">
              <label className="input-label">Officer Remarks / Audit Notes</label>
              <textarea 
                value={remarks}
                onChange={(e) => setRemarks(e.target.value)}
                placeholder="Enter review remarks or corrections notes..."
                className="input-field"
                rows={3}
                style={{ resize: 'vertical' }}
              />
            </div>

            {missingRequired.length > 0 && (
              <div style={{ fontSize: '0.78rem', color: 'var(--warning-color)' }}>
                Certification blocked: {missingRequiredLabels.join(', ')} still empty.
              </div>
            )}

            {actionError && (
              <div style={{ fontSize: '0.78rem', color: 'var(--error-color)' }}>{actionError}</div>
            )}

            <div style={{ display: 'grid', gridTemplateColumns: '1fr 1fr', gap: '0.75rem' }}>
              <button 
                onClick={() => handleVerificationAction('approve')} 
                disabled={submitting || missingRequired.length > 0}
                title={missingRequired.length > 0 ? `Fill required field(s): ${missingRequiredLabels.join(', ')}` : 'Certify this record'}
                className="btn btn-primary"
                style={{ background: 'var(--success-color)', borderColor: 'var(--success-color)', display: 'flex', justifyContent: 'center', alignItems: 'center', gap: '0.5rem', opacity: missingRequired.length > 0 ? 0.5 : 1, cursor: missingRequired.length > 0 ? 'not-allowed' : 'pointer' }}
              >
                <CheckCircle2 size={16} /> Approve &amp; Certify
              </button>
              <button 
                onClick={() => handleVerificationAction('review')} 
                disabled={submitting}
                className="btn btn-secondary"
                style={{ display: 'flex', justifyContent: 'center', alignItems: 'center', gap: '0.5rem' }}
              >
                <AlertTriangle size={16} /> Flag for Audit
              </button>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}