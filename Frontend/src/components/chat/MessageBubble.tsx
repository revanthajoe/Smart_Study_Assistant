import { motion } from 'framer-motion';
import { User, Sparkles } from 'lucide-react';
import { ChatMessage } from '@/store/useAppStore';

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
        className={`flex max-w-[80%] space-x-3 ${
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
          <div className={`prose prose-sm max-w-none ${!isUser && 'dark:prose-invert'}`}>
            {message.content.split('\n').map((line, index) => (
              <motion.p 
                key={index} 
                initial={{ opacity: 0, y: 5 }}
                animate={{ opacity: 1, y: 0 }}
                transition={{ delay: 0.15 + index * 0.05 }}
                className="mb-2 last:mb-0"
              >
                {line}
              </motion.p>
            ))}
          </div>
          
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
                // Handle both Date objects and string timestamps from localStorage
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
      </motion.div>
    </motion.div>
  );
};