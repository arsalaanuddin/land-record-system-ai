import React, { useEffect, useState } from 'react';
import { useNavigate } from 'react-router-dom';
import { 
  Server, 
  Settings, 
  FileSearch, 
  CheckCircle2, 
  ShieldCheck, 
  Layers
} from 'lucide-react';
import './Processing.css';

const STAGES = [
  { id: 'upload', label: 'Document Ingestion & Checksum Verification', desc: 'SHA-256 tamper-proof hash computed & logged', icon: <Server size={22} /> },
  { id: 'preprocess', label: 'OpenCV Preprocessing & Page Deskewing', desc: 'Contrast adjustment, binarization & border noise removed', icon: <Settings size={22} /> },
  { id: 'ocr', label: 'Deep Indic OCR & Modi/Cursive HTR', desc: 'Bhashini AI + TrOCR Indic Transformer inferencing', icon: <FileSearch size={22} /> },
  { id: 'layout', label: 'LayoutLM Predefined Schema Classification', desc: 'Extracting Survey, Khasra, Khata, Owner, Area & SRO data', icon: <Layers size={22} /> },
  { id: 'validate', label: 'DILRMP Cross-Verification & Business Logic', desc: 'Mathematical area consistency & duplicate claim screening', icon: <ShieldCheck size={22} /> }
];

export const Processing: React.FC = () => {
  const [currentStage, setCurrentStage] = useState(0);
  const navigate = useNavigate();

  useEffect(() => {
    let stage = 0;
    const interval = setInterval(() => {
      stage++;
      setCurrentStage(stage);
      
      if (stage >= STAGES.length) {
        clearInterval(interval);
        setTimeout(() => navigate('/dashboard/verification/REC-002'), 1000);
      }
    }, 1600);

    return () => clearInterval(interval);
  }, [navigate]);

  return (
    <div className="processing-container animate-fade-in">
      <div className="processing-card card">
        <div className="processing-badge">GovAI High-Throughput Pipeline</div>
        <h2 className="processing-title">Multi-Stage Land Record Processing</h2>
        <p className="processing-subtitle">Executing Indic OCR, Layout Classification &amp; Spatial Alignment</p>

        <div className="stepper">
          {STAGES.map((stage, index) => {
            const isCompleted = index < currentStage;
            const isActive = index === currentStage;
            const isPending = index > currentStage;

            return (
              <div key={stage.id} className={`step ${isCompleted ? 'completed' : ''} ${isActive ? 'active' : ''} ${isPending ? 'pending' : ''}`}>
                <div className="step-icon">
                  {isCompleted ? <CheckCircle2 size={22} className="completed-check" /> : stage.icon}
                  {isActive && <div className="spinner"></div>}
                </div>
                <div className="step-content">
                  <div className="step-label-row">
                    <h3>{stage.label}</h3>
                    {isCompleted && <span className="status-badge success">Passed</span>}
                    {isActive && <span className="status-badge active">Processing</span>}
                    {isPending && <span className="status-badge queued">Queued</span>}
                  </div>
                  <p className="step-desc">{stage.desc}</p>
                </div>
              </div>
            );
          })}
        </div>

        <div className="processing-footer-note">
          <p>
            Pipelines execute across distributed GPU worker nodes with automated fallback to the Human-in-the-Loop review queue.
          </p>
        </div>
      </div>
    </div>
  );
};
