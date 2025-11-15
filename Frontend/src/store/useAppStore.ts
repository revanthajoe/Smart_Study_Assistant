import { create } from 'zustand';
import { persist } from 'zustand/middleware';

export interface ChatMessage {
  id: string;
  role: 'user' | 'assistant';
  content: string;
  timestamp: Date | string; // Allow both Date and string for localStorage compatibility
  isStreaming?: boolean;
}

export interface UploadedFile {
  id: string;
  name: string;
  size: number;
  type: string;
  uploadedAt: Date | string; // Allow both Date and string for localStorage compatibility
  status: 'uploading' | 'processing' | 'ready' | 'error';
  progress?: number;
}

interface AppState {
  // Theme
  theme: 'light' | 'dark';
  setTheme: (theme: 'light' | 'dark') => void;

  // Files
  uploadedFiles: UploadedFile[];
  addFile: (file: UploadedFile) => void;
  updateFileStatus: (id: string, status: UploadedFile['status'], progress?: number) => void;
  removeFile: (id: string) => void;

  // Chat
  chatMessages: ChatMessage[];
  addMessage: (message: Omit<ChatMessage, 'id' | 'timestamp'>) => void;
  updateMessage: (id: string, updates: Partial<ChatMessage>) => void;
  clearChat: () => void;

  // UI State
  isUploading: boolean;
  setIsUploading: (uploading: boolean) => void;
  
  currentPage: 'upload' | 'chat';
  setCurrentPage: (page: 'upload' | 'chat') => void;

  // Sidebar
  isSidebarOpen: boolean;
  setIsSidebarOpen: (open: boolean) => void;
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
      updateFileStatus: (id, status, progress) =>
        set((state) => ({
          uploadedFiles: state.uploadedFiles.map((file) =>
            file.id === id ? { ...file, status, progress } : file
          ),
        })),
      removeFile: (id) =>
        set((state) => ({
          uploadedFiles: state.uploadedFiles.filter((file) => file.id !== id),
        })),

      // Chat
      chatMessages: [],
      addMessage: (message) => {
        const newMessage: ChatMessage = {
          ...message,
          id: crypto.randomUUID(),
          timestamp: new Date(),
        };
        set((state) => ({
          chatMessages: [...state.chatMessages, newMessage],
        }));
      },
      updateMessage: (id, updates) =>
        set((state) => ({
          chatMessages: state.chatMessages.map((msg) =>
            msg.id === id ? { ...msg, ...updates } : msg
          ),
        })),
      clearChat: () => set({ chatMessages: [] }),

      // UI State
      isUploading: false,
      setIsUploading: (uploading) => set({ isUploading: uploading }),
      
      currentPage: 'upload',
      setCurrentPage: (page) => set({ currentPage: page }),

      // Sidebar
      isSidebarOpen: false,
      setIsSidebarOpen: (open) => set({ isSidebarOpen: open }),
    }),
    {
      name: 'study-notes-store',
      partialize: (state) => ({
        theme: state.theme,
        uploadedFiles: state.uploadedFiles,
        chatMessages: state.chatMessages,
      }),
    }
  )
);