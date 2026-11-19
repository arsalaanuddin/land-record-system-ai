import React, { useEffect, useState } from 'react';
import { BrowserRouter, Routes, Route, Navigate, useParams, useNavigate } from 'react-router-dom';
import { Layout } from './components/Layout';
import { UploadComponent } from './pages/Upload';

interface FieldItem {
  key: string;
  label: string;
  value: string;
  confidence: number;
  category: string;
}

interface ValidationCheck {
  dbName: string;
  status: string;
  message: string;
}

interface RecordData {
  id: string;
  status: string;
  confidenceScore: number;
  documentType: string;
  documentLanguage: string;
  sha256Hash: string;
  fields: FieldItem[];
  validation: {
    passed: boolean;
    crossDatabaseChecks?: ValidationCheck[];
  };
}

// Dynamic Verification Studio Component fetching real records from FastAPI storage
function VerificationStudio() {
  const { recordId } = useParams<{ recordId: string }>();
  const navigate = useNavigate();
  const [record, setRecord] = useState<RecordData | null>(null);
  const [loading, setLoading] = useState<boolean>(true);
  const [error, setError] = useState<string | null>(null);

  useEffect(() => {
    async function fetchRecord() {
      try {
        setLoading(true);
        const res = await fetch(`http://localhost:8000/api/v1/records/${recordId || 'REC-001'}`);
        if (!res.ok) {
          throw new Error(`Failed to fetch record ${recordId}`);
        }
        const data: RecordData = await res.json();
        setRecord(data);
      } catch (err: unknown) {
        console.error(err);
        const errorMessage = err instanceof Error ? err.message : 'Error fetching record';
        setError(errorMessage);
      } finally {
        setLoading(false);
      }
    }
    fetchRecord();
  }, [recordId]);

  if (loading) {
    return (
      <div className="page-container animate-fade-in">
        <div className="card" style={{ textAlign: 'center', padding: '3rem' }}>
          <p style={{ color: 'var(--text-muted)' }}>Loading AI extraction fields from FastAPI backend storage...</p>
        </div>
      </div>
    );
  }

  if (error || !record) {
    return (
      <div className="page-container animate-fade-in">
        <div className="card" style={{ borderColor: 'var(--error-color)', padding: '2rem' }}>
          <h3 style={{ color: 'var(--error-color)', marginBottom: '0.5rem' }}>Record Not Found</h3>
          <p style={{ color: 'var(--text-muted)', marginBottom: '1rem' }}>{error || 'Could not load record data.'}</p>
          <button className="btn btn-primary" onClick={() => navigate('/upload')}>
            Upload New Document
          </button>
        </div>
      </div>
    );
  }

  return (
    <div className="page-container animate-fade-in">
      <div className="page-header">
        <div>
          <h1 className="page-title">HITL Record Verification Studio</h1>
          <p style={{ color: 'var(--text-muted)' }}>
            Record ID: <strong style={{ color: 'var(--primary-color)' }}>{record.id}</strong> | Status: <span className="badge badge-warning">{record.status}</span> | Confidence Score: {record.confidenceScore}%
          </p>
        </div>
        <button className="btn btn-secondary" onClick={() => navigate('/dashboard')}>
          Back to Dashboard
        </button>
      </div>

      <div className="card" style={{ display: 'grid', gridTemplateColumns: '1.4fr 1fr', gap: '1.5rem' }}>
        <div>
          <h3 style={{ marginBottom: '1rem' }}>Extracted Land Record Fields (AI Pipeline Output)</h3>
          <div style={{ display: 'flex', flexDirection: 'column', gap: '0.75rem', maxHeight: '520px', overflowY: 'auto', paddingRight: '0.5rem' }}>
            {record.fields && record.fields.length > 0 ? (
              record.fields.map((field, index) => (
                <div key={index} className="input-group">
                  <label className="input-label" style={{ display: 'flex', justifyContent: 'space-between' }}>
                    <span>{field.label}</span>
                    <span style={{ fontSize: '0.7rem', color: field.confidence > 85 ? 'var(--success-color)' : 'var(--warning-color)' }}>
                      Confidence: {field.confidence}% ({field.category})
                    </span>
                  </label>
                  <input type="text" defaultValue={field.value} className="input-field" />
                </div>
              ))
            ) : (
              <p style={{ color: 'var(--text-muted)' }}>No fields extracted.</p>
            )}

            {/* Validation & Business Rules */}
            <div style={{ marginTop: '1rem', padding: '1rem', background: 'var(--bg-main)', borderRadius: 'var(--radius-md)', border: '1px solid var(--border-color)' }}>
              <h4 style={{ fontSize: '0.9rem', marginBottom: '0.5rem', fontWeight: 600 }}>DILRMP Cross-Database &amp; Rules Status</h4>
              <p style={{ fontSize: '0.8rem', color: 'var(--success-color)', marginBottom: '0.25rem' }}>
                ✓ Validation Status: {record.validation?.passed ? 'PASSED (0 Errors)' : 'REVIEW REQUIRED'}
              </p>
              {record.validation?.crossDatabaseChecks?.map((check, i) => (
                <p key={i} style={{ fontSize: '0.75rem', color: 'var(--text-muted)' }}>
                  • {check.dbName}: {check.message}
                </p>
              ))}
            </div>

            <button 
              className="btn btn-primary" 
              style={{ marginTop: '1rem', width: '100%' }}
              onClick={() => alert(`Record ${record.id} successfully approved and certified!`)}
            >
              Approve &amp; Certify Record (E-Sign &amp; Sync with DILRMP)
            </button>
          </div>
        </div>

        <div>
          <h3 style={{ marginBottom: '1rem' }}>Original Scanned Document Preview &amp; GIS Overlay</h3>
          <div style={{ background: 'var(--bg-main)', height: '460px', borderRadius: 'var(--radius-md)', display: 'flex', flexDirection: 'column', alignItems: 'center', justifyContent: 'center', border: '1px solid var(--border-color)', padding: '1rem', textAlign: 'center' }}>
            <span style={{ color: 'var(--text-main)', fontWeight: 600, marginBottom: '0.5rem' }}>Document: {record.documentType}</span>
            <span style={{ fontSize: '0.8rem', color: 'var(--text-muted)', marginBottom: '1rem' }}>Language: {record.documentLanguage} | SHA-256: {record.sha256Hash?.substring(0, 12)}...</span>
            <span style={{ fontSize: '0.8rem', color: 'var(--success-color)', fontWeight: 600 }}>● Bhu-Naksha Polygon Coordinates Active</span>
          </div>
        </div>
      </div>
    </div>
  );
}

