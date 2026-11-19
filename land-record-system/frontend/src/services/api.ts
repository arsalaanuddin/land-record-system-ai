// frontend/src/services/api.ts

const API_BASE_URL = 'http://localhost:8000/api/v1';

export interface UploadOptions {
  file: File;
  language: string;
  documentType: string;
  state: string;
  district: string;
  enableDenoise: boolean;
  enableVector: boolean;
  enableDilrmp: boolean;
}

export const api = {
  // --- 1. Ingest Document Endpoint ---
  async uploadDocument(
    file: File, 
    language: string, 
    documentType: string,
    state: string,          // Dynamic from UI dropdown
    district: string,       // Dynamic from UI dropdown
    enableDenoise: boolean, // Dynamic from UI toggle
    enableVector: boolean,  // Dynamic from UI toggle
    enableDilrmp: boolean   // Dynamic from UI toggle
  ) {
    const formData = new FormData();
    formData.append('file', file);
    formData.append('language', language);
    formData.append('document_type', documentType);
    formData.append('state', state);
    formData.append('district', district);
    formData.append('enable_denoise', String(enableDenoise));
    formData.append('enable_cadastral_vector', String(enableVector));
    formData.append('enable_dilrmp_check', String(enableDilrmp));

    const response = await fetch(`${API_BASE_URL}/ingest/upload`, {
      method: 'POST',
      body: formData,
      // Note: Do NOT manually set Content-Type header; browser sets multipart boundary automatically
    });

    if (!response.ok) {
      const errorText = await response.text();
      throw new Error(`Server returned status ${response.status}: ${errorText}`);
    }

    return await response.json();
  },

  // --- 2. Fetch All Records ---
  async getAllRecords() {
    const response = await fetch(`${API_BASE_URL}/records`);
    if (!response.ok) throw new Error('Failed to fetch records list.');
    return await response.json();
  },

  // --- 3. Fetch Single Record for Verification Studio ---
  async getRecord(recordId: string) {
    const response = await fetch(`${API_BASE_URL}/records/${recordId}`);
    if (!response.ok) throw new Error(`Failed to fetch record details for ID: ${recordId}`);
    return await response.json();
  },

  // --- 4. Submit Verification / Approval ---
  async submitVerification(recordId: string, payload: {
    action: 'approve' | 'review' | 'reject';
    officer_id: string;
    role: string;
    updated_fields: Record<string, string>;
    remarks?: string;
  }) {
    const response = await fetch(`${API_BASE_URL}/records/${recordId}/verify`, {
      method: 'PUT',
      headers: { 'Content-Type': 'application/json' },
      body: JSON.stringify(payload),
    });
    if (!response.ok) throw new Error('Failed to submit verification review.');
    return await response.json();
  },

  // --- 5. Dashboard Statistics ---
  async getDashboardStats() {
    const response = await fetch(`${API_BASE_URL}/dashboard/stats`);
    if (!response.ok) throw new Error('Failed to fetch dashboard statistics.');
    return await response.json();
  }
};