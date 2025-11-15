import { motion } from 'framer-motion';
import { ChatInterface } from '@/components/chat/ChatInterface';
import { useAppStore } from '@/store/useAppStore';

const Chat = () => {
  const { uploadedFiles } = useAppStore();
  
  const readyFiles = uploadedFiles.filter(file => file.status === 'ready');

  return (
    <div className="container mx-auto px-4 py-8 max-w-4xl">
      <motion.div
        initial={{ opacity: 0, y: 20 }}
        animate={{ opacity: 1, y: 0 }}
        transition={{ duration: 0.6 }}
        className="space-y-8"
      >
        {/* Header */}
        <div className="text-center space-y-4">
          <motion.h1
            initial={{ opacity: 0, y: 20 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ delay: 0.2, duration: 0.6 }}
            className="text-4xl md:text-5xl font-bold bg-gradient-primary bg-clip-text text-transparent"
          >
            Ask Your Notes
          </motion.h1>
          
          <motion.p
            initial={{ opacity: 0, y: 20 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ delay: 0.4, duration: 0.6 }}
            className="text-xl text-muted-foreground max-w-2xl mx-auto"
          >
            {readyFiles.length > 0 
              ? `Chat with your ${readyFiles.length} uploaded document${readyFiles.length !== 1 ? 's' : ''}. Ask questions and get instant answers.`
              : 'Upload some documents first to start chatting with your notes.'
            }
          </motion.p>
        </div>

        {/* Chat Interface */}
        <motion.div
          initial={{ opacity: 0, y: 20 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ delay: 0.6, duration: 0.6 }}
        >
          <ChatInterface />
        </motion.div>

        {/* Tips */}
        {readyFiles.length > 0 && (
          <motion.div
            initial={{ opacity: 0, y: 20 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ delay: 0.8, duration: 0.6 }}
            className="glass-card p-6 rounded-lg"
          >
            <h3 className="font-semibold mb-3">💡 Tips for better answers:</h3>
            <ul className="space-y-2 text-sm text-muted-foreground">
              <li>• Be specific with your questions</li>
              <li>• Ask about concepts, definitions, or examples from your notes</li>
              <li>• Try "What does [topic] mean?" or "How does [concept] work?"</li>
              <li>• Ask for summaries: "Summarize the main points about [topic]"</li>
            </ul>
          </motion.div>
        )}
      </motion.div>
    </div>
  );
};

export default Chat;