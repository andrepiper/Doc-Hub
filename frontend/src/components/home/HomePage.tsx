import { FileText, MessageSquare, Upload, ArrowRight, Sparkles } from "lucide-react";
import { api } from "@/services/api";
import { useEffect, useState } from "react";

interface HomePageProps {
  onNavigateToKnowledge: () => void;
}

export function HomePage({ onNavigateToKnowledge }: HomePageProps) {
  const [docCount, setDocCount] = useState(0);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    api.listDocuments()
      .then(docs => setDocCount(docs.length))
      .catch(() => setDocCount(0))
      .finally(() => setLoading(false));
  }, []);

  const hasDocuments = docCount > 0;

  return (
    <div className="space-y-8 max-w-3xl">
      {/* Welcome Hero */}
      <div className="space-y-3">
        <div className="flex items-center gap-2">
          <div className="p-2 bg-gradient-to-br from-blue-500 to-indigo-600 rounded-xl text-white">
            <Sparkles className="w-5 h-5" />
          </div>
          <span className="text-sm font-medium text-blue-600 bg-blue-50 px-2 py-0.5 rounded-full">AI-Powered</span>
        </div>
        <h1 className="text-3xl font-bold tracking-tight text-gray-900">
          Your Knowledge Base
        </h1>
        <p className="text-gray-500 max-w-xl">
          Upload documents and get instant AI answers. No more searching through files.
        </p>
      </div>

      {/* Getting Started Flow - shows different states */}
      {!hasDocuments && !loading ? (
        // Empty state - guide user to upload first
        <div className="p-8 bg-gradient-to-br from-blue-50 to-indigo-50 rounded-2xl border-2 border-dashed border-blue-200">
          <div className="text-center space-y-4 max-w-md mx-auto">
            <div className="w-16 h-16 bg-white rounded-2xl shadow-sm flex items-center justify-center mx-auto">
              <Upload className="w-8 h-8 text-blue-600" />
            </div>
            <div>
              <h2 className="text-xl font-bold text-gray-900">Get Started</h2>
              <p className="text-gray-500 text-sm mt-1">
                Upload your first document to start asking questions
              </p>
            </div>
            <button
              onClick={onNavigateToKnowledge}
              className="inline-flex items-center gap-2 px-6 py-3 bg-gray-900 text-white rounded-xl hover:bg-black transition-colors font-medium"
            >
              <Upload className="w-4 h-4" />
              Upload Document
            </button>
            <p className="text-xs text-gray-400">
              Supports PDF, TXT, MD, and DOCX files
            </p>
          </div>
        </div>
      ) : (
        // Has documents - show stats and actions
        <>
          {/* Stats */}
          <div className="grid grid-cols-3 gap-4">
            <div className="p-5 bg-white rounded-xl border border-gray-100 shadow-sm">
              <div className="flex items-center gap-3">
                <div className="p-2.5 bg-blue-50 text-blue-600 rounded-lg">
                  <FileText className="w-5 h-5" />
                </div>
                <div>
                  <p className="text-2xl font-bold text-gray-900">
                    {loading ? "..." : docCount}
                  </p>
                  <p className="text-xs text-gray-500">Documents</p>
                </div>
              </div>
            </div>

            <div className="p-5 bg-white rounded-xl border border-gray-100 shadow-sm">
              <div className="flex items-center gap-3">
                <div className="p-2.5 bg-green-50 text-green-600 rounded-lg">
                  <svg className="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                    <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M5 13l4 4L19 7" />
                  </svg>
                </div>
                <div>
                  <p className="text-2xl font-bold text-green-600">Ready</p>
                  <p className="text-xs text-gray-500">Indexed</p>
                </div>
              </div>
            </div>

            <div className="p-5 bg-white rounded-xl border border-gray-100 shadow-sm">
              <div className="flex items-center gap-3">
                <div className="p-2.5 bg-purple-50 text-purple-600 rounded-lg">
                  <MessageSquare className="w-5 h-5" />
                </div>
                <div>
                  <p className="text-2xl font-bold text-purple-600">Active</p>
                  <p className="text-xs text-gray-500">AI Chat</p>
                </div>
              </div>
            </div>
          </div>

          {/* How to use */}
          <div className="p-6 bg-white rounded-xl border border-gray-100 shadow-sm">
            <h3 className="font-semibold text-gray-900 mb-4">How to use</h3>
            <div className="grid grid-cols-3 gap-6">
              <div className="text-center">
                <div className="w-10 h-10 bg-gray-100 rounded-full flex items-center justify-center text-gray-600 font-bold mx-auto mb-2">1</div>
                <p className="text-sm text-gray-600">Upload documents in Knowledge Base</p>
              </div>
              <div className="text-center">
                <div className="w-10 h-10 bg-gray-100 rounded-full flex items-center justify-center text-gray-600 font-bold mx-auto mb-2">2</div>
                <p className="text-sm text-gray-600">Wait for indexing to complete</p>
              </div>
              <div className="text-center">
                <div className="w-10 h-10 bg-gray-100 rounded-full flex items-center justify-center text-gray-600 font-bold mx-auto mb-2">3</div>
                <p className="text-sm text-gray-600">Ask questions in the chat →</p>
              </div>
            </div>
          </div>

          {/* Quick action */}
          <button
            onClick={onNavigateToKnowledge}
            className="w-full p-5 bg-gray-900 text-white rounded-xl flex items-center justify-between group hover:bg-black transition-colors"
          >
            <div className="flex items-center gap-3">
              <div className="p-2 bg-white/10 rounded-lg">
                <Upload className="w-5 h-5" />
              </div>
              <div className="text-left">
                <p className="font-semibold">Manage Documents</p>
                <p className="text-sm text-gray-400">Upload more or delete existing</p>
              </div>
            </div>
            <ArrowRight className="w-5 h-5 group-hover:translate-x-1 transition-transform" />
          </button>
        </>
      )}
    </div>
  );
}
