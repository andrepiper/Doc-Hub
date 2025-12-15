import { Send, Bot, User, Loader2, Sparkles, FileText, UploadCloud } from "lucide-react";
import { useState, useRef, useEffect, useCallback } from "react";
import { api, type DocumentInfo, type SourceCitation } from "@/services/api";
import { cn } from "@/lib/utils";
import { SourcePanel } from "./SourcePanel";
import { ContentActions } from "./ContentActions";
import { type Conversation } from "./ChatHistorySidebar";

interface Message {
  id: string;
  role: "user" | "agent";
  text: string;
  suggestedQuestions?: string[];
  sources?: SourceCitation[];
}

interface ChatInterfaceProps {
  currentConversationId?: string | null;
  onConversationChange?: (id: string | null) => void;
}

export interface ChatInterfaceHandle {
  newConversation: () => void;
  selectConversation: (id: string) => void;
}

const INITIAL_MESSAGE: Message = { 
  id: "1", 
  role: "agent", 
  text: "👋 Hi! I can answer questions about your documents.\n\nUpload a document in the Knowledge Base, then ask me anything about it using @filename or just ask directly." 
};

const STORAGE_KEY = "rag_chat_history";

function loadMessages(conversationId: string): Message[] {
  try {
    const data = localStorage.getItem(`${STORAGE_KEY}_${conversationId}`);
    return data ? JSON.parse(data) : [INITIAL_MESSAGE];
  } catch {
    return [INITIAL_MESSAGE];
  }
}

function saveMessages(conversationId: string, messages: Message[]) {
  localStorage.setItem(`${STORAGE_KEY}_${conversationId}`, JSON.stringify(messages));
}

function saveConversations(conversations: Conversation[]) {
  localStorage.setItem(STORAGE_KEY, JSON.stringify(conversations));
}

function loadConversations(): Conversation[] {
  try {
    const data = localStorage.getItem(STORAGE_KEY);
    return data ? JSON.parse(data) : [];
  } catch {
    return [];
  }
}

