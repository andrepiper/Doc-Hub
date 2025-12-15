import { useState, useRef, useEffect } from "react";
import { 
  Copy, 
  Check, 
  Download, 
  Share2, 
  FileText, 
  FileType, 
  File, 
  Link2, 
  Mail,
  ChevronDown
} from "lucide-react";
import { jsPDF } from "jspdf";
import { Document, Packer, Paragraph, TextRun, HeadingLevel } from "docx";
import { saveAs } from "file-saver";
import { cn } from "@/lib/utils";
import { type SourceCitation } from "@/services/api";

interface ContentActionsProps {
  messageText: string;
  sources?: SourceCitation[];
  messageId: string;
  conversationId?: string | null;
}

type ExportFormat = "txt" | "md" | "pdf" | "docx";

export function ContentActions({ 
  messageText, 
  sources, 
  messageId,
  conversationId 
}: ContentActionsProps) {
  const [copied, setCopied] = useState(false);
  const [showExportMenu, setShowExportMenu] = useState(false);
  const [showShareMenu, setShowShareMenu] = useState(false);
  const [linkCopied, setLinkCopied] = useState(false);
  
  const exportRef = useRef<HTMLDivElement>(null);
  const shareRef = useRef<HTMLDivElement>(null);

  // Close menus when clicking outside
  useEffect(() => {
    const handleClickOutside = (e: MouseEvent) => {
      if (exportRef.current && !exportRef.current.contains(e.target as Node)) {
        setShowExportMenu(false);
      }
      if (shareRef.current && !shareRef.current.contains(e.target as Node)) {
        setShowShareMenu(false);
      }
    };
    document.addEventListener("mousedown", handleClickOutside);
    return () => document.removeEventListener("mousedown", handleClickOutside);
  }, []);

  // Clean text by removing citation markers like [1], [2], etc.
  const cleanText = (text: string) => {
    return text.replace(/\[\d+\]/g, "").trim();
  };

  // Copy to clipboard
  const handleCopy = async () => {
    try {
      await navigator.clipboard.writeText(cleanText(messageText));
      setCopied(true);
      setTimeout(() => setCopied(false), 2000);
    } catch (err) {
      console.error("Failed to copy:", err);
      // Fallback for older browsers
      const textarea = document.createElement("textarea");
      textarea.value = cleanText(messageText);
      document.body.appendChild(textarea);
      textarea.select();
      document.execCommand("copy");
      document.body.removeChild(textarea);
      setCopied(true);
      setTimeout(() => setCopied(false), 2000);
    }
  };

  // Generate markdown content with sources
  const generateMarkdown = () => {
    let content = `# AI Response\n\n${cleanText(messageText)}\n`;
    
    if (sources && sources.length > 0) {
      content += "\n---\n\n## Sources\n\n";
      sources.forEach((source, idx) => {
        content += `**[${idx + 1}]** ${source.filename || source.document_id}`;
        if (source.page_number) {
          content += ` (Page ${source.page_number})`;
        }
        content += `\n> ${source.excerpt}\n\n`;
      });
    }
    
    return content;
  };

  // Export handlers
  const handleExport = async (format: ExportFormat) => {
    setShowExportMenu(false);
    const timestamp = new Date().toISOString().split("T")[0];
    const baseFilename = `rag-answer-${timestamp}`;

    switch (format) {
      case "txt": {
        const content = cleanText(messageText);
        const blob = new Blob([content], { type: "text/plain;charset=utf-8" });
        saveAs(blob, `${baseFilename}.txt`);
        break;
      }

      case "md": {
        const content = generateMarkdown();
        const blob = new Blob([content], { type: "text/markdown;charset=utf-8" });
        saveAs(blob, `${baseFilename}.md`);
        break;
      }

      case "pdf": {
        const doc = new jsPDF();
        const pageWidth = doc.internal.pageSize.getWidth();
        const margin = 20;
        const maxWidth = pageWidth - margin * 2;
        
        // Title
        doc.setFontSize(16);
        doc.setFont("helvetica", "bold");
        doc.text("AI Response", margin, 25);
        
        // Main content
        doc.setFontSize(11);
        doc.setFont("helvetica", "normal");
        const textLines = doc.splitTextToSize(cleanText(messageText), maxWidth);
        let yPos = 40;
        
        textLines.forEach((line: string) => {
          if (yPos > 270) {
            doc.addPage();
            yPos = 20;
          }
          doc.text(line, margin, yPos);
          yPos += 6;
        });
        
        // Sources
        if (sources && sources.length > 0) {
          yPos += 10;
          if (yPos > 250) {
            doc.addPage();
            yPos = 20;
          }
          
          doc.setFontSize(14);
          doc.setFont("helvetica", "bold");
          doc.text("Sources", margin, yPos);
          yPos += 10;
          
          doc.setFontSize(10);
          sources.forEach((source, idx) => {
            if (yPos > 270) {
              doc.addPage();
              yPos = 20;
            }
            
            doc.setFont("helvetica", "bold");
            let sourceText = `[${idx + 1}] ${source.filename || source.document_id}`;
            if (source.page_number) {
              sourceText += ` (Page ${source.page_number})`;
            }
            doc.text(sourceText, margin, yPos);
            yPos += 5;
            
            doc.setFont("helvetica", "normal");
            const excerptLines = doc.splitTextToSize(source.excerpt, maxWidth - 5);
            excerptLines.forEach((line: string) => {
              if (yPos > 270) {
                doc.addPage();
                yPos = 20;
              }
              doc.text(line, margin + 5, yPos);
              yPos += 5;
            });
            yPos += 5;
          });
        }
        
        doc.save(`${baseFilename}.pdf`);
        break;
      }

      case "docx": {
        const children: Paragraph[] = [
          new Paragraph({
            text: "AI Response",
            heading: HeadingLevel.HEADING_1,
          }),
          new Paragraph({
            children: [new TextRun({ text: cleanText(messageText) })],
          }),
        ];

        if (sources && sources.length > 0) {
          children.push(
            new Paragraph({ text: "" }), // Spacer
            new Paragraph({
              text: "Sources",
              heading: HeadingLevel.HEADING_2,
            })
          );

          sources.forEach((source, idx) => {
            let sourceTitle = `[${idx + 1}] ${source.filename || source.document_id}`;
            if (source.page_number) {
              sourceTitle += ` (Page ${source.page_number})`;
            }
            
            children.push(
              new Paragraph({
                children: [new TextRun({ text: sourceTitle, bold: true })],
              }),
              new Paragraph({
                children: [new TextRun({ text: source.excerpt, italics: true })],
              }),
              new Paragraph({ text: "" }) // Spacer
            );
          });
        }

        const docxDoc = new Document({
          sections: [{ children }],
        });

        const blob = await Packer.toBlob(docxDoc);
        saveAs(blob, `${baseFilename}.docx`);
        break;
      }
    }
  };

  // Share handlers
  const handleCopyLink = async () => {
    // For now, create a simple shareable URL with message in hash
    // In production, this would call a backend API
    const shareData = {
      text: cleanText(messageText),
      sources: sources?.map(s => ({
        filename: s.filename,
        excerpt: s.excerpt.slice(0, 100)
      }))
    };
    
    // Encode the data (note: for large messages, use backend instead)
    const encoded = btoa(encodeURIComponent(JSON.stringify(shareData)));
    const shareUrl = `${window.location.origin}/share?data=${encoded.slice(0, 500)}`;
    
    try {
      await navigator.clipboard.writeText(shareUrl);
      setLinkCopied(true);
      setTimeout(() => setLinkCopied(false), 2000);
    } catch (err) {
      console.error("Failed to copy link:", err);
    }
    setShowShareMenu(false);
  };

  const handleEmailShare = () => {
    const subject = encodeURIComponent("Shared AI Response");
    const body = encodeURIComponent(
      `Check out this AI response:\n\n${cleanText(messageText)}${
        sources?.length ? `\n\n---\nSources:\n${sources.map((s, i) => 
          `[${i + 1}] ${s.filename || s.document_id}`
        ).join("\n")}` : ""
      }`
    );
    window.open(`mailto:?subject=${subject}&body=${body}`, "_blank");
    setShowShareMenu(false);
  };

  return (
    <div className="flex items-center gap-1 mt-2 opacity-0 group-hover:opacity-100 transition-opacity duration-200">
      {/* Copy Button */}
      <button
        onClick={handleCopy}
        className={cn(
          "flex items-center gap-1.5 px-2 py-1 text-xs rounded-md transition-all duration-200",
          copied 
            ? "bg-green-100 text-green-600" 
            : "bg-gray-100 text-gray-500 hover:bg-gray-200 hover:text-gray-700"
        )}
        title="Copy to clipboard"
      >
        {copied ? (
          <>
            <Check className="w-3 h-3" />
            <span>Copied!</span>
          </>
        ) : (
          <>
            <Copy className="w-3 h-3" />
            <span>Copy</span>
          </>
        )}
      </button>

      {/* Export Dropdown */}
      <div className="relative" ref={exportRef}>
        <button
          onClick={() => {
            setShowExportMenu(!showExportMenu);
            setShowShareMenu(false);
          }}
          className="flex items-center gap-1 px-2 py-1 text-xs bg-gray-100 text-gray-500 rounded-md hover:bg-gray-200 hover:text-gray-700 transition-colors"
          title="Export"
        >
          <Download className="w-3 h-3" />
          <span>Export</span>
          <ChevronDown className="w-3 h-3" />
        </button>

        {showExportMenu && (
          <div className="absolute bottom-full left-0 mb-1 bg-white border border-gray-200 rounded-lg shadow-lg overflow-hidden z-50 min-w-[140px]">
            <button
              onClick={() => handleExport("txt")}
              className="w-full flex items-center gap-2 px-3 py-2 text-xs text-gray-700 hover:bg-gray-50 transition-colors"
            >
              <FileText className="w-3.5 h-3.5 text-gray-400" />
              <span>Plain Text (.txt)</span>
            </button>
            <button
              onClick={() => handleExport("md")}
              className="w-full flex items-center gap-2 px-3 py-2 text-xs text-gray-700 hover:bg-gray-50 transition-colors"
            >
              <FileType className="w-3.5 h-3.5 text-gray-400" />
              <span>Markdown (.md)</span>
            </button>
            <button
              onClick={() => handleExport("pdf")}
              className="w-full flex items-center gap-2 px-3 py-2 text-xs text-gray-700 hover:bg-gray-50 transition-colors"
            >
              <File className="w-3.5 h-3.5 text-red-400" />
              <span>PDF (.pdf)</span>
            </button>
            <button
              onClick={() => handleExport("docx")}
              className="w-full flex items-center gap-2 px-3 py-2 text-xs text-gray-700 hover:bg-gray-50 transition-colors"
            >
              <File className="w-3.5 h-3.5 text-blue-400" />
              <span>Word (.docx)</span>
            </button>
          </div>
        )}
      </div>

      {/* Share Dropdown */}
      <div className="relative" ref={shareRef}>
        <button
          onClick={() => {
            setShowShareMenu(!showShareMenu);
            setShowExportMenu(false);
          }}
          className={cn(
            "flex items-center gap-1 px-2 py-1 text-xs rounded-md transition-colors",
            linkCopied
              ? "bg-green-100 text-green-600"
              : "bg-gray-100 text-gray-500 hover:bg-gray-200 hover:text-gray-700"
          )}
          title="Share"
        >
          <Share2 className="w-3 h-3" />
          <span>{linkCopied ? "Link Copied!" : "Share"}</span>
          <ChevronDown className="w-3 h-3" />
        </button>

        {showShareMenu && (
          <div className="absolute bottom-full left-0 mb-1 bg-white border border-gray-200 rounded-lg shadow-lg overflow-hidden z-50 min-w-[140px]">
            <button
              onClick={handleCopyLink}
              className="w-full flex items-center gap-2 px-3 py-2 text-xs text-gray-700 hover:bg-gray-50 transition-colors"
            >
              <Link2 className="w-3.5 h-3.5 text-gray-400" />
              <span>Copy Link</span>
            </button>
            <button
              onClick={handleEmailShare}
              className="w-full flex items-center gap-2 px-3 py-2 text-xs text-gray-700 hover:bg-gray-50 transition-colors"
            >
              <Mail className="w-3.5 h-3.5 text-gray-400" />
              <span>Email</span>
            </button>
          </div>
        )}
      </div>
    </div>
  );
}
