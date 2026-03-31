import { motion } from 'framer-motion';
import { User, Sparkles } from 'lucide-react';
import { ChatMessage } from '@/store/useAppStore';
import ReactMarkdown from 'react-markdown';
import remarkGfm from 'remark-gfm';
import { Prism as SyntaxHighlighter } from 'react-syntax-highlighter';
import { oneDark } from 'react-syntax-highlighter/dist/esm/styles/prism';
import { SourceCitations } from './SourceCitations';

interface MessageBubbleProps {
  message: ChatMessage;
}

export const MessageBubble = ({ message }: MessageBubbleProps) => {
  const isUser = message.role === 'user';

  return (
    <motion.div
      initial={{ opacity: 0, y: 20, scale: 0.95 }}
      animate={{ opacity: 1, y: 0, scale: 1 }}
      transition={{ 
        duration: 0.4,
        type: "spring",
        stiffness: 260,
        damping: 20
      }}
      className={`flex ${isUser ? 'justify-end' : 'justify-start'}`}
    >
      <motion.div
        initial={{ scale: 0.9, opacity: 0 }}
        animate={{ scale: 1, opacity: 1 }}
        transition={{
          type: "spring",
          stiffness: 200,
          damping: 20,
          delay: 0.05
        }}
        className={`flex max-w-[85%] space-x-3 ${
          isUser ? 'flex-row-reverse space-x-reverse' : ''
        }`}
      >
        {/* Avatar */}
        <motion.div
          initial={{ scale: 0 }}
          animate={{ scale: 1 }}
          transition={{ 
            type: "spring",
            stiffness: 260,
            damping: 20,
            delay: 0.1
          }}
          className={`w-10 h-10 rounded-xl flex items-center justify-center flex-shrink-0 shadow-md ${
            isUser
              ? 'bg-gradient-primary'
              : 'bg-gradient-to-br from-secondary to-accent'
          }`}
        >
          {isUser ? (
            <User className="w-5 h-5 text-white" />
          ) : (
            <motion.div
              animate={{ rotate: [0, 10, -10, 0] }}
              transition={{ duration: 2, repeat: Infinity, ease: "easeInOut" }}
            >
              <Sparkles className="w-5 h-5 text-white" />
            </motion.div>
          )}
        </motion.div>

        {/* Message Content */}
        <div className="flex flex-col space-y-2 flex-1 min-w-0">
          <motion.div
            initial={{ opacity: 0, x: isUser ? 20 : -20 }}
            animate={{ opacity: 1, x: 0 }}
            transition={{ delay: 0.1, duration: 0.3 }}
            className={`rounded-2xl px-5 py-3 shadow-md transition-all hover:shadow-lg ${
              isUser
                ? 'bg-gradient-primary text-white rounded-br-sm'
                : 'bg-card/80 backdrop-blur-sm border border-border/50 rounded-bl-sm'
            }`}
          >
            {isUser ? (
              <p className="text-sm leading-relaxed whitespace-pre-wrap">{message.content}</p>
            ) : (
              <div className="prose prose-sm max-w-none dark:prose-invert prose-headings:text-foreground prose-p:text-foreground/90 prose-strong:text-foreground prose-code:text-primary prose-pre:bg-background/50 prose-pre:border prose-pre:border-border/30">
                <ReactMarkdown
                  remarkPlugins={[remarkGfm]}
                  components={{
                    code({ className, children, ...props }) {
                      const match = /language-(\w+)/.exec(className || '');
                      const isInline = !match;
                      return isInline ? (
                        <code className="px-1.5 py-0.5 rounded bg-muted text-primary text-xs font-mono" {...props}>
                          {children}
                        </code>
                      ) : (
                        <SyntaxHighlighter
                          style={oneDark}
                          language={match[1]}
                          PreTag="div"
                          customStyle={{
                            borderRadius: '0.75rem',
                            fontSize: '0.8rem',
                            margin: '0.5rem 0',
                          }}
                        >
                          {String(children).replace(/\n$/, '')}
                        </SyntaxHighlighter>
                      );
                    },
                    p({ children }) {
                      return <p className="mb-2 last:mb-0 leading-relaxed">{children}</p>;
                    },
                    ul({ children }) {
                      return <ul className="list-disc list-inside space-y-1 mb-2">{children}</ul>;
                    },
                    ol({ children }) {
                      return <ol className="list-decimal list-inside space-y-1 mb-2">{children}</ol>;
                    },
                    h1({ children }) {
                      return <h3 className="text-lg font-bold mb-2 mt-3">{children}</h3>;
                    },
                    h2({ children }) {
                      return <h4 className="text-base font-semibold mb-2 mt-2">{children}</h4>;
                    },
                    h3({ children }) {
                      return <h5 className="text-sm font-semibold mb-1 mt-2">{children}</h5>;
                    },
                    table({ children }) {
                      return (
                        <div className="overflow-x-auto my-2">
                          <table className="min-w-full text-sm border border-border rounded-lg">{children}</table>
                        </div>
                      );
                    },
                    th({ children }) {
                      return <th className="px-3 py-2 bg-muted/50 font-semibold text-left border-b border-border">{children}</th>;
                    },
                    td({ children }) {
                      return <td className="px-3 py-2 border-b border-border/30">{children}</td>;
                    },
                    blockquote({ children }) {
                      return <blockquote className="border-l-4 border-primary/50 pl-4 italic text-muted-foreground my-2">{children}</blockquote>;
                    },
                  }}
                >
                  {message.content}
                </ReactMarkdown>
                {message.isStreaming && (
                  <motion.span
                    animate={{ opacity: [1, 0] }}
                    transition={{ duration: 0.8, repeat: Infinity }}
                    className="inline-block w-2 h-4 bg-primary ml-1 rounded-sm"
                  />
                )}
              </div>
            )}
            
            <motion.div
              initial={{ opacity: 0 }}
              animate={{ opacity: 0.7 }}
              transition={{ delay: 0.3 }}
              className={`text-xs mt-2 flex items-center space-x-1 ${
                isUser ? 'text-white/70' : 'text-muted-foreground'
              }`}
            >
              <span>
                {(() => {
                  const timestamp = message.timestamp instanceof Date 
                    ? message.timestamp 
                    : new Date(message.timestamp);
                  return timestamp.toLocaleTimeString([], {
                    hour: '2-digit',
                    minute: '2-digit',
                  });
                })()}
              </span>
              {isUser && (
                <motion.span
                  initial={{ scale: 0 }}
                  animate={{ scale: 1 }}
                  transition={{ delay: 0.4 }}
                  className="text-white/50"
                >
                  ✓✓
                </motion.span>
              )}
            </motion.div>
          </motion.div>

          {/* Source Citations - only for assistant messages */}
          {!isUser && message.sources && message.sources.length > 0 && (
            <SourceCitations sources={message.sources} />
          )}
        </div>
      </motion.div>
    </motion.div>
  );
};