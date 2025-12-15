import axios from "axios";

// Default to backend port 8000
const API_BASE_URL = "http://localhost:8000/api/v1";

export interface DocumentInfo {
  document_id: string;
  filename: string;
  num_chunks: number;
  indexed: boolean;
  file_size?: number;
  created_at?: string;
}

export interface SourceCitation {
  citation_id: number;
  document_id: string;
  filename?: string;
  page_number?: number;
  excerpt: string;
}

export interface ChatResponse {
  response_text: string;
  focused_document_id?: string;
  suggested_questions?: string[];
  sources?: SourceCitation[];
}

export const api = {
  // Documents
  uploadDocument: async (file: File) => {
    const formData = new FormData();
    formData.append("file", file);
    const res = await axios.post(`${API_BASE_URL}/documents`, formData, {
      headers: { "Content-Type": "multipart/form-data" },
    });
    return res.data;
  },

  listDocuments: async () => {
    const res = await axios.get(`${API_BASE_URL}/documents`);
    // The API returns { documents: [...] }
    return res.data.documents as DocumentInfo[];
  },
  
  getDocumentStatus: async (docId: string) => {
    const res = await axios.get(`${API_BASE_URL}/documents/${docId}/status`);
    return res.data as DocumentInfo;
  },

  // Agent / Chat
  sendMessage: async (text: string) => {
    const res = await axios.post(`${API_BASE_URL}/agent/converse/`, { text });
    return res.data as ChatResponse;
  },

  // Global Search (if needed separately)
  search: async (query: string) => {
      const res = await axios.post(`${API_BASE_URL}/search`, { query });
      return res.data; // Returns answer + sources
  },

  deleteDocument: async (docId: string) => {
    await axios.delete(`${API_BASE_URL}/documents/${docId}`);
  }
};
