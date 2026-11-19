import React from 'react';
import './Layout.css';

export const Navbar: React.FC = () => {
  return (
    <header className="top-banner-bar">
      <div className="banner-left">
        <span className="env-pill">Production Node: NIC-MH-04</span>
        <span className="divider">•</span>
        <span className="banner-text">National Land Records Digitization &amp; Spatial Alignment Ecosystem</span>
      </div>
      <div className="banner-right">
        <span className="live-status-dot"></span>
        <span className="live-status-text">Bhashini OCR + TrOCR Pipeline: Operational</span>
      </div>
    </header>
  );
};

