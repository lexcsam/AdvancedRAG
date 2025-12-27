'use client';

import { useState, useCallback, useEffect } from 'react';
import { useDropzone } from 'react-dropzone';
import {
    Upload,
    FileText,
    File as FileIcon,
    Check,
    X,
    Trash2,
    RefreshCw,
    AlertCircle,
} from 'lucide-react';
import {
    uploadDocuments,
    getDocuments,
    clearDocuments,
    UploadResult,
} from '@/lib/api';

interface FileWithStatus {
    file: File;
    status: 'pending' | 'uploading' | 'success' | 'error';
    message?: string;
    chunksCreated?: number;
}

export default function UploadPage() {
    const [files, setFiles] = useState<FileWithStatus[]>([]);
    const [isUploading, setIsUploading] = useState(false);
    const [documents, setDocuments] = useState<string[]>([]);
    const [totalChunks, setTotalChunks] = useState(0);
    const [error, setError] = useState<string | null>(null);

    const loadDocuments = async () => {
        try {
            const data = await getDocuments();
            setDocuments(data.documents);
            setTotalChunks(data.total_chunks);
        } catch (err) {
            console.error('Failed to load documents:', err);
        }
    };

    useEffect(() => {
        loadDocuments();
    }, []);

    const onDrop = useCallback((acceptedFiles: File[]) => {
        const newFiles: FileWithStatus[] = acceptedFiles.map((file) => ({
            file,
            status: 'pending' as const,
        }));
        setFiles((prev) => [...prev, ...newFiles]);
        setError(null);
    }, []);

    const { getRootProps, getInputProps, isDragActive } = useDropzone({
        onDrop,
        accept: {
            'application/pdf': ['.pdf'],
            'text/markdown': ['.md', '.markdown'],
            'text/plain': ['.txt'],
        },
    });

    const handleUpload = async () => {
        if (files.length === 0) return;

        setIsUploading(true);
        setError(null);

        // Mark all as uploading
        setFiles((prev) =>
            prev.map((f) => ({ ...f, status: 'uploading' as const }))
        );

        try {
            const response = await uploadDocuments(
                files.map((f) => f.file)
            );

            // Update file statuses based on response
            setFiles((prev) =>
                prev.map((f) => {
                    const result = response.results.find((r) => r.filename === f.file.name);
                    if (result) {
                        return {
                            ...f,
                            status: result.status as 'success' | 'error',
                            message: result.message,
                            chunksCreated: result.chunks_created,
                        };
                    }
                    return f;
                })
            );

            // Reload document list
            await loadDocuments();
        } catch (err: any) {
            setError(err.message);
            setFiles((prev) =>
                prev.map((f) => ({
                    ...f,
                    status: 'error' as const,
                    message: 'Upload failed',
                }))
            );
        } finally {
            setIsUploading(false);
        }
    };

    const removeFile = (index: number) => {
        setFiles((prev) => prev.filter((_, i) => i !== index));
    };

    const clearFiles = () => {
        setFiles([]);
    };

    const handleClearAllDocuments = async () => {
        if (!confirm('Are you sure you want to clear all indexed documents?')) return;

        try {
            await clearDocuments();
            await loadDocuments();
        } catch (err: any) {
            setError(err.message);
        }
    };

    const getFileIcon = (status?: string) => {
        switch (status) {
            case 'success':
                return <Check className="w-5 h-5 text-green-400" />;
            case 'error':
                return <X className="w-5 h-5 text-red-400" />;
            case 'uploading':
                return <RefreshCw className="w-5 h-5 text-blue-400 animate-spin" />;
            default:
                return <FileText className="w-5 h-5 text-slate-400" />;
        }
    };

    const getStatusColor = (status?: string) => {
        switch (status) {
            case 'success':
                return 'border-green-500/30 bg-green-500/10';
            case 'error':
                return 'border-red-500/30 bg-red-500/10';
            case 'uploading':
                return 'border-blue-500/30 bg-blue-500/10';
            default:
                return 'border-white/10 bg-white/5';
        }
    };

    return (
        <div className="glass-card h-[calc(100vh-2rem)] overflow-y-auto p-6">
            {/* Header */}
            <div className="mb-8">
                <h1 className="text-2xl font-bold gradient-text">Document Management</h1>
                <p className="text-slate-400 text-sm mt-1">
                    Upload and manage your documents for RAG retrieval
                </p>
            </div>

            {/* Stats */}
            <div className="grid grid-cols-2 gap-4 mb-8">
                <div className="glass-card p-4">
                    <p className="text-slate-400 text-sm">Indexed Documents</p>
                    <p className="text-3xl font-bold">{documents.length}</p>
                </div>
                <div className="glass-card p-4">
                    <p className="text-slate-400 text-sm">Total Chunks</p>
                    <p className="text-3xl font-bold">{totalChunks}</p>
                </div>
            </div>

            {/* Dropzone */}
            <div
                {...getRootProps()}
                className={`dropzone mb-6 ${isDragActive ? 'active' : ''}`}
            >
                <input {...getInputProps()} />
                <Upload className="w-12 h-12 mx-auto text-slate-400 mb-4" />
                <p className="text-lg text-slate-300 mb-2">
                    {isDragActive
                        ? 'Drop the files here...'
                        : 'Drag & drop documents here, or click to select'}
                </p>
                <p className="text-sm text-slate-500">
                    Supports PDF, Markdown (.md), and Text (.txt) files
                </p>
            </div>

            {/* Error */}
            {error && (
                <div className="mb-6 p-4 rounded-xl bg-red-500/20 border border-red-500/30 flex items-center gap-3">
                    <AlertCircle className="w-5 h-5 text-red-400" />
                    <p className="text-red-300 text-sm">{error}</p>
                </div>
            )}

            {/* File list */}
            {files.length > 0 && (
                <div className="mb-6">
                    <div className="flex items-center justify-between mb-4">
                        <h2 className="text-lg font-semibold">Files to Upload</h2>
                        <button onClick={clearFiles} className="btn-secondary text-sm py-2">
                            Clear All
                        </button>
                    </div>

                    <div className="space-y-2">
                        {files.map((file, index) => (
                            <div
                                key={index}
                                className={`flex items-center gap-4 p-4 rounded-xl border ${getStatusColor(
                                    file.status
                                )}`}
                            >
                                {getFileIcon(file.status)}
                                <div className="flex-1 min-w-0">
                                    <p className="font-medium truncate">{file.file.name}</p>
                                    <p className="text-sm text-slate-400">
                                        {(file.file.size / 1024).toFixed(1)} KB
                                        {file.message && ` • ${file.message}`}
                                        {file.chunksCreated && ` • ${file.chunksCreated} chunks`}
                                    </p>
                                </div>
                                {!file.status || file.status === 'pending' ? (
                                    <button
                                        onClick={() => removeFile(index)}
                                        className="p-2 hover:bg-white/10 rounded-lg transition-colors"
                                    >
                                        <X className="w-5 h-5" />
                                    </button>
                                ) : null}
                            </div>
                        ))}
                    </div>

                    <button
                        onClick={handleUpload}
                        disabled={isUploading || files.every((f) => f.status === 'success')}
                        className="btn-primary w-full mt-4"
                    >
                        {isUploading ? (
                            <>
                                <RefreshCw className="w-5 h-5 animate-spin inline mr-2" />
                                Uploading...
                            </>
                        ) : (
                            <>
                                <Upload className="w-5 h-5 inline mr-2" />
                                Upload {files.filter((f) => f.status !== 'success').length} Files
                            </>
                        )}
                    </button>
                </div>
            )}

            {/* Indexed documents */}
            <div>
                <div className="flex items-center justify-between mb-4">
                    <h2 className="text-lg font-semibold">Indexed Documents</h2>
                    {documents.length > 0 && (
                        <button
                            onClick={handleClearAllDocuments}
                            className="btn-secondary text-sm py-2 text-red-400 border-red-400/30 hover:bg-red-500/10"
                        >
                            <Trash2 className="w-4 h-4 inline mr-2" />
                            Clear All
                        </button>
                    )}
                </div>

                {documents.length === 0 ? (
                    <div className="text-center py-12 text-slate-500">
                        <FileIcon className="w-12 h-12 mx-auto mb-4 opacity-50" />
                        <p>No documents indexed yet</p>
                        <p className="text-sm">Upload documents to start asking questions</p>
                    </div>
                ) : (
                    <div className="space-y-2">
                        {documents.map((doc, index) => (
                            <div
                                key={index}
                                className="flex items-center gap-4 p-4 rounded-xl border border-white/10 bg-white/5"
                            >
                                <FileText className="w-5 h-5 text-emerald-400" />
                                <p className="font-medium">{doc}</p>
                            </div>
                        ))}
                    </div>
                )}
            </div>
        </div>
    );
}
