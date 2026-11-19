const API_BASE_URL = 'http://localhost:8000/api/v1';

export const api = {
  async uploadDocument(file: File, language: string, documentType: string) {
    const formData = new FormData();
    formData.append('file', file);
    formData.append('language', language || 'auto');
    formData.append('document_type', documentType || 'register_7_12');
    
    // Explicitly append all expected backend form parameters to prevent 422 errors
    formData.append('state', 'Maharashtra');
    formData.append('district', 'Pune');
    formData.append('enable_denoise', 'true');
    formData.append('enable_cadastral_vector', 'true');
    formData.append('enable_dilrmp_check', 'true');

    const response = await fetch(`${API_BASE_URL}/ingest/upload`, {
      method: 'POST',
      body: formData,
    });

    if (!response.ok) {
      const errorText = await response.text();
      throw new Error(`Server returned status ${response.status}: ${errorText}`);
    }

    return await response.json();
  },
};