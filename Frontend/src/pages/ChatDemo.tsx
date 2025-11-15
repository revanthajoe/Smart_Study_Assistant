import { motion } from 'framer-motion';
import { ChatInterface } from '@/components/chat/ChatInterface';
import { useEffect } from 'react';
import { useAppStore } from '@/store/useAppStore';

const ChatDemo = () => {
  useEffect(() => {
    // Add sample documents for demo
    const { addFile, addMessage } = useAppStore.getState();
    
    // Add sample files
    addFile({
      id: '1',
      name: 'Introduction to Machine Learning.pdf',
      size: 2500000,
      type: 'application/pdf',
      uploadedAt: new Date(),
      status: 'ready',
    });
    
    addFile({
      id: '2',
      name: 'Data Structures Notes.pdf',
      size: 1800000,
      type: 'application/pdf',
      uploadedAt: new Date(),
      status: 'ready',
    });

    // Add sample chat messages
    addMessage({
      role: 'user',
      content: 'What are the main concepts in machine learning?',
    });

    addMessage({
      role: 'assistant',
      content: 'Based on your notes, the main concepts in machine learning include:\n\n1. **Supervised Learning**: Training models with labeled data\n2. **Unsupervised Learning**: Finding patterns in unlabeled data\n3. **Neural Networks**: Computational models inspired by biological neurons\n4. **Feature Engineering**: Selecting and transforming input variables\n5. **Model Evaluation**: Measuring accuracy, precision, and recall\n\nWould you like me to elaborate on any of these concepts?',
    });
  }, []);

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
            Chat with your 2 uploaded documents. Ask questions and get instant answers.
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
      </motion.div>
    </div>
  );
};

export default ChatDemo;
