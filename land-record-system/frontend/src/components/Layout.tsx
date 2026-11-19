import React from 'react';
import { Outlet, Link, useLocation } from 'react-router-dom';
import { 
  LayoutDashboard, 
  FileUp, 
  CheckSquare, 
  FileText, 
  //Map, 
  Database, 
  Cpu, 
  LogOut,
  Shield
} from 'lucide-react';

export function Layout() {
  const location = useLocation();
  const isActive = (path: string) => location.pathname === path;

  return (
    <div className="app-container">
      {/* Sidebar */}
      <aside className="sidebar" style={{ width: '260px', background: 'var(--bg-surface)', borderRight: '1px solid var(--border-color)', display: 'flex', flexDirection: 'column' }}>
        <div style={{ padding: '1.5rem', borderBottom: '1px solid var(--border-color)' }}>
          <div style={{ display: 'flex', alignItems: 'center', gap: '0.75rem' }}>
            <div style={{ background: 'var(--primary-glow)', padding: '0.5rem', borderRadius: 'var(--radius-md)' }}>
              <Shield size={24} style={{ color: 'var(--primary-color)' }} />
            </div>
            <div>
              <h2 style={{ fontSize: '1.1rem', fontWeight: 700 }}>LRDS Portal</h2>
              <span style={{ fontSize: '0.75rem', color: 'var(--text-dim)' }}>DILRMP Govt.</span>
            </div>
          </div>
        </div>

        {/* Officer Profile Card */}
        <div style={{ margin: '1rem', padding: '0.75rem', background: 'var(--bg-main)', borderRadius: 'var(--radius-md)', border: '1px solid var(--border-color)' }}>
          <div style={{ display: 'flex', alignItems: 'center', gap: '0.5rem', marginBottom: '0.25rem' }}>
            <div style={{ width: '8px', height: '8px', borderRadius: '50%', background: 'var(--success-color)' }}></div>
            <span style={{ fontSize: '0.75rem', fontWeight: 700, color: 'var(--success-color)' }}>VERIFIED</span>
          </div>
          <p style={{ fontSize: '0.85rem', fontWeight: 600 }}>OFFICER SHARMA</p>
          <span style={{ fontSize: '0.7rem', color: 'var(--text-muted)' }}>Revenue Inspector / Verifier</span>
        </div>

        {/* Navigation Links */}
        <nav style={{ padding: '0.5rem 1rem', flex: 1, display: 'flex', flexDirection: 'column', gap: '0.25rem' }}>
          <Link to="/dashboard" className={`btn ${isActive('/dashboard') ? 'btn-primary' : 'btn-secondary'}`} style={{ justifyContent: 'flex-start', width: '100%' }}>
            <LayoutDashboard size={16} /> Central Dashboard
          </Link>
          <Link to="/upload" className={`btn ${isActive('/upload') ? 'btn-primary' : 'btn-secondary'}`} style={{ justifyContent: 'flex-start', width: '100%' }}>
            <FileUp size={16} /> Multilingual Ingestion
          </Link>
          <Link to="/verify/REC-001" className={`btn ${isActive('/verify') ? 'btn-primary' : 'btn-secondary'}`} style={{ justifyContent: 'flex-start', width: '100%' }}>
            <CheckSquare size={16} /> HITL Review Queue
          </Link>
          <Link to="/dashboard" className="btn btn-secondary" style={{ justifyContent: 'flex-start', width: '100%' }}>
            <FileText size={16} /> All Digitized Records
          </Link>
          <Link to="/gis" className={`btn ${isActive('/gis') ? 'btn-primary' : 'btn-secondary'}`} style={{ justifyContent: 'flex-start', width: '100%' }}>
             Cadastral GIS Map
          </Link>
          <Link to="/dashboard" className="btn btn-secondary" style={{ justifyContent: 'flex-start', width: '100%' }}>
            <Database size={16} /> Repository &amp; Audit Logs
          </Link>
          <Link to="/dashboard" className="btn btn-secondary" style={{ justifyContent: 'flex-start', width: '100%' }}>
            <Cpu size={16} /> GovTech APIs &amp; Integrations
          </Link>
        </nav>

        {/* Sign Out */}
        <div style={{ padding: '1rem', borderTop: '1px solid var(--border-color)' }}>
          <button className="btn btn-danger" style={{ width: '100%', justifyContent: 'flex-start' }}>
            <LogOut size={16} /> Sign Out
          </button>
        </div>
      </aside>

      {/* Main Content Area */}
      <div className="main-content">
        <header style={{ height: '60px', background: 'var(--bg-surface)', borderBottom: '1px solid var(--border-color)', display: 'flex', alignItems: 'center', justifyContent: 'space-between', padding: '0 2rem' }}>
          <div style={{ fontSize: '0.85rem', color: 'var(--text-muted)' }}>
            Production Node: <strong style={{ color: 'var(--text-main)' }}>NIC-MH-04</strong>
          </div>
          <div style={{ fontSize: '0.85rem', color: 'var(--text-muted)' }}>
            National Land Records Digitization &amp; Spatial Alignment Ecosystem
          </div>
          <div style={{ fontSize: '0.85rem', color: 'var(--success-color)', fontWeight: 600 }}>
            ● Bhashini OCR • TrOCR Pipeline: Operational
          </div>
        </header>

        {/* Render Active Route */}
        <Outlet />
      </div>
    </div>
  );
}