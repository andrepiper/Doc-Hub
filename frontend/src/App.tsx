import { useState, useEffect, useCallback } from "react";
import { Sidebar } from "@/components/layout/Sidebar";
import { DocumentList } from "@/components/documents/DocumentList";
import { ChatInterface, type ChatInterfaceHandle } from "@/components/chat/ChatInterface";
import { HomePage } from "@/components/home/HomePage";
import { SettingsPage } from "@/components/settings/SettingsPage";

type ViewType = "home" | "knowledge" | "settings";

interface Conversation {
  id: string;
  title: string;
  lastMessage: string;
  updatedAt: string;
}

const STORAGE_KEY = "rag_chat_history";

function loadConversations(): Conversation[] {
  try {
    const data = localStorage.getItem(STORAGE_KEY);
    return data ? JSON.parse(data) : [];
  } catch {
    return [];
  }
}

function saveConversations(conversations: Conversation[]) {
  localStorage.setItem(STORAGE_KEY, JSON.stringify(conversations));
}

function App() {
  const [currentView, setCurrentView] = useState<ViewType>("home");
  const [conversations, setConversations] = useState<Conversation[]>([]);
  const [currentConversationId, setCurrentConversationId] = useState<string | null>(null);

  // Load conversations on mount
  useEffect(() => {
    setConversations(loadConversations());
  }, []);

  // Sync conversations from localStorage periodically (for updates from chat)
  useEffect(() => {
    const interval = setInterval(() => {
      setConversations(loadConversations());
    }, 1000);
    return () => clearInterval(interval);
  }, []);

  const handleNewConversation = useCallback(() => {
    setCurrentConversationId(null);
    // Trigger event for ChatInterface to listen to
    window.dispatchEvent(new CustomEvent('newConversation'));
  }, []);

  const handleSelectConversation = useCallback((id: string) => {
    setCurrentConversationId(id);
    window.dispatchEvent(new CustomEvent('selectConversation', { detail: id }));
  }, []);

  const handleDeleteConversation = useCallback((id: string) => {
    localStorage.removeItem(`${STORAGE_KEY}_${id}`);
    const updated = conversations.filter(c => c.id !== id);
    setConversations(updated);
    saveConversations(updated);
    if (currentConversationId === id) {
      handleNewConversation();
    }
  }, [conversations, currentConversationId, handleNewConversation]);

  const renderView = () => {
    switch (currentView) {
      case "home":
        return <HomePage onNavigateToKnowledge={() => setCurrentView("knowledge")} />;
      case "knowledge":
        return <DocumentList />;
      case "settings":
        return <SettingsPage />;
      default:
        return <HomePage onNavigateToKnowledge={() => setCurrentView("knowledge")} />;
    }
  };

  return (
    <div className="flex h-screen w-full bg-white text-foreground font-sans">
      {/* Left Sidebar with Chat History */}
      <Sidebar 
        currentView={currentView} 
        onViewChange={setCurrentView}
        conversations={conversations}
        currentConversationId={currentConversationId}
        onSelectConversation={handleSelectConversation}
        onNewConversation={handleNewConversation}
        onDeleteConversation={handleDeleteConversation}
      />

      {/* Middle Pane - Main Content (40%) */}
      <main className="w-[40%] border-r border-gray-200 bg-white overflow-hidden flex flex-col">
         <div className="flex-1 overflow-y-auto p-6">
            {renderView()}
         </div>
      </main>

      {/* Right Pane - Chat Assistant (60%) */}
      <aside className="w-[60%] bg-white flex flex-col">
         <ChatInterface 
           currentConversationId={currentConversationId}
           onConversationChange={setCurrentConversationId}
         />
      </aside>
    </div>
  );
}

export default App;
