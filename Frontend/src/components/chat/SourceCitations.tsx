import { useState } from 'react';
import { motion, AnimatePresence } from 'framer-motion';
import { FileText, ChevronDown, ChevronUp } from 'lucide-react';

interface Source {
  file_id: string;
  content_snippet: string;
  relevance_score: number;
  filename?: string;
}

interface SourceCitationsProps {
  sources: Source[];
}

export const SourceCitations = ({ sources }: SourceCitationsProps) => {
  const [isExpanded, setIsExpanded] = useState(false);

  if (!sources || sources.length === 0) return null;

  return (
    <motion.div
      initial={{ opacity: 0, y: 5 }}
      animate={{ opacity: 1, y: 0 }}
      transition={{ delay: 0.2 }}
    >
      <button
        onClick={() => setIsExpanded(!isExpanded)}
        className="flex items-center space-x-2 text-xs text-muted-foreground hover:text-primary transition-colors group"
      >
        <FileText className="w-3 h-3" />
        <span className="font-medium">
          {sources.length} source{sources.length !== 1 ? 's' : ''} referenced
        </span>
        {isExpanded ? (
          <ChevronUp className="w-3 h-3 transition-transform" />
        ) : (
          <ChevronDown className="w-3 h-3 transition-transform" />
        )}
      </button>

      <AnimatePresence>
        {isExpanded && (
          <motion.div
            initial={{ opacity: 0, height: 0 }}
            animate={{ opacity: 1, height: 'auto' }}
            exit={{ opacity: 0, height: 0 }}
            transition={{ duration: 0.2 }}
            className="mt-2 space-y-2 overflow-hidden"
          >
            {sources.map((source, index) => (
              <motion.div
                key={index}
                initial={{ opacity: 0, x: -10 }}
                animate={{ opacity: 1, x: 0 }}
                transition={{ delay: index * 0.05 }}
                className="p-3 rounded-lg bg-muted/20 border border-border/30 text-xs"
              >
                <div className="flex items-center justify-between mb-1.5">
                  <div className="flex items-center space-x-2">
                    <FileText className="w-3 h-3 text-primary" />
                    <span className="font-medium text-foreground/80">
                      {source.filename || `Document ${source.file_id.slice(0, 8)}`}
                    </span>
                  </div>
                  {source.relevance_score > 0 && (
                    <span className="px-1.5 py-0.5 rounded-full bg-primary/10 text-primary text-[10px] font-medium">
                      {(source.relevance_score * 100).toFixed(0)}% match
                    </span>
                  )}
                </div>
                <p className="text-muted-foreground leading-relaxed line-clamp-3">
                  {source.content_snippet}
                </p>
              </motion.div>
            ))}
          </motion.div>
        )}
      </AnimatePresence>
    </motion.div>
  );
};
