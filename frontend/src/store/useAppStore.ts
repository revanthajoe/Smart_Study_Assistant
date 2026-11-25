import { create } from 'zustand';
import { persist } from 'zustand/middleware';

export interface ChatMessage {
  id: string;
  role: 'user' | 'assistant';
  content: string;
  timestamp: Date | string;
  isStreaming?: boolean;
  sources?: {
    file_id: string;
    content_snippet: string;
    relevance_score: number;
    filename?: string;
  }[];
}

export interface UploadedFile {
  id: string;
  name: string;
  size: number;
  type: string;
  uploadedAt: Date | string;
  status: 'uploading' | 'processing' | 'ready' | 'error';
  progress?: number;
}

export interface ChatSessionSummary {
  sessionId: string;
  title: string;
  createdAt: string;
  messageCount: number;
}

interface AppState {
  // Theme
  theme: 'light' | 'dark';
  setTheme: (theme: 'light' | 'dark') => void;

  // Files
  uploadedFiles: UploadedFile[];
  addFile: (file: UploadedFile) => void;
  updateFileStatus: (id: string, status: UploadedFile['status'], progress?: number, newId?: string) => void;
  removeFile: (id: string) => void;
  syncFilesFromBackend: (backendFiles: Array<{ file_id: string; filename: string; status: string; chunk_count: number }>) => void;

  // Chat
  chatMessages: ChatMessage[];
  addMessage: (message: Omit<ChatMessage, 'id' | 'timestamp'>) => string;
  updateMessage: (id: string, updates: Partial<ChatMessage>) => void;
  appendToMessage: (id: string, token: string) => void;
  clearChat: () => void;

  // Chat Sessions
  currentSessionId: string | null;
  setCurrentSessionId: (id: string | null) => void;
  chatSessions: ChatSessionSummary[];
  setChatSessions: (sessions: ChatSessionSummary[]) => void;
  addChatSession: (session: ChatSessionSummary) => void;
  removeChatSession: (sessionId: string) => void;

  // UI State
  isUploading: boolean;
  setIsUploading: (uploading: boolean) => void;
  
  currentPage: 'upload' | 'chat';
  setCurrentPage: (page: 'upload' | 'chat') => void;

  // Sidebar
  isSidebarOpen: boolean;
  setIsSidebarOpen: (open: boolean) => void;
  sidebarTab: 'documents' | 'history';
  setSidebarTab: (tab: 'documents' | 'history') => void;

  // Export
  exportChat: (format: 'md' | 'txt') => void;
}

