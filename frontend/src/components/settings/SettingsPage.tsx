import { Settings as SettingsIcon, Info, Database } from "lucide-react";

export function SettingsPage() {
  return (
    <div className="space-y-10 max-w-4xl">
      <div className="space-y-2">
        <h1 className="text-2xl font-bold tracking-tight text-gray-900">Settings</h1>
        <p className="text-gray-500">Manage your application preferences</p>
      </div>

      <div className="space-y-6">
        {/* General Settings Section */}
        <div className="p-6 bg-white rounded-2xl border border-gray-100 shadow-sm">
          <div className="flex items-center gap-3 mb-6">
            <div className="p-2 bg-gray-100 rounded-lg">
              <SettingsIcon className="w-5 h-5 text-gray-600" />
            </div>
            <h2 className="text-lg font-semibold text-gray-900">General</h2>
          </div>
          
          <div className="space-y-4">
            <div className="flex items-center justify-between py-3 border-b border-gray-50">
              <div>
                <p className="font-medium text-gray-900">Application Name</p>
                <p className="text-sm text-gray-500">Enterprise RAG Assistant</p>
              </div>
            </div>
            <div className="flex items-center justify-between py-3 border-b border-gray-50">
              <div>
                <p className="font-medium text-gray-900">Version</p>
                <p className="text-sm text-gray-500">1.0.0</p>
              </div>
            </div>
          </div>
        </div>

        {/* API Settings */}
        <div className="p-6 bg-white rounded-2xl border border-gray-100 shadow-sm">
          <div className="flex items-center gap-3 mb-6">
            <div className="p-2 bg-blue-50 rounded-lg">
              <Database className="w-5 h-5 text-blue-600" />
            </div>
            <h2 className="text-lg font-semibold text-gray-900">API Configuration</h2>
          </div>
          
          <div className="space-y-4">
            <div className="flex items-center justify-between py-3 border-b border-gray-50">
              <div>
                <p className="font-medium text-gray-900">Backend URL</p>
                <p className="text-sm text-gray-500">http://localhost:8000</p>
              </div>
              <span className="px-3 py-1 bg-green-100 text-green-700 text-sm font-medium rounded-full">
                Connected
              </span>
            </div>
            <div className="flex items-center justify-between py-3 border-b border-gray-50">
              <div>
                <p className="font-medium text-gray-900">Vector Store</p>
                <p className="text-sm text-gray-500">ChromaDB (Persistent)</p>
              </div>
              <span className="px-3 py-1 bg-green-100 text-green-700 text-sm font-medium rounded-full">
                Active
              </span>
            </div>
          </div>
        </div>

        {/* About Section */}
        <div className="p-6 bg-gradient-to-br from-gray-50 to-gray-100 rounded-2xl border border-gray-100">
          <div className="flex items-center gap-3 mb-4">
            <div className="p-2 bg-white rounded-lg shadow-sm">
              <Info className="w-5 h-5 text-gray-600" />
            </div>
            <h2 className="text-lg font-semibold text-gray-900">About</h2>
          </div>
          <p className="text-gray-600 leading-relaxed">
            This is an AI-powered RAG (Retrieval-Augmented Generation) application 
            that allows you to upload documents, index them for semantic search, 
            and query them using natural language. Powered by OpenAI embeddings 
            and ChromaDB vector storage.
          </p>
        </div>
      </div>
    </div>
  );
}
