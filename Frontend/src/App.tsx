import { Toaster } from "@/components/ui/toaster";
import { Toaster as Sonner } from "@/components/ui/sonner";
import { TooltipProvider } from "@/components/ui/tooltip";
import { QueryClient, QueryClientProvider } from "@tanstack/react-query";
import { Layout } from "@/components/layout/Layout";
import { useAppStore } from "@/store/useAppStore";
import Upload from "./pages/Upload";
import Chat from "./pages/Chat";

const queryClient = new QueryClient();

const App = () => {
  const { currentPage } = useAppStore();

  const renderPage = () => {
    return currentPage === 'upload' ? <Upload /> : <Chat />;
  };

  return (
    <QueryClientProvider client={queryClient}>
      <TooltipProvider>
        <Toaster />
        <Sonner />
        <Layout>
          {renderPage()}
        </Layout>
      </TooltipProvider>
    </QueryClientProvider>
  );
};

export default App;
