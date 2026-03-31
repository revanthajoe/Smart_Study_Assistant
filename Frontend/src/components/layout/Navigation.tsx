import { motion } from 'framer-motion';
import { Upload, MessageSquare } from 'lucide-react';
import { useAppStore } from '@/store/useAppStore';
import { Button } from '@/components/ui/button';
import { Badge } from '@/components/ui/badge';

export const Navigation = () => {
  const { currentPage, setCurrentPage, uploadedFiles } = useAppStore();
  
  const hasFiles = uploadedFiles.length > 0;
  const readyFilesCount = uploadedFiles.filter(f => f.status === 'ready').length;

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
        {uploadedFiles.length > 0 && (
          <Badge variant="secondary" className="ml-1 h-5 px-1.5 text-[10px]">
            {uploadedFiles.length}
          </Badge>
        )}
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
        {readyFilesCount > 0 && (
          <motion.div
            initial={{ scale: 0 }}
            animate={{ scale: 1 }}
            className="w-2 h-2 bg-accent rounded-full"
          />
        )}
      </Button>
    </div>
  );
};