import { X, FileText, ExternalLink } from "lucide-react";
import { type SourceCitation } from "@/services/api";
import { cn } from "@/lib/utils";

interface SourcePanelProps {
  sources: SourceCitation[];
  selectedSource: number | null;
  onSelectSource: (id: number | null) => void;
  onClose: () => void;
}

export function SourcePanel({ sources, selectedSource, onSelectSource, onClose }: SourcePanelProps) {
  const selectedCitation = sources.find(s => s.citation_id === selectedSource);
  
  if (!selectedCitation) return null;

  return (
    <div className="fixed inset-0 z-50 flex justify-end">
      {/* Backdrop */}
      <div 
        className="absolute inset-0 bg-black/20 backdrop-blur-sm"
        onClick={onClose}
      />
      
      {/* Panel */}
      <div className="relative w-full max-w-lg bg-white shadow-2xl flex flex-col animate-slide-in-right">
        {/* Header */}
        <div className="flex items-center justify-between p-4 border-b border-gray-100">
          <div className="flex items-center gap-3">
            <div className="p-2 bg-blue-50 text-blue-600 rounded-lg">
              <FileText className="w-5 h-5" />
            </div>
            <div>
              <h3 className="font-semibold text-gray-900">Source [{selectedCitation.citation_id}]</h3>
              {selectedCitation.filename && (
                <p className="text-sm text-gray-500">{selectedCitation.filename}</p>
              )}
              {selectedCitation.page_number && (
                <p className="text-xs text-gray-400">Page {selectedCitation.page_number}</p>
              )}
            </div>
          </div>
          <button
            onClick={onClose}
            className="p-2 text-gray-400 hover:text-gray-600 hover:bg-gray-100 rounded-lg transition-colors"
          >
            <X className="w-5 h-5" />
          </button>
        </div>
        
        {/* Content */}
        <div className="flex-1 overflow-y-auto p-6">
          <div className="prose prose-sm max-w-none">
            <h4 className="text-sm font-medium text-gray-500 uppercase tracking-wide mb-3">
              Excerpt
            </h4>
            <div className="bg-yellow-50 border-l-4 border-yellow-400 p-4 rounded-r-lg">
              <p className="text-gray-700 leading-relaxed whitespace-pre-wrap">
                {selectedCitation.excerpt}
              </p>
            </div>
          </div>
        </div>
        
        {/* Source Navigation */}
        {sources.length > 1 && (
          <div className="p-4 border-t border-gray-100 bg-gray-50">
            <p className="text-xs text-gray-500 mb-2">All sources from this answer:</p>
            <div className="flex flex-wrap gap-2">
              {sources.map(source => (
                <button
                  key={source.citation_id}
                  onClick={() => onSelectSource(source.citation_id)}
                  className={cn(
                    "px-3 py-1.5 text-sm font-medium rounded-lg transition-colors",
                    source.citation_id === selectedSource
                      ? "bg-blue-600 text-white"
                      : "bg-white border border-gray-200 text-gray-600 hover:bg-gray-100"
                  )}
                >
                  [{source.citation_id}]
                </button>
              ))}
            </div>
          </div>
        )}
      </div>
    </div>
  );
}
