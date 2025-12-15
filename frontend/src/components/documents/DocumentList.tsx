import { Loader2, Plus, UploadCloud, FileType, Trash2 } from "lucide-react";
import { useEffect, useState, useRef, useCallback } from "react";
import { api, type DocumentInfo } from "@/services/api";
import { cn } from "@/lib/utils";

// Helper function to format file size
function formatFileSize(bytes?: number): string {
  if (!bytes) return "—";
  if (bytes < 1024) return `${bytes} B`;
  if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} KB`;
  return `${(bytes / (1024 * 1024)).toFixed(1)} MB`;
}

// Helper function to format relative time
function formatRelativeDate(isoDate?: string): string {
  if (!isoDate) return "—";
  const date = new Date(isoDate);
  const now = new Date();
  const diffMs = now.getTime() - date.getTime();
  const diffDays = Math.floor(diffMs / (1000 * 60 * 60 * 24));
  
  if (diffDays === 0) return "Today";
  if (diffDays === 1) return "Yesterday";
  if (diffDays < 7) return `${diffDays} days ago`;
  return date.toLocaleDateString();
}

export function DocumentList() {
  const [documents, setDocuments] = useState<DocumentInfo[]>([]);
  const [isLoading, setIsLoading] = useState(true);
  const [isUploading, setIsUploading] = useState(false);
  const [isDragging, setIsDragging] = useState(false);
  const fileInputRef = useRef<HTMLInputElement>(null);
  const dropZoneRef = useRef<HTMLDivElement>(null);

  const fetchDocuments = async () => {
    try {
      const docs = await api.listDocuments();
      setDocuments(docs);
    } catch (error) {
      console.error("Failed to fetch documents", error);
    } finally {
      setIsLoading(false);
    }
  };

  useEffect(() => {
    fetchDocuments();
  }, []);

  const uploadFile = async (file: File) => {
    if (!file) return;
    
    // Check file type
    const validTypes = ['.pdf', '.txt', '.md', '.docx'];
    const ext = '.' + file.name.split('.').pop()?.toLowerCase();
    if (!validTypes.includes(ext)) {
      alert('Please upload PDF, TXT, MD, or DOCX files only.');
      return;
    }

    setIsUploading(true);
    try {
      await api.uploadDocument(file);
      await fetchDocuments();
    } catch (error) {
      console.error("Upload failed", error);
      alert('Upload failed. Please try again.');
    } finally {
      setIsUploading(false);
    }
  };

  const handleFileUpload = async (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0];
    if (file) {
      await uploadFile(file);
    }
    e.target.value = "";
  };

  // Drag and drop handlers
  const handleDragEnter = useCallback((e: React.DragEvent) => {
    e.preventDefault();
    e.stopPropagation();
    setIsDragging(true);
  }, []);

  const handleDragLeave = useCallback((e: React.DragEvent) => {
    e.preventDefault();
    e.stopPropagation();
    // Only set dragging false if we're leaving the drop zone entirely
    if (dropZoneRef.current && !dropZoneRef.current.contains(e.relatedTarget as Node)) {
      setIsDragging(false);
    }
  }, []);

  const handleDragOver = useCallback((e: React.DragEvent) => {
    e.preventDefault();
    e.stopPropagation();
  }, []);

  const handleDrop = useCallback(async (e: React.DragEvent) => {
    e.preventDefault();
    e.stopPropagation();
    setIsDragging(false);

    const files = e.dataTransfer.files;
    if (files.length > 0) {
      await uploadFile(files[0]);
    }
  }, []);

  const handleDelete = async (docId: string) => {
    if (!confirm("Are you sure you want to delete this document?")) return;
    
    try {
      await api.deleteDocument(docId);
      await fetchDocuments();
    } catch (error) {
       console.error("Delete failed", error);
       alert("Failed to delete document");
    }
  };

  return (
    <div className="space-y-8 max-w-4xl">
      {/* Header section with Upload Box */}
      <div className="space-y-4">
        <h2 className="text-lg font-bold tracking-tight text-gray-900">Upload Knowledge</h2>
        
        <div 
          ref={dropZoneRef}
          className="relative group"
          onDragEnter={handleDragEnter}
          onDragOver={handleDragOver}
          onDragLeave={handleDragLeave}
          onDrop={handleDrop}
        >
          <input
            ref={fileInputRef}
            type="file"
            id="file-upload"
            className="hidden"
            accept=".pdf,.txt,.md,.docx"
            onChange={handleFileUpload}
            disabled={isUploading}
          />
          <label
            htmlFor="file-upload"
            className={cn(
               "flex flex-col items-center justify-center w-full h-40 rounded-xl border-2 border-dashed transition-all cursor-pointer",
               isDragging 
                 ? "border-blue-500 bg-blue-50 scale-[1.02]" 
                 : "border-gray-200 bg-white hover:border-blue-400 hover:bg-blue-50/30",
               isUploading && "opacity-50 cursor-not-allowed bg-gray-50"
            )}
          >
            <div className={cn(
              "flex items-center justify-center w-12 h-12 mb-3 rounded-full transition-all shadow-sm",
              isDragging 
                ? "bg-blue-500 text-white scale-110" 
                : "bg-gray-50 text-gray-400 group-hover:bg-white group-hover:text-blue-500"
            )}>
               {isUploading ? <Loader2 className="w-6 h-6 animate-spin" /> : <UploadCloud className="w-6 h-6" />}
            </div>
            <p className="text-sm font-semibold text-gray-700">
              {isDragging ? "Drop file here!" : "Drag & drop or click to upload"}
            </p>
            <p className="text-xs text-gray-400 mt-1">PDF, TXT, MD or DOCX (max. 10MB)</p>
          </label>
        </div>
      </div>

      {/* File List Section */}
      <div className="space-y-3">
        <div className="flex items-center justify-between">
           <span className="text-xs font-bold text-gray-400 uppercase tracking-wider">Documents</span>
           
           <button 
             onClick={() => fileInputRef.current?.click()}
             className="flex items-center gap-2 px-3 py-1.5 bg-gray-800 text-white rounded-lg hover:bg-black transition-colors text-xs font-medium"
           >
             <Plus className="w-3.5 h-3.5" />
             Add New
           </button>
        </div>

        {/* Table Headers */}
        <div className="grid grid-cols-12 gap-3 px-3 py-2 text-[10px] font-bold text-gray-400 uppercase tracking-wider">
           <div className="col-span-6">File Name</div>
           <div className="col-span-2 text-center">Status</div>
           <div className="col-span-2 text-center">Added</div>
           <div className="col-span-2 text-right">Size</div>
        </div>

        <div className="space-y-2">
          {isLoading ? (
             <div className="text-center py-8 text-gray-400 text-sm">Loading...</div>
          ) : documents.length === 0 ? (
             <div className="text-center py-8 text-gray-400 text-sm italic">No documents yet. Upload one above!</div>
          ) : (
            documents.map((doc) => (
              <div key={doc.document_id} className="group grid grid-cols-12 gap-3 p-3 bg-white rounded-xl border border-gray-100 shadow-sm items-center hover:shadow-md transition-shadow">
                <div className="col-span-6 flex items-center gap-3">
                   <div className="p-2 bg-blue-50 text-blue-500 rounded-lg">
                      <FileType className="w-5 h-5" />
                   </div>
                   <span className="font-medium text-sm text-gray-900 truncate">{doc.filename}</span>
                </div>
                
                <div className="col-span-2 flex justify-center">
                   <span
                      className={cn(
                        "px-2 py-0.5 rounded-full text-[10px] font-bold",
                        doc.indexed
                          ? "bg-green-100 text-green-700"
                          : "bg-yellow-100 text-yellow-700"
                      )}
                    >
                      {doc.indexed ? "Indexed" : "Processing"}
                    </span>
                </div>
                
                <div className="col-span-2 text-center text-xs text-gray-500">
                   {formatRelativeDate(doc.created_at)}
                </div>
                
                <div className="col-span-2 text-right text-xs text-gray-500 flex items-center justify-end gap-2">
                   <span>{formatFileSize(doc.file_size)}</span>
                   <button 
                     onClick={() => handleDelete(doc.document_id)}
                     className="p-1.5 text-gray-300 hover:text-red-500 hover:bg-red-50 rounded-lg transition-colors opacity-0 group-hover:opacity-100"
                     title="Delete"
                   >
                     <Trash2 className="w-3.5 h-3.5" />
                   </button>
                </div>
              </div>
            ))
          )}
        </div>
      </div>
    </div>
  );
}
