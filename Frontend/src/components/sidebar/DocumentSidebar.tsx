import { useState } from 'react';
import { motion, AnimatePresence } from 'framer-motion';
import { FileText, Eye, X, Upload, MessageSquare, Sparkles, Lightbulb, BookOpen, History } from 'lucide-react';
import { useAppStore } from '@/store/useAppStore';
import { Button } from '@/components/ui/button';
import { ScrollArea } from '@/components/ui/scroll-area';
import { Badge } from '@/components/ui/badge';
import { ChatSessionSidebar } from '@/components/chat/ChatSessionSidebar';

interface DocumentSidebarProps {
  isOpen: boolean;
  onToggle: () => void;
}

export const DocumentSidebar = ({ isOpen, onToggle }: DocumentSidebarProps) => {
  const { uploadedFiles, sidebarTab, setSidebarTab } = useAppStore();
  const [selectedFile, setSelectedFile] = useState<string | null>(null);
  
  const readyFiles = uploadedFiles.filter(file => file.status === 'ready');

  const formatFileSize = (bytes: number): string => {
    if (bytes === 0) return '0 Bytes';
    const k = 1024;
    const sizes = ['Bytes', 'KB', 'MB', 'GB'];
    const i = Math.floor(Math.log(bytes) / Math.log(k));
    return parseFloat((bytes / Math.pow(k, i)).toFixed(2)) + ' ' + sizes[i];
  };

  const getFileExtension = (filename: string): string => {
    return filename.split('.').pop()?.toUpperCase() || 'FILE';
  };

  return (
    <>
      {/* Sidebar */}
      <AnimatePresence>
        {isOpen && (
          <motion.div
            initial={{ x: -320 }}
            animate={{ x: 0 }}
            exit={{ x: -320 }}
            transition={{ duration: 0.3, ease: "easeInOut" }}
            className="fixed left-0 top-20 bottom-0 w-80 bg-card/95 backdrop-blur-md border-r border-border z-40 shadow-elegant"
          >
            <div className="flex flex-col h-full">
              {/* Tab Switcher */}
              <div className="p-3 border-b border-border">
                <div className="flex rounded-lg bg-muted/30 p-1">
                  <button
                    onClick={() => setSidebarTab('documents')}
                    className={`flex-1 flex items-center justify-center space-x-2 py-2 px-3 rounded-md text-sm font-medium transition-all ${
                      sidebarTab === 'documents'
                        ? 'bg-background shadow-sm text-foreground'
                        : 'text-muted-foreground hover:text-foreground'
                    }`}
                  >
                    <FileText className="w-4 h-4" />
                    <span>Documents</span>
                    {readyFiles.length > 0 && (
                      <Badge variant="secondary" className="h-5 px-1.5 text-[10px]">
                        {readyFiles.length}
                      </Badge>
                    )}
                  </button>
                  <button
                    onClick={() => setSidebarTab('history')}
                    className={`flex-1 flex items-center justify-center space-x-2 py-2 px-3 rounded-md text-sm font-medium transition-all ${
                      sidebarTab === 'history'
                        ? 'bg-background shadow-sm text-foreground'
                        : 'text-muted-foreground hover:text-foreground'
                    }`}
                  >
                    <History className="w-4 h-4" />
                    <span>History</span>
                  </button>
                </div>
              </div>

              {/* Content */}
              {sidebarTab === 'documents' ? (
                <>
                  {/* Document List */}
                  <ScrollArea className="flex-1">
                    <div className="p-4 space-y-3">
                      {readyFiles.length === 0 ? (
                        <div className="space-y-4">
                          {/* Welcome Message */}
                          <motion.div
                            initial={{ opacity: 0, scale: 0.95 }}
                            animate={{ opacity: 1, scale: 1 }}
                            transition={{ delay: 0.1 }}
                            className="text-center py-6 space-y-3"
                          >
                            <div className="w-20 h-20 bg-gradient-primary rounded-2xl flex items-center justify-center mx-auto shadow-glow">
                              <BookOpen className="w-10 h-10 text-white" />
                            </div>
                            <h3 className="font-semibold text-lg">Welcome to IntelliLearn</h3>
                            <p className="text-sm text-muted-foreground px-4">
                              Upload your study materials and ask questions to get instant answers!
                            </p>
                          </motion.div>

                          {/* Info Boxes */}
                          <motion.div
                            initial={{ opacity: 0, y: 20 }}
                            animate={{ opacity: 1, y: 0 }}
                            transition={{ delay: 0.2 }}
                            className="glass-card p-4 rounded-lg border border-primary/20"
                          >
                            <div className="flex items-start space-x-3">
                              <div className="w-10 h-10 bg-primary/10 rounded-lg flex items-center justify-center flex-shrink-0">
                                <Upload className="w-5 h-5 text-primary" />
                              </div>
                              <div>
                                <h4 className="font-semibold text-sm mb-1">Upload Documents</h4>
                                <p className="text-xs text-muted-foreground">
                                  PDF, DOCX, PPTX, TXT, MD, and images supported.
                                </p>
                              </div>
                            </div>
                          </motion.div>

                          <motion.div
                            initial={{ opacity: 0, y: 20 }}
                            animate={{ opacity: 1, y: 0 }}
                            transition={{ delay: 0.3 }}
                            className="glass-card p-4 rounded-lg border border-secondary/20"
                          >
                            <div className="flex items-start space-x-3">
                              <div className="w-10 h-10 bg-secondary/10 rounded-lg flex items-center justify-center flex-shrink-0">
                                <MessageSquare className="w-5 h-5 text-secondary" />
                              </div>
                              <div>
                                <h4 className="font-semibold text-sm mb-1">Ask Questions</h4>
                                <p className="text-xs text-muted-foreground">
                                  Get AI-powered answers with streaming responses.
                                </p>
                              </div>
                            </div>
                          </motion.div>

                          <motion.div
                            initial={{ opacity: 0, y: 20 }}
                            animate={{ opacity: 1, y: 0 }}
                            transition={{ delay: 0.4 }}
                            className="glass-card p-4 rounded-lg border border-accent/20"
                          >
                            <div className="flex items-start space-x-3">
                              <div className="w-10 h-10 bg-accent/10 rounded-lg flex items-center justify-center flex-shrink-0">
                                <Sparkles className="w-5 h-5 text-accent" />
                              </div>
                              <div>
                                <h4 className="font-semibold text-sm mb-1">Smart Features</h4>
                                <p className="text-xs text-muted-foreground">
                                  Summaries, quizzes, source citations, and chat export.
                                </p>
                              </div>
                            </div>
                          </motion.div>

                          <motion.div
                            initial={{ opacity: 0, y: 20 }}
                            animate={{ opacity: 1, y: 0 }}
                            transition={{ delay: 0.5 }}
                            className="p-4 rounded-lg bg-muted/30 border border-border"
                          >
                            <div className="flex items-start space-x-2 mb-3">
                              <Lightbulb className="w-4 h-4 text-primary flex-shrink-0 mt-0.5" />
                              <h4 className="font-semibold text-sm">Quick Tips</h4>
                            </div>
                            <ul className="space-y-2 text-xs text-muted-foreground">
                              <li className="flex items-start">
                                <span className="text-primary mr-2">•</span>
                                <span>Supports files up to 50MB</span>
                              </li>
                              <li className="flex items-start">
                                <span className="text-primary mr-2">•</span>
                                <span>Multiple files can be uploaded</span>
                              </li>
                              <li className="flex items-start">
                                <span className="text-primary mr-2">•</span>
                                <span>Toggle streaming mode for real-time answers</span>
                              </li>
                              <li className="flex items-start">
                                <span className="text-primary mr-2">•</span>
                                <span>Export conversations as Markdown</span>
                              </li>
                            </ul>
                          </motion.div>

                          <motion.div
                            initial={{ opacity: 0, y: 20 }}
                            animate={{ opacity: 1, y: 0 }}
                            transition={{ delay: 0.6 }}
                          >
                            <Button 
                              className="w-full"
                              onClick={() => {
                                const { setCurrentPage } = useAppStore.getState();
                                setCurrentPage('upload');
                              }}
                            >
                              <Upload className="w-4 h-4 mr-2" />
                              Go to Upload
                            </Button>
                          </motion.div>
                        </div>
                      ) : (
                        readyFiles.map((file) => (
                          <motion.div
                            key={file.id}
                            initial={{ opacity: 0, y: 10 }}
                            animate={{ opacity: 1, y: 0 }}
                            className={`p-3 rounded-lg border cursor-pointer transition-all hover:bg-muted/50 ${
                              selectedFile === file.id 
                                ? 'border-primary bg-primary/5' 
                                : 'border-border'
                            }`}
                            onClick={() => setSelectedFile(selectedFile === file.id ? null : file.id)}
                          >
                            <div className="flex items-start space-x-3">
                              <div className="w-10 h-10 bg-primary/10 rounded-lg flex items-center justify-center flex-shrink-0">
                                <FileText className="w-5 h-5 text-primary" />
                              </div>
                              
                              <div className="flex-1 min-w-0">
                                <p className="font-medium text-sm truncate" title={file.name}>
                                  {file.name}
                                </p>
                                <p className="text-xs text-muted-foreground mt-1">
                                  {formatFileSize(file.size)}
                                </p>
                                <div className="flex items-center space-x-2 mt-2">
                                  <Badge variant="outline" className="text-xs">
                                    {getFileExtension(file.name)}
                                  </Badge>
                                </div>
                              </div>
                            </div>

                            {/* Expanded content */}
                            <AnimatePresence>
                              {selectedFile === file.id && (
                                <motion.div
                                  initial={{ opacity: 0, height: 0 }}
                                  animate={{ opacity: 1, height: "auto" }}
                                  exit={{ opacity: 0, height: 0 }}
                                  className="mt-3 pt-3 border-t border-border"
                                >
                                  <div className="text-xs text-muted-foreground space-y-1">
                                    <p><span className="font-medium">Uploaded:</span> {(() => {
                                      const uploadedAt = file.uploadedAt instanceof Date 
                                        ? file.uploadedAt 
                                        : new Date(file.uploadedAt);
                                      return uploadedAt.toLocaleDateString();
                                    })()}</p>
                                    <p><span className="font-medium">Type:</span> {file.type || getFileExtension(file.name)}</p>
                                    <p><span className="font-medium">Status:</span> <span className="text-accent">Ready for chat</span></p>
                                  </div>
                                  
                                  <div className="mt-3 p-2 bg-muted/30 rounded text-xs text-muted-foreground">
                                    <p>💡 This document is ready for Q&A in the chat section</p>
                                  </div>
                                </motion.div>
                              )}
                            </AnimatePresence>
                          </motion.div>
                        ))
                      )}
                    </div>
                  </ScrollArea>

                  {/* Footer */}
                  {readyFiles.length > 0 && (
                    <div className="p-4 border-t border-border">
                      <Button 
                        size="sm" 
                        className="w-full"
                        onClick={() => {
                          const { setCurrentPage } = useAppStore.getState();
                          setCurrentPage('chat');
                        }}
                      >
                        Ask Questions About These Files
                      </Button>
                    </div>
                  )}
                </>
              ) : (
                /* Chat History Tab */
                <ChatSessionSidebar />
              )}
            </div>
          </motion.div>
        )}
      </AnimatePresence>

      {/* Overlay */}
      <AnimatePresence>
        {isOpen && (
          <motion.div
            initial={{ opacity: 0 }}
            animate={{ opacity: 1 }}
            exit={{ opacity: 0 }}
            className="fixed inset-0 bg-black/20 backdrop-blur-sm z-30"
            onClick={onToggle}
          />
        )}
      </AnimatePresence>
    </>
  );
};