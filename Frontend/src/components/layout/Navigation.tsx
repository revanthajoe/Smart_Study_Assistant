import { motion } from 'framer-motion';
import { Upload, MessageSquare } from 'lucide-react';
import { useAppStore } from '@/store/useAppStore';
import { Button } from '@/components/ui/button';

export const Navigation = () => {
  const { currentPage, setCurrentPage, uploadedFiles } = useAppStore();
  
  const hasFiles = uploadedFiles.length > 0;

  return (
    <div className="flex items-center space-x-2">
      <Button
        variant={currentPage === 'upload' ? 'default' : 'ghost'}
        size="sm"
        onClick={() => setCurrentPage('upload')}
        className="flex items-center space-x-2"
      >
        <Upload className="w-4 h-4" />
        <span>Upload</span>
      </Button>
      
      <Button
        variant={currentPage === 'chat' ? 'default' : 'ghost'}
        size="sm"
        onClick={() => setCurrentPage('chat')}
        disabled={!hasFiles}
        className="flex items-center space-x-2"
      >
        <MessageSquare className="w-4 h-4" />
        <span>Chat</span>
        {hasFiles && (
          <motion.div
            initial={{ scale: 0 }}
            animate={{ scale: 1 }}
            className="w-2 h-2 bg-primary rounded-full"
          />
        )}
      </Button>
    </div>
  );
};