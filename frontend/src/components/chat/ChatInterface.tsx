import { useState, useRef, useEffect } from 'react';
import { motion, AnimatePresence } from 'framer-motion';
import { Send, Loader2, Sparkles, BookOpen, Brain, Zap, Plus, Download } from 'lucide-react';
import { useAppStore } from '@/store/useAppStore';
import { apiService } from '@/services/api';
import { Button } from '@/components/ui/button';
import { Textarea } from '@/components/ui/textarea';
import { MessageBubble } from './MessageBubble';
import { useToast } from '@/hooks/use-toast';
import { Badge } from '@/components/ui/badge';

export const ChatInterface = () => {
  const {
    chatMessages,
    addMessage,
    appendToMessage,
    updateMessage,
    uploadedFiles,
    currentSessionId,
    setCurrentSessionId,
    clearChat,
    exportChat,
  } = useAppStore();
  const { toast } = useToast();
  const [input, setInput] = useState('');
  const [isLoading, setIsLoading] = useState(false);
  const [useStreaming, setUseStreaming] = useState(true);
  const messagesEndRef = useRef<HTMLDivElement>(null);
  const readyFiles = uploadedFiles.filter(file => file.status === 'ready');

  const exampleQueries = [
    { icon: BookOpen, text: "Summarize the main concepts", color: "primary" },
    { icon: Brain, text: "Explain this topic in simple terms", color: "secondary" },
    { icon: Sparkles, text: "What are the key takeaways?", color: "accent" },
    { icon: Zap, text: "Give me practice questions", color: "primary" },
  ];

  const scrollToBottom = () => {
    messagesEndRef.current?.scrollIntoView({ behavior: 'smooth' });
  };

  useEffect(() => {
    scrollToBottom();
  }, [chatMessages]);

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!input.trim() || isLoading) return;

    const question = input.trim();
    setInput('');
    setIsLoading(true);

    // Add user message
    addMessage({ role: 'user', content: question });

    try {
      const readyFileIds = uploadedFiles
        .filter(file => file.status === 'ready')
        .map(file => file.id);

      const queryRequest = {
        question,
        file_ids: readyFileIds,
        session_id: currentSessionId || undefined,
      };

      if (useStreaming) {
        // Streaming mode
        const assistantMsgId = addMessage({
          role: 'assistant',
          content: '',
          isStreaming: true,
        });

        await apiService.queryNotesStream(
          queryRequest,
          (token) => {
            appendToMessage(assistantMsgId, token);
          },
          (sessionId, sources) => {
            updateMessage(assistantMsgId, {
              isStreaming: false,
              sources: sources?.map(s => ({
                file_id: s.file_id,
                content_snippet: s.content_snippet,
                relevance_score: s.relevance_score,
                filename: s.filename || s.file_name,
              })),
            });
            if (sessionId) {
              setCurrentSessionId(sessionId);
            }
          },
          (error) => {
            updateMessage(assistantMsgId, {
              content: `Sorry, an error occurred: ${error}`,
              isStreaming: false,
            });
          }
        );
      } else {
        // Standard mode
        const response = await apiService.queryNotes(queryRequest);

        addMessage({
          role: 'assistant',
          content: response.answer,
          sources: response.sources.map(s => ({
            file_id: s.file_id,
            content_snippet: s.content_snippet,
            relevance_score: s.relevance_score,
            filename: s.filename,
          })),
        });

        if (response.session_id) {
          setCurrentSessionId(response.session_id);
        }
      }
    } catch (error) {
      console.error('Chat error:', error);
      
      addMessage({
        role: 'assistant',
        content: 'Sorry, I encountered an error while processing your question. Please try again.',
      });

      toast({
        title: 'Error',
        description: 'Failed to get response. Please try again.',
        variant: 'destructive',
      });
    } finally {
      setIsLoading(false);
    }
  };

  const handleKeyDown = (e: React.KeyboardEvent) => {
    if (e.key === 'Enter' && !e.shiftKey) {
      e.preventDefault();
      handleSubmit(e);
    }
  };

  const handleExampleClick = (query: string) => {
    setInput(query);
  };

  const handleNewChat = () => {
    clearChat();
    toast({ title: 'New Chat', description: 'Started a fresh conversation.' });
  };

  const handleExport = (format: 'md' | 'txt') => {
    exportChat(format);
    toast({ title: 'Exported', description: `Chat downloaded as .${format} file.` });
  };

  // Chat action bar (shared between both views)
  const ChatActions = () => (
    <div className="flex items-center space-x-2">
      {chatMessages.length > 0 && (
        <>
          <Button
            variant="ghost"
            size="sm"
            onClick={() => handleExport('md')}
            className="h-8 px-2 text-xs"
          >
            <Download className="w-3 h-3 mr-1" />
            Export
          </Button>
          <Button
            variant="ghost"
            size="sm"
            onClick={handleNewChat}
            className="h-8 px-2 text-xs"
          >
            <Plus className="w-3 h-3 mr-1" />
            New Chat
          </Button>
        </>
      )}
      <Button
        variant={useStreaming ? 'default' : 'outline'}
        size="sm"
        onClick={() => setUseStreaming(!useStreaming)}
        className="h-8 px-2 text-xs"
      >
        <Zap className="w-3 h-3 mr-1" />
        {useStreaming ? 'Stream' : 'Standard'}
      </Button>
    </div>
  );

  // Welcome screen for when no files are uploaded
  if (readyFiles.length === 0) {
    return (
      <div className="flex flex-col space-y-4">
        {/* Main Interface Box */}
        <div className="glass-card rounded-2xl border border-border overflow-hidden shadow-elegant p-8 min-h-[400px]">
          <div className="flex flex-col items-center justify-center space-y-6">
            {/* Hero Section */}
            <motion.div
              initial={{ opacity: 0, scale: 0.9 }}
              animate={{ opacity: 1, scale: 1 }}
              transition={{ duration: 0.5 }}
              className="text-center space-y-4"
            >
              <div className="relative">
                {/* Restored rotating blur-3xl aura using optimized CSS animations instead of JS framer-motion loops */}
                <div 
                  className="absolute inset-0 bg-gradient-primary opacity-20 blur-3xl rounded-full animate-spin pointer-events-none" 
                  style={{ animationDuration: '20s', willChange: 'transform' }} 
                />
                <div className="relative w-24 h-24 bg-gradient-primary rounded-3xl flex items-center justify-center mx-auto shadow-glow">
                  <Sparkles className="w-12 h-12 text-white" />
                </div>
              </div>
              
              <h2 className="text-3xl font-bold bg-gradient-primary bg-clip-text text-transparent">
                AI-Powered Study Assistant
              </h2>
              <p className="text-muted-foreground max-w-md">
                Upload your study materials and get instant, intelligent answers to your questions
              </p>
            </motion.div>

            {/* Example Queries */}
            <motion.div
              initial={{ opacity: 0, y: 20 }}
              animate={{ opacity: 1, y: 0 }}
              transition={{ delay: 0.2 }}
              className="w-full max-w-2xl space-y-3"
            >
              <div className="flex items-center justify-center space-x-2 mb-4">
                <Badge variant="outline" className="border-primary/30">
                  Try these example queries
                </Badge>
              </div>
              
              <div className="grid grid-cols-1 md:grid-cols-2 gap-3">
                {exampleQueries.map((query, index) => (
                  <motion.button
                    key={index}
                    initial={{ opacity: 0, y: 20 }}
                    animate={{ opacity: 1, y: 0 }}
                    transition={{ delay: 0.1 * index }}
                    onClick={() => handleExampleClick(query.text)}
                    className="glass-card p-4 rounded-xl border border-border hover:border-primary/50 transition-all group text-left"
                  >
                    <div className="flex items-start space-x-3">
                      <div className="w-10 h-10 bg-primary/10 rounded-lg flex items-center justify-center flex-shrink-0 group-hover:scale-110 transition-transform">
                        <query.icon className="w-5 h-5 text-primary" />
                      </div>
                      <div className="flex-1">
                        <p className="text-sm font-medium group-hover:text-primary transition-colors">
                          {query.text}
                        </p>
                      </div>
                    </div>
                  </motion.button>
                ))}
              </div>
            </motion.div>

            {/* Features */}
            <motion.div
              initial={{ opacity: 0, y: 20 }}
              animate={{ opacity: 1, y: 0 }}
              transition={{ delay: 0.4 }}
              className="grid grid-cols-3 gap-4 w-full max-w-2xl pt-6 pb-4"
            >
              {[
                { icon: Brain, label: "Smart AI", desc: "Advanced understanding" },
                { icon: Zap, label: "Streaming", desc: "Real-time responses" },
                { icon: BookOpen, label: "Multi-Doc", desc: "Query multiple files" },
              ].map((feature, index) => (
                <motion.div
                  key={index}
                  initial={{ opacity: 0, scale: 0.9 }}
                  animate={{ opacity: 1, scale: 1 }}
                  transition={{ delay: 0.5 + index * 0.1 }}
                  className="text-center space-y-2"
                >
                  <div className="w-12 h-12 bg-muted/30 rounded-xl flex items-center justify-center mx-auto">
                    <feature.icon className="w-6 h-6 text-primary" />
                  </div>
                  <div>
                    <p className="text-sm font-semibold">{feature.label}</p>
                    <p className="text-xs text-muted-foreground">{feature.desc}</p>
                  </div>
                </motion.div>
              ))}
            </motion.div>

            {/* CTA */}
            <motion.div
              initial={{ opacity: 0, y: 20 }}
              animate={{ opacity: 1, y: 0 }}
              transition={{ delay: 0.7 }}
              className="pt-4"
            >
              <Button 
                size="lg"
                onClick={() => {
                  const { setCurrentPage } = useAppStore.getState();
                  setCurrentPage('upload');
                }}
                className="shadow-glow"
              >
                <BookOpen className="w-5 h-5 mr-2" />
                Upload Your First Document
              </Button>
            </motion.div>
          </div>
        </div>

        {/* Separated Message Input Box */}
        <motion.form 
          initial={{ opacity: 0, y: 20 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ delay: 0.3 }}
          onSubmit={handleSubmit} 
          className="glass-card rounded-2xl border border-border p-4 shadow-elegant bg-gradient-to-t from-card to-card/50 backdrop-blur-sm"
        >
          <div className="space-y-3">
            <div className="flex items-end space-x-3">
              <div className="flex-1 relative">
                <Textarea
                  value={input}
                  onChange={(e) => setInput(e.target.value)}
                  onKeyDown={handleKeyDown}
                  placeholder="Ask me anything... (Upload documents for document-specific queries)"
                  className="resize-none min-h-[80px] max-h-[160px] bg-background/50 backdrop-blur-sm border-border focus:border-primary transition-all rounded-2xl pr-20 shadow-sm hover:shadow-md"
                  disabled={isLoading}
                  maxLength={1000}
                />
                <div className="absolute bottom-3 right-3 flex items-center space-x-2">
                  {input.length > 0 && (
                    <motion.span
                      initial={{ opacity: 0, scale: 0.8 }}
                      animate={{ opacity: 1, scale: 1 }}
                      className={`text-xs font-medium ${
                        input.length > 1800 ? 'text-destructive' : 'text-muted-foreground'
                      }`}
                    >
                      {input.length}/2000
                    </motion.span>
                  )}
                </div>
              </div>
              <motion.div
                whileHover={{ scale: 1.05 }}
                whileTap={{ scale: 0.95 }}
              >
                <Button
                  type="submit"
                  disabled={!input.trim() || isLoading}
                  className="h-[80px] w-[80px] shadow-elegant hover:shadow-glow transition-all rounded-2xl"
                  size="lg"
                >
                  {isLoading ? (
                    <motion.div
                      animate={{ rotate: 360 }}
                      transition={{ duration: 1, repeat: Infinity, ease: "linear" }}
                    >
                      <Loader2 className="w-6 h-6" />
                    </motion.div>
                  ) : (
                    <Send className="w-6 h-6" />
                  )}
                </Button>
              </motion.div>
            </div>
            
            <div className="flex items-center justify-between text-xs">
              <motion.div
                initial={{ opacity: 0 }}
                animate={{ opacity: 1 }}
                className="flex items-center space-x-4 text-muted-foreground"
              >
                <span className="flex items-center space-x-1">
                  <kbd className="px-2 py-1 bg-muted rounded text-xs">Enter</kbd>
                  <span>to send</span>
                </span>
                <span className="flex items-center space-x-1">
                  <kbd className="px-2 py-1 bg-muted rounded text-xs">Shift+Enter</kbd>
                  <span>new line</span>
                </span>
              </motion.div>
            </div>
          </div>
        </motion.form>
      </div>
    );
  }

  return (
    <div className="flex flex-col space-y-4">
      {/* Main Chat Interface Box */}
      <div className="flex flex-col h-[calc(100vh-16rem)] min-h-[400px] max-h-[600px] glass-card rounded-2xl border border-border overflow-hidden shadow-elegant">
        {/* Chat Header */}
        <motion.div 
          initial={{ opacity: 0, y: -20 }}
          animate={{ opacity: 1, y: 0 }}
          className="p-4 border-b border-border bg-gradient-to-r from-primary/5 via-transparent to-accent/5 flex-shrink-0"
        >
          <div className="flex items-center justify-between">
            <div>
              <h3 className="font-semibold flex items-center space-x-2">
                <Sparkles className="w-5 h-5 text-primary" />
                <span>AI Study Assistant</span>
              </h3>
              <p className="text-sm text-muted-foreground">
                {readyFiles.length} document{readyFiles.length !== 1 ? 's' : ''} ready • Ask me anything!
              </p>
            </div>
            <div className="flex items-center space-x-2">
              <ChatActions />
              <Badge variant="outline" className="border-primary/30">
                <div className="w-2 h-2 bg-primary rounded-full mr-2 animate-pulse" />
                Online
              </Badge>
            </div>
          </div>
        </motion.div>

        {/* Messages */}
        <div className="flex-1 overflow-y-auto p-4 space-y-4">
          {chatMessages.length === 0 && (
            <motion.div
              initial={{ opacity: 0, y: 20 }}
              animate={{ opacity: 1, y: 0 }}
              className="space-y-4"
            >
              <div className="text-center py-8">
                <motion.div
                  animate={{ y: [0, -10, 0] }}
                  transition={{ duration: 2, repeat: Infinity, ease: "easeInOut" }}
                  className="w-16 h-16 bg-gradient-primary rounded-2xl flex items-center justify-center mx-auto mb-4 shadow-glow"
                >
                  <Brain className="w-8 h-8 text-white" />
                </motion.div>
                <h4 className="font-semibold mb-2">Start a conversation</h4>
                <p className="text-sm text-muted-foreground mb-6">
                  Ask me anything about your uploaded documents
                </p>
              </div>

              {/* Quick Suggestions */}
              <div className="space-y-2">
                <p className="text-xs text-muted-foreground text-center mb-3">
                  Try asking:
                </p>
                <div className="grid gap-2">
                  {[
                    "What are the main topics covered?",
                    "Explain the key concepts",
                    "Create a summary",
                    "Generate practice questions"
                  ].map((suggestion, index) => (
                    <motion.button
                      key={index}
                      initial={{ opacity: 0, x: -20 }}
                      animate={{ opacity: 1, x: 0 }}
                      transition={{ delay: index * 0.1 }}
                      onClick={() => setInput(suggestion)}
                      className="text-left p-3 rounded-lg bg-muted/30 hover:bg-muted/50 border border-border hover:border-primary/30 transition-all text-sm group"
                    >
                      <span className="group-hover:text-primary transition-colors">{suggestion}</span>
                    </motion.button>
                  ))}
                </div>
              </div>
            </motion.div>
          )}
          
          <AnimatePresence>
            {chatMessages.map((message) => (
              <MessageBubble key={message.id} message={message} />
            ))}
          </AnimatePresence>
          
          {isLoading && !chatMessages.some(m => m.isStreaming) && (
            <motion.div
              initial={{ opacity: 0, y: 20 }}
              animate={{ opacity: 1, y: 0 }}
              className="flex items-center space-x-3 p-4 rounded-lg bg-muted/30"
            >
              <motion.div
                animate={{ rotate: 360 }}
                transition={{ duration: 2, repeat: Infinity, ease: "linear" }}
              >
                <Loader2 className="w-5 h-5 text-primary" />
              </motion.div>
              <div>
                <p className="text-sm font-medium">Analyzing your documents...</p>
                <p className="text-xs text-muted-foreground">This may take a moment</p>
              </div>
            </motion.div>
          )}
          
          <div ref={messagesEndRef} />
        </div>
      </div>

      {/* Separated Message Input Box */}
      <motion.form 
        initial={{ opacity: 0, y: 20 }}
        animate={{ opacity: 1, y: 0 }}
        transition={{ delay: 0.1 }}
        onSubmit={handleSubmit} 
        className="glass-card rounded-2xl border border-border p-4 shadow-elegant bg-gradient-to-t from-card to-card/50 backdrop-blur-sm"
      >
        <div className="space-y-3">
          <div className="flex items-end space-x-3">
            <div className="flex-1 relative">
              <Textarea
                value={input}
                onChange={(e) => setInput(e.target.value)}
                onKeyDown={handleKeyDown}
                placeholder="Type your message here... (Shift+Enter for new line)"
                className="resize-none min-h-[80px] max-h-[160px] bg-background/50 backdrop-blur-sm border-border focus:border-primary transition-all rounded-2xl pr-20 shadow-sm hover:shadow-md"
                disabled={isLoading}
                maxLength={1000}
              />
              <div className="absolute bottom-3 right-3 flex items-center space-x-2">
                {input.length > 0 && (
                  <motion.span
                    initial={{ opacity: 0, scale: 0.8 }}
                    animate={{ opacity: 1, scale: 1 }}
                    className={`text-xs font-medium ${
                      input.length > 1800 ? 'text-destructive' : 'text-muted-foreground'
                    }`}
                  >
                    {input.length}/2000
                  </motion.span>
                )}
              </div>
            </div>
            <motion.div
              whileHover={{ scale: 1.05 }}
              whileTap={{ scale: 0.95 }}
            >
              <Button
                type="submit"
                disabled={!input.trim() || isLoading}
                className="h-[80px] w-[80px] shadow-elegant hover:shadow-glow transition-all rounded-2xl"
                size="lg"
              >
                {isLoading ? (
                  <motion.div
                    animate={{ rotate: 360 }}
                    transition={{ duration: 1, repeat: Infinity, ease: "linear" }}
                  >
                    <Loader2 className="w-6 h-6" />
                  </motion.div>
                ) : (
                  <Send className="w-6 h-6" />
                )}
              </Button>
            </motion.div>
          </div>
          
          <div className="flex items-center justify-between text-xs">
            <motion.div
              initial={{ opacity: 0 }}
              animate={{ opacity: 1 }}
              className="flex items-center space-x-4 text-muted-foreground"
            >
              <span className="flex items-center space-x-1">
                <kbd className="px-2 py-1 bg-muted rounded text-xs">Enter</kbd>
                <span>to send</span>
              </span>
              <span className="flex items-center space-x-1">
                <kbd className="px-2 py-1 bg-muted rounded text-xs">Shift+Enter</kbd>
                <span>new line</span>
              </span>
            </motion.div>
            
            {isLoading && (
              <motion.div
                initial={{ opacity: 0, x: 20 }}
                animate={{ opacity: 1, x: 0 }}
                className="flex items-center space-x-2 text-primary"
              >
                <div className="flex space-x-1">
                  <motion.div
                    animate={{ y: [0, -4, 0] }}
                    transition={{ duration: 0.6, repeat: Infinity, delay: 0 }}
                    className="w-1.5 h-1.5 bg-primary rounded-full"
                  />
                  <motion.div
                    animate={{ y: [0, -4, 0] }}
                    transition={{ duration: 0.6, repeat: Infinity, delay: 0.2 }}
                    className="w-1.5 h-1.5 bg-primary rounded-full"
                  />
                  <motion.div
                    animate={{ y: [0, -4, 0] }}
                    transition={{ duration: 0.6, repeat: Infinity, delay: 0.4 }}
                    className="w-1.5 h-1.5 bg-primary rounded-full"
                  />
                </div>
                <span className="font-medium">AI is thinking...</span>
              </motion.div>
            )}
          </div>
        </div>
      </motion.form>
    </div>
  );
};
