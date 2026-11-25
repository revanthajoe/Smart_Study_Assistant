import { motion, AnimatePresence } from 'framer-motion';
import { FileText, CheckCircle, AlertCircle, X, Loader2 } from 'lucide-react';
import { useAppStore, UploadedFile } from '@/store/useAppStore';
import { Button } from '@/components/ui/button';
import { Progress } from '@/components/ui/progress';

import { apiService } from '@/services/api';
import { useToast } from '@/hooks/use-toast';

export const FileList = () => {
  const { uploadedFiles, removeFile, addFile, setCurrentPage } = useAppStore();
  const { toast } = useToast();

  if (uploadedFiles.length === 0) {
    return null;
  }

  const getStatusIcon = (status: string) => {
    switch (status) {
      case 'uploading':
      case 'processing':
        return <Loader2 className="w-4 h-4 animate-spin" />;
      case 'ready':
        return <CheckCircle className="w-4 h-4 text-accent" />;
      case 'error':
        return <AlertCircle className="w-4 h-4 text-destructive" />;
      default:
        return <FileText className="w-4 h-4" />;
    }
  };

  const getStatusText = (status: string) => {
    switch (status) {
      case 'uploading':
        return 'Uploading...';
      case 'processing':
        return 'Processing...';
      case 'ready':
        return 'Ready';
      case 'error':
        return 'Error';
      default:
        return 'Unknown';
    }
  };

  const handleDelete = async (fileId: string) => {
    // Find the file snapshot BEFORE removing so we can restore on failure
    const fileSnapshot = uploadedFiles.find(f => f.id === fileId);
    try {
      // Remove from UI optimistically
      removeFile(fileId);
      await apiService.deleteFile(fileId);
      toast({ title: 'Deleted', description: 'File removed successfully.' });
    } catch (error) {
      // Restore the file on failure
      if (fileSnapshot) {
        addFile(fileSnapshot);
      }
      const errorMessage = error instanceof Error ? error.message : 'Unknown error';
      toast({
        title: 'Delete Failed',
        description: `Could not delete file: ${errorMessage}`,
        variant: 'destructive',
      });
    }
  };

  const readyFiles = uploadedFiles.filter(file => file.status === 'ready');

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <h3 className="text-lg font-semibold">Uploaded Files</h3>
        {readyFiles.length > 0 && (
          <Button 
            onClick={() => setCurrentPage('chat')}
            className="btn-hero"
          >
            Start Asking Questions
          </Button>
        )}
      </div>

      <div className="space-y-3">
        <AnimatePresence mode="popLayout">
          {uploadedFiles.map((file, index) => (
            <motion.div
              key={file.id}
              initial={{ opacity: 0, y: 20, scale: 0.95 }}
              animate={{ opacity: 1, y: 0, scale: 1 }}
              exit={{ opacity: 0, x: -100, scale: 0.9 }}
              transition={{ 
                type: "spring",
                stiffness: 300,
                damping: 25,
                delay: index * 0.05
              }}
              layout
              className="glass-card p-4 rounded-xl border border-border hover:border-primary/30 transition-all"
            >
              <div className="flex items-center justify-between">
                <div className="flex items-center space-x-4 flex-1">
                  <motion.div
                    initial={{ rotate: 0 }}
                    animate={{ 
                      rotate: file.status === 'uploading' || file.status === 'processing' ? 360 : 0 
                    }}
                    transition={{ 
                      duration: 2, 
                      repeat: file.status === 'uploading' || file.status === 'processing' ? Infinity : 0,
                      ease: "linear" 
                    }}
                    className="w-12 h-12 bg-primary/10 rounded-xl flex items-center justify-center flex-shrink-0"
                  >
                    <FileText className="w-6 h-6 text-primary" />
                  </motion.div>
                  
                  <div className="flex-1 min-w-0">
                    <p className="font-medium truncate">{file.name}</p>
                    <div className="flex items-center space-x-4 text-sm text-muted-foreground mt-1">
                      <span>{formatFileSize(file.size)}</span>
                      <motion.div 
                        className="flex items-center space-x-1"
                        initial={{ opacity: 0 }}
                        animate={{ opacity: 1 }}
                        transition={{ delay: 0.2 }}
                      >
                        {getStatusIcon(file.status)}
                        <span>{getStatusText(file.status)}</span>
                      </motion.div>
                    </div>
                    
                    {(file.status === 'uploading' || file.status === 'processing') && (
                      <motion.div 
                        className="mt-2"
                        initial={{ opacity: 0, scaleX: 0 }}
                        animate={{ opacity: 1, scaleX: 1 }}
                        style={{ originX: 0 }}
                      >
                        <Progress 
                          value={file.progress || 0} 
                          className="h-2"
                        />
                      </motion.div>
                    )}

                    {file.status === 'ready' && (
                      <motion.div
                        initial={{ opacity: 0, y: 5 }}
                        animate={{ opacity: 1, y: 0 }}
                        className="mt-2 flex items-center space-x-1"
                      >
                        <motion.div
                          initial={{ scale: 0 }}
                          animate={{ scale: 1 }}
                          transition={{ 
                            type: "spring", 
                            stiffness: 500, 
                            damping: 15,
                            delay: 0.2
                          }}
                        >
                          <CheckCircle className="w-4 h-4 text-accent" />
                        </motion.div>
                        <span className="text-xs text-accent font-medium">Ready to chat!</span>
                      </motion.div>
                    )}
                  </div>
                </div>
                
                <motion.div
                  whileHover={{ scale: 1.1 }}
                  whileTap={{ scale: 0.9 }}
                >
                  <Button
                    variant="ghost"
                    size="sm"
                    onClick={() => handleDelete(file.id)}
                    className="text-muted-foreground hover:text-destructive"
                  >
                    <X className="w-4 h-4" />
                  </Button>
                </motion.div>
              </div>
            </motion.div>
          ))}
        </AnimatePresence>
      </div>
    </div>
  );
};

// Utility function for formatting file sizes
function formatFileSize(bytes: number): string {
  if (bytes === 0) return '0 Bytes';
  
  const k = 1024;
  const sizes = ['Bytes', 'KB', 'MB', 'GB'];
  const i = Math.floor(Math.log(bytes) / Math.log(k));
  
  return parseFloat((bytes / Math.pow(k, i)).toFixed(2)) + ' ' + sizes[i];
}