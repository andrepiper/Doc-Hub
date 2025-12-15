import { Home, Database, Settings, MessageSquare, Plus, Trash2, Clock } from "lucide-react";
import { cn } from "@/lib/utils";

interface Conversation {
  id: string;
  title: string;
  lastMessage: string;
  updatedAt: string;
}

interface SidebarProps {
  currentView: "home" | "knowledge" | "settings";
  onViewChange: (view: "home" | "knowledge" | "settings") => void;
  conversations?: Conversation[];
  currentConversationId?: string | null;
  onSelectConversation?: (id: string) => void;
  onNewConversation?: () => void;
  onDeleteConversation?: (id: string) => void;
}

function formatTimeAgo(dateString: string): string {
  const date = new Date(dateString);
  const now = new Date();
  const diffMs = now.getTime() - date.getTime();
  const diffMins = Math.floor(diffMs / 60000);
  const diffHours = Math.floor(diffMs / 3600000);
  const diffDays = Math.floor(diffMs / 86400000);
  
  if (diffMins < 1) return "Just now";
  if (diffMins < 60) return `${diffMins}m`;
  if (diffHours < 24) return `${diffHours}h`;
  if (diffDays < 7) return `${diffDays}d`;
  return date.toLocaleDateString();
}

export function Sidebar({ 
  currentView, 
  onViewChange,
  conversations = [],
  currentConversationId,
  onSelectConversation,
  onNewConversation,
  onDeleteConversation
}: SidebarProps) {
  return (
    <div className="w-56 bg-gray-50/80 border-r border-gray-200 flex flex-col h-full">
      {/* Workspace Header */}
      <div className="p-4 pb-2">
        <h2 className="text-[10px] font-bold text-gray-400 uppercase tracking-widest">
          Workspace
        </h2>
      </div>

      <nav className="px-3 space-y-0.5">
        <button
          onClick={() => onViewChange("home")}
          className={cn(
            "w-full flex items-center gap-2.5 px-3 py-2 rounded-lg text-sm font-medium transition-all",
            currentView === "home" 
              ? "bg-gray-900 text-white" 
              : "text-gray-600 hover:bg-gray-100"
          )}
        >
          <Home className="w-4 h-4" />
          Home
        </button>

        <button
          onClick={() => onViewChange("knowledge")}
          className={cn(
            "w-full flex items-center gap-2.5 px-3 py-2 rounded-lg text-sm font-medium transition-all",
            currentView === "knowledge" 
              ? "bg-gray-900 text-white" 
              : "text-gray-600 hover:bg-gray-100"
          )}
        >
          <Database className="w-4 h-4" />
          Knowledge Base
        </button>
      </nav>

      {/* Chat History Section */}
      <div className="flex-1 flex flex-col mt-4 border-t border-gray-200 overflow-hidden">
        <div className="p-3 pb-2 flex items-center justify-between">
          <h2 className="text-[10px] font-bold text-gray-400 uppercase tracking-widest">
            Chat History
          </h2>
          {onNewConversation && (
            <button
              onClick={onNewConversation}
              className="p-1 text-gray-400 hover:text-gray-600 hover:bg-gray-100 rounded transition-colors"
              title="New chat"
            >
              <Plus className="w-3.5 h-3.5" />
            </button>
          )}
        </div>
        
        <div className="flex-1 overflow-y-auto px-2 space-y-0.5">
          {conversations.length === 0 ? (
            <div className="text-center py-6 text-gray-400 text-xs">
              <MessageSquare className="w-5 h-5 mx-auto mb-1 opacity-50" />
              <p>No chats yet</p>
            </div>
          ) : (
            conversations.map(conv => (
              <div
                key={conv.id}
                className={cn(
                  "group relative p-2 rounded-lg cursor-pointer transition-all",
                  conv.id === currentConversationId
                    ? "bg-blue-50 border border-blue-100"
                    : "hover:bg-gray-100"
                )}
                onClick={() => onSelectConversation?.(conv.id)}
              >
                <div className="flex items-start gap-2">
                  <MessageSquare className={cn(
                    "w-3.5 h-3.5 mt-0.5 shrink-0",
                    conv.id === currentConversationId ? "text-blue-500" : "text-gray-400"
                  )} />
                  <div className="flex-1 min-w-0">
                    <p className="text-xs font-medium text-gray-900 truncate">
                      {conv.title}
                    </p>
                    <div className="flex items-center gap-1 text-[10px] text-gray-400">
                      <Clock className="w-2.5 h-2.5" />
                      {formatTimeAgo(conv.updatedAt)}
                    </div>
                  </div>
                  
                  {onDeleteConversation && (
                    <button
                      onClick={(e) => {
                        e.stopPropagation();
                        onDeleteConversation(conv.id);
                      }}
                      className="p-1 text-gray-300 hover:text-red-500 rounded opacity-0 group-hover:opacity-100 transition-all"
                    >
                      <Trash2 className="w-3 h-3" />
                    </button>
                  )}
                </div>
              </div>
            ))
          )}
        </div>
      </div>

      {/* Settings Footer */}
      <div className="p-3 border-t border-gray-100">
        <button 
          onClick={() => onViewChange("settings")}
          className={cn(
            "w-full flex items-center gap-2.5 px-3 py-2 text-sm font-medium rounded-lg transition-colors",
            currentView === "settings"
              ? "bg-gray-900 text-white"
              : "text-gray-600 hover:bg-gray-100"
          )}
        >
           <Settings className="w-4 h-4" />
           Settings
        </button>
      </div>
    </div>
  );
}
