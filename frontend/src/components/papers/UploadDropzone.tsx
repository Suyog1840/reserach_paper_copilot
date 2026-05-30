"use client";

import { useCallback, useState } from "react";
import { useDropzone } from "react-dropzone";
import { UploadCloud, File, X, Loader2 } from "lucide-react";
import { usePaperStore } from "@/stores/usePaperStore";

interface Props {
  projectId: string;
  onUploaded?: () => void;
}

interface FileEntry {
  file: File;
  id: string;
}

export function UploadDropzone({ projectId, onUploaded }: Props) {
  const [files, setFiles] = useState<FileEntry[]>([]);
  const [uploadError, setUploadError] = useState<string | null>(null);
  const { uploadPapers, isUploading } = usePaperStore();

  const onDrop = useCallback((accepted: File[]) => {
    const newEntries: FileEntry[] = accepted.map((file) => ({
      file,
      id: Math.random().toString(36).slice(2),
    }));
    setFiles((prev) => [...prev, ...newEntries]);
    setUploadError(null);
  }, []);

  const { getRootProps, getInputProps, isDragActive } = useDropzone({
    onDrop,
    accept: { "application/pdf": [".pdf"] },
    multiple: true,
  });

  const removeFile = (id: string) => {
    setFiles((prev) => prev.filter((f) => f.id !== id));
  };

  const handleUpload = async () => {
    if (files.length === 0 || isUploading) return;
    setUploadError(null);
    try {
      await uploadPapers(projectId, files.map((f) => f.file));
      setFiles([]);
      onUploaded?.();
    } catch {
      setUploadError("Upload failed. Make sure the backend is running.");
    }
  };

  return (
    <div>
      {/* Drop zone */}
      <div
        {...getRootProps()}
        className={`dropzone ${isDragActive ? "active" : ""}`}
        id="pdf-dropzone"
      >
        <input {...getInputProps()} />
        <div style={{ display: "flex", flexDirection: "column", alignItems: "center", gap: 10 }}>
          <div
            style={{
              width: 48,
              height: 48,
              background: isDragActive ? "var(--accent-muted)" : "rgba(255,255,255,0.04)",
              border: `1px solid ${isDragActive ? "var(--accent)" : "var(--border-hover)"}`,
              borderRadius: 12,
              display: "flex",
              alignItems: "center",
              justifyContent: "center",
              transition: "all 0.2s ease",
            }}
          >
            <UploadCloud size={22} color={isDragActive ? "var(--accent)" : "var(--text-muted)"} />
          </div>
          <div>
            <p style={{ fontSize: 14, color: "var(--text-secondary)", fontWeight: 500 }}>
              {isDragActive
                ? "Drop your PDFs here"
                : "Drag & drop PDFs or click to browse"}
            </p>
            <p style={{ fontSize: 12, color: "var(--text-muted)", marginTop: 4, textAlign: "center" }}>
              Supports multiple PDF files — up to 50 MB each
            </p>
          </div>
        </div>
      </div>

      {/* Selected files */}
      {files.length > 0 && (
        <div style={{ marginTop: 12, display: "flex", flexDirection: "column", gap: 6 }}>
          {files.map(({ file, id }) => (
            <div
              key={id}
              style={{
                display: "flex",
                alignItems: "center",
                gap: 10,
                padding: "8px 12px",
                background: "var(--bg-card)",
                border: "1px solid var(--border)",
                borderRadius: 8,
              }}
            >
              <File size={14} color="var(--accent)" style={{ flexShrink: 0 }} />
              <span
                style={{
                  flex: 1,
                  fontSize: 13,
                  color: "var(--text-secondary)",
                  overflow: "hidden",
                  textOverflow: "ellipsis",
                  whiteSpace: "nowrap",
                }}
              >
                {file.name}
              </span>
              <span style={{ fontSize: 12, color: "var(--text-muted)", flexShrink: 0 }}>
                {(file.size / 1024 / 1024).toFixed(1)} MB
              </span>
              <button
                onClick={() => removeFile(id)}
                style={{
                  background: "transparent",
                  border: "none",
                  cursor: "pointer",
                  color: "var(--text-muted)",
                  flexShrink: 0,
                }}
              >
                <X size={14} />
              </button>
            </div>
          ))}
        </div>
      )}

      {/* Error */}
      {uploadError && (
        <div
          style={{
            marginTop: 10,
            padding: "10px 14px",
            background: "rgba(239,68,68,0.08)",
            border: "1px solid rgba(239,68,68,0.20)",
            borderRadius: 8,
            color: "#f87171",
            fontSize: 13,
          }}
        >
          {uploadError}
        </div>
      )}

      {/* Upload button */}
      {files.length > 0 && (
        <button
          className="btn-primary"
          onClick={handleUpload}
          disabled={isUploading}
          style={{ marginTop: 12, opacity: isUploading ? 0.7 : 1 }}
          id="upload-papers-btn"
        >
          {isUploading ? (
            <>
              <Loader2 size={15} style={{ animation: "spin 1s linear infinite" }} />
              Uploading {files.length} file{files.length > 1 ? "s" : ""}...
            </>
          ) : (
            <>
              <UploadCloud size={15} />
              Upload {files.length} file{files.length > 1 ? "s" : ""}
            </>
          )}
        </button>
      )}
      <style>{`
        @keyframes spin { from { transform: rotate(0deg); } to { transform: rotate(360deg); } }
      `}</style>
    </div>
  );
}