export const useAppStore = create<AppState>()(
  persist(
    (set, get) => ({
      // Theme
      theme: 'dark',
      setTheme: (theme) => set({ theme }),

      // Files
      uploadedFiles: [],
      addFile: (file) => 
        set((state) => ({ 
          uploadedFiles: [...state.uploadedFiles, file] 
        })),
      updateFileStatus: (id, status, progress, newId) =>
        set((state) => ({
          uploadedFiles: state.uploadedFiles.map((file) =>
            file.id === id
              ? { ...file, id: newId || file.id, status, progress }
              : file
          ),
        })),
      removeFile: (id) =>
        set((state) => ({
          uploadedFiles: state.uploadedFiles.filter((file) => file.id !== id),
        })),
      syncFilesFromBackend: (backendFiles) =>
        set((state) => {
          const backendMap = new Map(backendFiles.map((f) => [f.file_id, f]));
          const existingMap = new Map(state.uploadedFiles.map((f) => [f.id, f]));

          const synced: UploadedFile[] = [];

          // Keep in-flight uploads/errors and backend-confirmed files
          for (const bf of backendFiles) {
            const existing = existingMap.get(bf.file_id);
            const mappedStatus: UploadedFile['status'] =
              bf.status === 'completed'
                ? 'ready'
                : bf.status === 'failed'
                  ? 'error'
                  : 'processing';
            synced.push({
              id: bf.file_id,
              name: bf.filename,
              size: existing?.size ?? 0,
              type: existing?.type ?? 'application/octet-stream',
              status: mappedStatus,
              progress: mappedStatus === 'ready' ? 100 : undefined,
              uploadedAt: existing?.uploadedAt ?? new Date(),
            });
          }

          // Preserve actively uploading files not yet on backend
          for (const f of state.uploadedFiles) {
            if (f.status === 'uploading' && !backendMap.has(f.id)) {
              synced.push(f);
            }
          }

          return { uploadedFiles: synced };
        }),

      // Chat
      chatMessages: [],
      addMessage: (message) => {
        const id = crypto.randomUUID();
        const newMessage: ChatMessage = {
          ...message,
          id,
          timestamp: new Date(),
        };
        set((state) => ({
          chatMessages: [...state.chatMessages, newMessage],
        }));
        return id;
      },
      updateMessage: (id, updates) =>
        set((state) => ({
          chatMessages: state.chatMessages.map((msg) =>
            msg.id === id ? { ...msg, ...updates } : msg
          ),
        })),
      appendToMessage: (id, token) =>
        set((state) => ({
          chatMessages: state.chatMessages.map((msg) =>
            msg.id === id ? { ...msg, content: msg.content + token } : msg
          ),
        })),
      clearChat: () => set({ chatMessages: [], currentSessionId: null }),

      // Chat Sessions
      currentSessionId: null,
      setCurrentSessionId: (id) => set({ currentSessionId: id }),
      chatSessions: [],
      setChatSessions: (sessions) => set({ chatSessions: sessions }),
      addChatSession: (session) =>
        set((state) => ({
          chatSessions: [session, ...state.chatSessions],
        })),
      removeChatSession: (sessionId) =>
        set((state) => ({
          chatSessions: state.chatSessions.filter((s) => s.sessionId !== sessionId),
        })),

      // UI State
      isUploading: false,
      setIsUploading: (uploading) => set({ isUploading: uploading }),
      
      currentPage: 'upload',
      setCurrentPage: (page) => set({ currentPage: page }),

      // Sidebar
      isSidebarOpen: false,
      setIsSidebarOpen: (open) => set({ isSidebarOpen: open }),
      sidebarTab: 'documents',
      setSidebarTab: (tab) => set({ sidebarTab: tab }),

      // Export
      exportChat: (format) => {
        const { chatMessages } = get();
        if (chatMessages.length === 0) return;

        let content = '';
        const timestamp = new Date().toLocaleString();

        if (format === 'md') {
          content = `# IntelliLearn Chat Export\n\n_Exported on ${timestamp}_\n\n---\n\n`;
          chatMessages.forEach((msg) => {
            const role = msg.role === 'user' ? '**You**' : '**AI Assistant**';
            content += `### ${role}\n\n${msg.content}\n\n---\n\n`;
          });
        } else {
          content = `IntelliLearn Chat Export\nExported on ${timestamp}\n${'='.repeat(50)}\n\n`;
          chatMessages.forEach((msg) => {
            const role = msg.role === 'user' ? 'You' : 'AI Assistant';
            content += `[${role}]\n${msg.content}\n\n${'-'.repeat(40)}\n\n`;
          });
        }

        const blob = new Blob([content], { type: 'text/plain;charset=utf-8' });
        const url = URL.createObjectURL(blob);
        const a = document.createElement('a');
        a.href = url;
        a.download = `intellilearn-chat-${Date.now()}.${format}`;
        document.body.appendChild(a);
        a.click();
        document.body.removeChild(a);
        URL.revokeObjectURL(url);
      },
    }),
    {
      name: 'study-notes-store',
      partialize: (state) => ({
        theme: state.theme,
        uploadedFiles: state.uploadedFiles,
        chatMessages: state.chatMessages,
        currentSessionId: state.currentSessionId,
        chatSessions: state.chatSessions,
      }),
    }
  )
);