export function ChatInterface({ currentConversationId, onConversationChange }: ChatInterfaceProps) {
  const [localConversationId, setLocalConversationId] = useState<string | null>(null);
  const [messages, setMessages] = useState<Message[]>([INITIAL_MESSAGE]);
  const [input, setInput] = useState("");
  const [isLoading, setIsLoading] = useState(false);
  const scrollRef = useRef<HTMLDivElement>(null);
  
  // Source panel state
  const [selectedSource, setSelectedSource] = useState<number | null>(null);
  const [currentSources, setCurrentSources] = useState<SourceCitation[]>([]);
  
  // Autocomplete state
  const [documents, setDocuments] = useState<DocumentInfo[]>([]);
  const [showMentions, setShowMentions] = useState(false);
  const [mentionQuery, setMentionQuery] = useState("");
  const [selectedMentionIndex, setSelectedMentionIndex] = useState(0);
  const [isDragging, setIsDragging] = useState(false);
  const [isUploading, setIsUploading] = useState(false);
  const inputRef = useRef<HTMLInputElement>(null);
  const dropZoneRef = useRef<HTMLDivElement>(null);

  // Use prop or local state
  const conversationId = currentConversationId !== undefined ? currentConversationId : localConversationId;
  const setConversationId = onConversationChange || setLocalConversationId;

  // Load documents
  useEffect(() => {
    api.listDocuments().then(setDocuments).catch(console.error);
  }, []);

  // Listen for external events
  useEffect(() => {
    const handleNew = () => {
      setMessages([{ ...INITIAL_MESSAGE, id: Date.now().toString() }]);
      setInput("");
      setShowMentions(false);
      setSelectedSource(null);
      setCurrentSources([]);
      setConversationId(null);
    };
    
    const handleSelect = (e: CustomEvent<string>) => {
      const id = e.detail;
      setMessages(loadMessages(id));
      setSelectedSource(null);
      setCurrentSources([]);
    };
    
    window.addEventListener('newConversation', handleNew as EventListener);
    window.addEventListener('selectConversation', handleSelect as EventListener);
    
    return () => {
      window.removeEventListener('newConversation', handleNew as EventListener);
      window.removeEventListener('selectConversation', handleSelect as EventListener);
    };
  }, [setConversationId]);

  // Load messages when conversation changes
  useEffect(() => {
    if (conversationId) {
      setMessages(loadMessages(conversationId));
    } else {
      setMessages([{ ...INITIAL_MESSAGE, id: Date.now().toString() }]);
    }
  }, [conversationId]);

  // Auto-scroll
  useEffect(() => {
    if (scrollRef.current) {
      scrollRef.current.scrollTop = scrollRef.current.scrollHeight;
    }
  }, [messages]);

  // Save messages when they change
  useEffect(() => {
    if (conversationId) {
      saveMessages(conversationId, messages);
    }
  }, [messages, conversationId]);

  const filteredDocs = documents.filter(doc => {
    if (!mentionQuery) return true;
    const filename = doc.filename?.toLowerCase() || "";
    return filename.includes(mentionQuery.toLowerCase());
  });

  const handleInputChange = (e: React.ChangeEvent<HTMLInputElement>) => {
    const value = e.target.value;
    setInput(value);
    
    const lastAtIndex = value.lastIndexOf("@");
    if (lastAtIndex !== -1) {
      const textAfterAt = value.substring(lastAtIndex + 1);
      if (!textAfterAt.includes(" ")) {
        setMentionQuery(textAfterAt);
        setShowMentions(true);
        setSelectedMentionIndex(0);
        return;
      }
    }
    setShowMentions(false);
    setMentionQuery("");
  };

  const handleSelectMention = (doc: DocumentInfo) => {
    const lastAtIndex = input.lastIndexOf("@");
    if (lastAtIndex !== -1) {
      const beforeAt = input.substring(0, lastAtIndex);
      const docName = doc.filename?.split('.')[0] || doc.document_id;
      setInput(`${beforeAt}@${docName} `);
    }
    setShowMentions(false);
    inputRef.current?.focus();
  };

  const handleSend = async (textToSend?: string) => {
    const messageText = textToSend || input;
    if (!messageText.trim() || isLoading) return;

    const userMsg: Message = { id: Date.now().toString(), role: "user", text: messageText };
    setMessages((prev) => [...prev, userMsg]);
    setInput("");
    setShowMentions(false);
    setIsLoading(true);

    // Create/update conversation
    if (!conversationId) {
      const newId = Date.now().toString();
      const newConv: Conversation = {
        id: newId,
        title: messageText.slice(0, 35) + (messageText.length > 35 ? "..." : ""),
        lastMessage: messageText.slice(0, 50),
        updatedAt: new Date().toISOString()
      };
      setConversationId(newId);
      const existing = loadConversations();
      saveConversations([newConv, ...existing]);
    } else {
      const existing = loadConversations();
      const updated = existing.map(c => 
        c.id === conversationId 
          ? { ...c, lastMessage: messageText.slice(0, 50), updatedAt: new Date().toISOString() }
          : c
      );
      saveConversations(updated);
    }

    try {
      const response = await api.sendMessage(messageText);
      
      const agentMsg: Message = {
        id: (Date.now() + 1).toString(),
        role: "agent",
        text: response.response_text,
        suggestedQuestions: response.suggested_questions,
        sources: response.sources
      };
      setMessages((prev) => [...prev, agentMsg]);
    } catch (error) {
      console.error("Chat error", error);
      const errorMsg: Message = { 
        id: Date.now().toString(), 
        role: "agent", 
        text: "⚠️ Something went wrong. Please try again." 
      };
      setMessages((prev) => [...prev, errorMsg]);
    } finally {
      setIsLoading(false);
    }
  };

  const handleKeyDown = (e: React.KeyboardEvent) => {
    if (showMentions && filteredDocs.length > 0) {
      if (e.key === "ArrowDown") {
        e.preventDefault();
        setSelectedMentionIndex(prev => prev < filteredDocs.length - 1 ? prev + 1 : 0);
        return;
      }
      if (e.key === "ArrowUp") {
        e.preventDefault();
        setSelectedMentionIndex(prev => prev > 0 ? prev - 1 : filteredDocs.length - 1);
        return;
      }
      if (e.key === "Tab" || e.key === "Enter") {
        e.preventDefault();
        handleSelectMention(filteredDocs[selectedMentionIndex]);
        return;
      }
      if (e.key === "Escape") {
        setShowMentions(false);
        return;
      }
    }
    
    if (e.key === "Enter" && !e.shiftKey) {
      e.preventDefault();
      handleSend();
    }
  };

  const handleCitationClick = (citationId: number, sources: SourceCitation[]) => {
    setCurrentSources(sources);
    setSelectedSource(citationId);
  };

  const renderText = (text: string, sources?: SourceCitation[]) => {
    const parts = text.split(/(\[\d+\]|\b[\w-]+\.pdf\b)/g);
    return (
      <div className="whitespace-pre-wrap">
        {parts.map((part, i) => {
          const citationMatch = part.match(/^\[(\d+)\]$/);
          if (citationMatch && sources?.length) {
            const citationId = parseInt(citationMatch[1]);
            return (
              <button
                key={i}
                onClick={() => handleCitationClick(citationId, sources)}
                className="inline-flex items-center justify-center w-5 h-5 text-[10px] font-bold bg-blue-100 text-blue-600 rounded hover:bg-blue-200 transition-colors mx-0.5"
                title="View source"
              >
                {citationId}
              </button>
            );
          }
          if (part.endsWith(".pdf")) {
            return <span key={i} className="text-blue-500 font-medium">{part}</span>;
          }
          return <span key={i}>{part}</span>;
        })}
      </div>
    );
  };

  const hasDocuments = documents.length > 0;

  // Drag and drop handlers
  const handleDragEnter = useCallback((e: React.DragEvent) => {
    e.preventDefault();
    e.stopPropagation();
    setIsDragging(true);
  }, []);

  const handleDragLeave = useCallback((e: React.DragEvent) => {
    e.preventDefault();
    e.stopPropagation();
    if (dropZoneRef.current && !dropZoneRef.current.contains(e.relatedTarget as Node)) {
      setIsDragging(false);
    }
  }, []);

  const handleDragOver = useCallback((e: React.DragEvent) => {
    e.preventDefault();
    e.stopPropagation();
  }, []);

  const handleFileDrop = useCallback(async (e: React.DragEvent) => {
    e.preventDefault();
    e.stopPropagation();
    setIsDragging(false);

    const files = e.dataTransfer.files;
    if (files.length > 0) {
      const file = files[0];
      const validTypes = ['.pdf', '.txt', '.md', '.docx'];
      const ext = '.' + file.name.split('.').pop()?.toLowerCase();
      
      if (!validTypes.includes(ext)) {
        setMessages(prev => [...prev, {
          id: Date.now().toString(),
          role: "agent",
          text: "⚠️ Please drop PDF, TXT, MD, or DOCX files only."
        }]);
        return;
      }

      setIsUploading(true);
      setMessages(prev => [...prev, {
        id: Date.now().toString(),
        role: "agent",
        text: `📄 Uploading **${file.name}**...`
      }]);

      try {
        await api.uploadDocument(file);
        const docs = await api.listDocuments();
        setDocuments(docs);
        
        setMessages(prev => [...prev, {
          id: (Date.now() + 1).toString(),
          role: "agent",
          text: `✅ **${file.name}** uploaded successfully! You can now ask questions about it using @${file.name.split('.')[0]}`
        }]);
      } catch (error) {
        setMessages(prev => [...prev, {
          id: Date.now().toString(),
          role: "agent",
          text: `❌ Failed to upload **${file.name}**. Please try again.`
        }]);
      } finally {
        setIsUploading(false);
      }
    }
  }, []);

  return (
    <div 
      ref={dropZoneRef}
      className="flex flex-col h-full bg-gray-50/30 relative"
      onDragEnter={handleDragEnter}
      onDragOver={handleDragOver}
      onDragLeave={handleDragLeave}
      onDrop={handleFileDrop}
    >
      {/* Drag Overlay */}
      {isDragging && (
        <div className="absolute inset-0 bg-blue-500/10 backdrop-blur-sm z-50 flex items-center justify-center border-2 border-dashed border-blue-500 rounded-xl m-2">
          <div className="text-center">
            <div className="w-16 h-16 bg-blue-500 rounded-full flex items-center justify-center mx-auto mb-3 animate-pulse">
              <UploadCloud className="w-8 h-8 text-white" />
            </div>
            <p className="text-lg font-semibold text-blue-600">Drop file to upload</p>
            <p className="text-sm text-blue-400">PDF, TXT, MD, or DOCX</p>
          </div>
        </div>
      )}
      {/* Header */}
      <div className="h-14 border-b border-gray-100 flex items-center px-5 bg-white shrink-0">
        <div className="p-1.5 bg-gradient-to-br from-blue-500 to-indigo-600 rounded-lg mr-3 text-white">
          <Sparkles className="w-4 h-4" />
        </div>
        <div>
          <h3 className="text-sm font-semibold text-gray-900">AI Assistant</h3>
          <span className="text-[10px] text-green-600 font-medium flex items-center gap-1">
            <span className="w-1.5 h-1.5 rounded-full bg-green-500"></span>
            Ready
          </span>
        </div>
      </div>

      {/* Messages */}
      <div className="flex-1 overflow-y-auto p-5 space-y-4" ref={scrollRef}>
        {messages.map((msg) => (
          <div key={msg.id} className="space-y-2 group">
            <div
              className={cn(
                "flex gap-3",
                msg.role === "user" ? "flex-row-reverse" : ""
              )}
            >
              <div
                className={cn(
                  "w-7 h-7 rounded-full flex items-center justify-center shrink-0",
                  msg.role === "agent" 
                    ? "bg-gradient-to-br from-blue-500 to-indigo-600 text-white" 
                    : "bg-gray-200 text-gray-600"
                )}
              >
                {msg.role === "agent" ? <Bot className="w-4 h-4" /> : <User className="w-4 h-4" />}
              </div>
              
              <div className={cn(
                "max-w-[80%] rounded-2xl px-4 py-2.5 text-sm leading-relaxed",
                msg.role === "agent"
                  ? "bg-white text-gray-700 border border-gray-100 shadow-sm" 
                  : "bg-gray-900 text-white" 
              )}>
                {renderText(msg.text, msg.sources)}
              </div>
            </div>
            
            {/* Content Actions for Agent Messages */}
            {msg.role === "agent" && msg.id !== "1" && (
              <div className="pl-10">
                <ContentActions
                  messageText={msg.text}
                  sources={msg.sources}
                  messageId={msg.id}
                  conversationId={conversationId}
                />
              </div>
            )}
            
            {/* Follow-up Suggestions */}
            {msg.role === "agent" && msg.suggestedQuestions && msg.suggestedQuestions.length > 0 && (
              <div className="flex flex-wrap gap-1.5 pl-10">
                {msg.suggestedQuestions.map((question, idx) => (
                  <button
                    key={idx}
                    onClick={() => handleSend(question)}
                    className="px-2.5 py-1 text-xs bg-gray-100 text-gray-600 rounded-full hover:bg-gray-200 transition-colors"
                  >
                    {question}
                  </button>
                ))}
              </div>
            )}
          </div>
        ))}

        {isLoading && (
          <div className="flex gap-3">
            <div className="w-7 h-7 rounded-full bg-gradient-to-br from-blue-500 to-indigo-600 text-white flex items-center justify-center shrink-0">
              <Bot className="w-4 h-4" />
            </div>
            <div className="bg-white rounded-2xl px-4 py-2.5 border border-gray-100 shadow-sm flex items-center gap-2">
              <Loader2 className="w-4 h-4 animate-spin text-blue-500" />
              <span className="text-sm text-gray-400">Thinking...</span>
            </div>
          </div>
        )}
      </div>

      {/* Input Area */}
      <div className="p-4 bg-white border-t border-gray-100">
        {!hasDocuments && messages.length === 1 && (
          <div className="mb-3 p-2.5 bg-amber-50 border border-amber-100 rounded-lg text-xs text-amber-700">
            💡 <strong>Tip:</strong> Upload a document in the Knowledge Base first.
          </div>
        )}
        
        <div className="relative">
          {showMentions && filteredDocs.length > 0 && (
            <div className="absolute bottom-full left-0 right-0 mb-2 bg-white border border-gray-200 rounded-xl shadow-lg overflow-hidden z-50 max-h-40 overflow-y-auto">
              <div className="px-2 py-1.5 text-[10px] font-medium text-gray-400 uppercase tracking-wide border-b border-gray-100 bg-gray-50">
                Select document
              </div>
              {filteredDocs.slice(0, 4).map((doc, idx) => (
                <button
                  key={doc.document_id}
                  onClick={() => handleSelectMention(doc)}
                  className={cn(
                    "w-full flex items-center gap-2 px-3 py-2 text-left hover:bg-gray-50 transition-colors",
                    idx === selectedMentionIndex && "bg-blue-50"
                  )}
                >
                  <FileText className="w-4 h-4 text-gray-400" />
                  <span className="text-sm text-gray-900 truncate">{doc.filename}</span>
                </button>
              ))}
            </div>
          )}
          
          <input
            ref={inputRef}
            type="text"
            value={input}
            onChange={handleInputChange}
            onKeyDown={handleKeyDown}
            placeholder={hasDocuments ? "Ask about your documents... (@ to select)" : "Upload a document first..."}
            className="w-full pl-4 pr-12 py-3 bg-gray-50 border border-gray-200 rounded-xl focus:outline-none focus:ring-2 focus:ring-blue-100 focus:border-blue-300 focus:bg-white transition-all text-sm placeholder:text-gray-400"
            disabled={!hasDocuments}
            autoFocus
          />
          <button
            onClick={() => handleSend()}
            disabled={!input.trim() || isLoading || !hasDocuments}
            className="absolute right-2 top-1/2 -translate-y-1/2 p-2 bg-blue-600 text-white rounded-lg hover:bg-blue-700 disabled:opacity-40 disabled:cursor-not-allowed transition-colors"
          >
            <Send className="w-4 h-4" />
          </button>
        </div>
      </div>
      
      {/* Source Panel */}
      {selectedSource !== null && currentSources.length > 0 && (
        <SourcePanel
          sources={currentSources}
          selectedSource={selectedSource}
          onSelectSource={setSelectedSource}
          onClose={() => {
            setSelectedSource(null);
            setCurrentSources([]);
          }}
        />
      )}
    </div>
  );
}