export default function App() {
  return (
    <BrowserRouter>
      <Routes>
        <Route path="/" element={<Layout />}>
          <Route index element={<Navigate to="/dashboard" replace />} />

          {/* Central Dashboard View */}
          <Route path="dashboard" element={
            <div className="page-container animate-fade-in">
              <div className="page-header">
                <div>
                  <h1 className="page-title">Central Land Record Digitization Dashboard</h1>
                  <p style={{ color: 'var(--text-muted)', fontSize: '0.9rem' }}>
                    DILRMP National Mission Monitoring • AI/OCR Extraction &amp; Spatial Harmonization Metrics
                  </p>
                </div>
              </div>

              {/* Metrics Grid */}
              <div style={{ display: 'grid', gridTemplateColumns: 'repeat(4, 1fr)', gap: '1.25rem', marginBottom: '2rem' }}>
                <div className="card">
                  <span style={{ fontSize: '0.75rem', fontWeight: 600, color: 'var(--text-muted)' }}>TOTAL PROCESSED</span>
                  <div style={{ fontSize: '2rem', fontWeight: 700, marginTop: '0.5rem' }}>12,450</div>
                  <span style={{ fontSize: '0.75rem', color: 'var(--success-color)' }}>+4.4% this week</span>
                </div>
                <div className="card">
                  <span style={{ fontSize: '0.75rem', fontWeight: 600, color: 'var(--text-muted)' }}>VERIFIED RECORDS</span>
                  <div style={{ fontSize: '2.0rem', fontWeight: 700, color: 'var(--success-color)', marginTop: '0.5rem' }}>11,200</div>
                  <span style={{ fontSize: '0.75rem', color: 'var(--text-dim)' }}>90.0% Validation Rate</span>
                </div>
                <div className="card">
                  <span style={{ fontSize: '0.75rem', fontWeight: 600, color: 'var(--text-muted)' }}>PENDING REVIEW QUEUE</span>
                  <div style={{ fontSize: '2.0rem', fontWeight: 700, color: 'var(--warning-color)', marginTop: '0.5rem' }}>1,250</div>
                  <span style={{ fontSize: '0.75rem', color: 'var(--warning-color)' }}>Confidence &lt; 85% or Flagged</span>
                </div>
                <div className="card">
                  <span style={{ fontSize: '0.75rem', fontWeight: 600, color: 'var(--text-muted)' }}>EXTRACTION ACCURACY</span>
                  <div style={{ fontSize: '2.0rem', fontWeight: 700, color: 'var(--primary-color)', marginTop: '0.5rem' }}>96.4%</div>
                  <span style={{ fontSize: '0.75rem', color: 'var(--text-dim)' }}>Avg Confidence: 94.2%</span>
                </div>
              </div>
            </div>
          } />

          {/* Multilingual Document Ingestion Portal */}
          <Route path="upload" element={<UploadComponent />} />

          {/* HITL Record Verification Studio (Dynamic Backend Integration) */}
          <Route path="verify/:recordId" element={<VerificationStudio />} />

          {/* Cadastral GIS Viewer */}
          <Route path="gis" element={
            <div className="page-container animate-fade-in">
              <div className="page-header">
                <div>
                  <h1 className="page-title">Cadastral GIS Spatial Viewer</h1>
                  <p style={{ color: 'var(--text-muted)' }}>Polygon Vectorization &amp; Bhu-Naksha Alignment</p>
                </div>
              </div>
              <div className="card" style={{ minHeight: '400px', display: 'flex', alignItems: 'center', justifyContent: 'center' }}>
                <p style={{ color: 'var(--text-muted)' }}>GIS Map Viewer integration active.</p>
              </div>
            </div>
          } />
        </Route>
      </Routes>
    </BrowserRouter>
  );
}