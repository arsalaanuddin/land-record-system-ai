import React, { useEffect, useState } from 'react';
import { api, DashboardStats } from '../services/api';
import { 
  FileText, 
  CheckCircle, 
  AlertTriangle, 
  Activity, 
  Target, 
  BrainCircuit, 
  MapPin, 
  TrendingUp, 
  AlertOctagon,
  RefreshCw,
  Search
} from 'lucide-react';
import { useNavigate } from 'react-router-dom';
import './Dashboard.css';

export const Dashboard: React.FC = () => {
  const [stats, setStats] = useState<DashboardStats | null>(null);
  const [stateFilter, setStateFilter] = useState('');
  const navigate = useNavigate();

  useEffect(() => {
    api.getDashboardStats().then(setStats);
  }, []);

  if (!stats) {
    return (
      <div className="page-container loading-container">
        <RefreshCw size={24} className="spin-icon text-muted" />
        <p>Loading real-time DILRMP analytics...</p>
      </div>
    );
  }

  const filteredStates = stats.stateProgress.filter(s => 
    s.state.toLowerCase().includes(stateFilter.toLowerCase())
  );

  return (
    <div className="page-container animate-fade-in dashboard-page">
      {/* Header */}
      <div className="page-header">
        <div>
          <h1 className="page-title">
            <Activity size={26} className="text-primary" />
            Central Land Record Digitization Dashboard
          </h1>
          <p className="subtitle">
            DILRMP National Mission Monitoring • AI/OCR Extraction & Spatial Harmonization Metrics
          </p>
        </div>
        <div className="header-actions">
          <button className="btn btn-primary" onClick={() => navigate('/dashboard/upload')}>
            + Ingest New Land Document
          </button>
        </div>
      </div>

      {/* KPI Stats Grid */}
      <div className="dashboard-grid">
        <div className="stat-card card">
          <div className="stat-icon info"><FileText size={22} /></div>
          <div className="stat-details">
            <h3>Total Processed</h3>
            <p className="stat-value">{stats.totalProcessed.toLocaleString()}</p>
            <span className="stat-trend positive"><TrendingUp size={14} /> +8.4% this week</span>
          </div>
        </div>

        <div className="stat-card card">
          <div className="stat-icon success"><CheckCircle size={22} /></div>
          <div className="stat-details">
            <h3>Verified Records</h3>
            <p className="stat-value">{stats.verifiedRecords.toLocaleString()}</p>
            <span className="stat-trend positive">90.0% Validation Rate</span>
          </div>
        </div>

        <div className="stat-card card">
          <div className="stat-icon warning"><AlertTriangle size={22} /></div>
          <div className="stat-details">
            <h3>Pending Review Queue</h3>
            <p className="stat-value">{stats.requiresReview.toLocaleString()}</p>
            <span className="stat-trend neutral">Confidence &lt; 85% or Flagged</span>
          </div>
        </div>

        <div className="stat-card card highlight-card">
          <div className="stat-icon primary-accent"><Target size={22} /></div>
          <div className="stat-details">
            <h3>Extraction Accuracy</h3>
            <p className="stat-value">{stats.extractionAccuracy}%</p>
            <span className="stat-trend positive">Avg Confidence: {stats.avgConfidenceScore}%</span>
          </div>
        </div>

        <div className="stat-card card">
          <div className="stat-icon purple-accent"><BrainCircuit size={22} /></div>
          <div className="stat-details">
            <h3>Active Learning Retrained</h3>
            <p className="stat-value">{stats.activeLearningRetrainedCount}</p>
            <span className="stat-trend positive">Self-improving AI Loop Active</span>
          </div>
        </div>
      </div>

      {/* Center Row: Progress + Error Breakdown */}
      <div className="dashboard-two-col">
        {/* Processing Target Card */}
        <div className="card progress-overview-card">
          <div className="card-header-flex">
            <h3>DILRMP National Modernization Target</h3>
            <span className="badge badge-success">Phase II In-Progress</span>
          </div>
          
          <div className="target-progress-bar-wrapper">
            <div className="progress-bar-container">
              <div className="progress-bar" style={{ width: `${stats.processingProgress}%` }}></div>
            </div>
            <div className="progress-meta">
              <span className="meta-left"><strong>{stats.processingProgress}% Completed</strong> (Cadastral &amp; Textual)</span>
              <span className="meta-right">Target Deadline: Q4 2026</span>
            </div>
          </div>

          <div className="progress-milestones">
            <div className="milestone-item">
              <span className="milestone-label">Cadastral Maps Vectorized</span>
              <span className="milestone-val">84.2%</span>
            </div>
            <div className="milestone-item">
              <span className="milestone-label">Textual RoR Digitized</span>
              <span className="milestone-val">93.5%</span>
            </div>
            <div className="milestone-item">
              <span className="milestone-label">SRO Integration Rate</span>
              <span className="milestone-val">91.0%</span>
            </div>
          </div>
        </div>

        {/* Error Statistics Breakdown */}
        <div className="card error-stats-card">
          <div className="card-header-flex">
            <h3>
              <AlertOctagon size={18} className="text-warning inline-icon" />
              OCR &amp; Validation Error Breakdown
            </h3>
            <span className="badge badge-warning">1,250 Exceptions</span>
          </div>
          <p className="section-subtext">Distribution of failure causes triggering Human-in-the-Loop review.</p>

          <div className="error-list">
            {stats.errorStats.map((err, idx) => (
              <div key={idx} className="error-stat-row">
                <div className="error-stat-header">
                  <span className="error-stat-name">{err.type}</span>
                  <span className="error-stat-numbers">{err.count} ({err.percentage}%)</span>
                </div>
                <div className="error-bar-bg">
                  <div className="error-bar-fill" style={{ width: `${err.percentage * 2.2}%`, backgroundColor: err.color }}></div>
                </div>
              </div>
            ))}
          </div>
        </div>
      </div>

      {/* State-wise & District-wise Digitization Progress Table */}
      <div className="card state-progress-card">
        <div className="card-header-flex">
          <div>
            <h3>
              <MapPin size={20} className="text-primary inline-icon" />
              State &amp; District-wise Digitization Progress
            </h3>
            <p className="section-subtext">Cumulative tracking across high-volume revenue jurisdictions</p>
          </div>
          <div className="input-with-icon search-states">
            <Search size={16} className="input-icon" />
            <input 
              type="text" 
              placeholder="Search State..." 
              value={stateFilter}
              onChange={(e) => setStateFilter(e.target.value)}
              className="input-field input-field-sm"
            />
          </div>
        </div>

        <div className="table-container">
          <table className="state-table">
            <thead>
              <tr>
                <th>State / UT</th>
                <th>Districts Covered</th>
                <th>Total Land Parcels</th>
                <th>Verified Records</th>
                <th>Pending Queue</th>
                <th>OCR Accuracy</th>
                <th>Digitization Progress</th>
              </tr>
            </thead>
            <tbody>
              {filteredStates.map((st) => (
                <tr key={st.state}>
                  <td><strong>{st.state}</strong></td>
                  <td>{st.digitizedDistricts} / {st.totalDistricts}</td>
                  <td>{(st.totalParcels / 1000000).toFixed(2)} Million</td>
                  <td className="text-success font-semibold">{(st.verifiedCount / 1000000).toFixed(2)} M</td>
                  <td className="text-warning">{(st.pendingReview / 1000).toFixed(0)}k</td>
                  <td>
                    <span className="badge badge-success">{st.accuracy}%</span>
                  </td>
                  <td>
                    <div className="mini-progress-wrapper">
                      <div className="mini-progress-bar">
                        <div className="mini-progress-fill" style={{ width: `${st.progressPercent}%` }}></div>
                      </div>
                      <span className="mini-progress-text">{st.progressPercent}%</span>
                    </div>
                  </td>
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </div>

      {/* Recent Activity Stream */}
      <div className="card activity-card">
        <h3>Live System Ingestion &amp; Verification Activity</h3>
        <ul className="activity-list">
          {stats.recentActivity.map((act) => (
            <li key={act.id} className="activity-item">
              <div className={`activity-dot ${act.type}`}></div>
              <div className="activity-info">
                <p>{act.text}</p>
                <span className="activity-time">{act.time}</span>
              </div>
            </li>
          ))}
        </ul>
      </div>
    </div>
  );
};
