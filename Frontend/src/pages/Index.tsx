import { useAppStore } from '@/store/useAppStore';
import Upload from './Upload';
import Chat from './Chat';

const Index = () => {
  const { currentPage } = useAppStore();
  
  return currentPage === 'upload' ? <Upload /> : <Chat />;
};

export default Index;
