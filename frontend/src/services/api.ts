/**
 * API service for communicating with the FastAPI backend.
 * Includes error handling, request tracking, timeout, and retry logic.
 */

import errorHandler from './errorHandler';

const API_BASE_URL = import.meta.env.VITE_API_URL || 'http://localhost:8000';
const REQUEST_TIMEOUT_MS = 60000; // 60 seconds

// ============================================================
// Types
// ============================================================

export interface UploadResponse {
  success: boolean;
  file_id: string;
  message: string;
}

export interface QueryRequest {
  question: string;
  file_ids?: string[];
  session_id?: string;
}

export interface SourceInfo {
  file_id: string;
  filename?: string;
  file_name?: string;
  page_number?: number;
  page?: number;
  section?: string;
  content_snippet: string;
  snippet?: string;
  relevance_score: number;
}

export interface QueryResponse {
  answer: string;
  sources: SourceInfo[];
  metadata: {
    processing_time: number;
    model_used: string;
    intent?: string;
    request_id?: string;
  };
  session_id?: string;
}

export interface FileInfo {
  file_id: string;
  filename: string;
  status: string;
  chunk_count: number;
}

export interface HealthResponse {
  status: string;
  embedding_model: string;
  llm_model: string;
  document_count: number;
  total_chunks: number;
}

export interface ChatSessionInfo {
  session_id: string;
  title: string;
  created_at: string;
  message_count: number;
}

export interface ChatMessageInfo {
  role: string;
  content: string;
  timestamp: string;
}

export interface ChatHistoryResponse {
  session_id: string;
  messages: ChatMessageInfo[];
}

export interface StreamToken {
  token: string;
  done: boolean;
  session_id?: string;
  sources?: SourceInfo[];
  error?: boolean;
}

// ============================================================
// API Service Class
// ============================================================

export class ApiService {
  private baseUrl: string;
  private requestTimeout: number;

  constructor() {
    this.baseUrl = API_BASE_URL;
    this.requestTimeout = REQUEST_TIMEOUT_MS;
  }

  /**
   * Generate unique request ID for tracing
   */
  private generateRequestId(): string {
    return `${Date.now()}-${Math.random().toString(36).substr(2, 9)}`;
  }

  /**
   * Create fetch request with timeout
   */
  private fetchWithTimeout(
    url: string,
    options: RequestInit = {}
  ): Promise<Response> {
    return Promise.race([
      fetch(url, options),
      new Promise<Response>((_, reject) =>
        setTimeout(
          () => reject(new Error('Request timeout')),
          this.requestTimeout
        )
      ),
    ]);
  }

  /**
   * Handle API response and errors
   */
  private async handleResponse<T>(response: Response, requestId: string): Promise<T> {
    if (!response.ok) {
      let errorDetail = response.statusText;
      try {
        const body = await response.json();
        if (body.detail) {
          if (Array.isArray(body.detail)) {
            // FastAPI validation error array mapping
            errorDetail = body.detail.map((err: any) => `${err.loc.join('.')}: ${err.msg}`).join(', ');
          } else {
            errorDetail = body.detail;
          }
        }
      } catch {
        // Ignore JSON parse errors
      }

      const error = new Error(errorDetail);
      errorHandler.logError(error, {
        requestId,
        status: response.status,
        url: response.url,
      });

      throw error;
    }
    return response.json();
  }

  // ---- Upload & Files ----

  async uploadFile(file: File): Promise<UploadResponse> {
    const requestId = this.generateRequestId();
    const formData = new FormData();
    formData.append('file', file);

    try {
      const response = await this.fetchWithTimeout(
        `${this.baseUrl}/upload`,
        {
          method: 'POST',
          body: formData,
          headers: {
            'X-Request-ID': requestId,
          },
        }
      );

      return this.handleResponse<UploadResponse>(response, requestId);
    } catch (error) {
      errorHandler.logError(error as Error, {
        action: 'uploadFile',
        fileName: file.name,
        requestId,
      });
      throw error;
    }
  }

  async listFiles(): Promise<FileInfo[]> {
    const requestId = this.generateRequestId();
    try {
      const response = await this.fetchWithTimeout(
        `${this.baseUrl}/files`,
        {
          headers: { 'X-Request-ID': requestId },
        }
      );
      return this.handleResponse<FileInfo[]>(response, requestId);
    } catch (error) {
      errorHandler.logError(error as Error, {
        action: 'listFiles',
        requestId,
      });
      throw error;
    }
  }

  async getFileStatus(
    fileId: string
  ): Promise<{ status: string; progress?: number }> {
    const requestId = this.generateRequestId();
    try {
      const response = await this.fetchWithTimeout(
        `${this.baseUrl}/status/${fileId}`,
        {
          headers: { 'X-Request-ID': requestId },
        }
      );
      return this.handleResponse<{ status: string; progress?: number }>(
        response,
        requestId
      );
    } catch (error) {
      errorHandler.logError(error as Error, {
        action: 'getFileStatus',
        fileId,
        requestId,
      });
      throw error;
    }
  }

  async deleteFile(fileId: string): Promise<{ success: boolean }> {
    const requestId = this.generateRequestId();
    try {
      const response = await this.fetchWithTimeout(
        `${this.baseUrl}/files/${fileId}`,
        {
          method: 'DELETE',
          headers: { 'X-Request-ID': requestId },
        }
      );
      return this.handleResponse<{ success: boolean }>(response, requestId);
    } catch (error) {
      errorHandler.logError(error as Error, {
        action: 'deleteFile',
        fileId,
        requestId,
      });
      throw error;
    }
  }

  // ---- Query ----

