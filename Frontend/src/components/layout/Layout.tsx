import { motion } from 'framer-motion';
import { Menu, X } from 'lucide-react';
import { useAppStore } from '@/store/useAppStore';
import { ThemeToggle } from '@/components/ui/theme-toggle';
import { Navigation } from '@/components/layout/Navigation';
import { AnimatedBackground } from '@/components/background/AnimatedBackground';
import { DocumentSidebar } from '@/components/sidebar/DocumentSidebar';
import { Button } from '@/components/ui/button';

interface LayoutProps {
  children: React.ReactNode;
}

export const Layout = ({ children }: LayoutProps) => {
  const { theme, isSidebarOpen, setIsSidebarOpen } = useAppStore();

  return (
    <div className={`min-h-screen ${theme}`}>
      <AnimatedBackground />
      <div className="relative min-h-screen text-foreground">
        {/* Header */}
        <header className="fixed top-0 left-0 right-0 z-50 bg-background/80 backdrop-blur-md border-b border-border">
          <div className="container mx-auto px-4 py-4 flex items-center justify-between">
            <div className="flex items-center space-x-3">
              {/* Sidebar Toggle Button */}
              <Button
                variant="ghost"
                size="sm"
                onClick={() => setIsSidebarOpen(!isSidebarOpen)}
                className="relative w-9 h-9 hover:bg-primary/10"
              >
                <motion.div
                  key={isSidebarOpen ? 'close' : 'open'}
                  initial={{ scale: 0, rotate: -180 }}
                  animate={{ scale: 1, rotate: 0 }}
                  transition={{ duration: 0.3 }}
                >
                  {isSidebarOpen ? (
                    <X className="w-5 h-5" />
                  ) : (
                    <Menu className="w-5 h-5" />
                  )}
                </motion.div>
              </Button>

              <motion.div
                initial={{ opacity: 0, x: -20 }}
                animate={{ opacity: 1, x: 0 }}
                className="flex items-center space-x-3"
              >
                <div className="w-8 h-8 bg-gradient-primary rounded-lg flex items-center justify-center shadow-glow">
                  <span className="text-white font-bold text-lg">S</span>
                </div>
                <h1 className="text-xl font-semibold">IntelliLearn - Your StudyMate</h1>
              </motion.div>
            </div>
            
            <div className="flex items-center space-x-4">
              <Navigation />
              <ThemeToggle />
            </div>
          </div>
        </header>

        {/* Document Sidebar */}
        <DocumentSidebar 
          isOpen={isSidebarOpen} 
          onToggle={() => setIsSidebarOpen(!isSidebarOpen)} 
        />

        {/* Main Content */}
        <main className={`pt-20 transition-all duration-300 ${isSidebarOpen ? 'ml-80' : 'ml-0'}`}>
          <motion.div
            key={location.pathname}
            initial={{ opacity: 0, y: 20 }}
            animate={{ opacity: 1, y: 0 }}
            exit={{ opacity: 0, y: -20 }}
            transition={{ duration: 0.3 }}
          >
            {children}
          </motion.div>
        </main>
      </div>
    </div>
  );
};