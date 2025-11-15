import { motion } from 'framer-motion';
import { UploadZone } from '@/components/upload/UploadZone';
import { FileList } from '@/components/upload/FileList';
import { AnimatedHeroSection } from '@/components/enhanced/AnimatedHeroSection';
import { useAppStore } from '@/store/useAppStore';

const Upload = () => {
  const { setCurrentPage, uploadedFiles } = useAppStore();
  
  const readyFiles = uploadedFiles.filter(file => file.status === 'ready');

  const handleGetStarted = () => {
    if (readyFiles.length > 0) {
      setCurrentPage('chat');
    }
  };
  return (
    <div className="min-h-screen">
      {/* Enhanced Hero Section */}
      <AnimatedHeroSection
        title="Transform Your Notes into Intelligence"
        subtitle="Upload your study materials, PDFs, and documents to create an intelligent Q&A system. Experience the future of learning with AI-powered conversations."
        onGetStarted={handleGetStarted}
      />

      {/* Upload Section */}
      <div className="container mx-auto px-4 py-16 max-w-4xl">
        <motion.div
          initial={{ opacity: 0, y: 40 }}
          animate={{ opacity: 1, y: 0 }}
          transition={{ duration: 0.8, delay: 0.3 }}
          className="space-y-12"
        >
          {/* Upload Zone */}
          <div className="text-center space-y-8">
            <motion.h2
              initial={{ opacity: 0, y: 20 }}
              animate={{ opacity: 1, y: 0 }}
              transition={{ delay: 0.5, duration: 0.6 }}
              className="text-heading"
            >
              Start Your Learning Journey
            </motion.h2>
            
            <motion.div
              initial={{ opacity: 0, scale: 0.95 }}
              animate={{ opacity: 1, scale: 1 }}
              transition={{ delay: 0.7, duration: 0.6 }}
            >
              <UploadZone />
            </motion.div>
          </div>

          {/* File List */}
          <motion.div
            initial={{ opacity: 0, y: 20 }}
            animate={{ opacity: 1, y: 0 }}
            transition={{ delay: 0.9, duration: 0.6 }}
          >
            <FileList />
          </motion.div>
        </motion.div>
      </div>
    </div>
  );
};

export default Upload;