  async queryNotes(request: QueryRequest): Promise<QueryResponse> {
    const requestId = this.generateRequestId();
    try {
      const response = await this.fetchWithTimeout(
        `${this.baseUrl}/query`,
        {
          method: 'POST',
          headers: {
            'Content-Type': 'application/json',
            'X-Request-ID': requestId,
          },
          body: JSON.stringify(request),
        }
      );
      const result = await this.handleResponse<QueryResponse>(
        response,
        requestId
      );
      result.metadata.request_id = requestId;
      return result;
    } catch (error) {
      errorHandler.logError(error as Error, {
        action: 'queryNotes',
        question: request.question?.substring(0, 50),
        requestId,
      });
      throw error;
    }
  }

  async queryNotesStream(
    request: QueryRequest,
    onToken: (token: string) => void,
    onDone: (sessionId?: string, sources?: SourceInfo[]) => void,
    onError: (error: string) => void
  ): Promise<void> {
    const requestId = this.generateRequestId();
    try {
      const response = await this.fetchWithTimeout(
        `${this.baseUrl}/query/stream`,
        {
          method: 'POST',
          headers: {
            'Content-Type': 'application/json',
            'X-Request-ID': requestId,
          },
          body: JSON.stringify(request),
        }
      );

      if (!response.ok) {
        let errorDetail = response.statusText;
        try {
          const body = await response.json();
          errorDetail = body.detail || errorDetail;
        } catch {
          // Ignore
        }
        const error = new Error(errorDetail);
        errorHandler.logError(error, {
          action: 'queryNotesStream',
          status: response.status,
          requestId,
        });
        onError(errorDetail);
        return;
      }

      const reader = response.body?.getReader();
      if (!reader) {
        const error = new Error('No response body');
        errorHandler.logError(error, { action: 'queryNotesStream', requestId });
        onError('No response body');
        return;
      }

      const decoder = new TextDecoder();
      let buffer = '';

      while (true) {
        const { done, value } = await reader.read();
        if (done) break;

        buffer += decoder.decode(value, { stream: true });
        const lines = buffer.split('\n');
        buffer = lines.pop() || '';

        for (const line of lines) {
          if (line.startsWith('data: ')) {
            try {
              const data: StreamToken = JSON.parse(line.slice(6));
              if (data.error) {
                const error = new Error(data.token);
                errorHandler.logError(error, {
                  action: 'queryNotesStream',
                  requestId,
                });
                onError(data.token);
                return;
              }
              if (data.done) {
                onDone(data.session_id, data.sources);
                return;
              }
              onToken(data.token);
            } catch (parseError) {
              // Ignore malformed SSE data
              console.warn('Failed to parse SSE data:', line, parseError);
            }
          }
        }
      }
    } catch (err) {
      const errorMsg = err instanceof Error ? err.message : 'Stream connection failed';
      errorHandler.logError(new Error(errorMsg), {
        action: 'queryNotesStream',
        requestId,
      });
      onError(errorMsg);
    }
  }

  // ---- Health ----

  async getHealth(): Promise<HealthResponse> {
    const requestId = this.generateRequestId();
    try {
      const response = await this.fetchWithTimeout(
        `${this.baseUrl}/health`,
        {
          headers: { 'X-Request-ID': requestId },
        }
      );
      return this.handleResponse<HealthResponse>(response, requestId);
    } catch (error) {
      errorHandler.logError(error as Error, {
        action: 'getHealth',
        requestId,
      });
      throw error;
    }
  }

  // ---- Chat Sessions ----

  async listChatSessions(): Promise<ChatSessionInfo[]> {
    const requestId = this.generateRequestId();
    try {
      const response = await this.fetchWithTimeout(
        `${this.baseUrl}/chat/sessions`,
        {
          headers: { 'X-Request-ID': requestId },
        }
      );
      return this.handleResponse<ChatSessionInfo[]>(response, requestId);
    } catch (error) {
      errorHandler.logError(error as Error, {
        action: 'listChatSessions',
        requestId,
      });
      throw error;
    }
  }

  async createChatSession(): Promise<{ session_id: string }> {
    const requestId = this.generateRequestId();
    try {
      const response = await this.fetchWithTimeout(
        `${this.baseUrl}/chat/sessions`,
        {
          method: 'POST',
          headers: { 'X-Request-ID': requestId },
        }
      );
      return this.handleResponse<{ session_id: string }>(response, requestId);
    } catch (error) {
      errorHandler.logError(error as Error, {
        action: 'createChatSession',
        requestId,
      });
      throw error;
    }
  }

  async getChatSessionHistory(
    sessionId: string
  ): Promise<ChatHistoryResponse> {
    const requestId = this.generateRequestId();
    try {
      const response = await this.fetchWithTimeout(
        `${this.baseUrl}/chat/sessions/${sessionId}`,
        {
          headers: { 'X-Request-ID': requestId },
        }
      );
      return this.handleResponse<ChatHistoryResponse>(response, requestId);
    } catch (error) {
      errorHandler.logError(error as Error, {
        action: 'getChatSessionHistory',
        sessionId,
        requestId,
      });
      throw error;
    }
  }

  async deleteChatSession(sessionId: string): Promise<{ success: boolean }> {
    const requestId = this.generateRequestId();
    try {
      const response = await this.fetchWithTimeout(
        `${this.baseUrl}/chat/sessions/${sessionId}`,
        {
          method: 'DELETE',
          headers: { 'X-Request-ID': requestId },
        }
      );
      return this.handleResponse<{ success: boolean }>(response, requestId);
    } catch (error) {
      errorHandler.logError(error as Error, {
        action: 'deleteChatSession',
        sessionId,
        requestId,
      });
      throw error;
    }
  }
}

export const apiService = new ApiService();