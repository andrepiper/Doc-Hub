import { MessageSquare, Plus, Trash2, Clock } from "lucide-react";
import { cn } from "@/lib/utils";

export interface Conversation {
  id: string;
  title: string;
  lastMessage: string;
  updatedAt: string;
}

interface ChatHistorySidebarProps {
  conversations: Conversation[];
  currentConversationId: string | null;
  onSelectConversation: (id: string) => void;
  onNewConversation: () => void;
  onDeleteConversation: (id: string) => void;
  isCollapsed?: boolean;
}

function formatTimeAgo(dateString: string): string {
  const date = new Date(dateString);
  const now = new Date();
  const diffMs = now.getTime() - date.getTime();
  const diffMins = Math.floor(diffMs / 60000);
  const diffHours = Math.floor(diffMs / 3600000);
  const diffDays = Math.floor(diffMs / 86400000);
  
  if (diffMins < 1) return "Just now";
  if (diffMins < 60) return `${diffMins}m ago`;
  if (diffHours < 24) return `${diffHours}h ago`;
  if (diffDays < 7) return `${diffDays}d ago`;
  return date.toLocaleDateString();
}

export function ChatHistorySidebar({
  conversations,
  currentConversationId,
  onSelectConversation,
  onNewConversation,
  onDeleteConversation,
  isCollapsed = false
}: ChatHistorySidebarProps) {
  if (isCollapsed) {
    return (
      <div className="w-12 bg-gray-50 border-r border-gray-100 flex flex-col items-center py-4">
        <button
          onClick={onNewConversation}
          className="p-2 bg-gray-900 text-white rounded-lg hover:bg-black transition-colors mb-4"
          title="New conversation"
        >
          <Plus className="w-5 h-5" />
        </button>
        {conversations.slice(0, 5).map((conv, idx) => (
          <button
            key={conv.id}
            onClick={() => onSelectConversation(conv.id)}
            className={cn(
              "w-8 h-8 rounded-lg flex items-center justify-center text-xs font-medium mb-2 transition-colors",
              conv.id === currentConversationId
                ? "bg-blue-100 text-blue-600"
                : "bg-white text-gray-500 hover:bg-gray-100"
            )}
            title={conv.title}
          >
            {idx + 1}
          </button>
        ))}
      </div>
    );
  }

  return (
    <div className="w-64 bg-gray-50 border-r border-gray-100 flex flex-col">
      {/* Header */}
      <div className="p-4 border-b border-gray-100">
        <button
          onClick={onNewConversation}
          className="w-full flex items-center justify-center gap-2 px-4 py-2.5 bg-gray-900 text-white rounded-xl hover:bg-black transition-colors text-sm font-medium"
        >
          <Plus className="w-4 h-4" />
          New Chat
        </button>
      </div>
      
      {/* Conversation List */}
      <div className="flex-1 overflow-y-auto p-2">
        {conversations.length === 0 ? (
          <div className="text-center py-8 text-gray-400 text-sm">
            <MessageSquare className="w-8 h-8 mx-auto mb-2 opacity-50" />
            <p>No conversations yet</p>
          </div>
        ) : (
          <div className="space-y-1">
            {conversations.map(conv => (
              <div
                key={conv.id}
                className={cn(
                  "group relative p-3 rounded-xl cursor-pointer transition-all",
                  conv.id === currentConversationId
                    ? "bg-white shadow-sm border border-gray-100"
                    : "hover:bg-white/60"
                )}
                onClick={() => onSelectConversation(conv.id)}
              >
                <div className="flex items-start gap-3">
                  <div className={cn(
                    "p-1.5 rounded-lg shrink-0",
                    conv.id === currentConversationId
                      ? "bg-blue-50 text-blue-600"
                      : "bg-gray-100 text-gray-400"
                  )}>
                    <MessageSquare className="w-4 h-4" />
                  </div>
                  <div className="flex-1 min-w-0">
                    <p className="text-sm font-medium text-gray-900 truncate">
                      {conv.title}
                    </p>
                    <p className="text-xs text-gray-400 truncate mt-0.5">
                      {conv.lastMessage}
                    </p>
                    <div className="flex items-center gap-1 mt-1 text-[10px] text-gray-300">
                      <Clock className="w-3 h-3" />
                      {formatTimeAgo(conv.updatedAt)}
                    </div>
                  </div>
                </div>
                
                {/* Delete button */}
                <button
                  onClick={(e) => {
                    e.stopPropagation();
                    onDeleteConversation(conv.id);
                  }}
                  className="absolute top-2 right-2 p-1.5 text-gray-300 hover:text-red-500 hover:bg-red-50 rounded-lg opacity-0 group-hover:opacity-100 transition-all"
                >
                  <Trash2 className="w-3.5 h-3.5" />
                </button>
              </div>
            ))}
          </div>
        )}
      </div>
    </div>
  );
}
