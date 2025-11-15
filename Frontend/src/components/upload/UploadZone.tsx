import { useCallback, useState } from 'react';
import { motion, AnimatePresence } from 'framer-motion';
import { Upload, FileText, CheckCircle, AlertCircle, X } from 'lucide-react';
import { useDropzone } from 'react-dropzone';
import { useAppStore } from '@/store/useAppStore';
import { apiService } from '@/services/api';
import { Button } from '@/components/ui/button';
import { Progress } from '@/components/ui/progress';
import { useToast } from '@/hooks/use-toast';

const ACCEPTED_FILE_TYPES = {
  'application/pdf': ['.pdf'],
  'text/plain': ['.txt'],
  'text/markdown': ['.md'],
  'application/msword': ['.doc'],
  'application/vnd.openxmlformats-officedocument.wordprocessingml.document': ['.docx'],
};

export const UploadZone = () => {
  const { addFile, updateFileStatus, removeFile, setCurrentPage } = useAppStore();
  const { toast } = useToast();
  const [isDragActive, setIsDragActive] = useState(false);

  const onDrop = useCallback(async (acceptedFiles: File[]) => {
    for (const file of acceptedFiles) {
      const fileId = crypto.randomUUID();
      
      // Add file to store
      addFile({
        id: fileId,
        name: file.name,
        size: file.size,
        type: file.type,
        uploadedAt: new Date(),
        status: 'uploading',
        progress: 0,
      });

      try {
        // Simulate upload progress
        for (let progress = 0; progress <= 100; progress += 10) {
          await new Promise(resolve => setTimeout(resolve, 100));
          updateFileStatus(fileId, 'uploading', progress);
        }

        // Upload to backend
        const response = await apiService.uploadFile(file);
        
        if (response.success) {
          updateFileStatus(fileId, 'processing');
          
          // Simulate processing
          await new Promise(resolve => setTimeout(resolve, 2000));
          updateFileStatus(fileId, 'ready');
          
          toast({
            title: 'File uploaded successfully',
            description: `${file.name} is ready for questions!`,
          });
        }
      } catch (error) {
        updateFileStatus(fileId, 'error');
        toast({
          title: 'Upload failed',
          description: `Failed to upload ${file.name}. Please try again.`,
          variant: 'destructive',
        });
      }
    }
  }, [addFile, updateFileStatus, toast]);

  const { getRootProps, getInputProps, isDragAccept, isDragReject } = useDropzone({
    onDrop,
    accept: ACCEPTED_FILE_TYPES,
    maxSize: 50 * 1024 * 1024, // 50MB
    onDragEnter: () => setIsDragActive(true),
    onDragLeave: () => setIsDragActive(false),
  });

  const getDropzoneClassName = () => {
    let className = 'upload-zone flex flex-col items-center justify-center p-12 rounded-lg border-2 border-dashed cursor-pointer transition-all duration-300 min-h-[300px]';
    
    if (isDragAccept) {
      className += ' border-accent bg-accent/10';
    } else if (isDragReject) {
      className += ' border-destructive bg-destructive/10';
    } else if (isDragActive) {
      className += ' drag-over';
    }
    
    return className;
  };

  return (
    <div className="space-y-6">
      <div {...getRootProps()}>
        <motion.div 
          className={getDropzoneClassName()}
          whileHover={{ scale: 1.02 }}
          whileTap={{ scale: 0.98 }}
          transition={{ type: "spring", stiffness: 300, damping: 25 }}
        >
          <input {...getInputProps()} />
          
          <motion.div
            initial={{ scale: 0.8, opacity: 0 }}
            animate={{ 
              scale: isDragActive ? 1.05 : 1, 
              opacity: 1,
              y: isDragActive ? -5 : 0
            }}
            transition={{ 
              duration: 0.3,
              type: "spring",
              stiffness: 300,
              damping: 20
            }}
            className="flex flex-col items-center space-y-4"
          >
            <motion.div 
              className="w-20 h-20 rounded-2xl bg-gradient-primary flex items-center justify-center shadow-glow"
              animate={{ 
                rotate: isDragActive ? 360 : 0,
                scale: isDragActive ? 1.1 : 1
              }}
              transition={{ 
                rotate: { duration: 0.6, ease: "easeInOut" },
                scale: { duration: 0.2 }
              }}
            >
              <Upload className="w-10 h-10 text-white" />
            </motion.div>
            
            <div className="text-center space-y-2">
              <motion.h3
                className="text-xl font-semibold"
                animate={{
                  color: isDragActive ? "hsl(var(--primary))" : "hsl(var(--foreground))"
                }}
              >
                {isDragActive ? 'Drop files here' : 'Upload your study notes'}
              </motion.h3>
              <p className="text-muted-foreground">
                Drag & drop PDF, TXT, DOC, or MD files here, or click to browse
              </p>
              <motion.p 
                className="text-sm text-muted-foreground"
                initial={{ opacity: 0.7 }}
                animate={{ opacity: [0.7, 1, 0.7] }}
                transition={{ duration: 2, repeat: Infinity }}
              >
                Maximum file size: 50MB
              </motion.p>
            </div>
            
            <motion.div
              whileHover={{ scale: 1.05 }}
              whileTap={{ scale: 0.95 }}
            >
              <Button className="shadow-glow">
                <Upload className="w-4 h-4 mr-2" />
                Choose Files
              </Button>
            </motion.div>
          </motion.div>
        </motion.div>
      </div>
    </div>
  );
};