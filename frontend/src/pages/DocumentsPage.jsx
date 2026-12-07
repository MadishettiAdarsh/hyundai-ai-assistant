import React, { useEffect, useRef, useState } from 'react';
import {
  UploadCloud,
  Search,
  Trash2,
  Eye,
  RefreshCw,
  FileText,
  Loader2,
  AlertCircle,
  CheckCircle2,
  X,
} from 'lucide-react';
import { documentsApi, extractErrorMessage } from '../services/api';
import StatusBadge from '../components/StatusBadge';

const PRESET_MODELS = [
  'Hyundai Alcazar',
  'Hyundai Creta',
  'Hyundai i20',
  'Hyundai Aura',
  'Hyundai Venue',
  'Hyundai Verna',
  'Hyundai Exter',
  'Hyundai Tucson',
  'Hyundai IONIQ 5',
];

function formatFileSize(bytes) {
  if (!bytes) return '0 B';
  if (bytes < 1024) return `${bytes} B`;
  if (bytes < 1024 * 1024) return `${(bytes / 1024).toFixed(1)} KB`;
  return `${(bytes / (1024 * 1024)).toFixed(2)} MB`;
}

export default function DocumentsPage() {
  const fileInputRef = useRef(null);
  const [documents, setDocuments] = useState([]);
  const [loading, setLoading] = useState(true);
  const [error, setError] = useState('');
  const [successMsg, setSuccessMsg] = useState('');

  // Upload state
  const [selectedFile, setSelectedFile] = useState(null);
  const [vehicleModel, setVehicleModel] = useState('Hyundai Alcazar');
  const [customModel, setCustomModel] = useState('');
  const [uploading, setUploading] = useState(false);
  const [uploadProgress, setUploadProgress] = useState(0);

  // Filters
  const [searchTerm, setSearchTerm] = useState('');
  const [statusFilter, setStatusFilter] = useState('');
  const [modelFilter, setModelFilter] = useState('');

  // Detail modal
  const [detailModal, setDetailModal] = useState(null);
  const [detailLoading, setDetailLoading] = useState(false);

  // Action states
  const [busyId, setBusyId] = useState('');

  const loadDocuments = async () => {
    setLoading(true);
    setError('');
    try {
      const res = await documentsApi.list({
        search: searchTerm,
        status: statusFilter,
        vehicle_model: modelFilter,
      });
      setDocuments(res.documents || []);
    } catch (err) {
      setError(extractErrorMessage(err, 'Failed to load brochure documents.'));
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    loadDocuments();
  }, [statusFilter, modelFilter]);

  const handleSearchSubmit = (e) => {
    e.preventDefault();
    loadDocuments();
  };

  const handleFilePick = (file) => {
    if (!file) return;
    if (!file.name.toLowerCase().endsWith('.pdf')) {
      setError('Only .pdf brochure files are supported.');
      return;
    }
    setError('');
    setSelectedFile(file);
  };

  const handleUpload = async (e) => {
    e.preventDefault();
    setError('');
    setSuccessMsg('');
    const targetModel = (vehicleModel === '__custom__' ? customModel : vehicleModel).trim();
    if (!selectedFile) {
      setError('Please select a Hyundai brochure PDF file.');
      return;
    }
    if (!targetModel) {
      setError('Please specify the Hyundai vehicle model name.');
      return;
    }

    setUploading(true);
    setUploadProgress(0);
    try {
      const created = await documentsApi.upload(selectedFile, targetModel, (evt) => {
        if (evt.total) {
          setUploadProgress(Math.round((evt.loaded * 100) / evt.total));
        }
      });
      setSelectedFile(null);
      if (fileInputRef.current) fileInputRef.current.value = '';
      if (created.processing_status === 'completed') {
        setSuccessMsg(
          `Uploaded & indexed "${created.original_filename}" (${created.page_count} pages, ${created.chunk_count} chunks).`
        );
      } else {
        setError(
          `Uploaded "${created.original_filename}", but processing failed: ${created.error_message}`
        );
      }
      await loadDocuments();
    } catch (err) {
      setError(extractErrorMessage(err, 'PDF upload failed.'));
    } finally {
      setUploading(false);
      setUploadProgress(0);
    }
  };

  const handleViewDetail = async (documentId) => {
    setDetailLoading(true);
    setDetailModal({ document: null, chunks_preview: [] });
    try {
      const detail = await documentsApi.getDetail(documentId);
      setDetailModal(detail);
    } catch (err) {
      setDetailModal(null);
      setError(extractErrorMessage(err, 'Failed to fetch document details.'));
    } finally {
      setDetailLoading(false);
    }
  };

  const handleRetry = async (documentId) => {
    setBusyId(documentId);
    setError('');
    setSuccessMsg('');
    try {
      const updated = await documentsApi.retry(documentId);
      if (updated.processing_status === 'completed') {
        setSuccessMsg(`Successfully re-processed "${updated.original_filename}".`);
      } else {
        setError(`Retry failed: ${updated.error_message}`);
      }
      await loadDocuments();
    } catch (err) {
      setError(extractErrorMessage(err, 'Retry processing failed.'));
    } finally {
      setBusyId('');
    }
  };

  const handleDelete = async (doc) => {
    if (
      !window.confirm(
        `Delete "${doc.original_filename}" (${doc.vehicle_model}) and all its indexed vector chunks?`
      )
    ) {
      return;
    }
    setBusyId(doc.id);
    setError('');
    setSuccessMsg('');
    try {
      await documentsApi.remove(doc.id);
      setSuccessMsg(`Deleted "${doc.original_filename}".`);
      await loadDocuments();
    } catch (err) {
      setError(extractErrorMessage(err, 'Failed to delete document.'));
    } finally {
      setBusyId('');
    }
  };

  const distinctModels = Array.from(new Set(documents.map((d) => d.vehicle_model))).sort();

  return (
    <div className="space-y-6">
      <div>
        <h1 className="text-2xl font-bold text-white tracking-tight">
          Brochure Document Management
        </h1>
        <p className="text-sm text-slate-400 mt-1">
          Upload Hyundai vehicle PDF brochures. Files are stored in Supabase Storage, extracted page-by-page with PyMuPDF, and indexed in pgvector.
        </p>
      </div>

      {error && (
        <div className="p-3.5 rounded-xl bg-red-500/15 border border-red-500/30 text-red-200 text-sm flex items-start gap-2.5">
          <AlertCircle className="w-5 h-5 shrink-0 mt-0.5" />
          <span>{error}</span>
        </div>
      )}

      {successMsg && (
        <div className="p-3.5 rounded-xl bg-emerald-500/15 border border-emerald-500/30 text-emerald-200 text-sm flex items-start gap-2.5">
          <CheckCircle2 className="w-5 h-5 shrink-0 mt-0.5" />
          <span>{successMsg}</span>
        </div>
      )}

      {/* Upload Form Card */}
      <form
        onSubmit={handleUpload}
        className="bg-navy-900 border border-navy-700/80 rounded-2xl p-6 space-y-5"
      >
        <div className="grid grid-cols-1 lg:grid-cols-3 gap-5">
          {/* File Dropzone */}
          <div className="lg:col-span-2">
            <label className="block text-xs font-medium text-slate-300 mb-2">
              Hyundai Brochure PDF (Max 50 MB)
            </label>
            <div
              onDragOver={(e) => e.preventDefault()}
              onDrop={(e) => {
                e.preventDefault();
                handleFilePick(e.dataTransfer.files?.[0]);
              }}
              onClick={() => fileInputRef.current?.click()}
              className="border-2 border-dashed border-navy-600 hover:border-hyundai-red/70 rounded-xl p-6 text-center cursor-pointer bg-navy-950/60 transition-colors"
            >
              <input
                ref={fileInputRef}
                type="file"
                accept=".pdf,application/pdf"
                className="hidden"
                onChange={(e) => handleFilePick(e.target.files?.[0])}
              />
              <UploadCloud className="w-8 h-8 text-hyundai-red mx-auto mb-2" />
              {selectedFile ? (
                <div>
                  <p className="text-sm font-semibold text-white">{selectedFile.name}</p>
                  <p className="text-xs text-slate-400 mt-0.5">
                    {formatFileSize(selectedFile.size)} — Click or drop to replace
                  </p>
                </div>
              ) : (
                <div>
                  <p className="text-sm font-medium text-slate-200">
                    Drag & drop PDF brochure here, or click to browse
                  </p>
                  <p className="text-xs text-slate-500 mt-1">
                    Supports official Hyundai Alcazar, Creta, i20, Aura, Venue, and other PDFs
                  </p>
                </div>
              )}
            </div>
          </div>

          {/* Model Selection & Submit */}
          <div className="flex flex-col justify-between gap-4">
            <div className="space-y-3">
              <div>
                <label className="block text-xs font-medium text-slate-300 mb-1.5">
                  Vehicle Model
                </label>
                <select
                  value={vehicleModel}
                  onChange={(e) => setVehicleModel(e.target.value)}
                  className="w-full px-3.5 py-2.5 rounded-xl bg-navy-950 border border-navy-700 text-sm text-white focus:outline-none focus:border-hyundai-red"
                >
                  {PRESET_MODELS.map((m) => (
                    <option key={m} value={m}>
                      {m}
                    </option>
                  ))}
                  <option value="__custom__">Other Hyundai Model (Custom)...</option>
                </select>
              </div>

              {vehicleModel === '__custom__' && (
                <div>
                  <label className="block text-xs font-medium text-slate-300 mb-1.5">
                    Custom Vehicle Model Name
                  </label>
                  <input
                    type="text"
                    value={customModel}
                    onChange={(e) => setCustomModel(e.target.value)}
                    placeholder="e.g., Hyundai Grand i10 Nios"
                    className="w-full px-3.5 py-2.5 rounded-xl bg-navy-950 border border-navy-700 text-sm text-white placeholder-slate-500 focus:outline-none focus:border-hyundai-red"
                  />
                </div>
              )}
            </div>

            <button
              type="submit"
              disabled={uploading || !selectedFile}
              className="w-full py-2.5 px-4 rounded-xl bg-hyundai-red hover:bg-hyundai-redHover disabled:opacity-50 text-white text-sm font-semibold flex items-center justify-center gap-2 transition-colors"
            >
              {uploading ? (
                <>
                  <Loader2 className="w-4 h-4 animate-spin" />
                  {uploadProgress < 100
                    ? `Uploading ${uploadProgress}%...`
                    : 'Extracting & Indexing Vectors...'}
                </>
              ) : (
                <>
                  <UploadCloud className="w-4 h-4" />
                  Upload & Process Brochure
                </>
              )}
            </button>
          </div>
        </div>
      </form>

      {/* Search & Filters */}
      <div className="bg-navy-900 border border-navy-700/80 rounded-2xl p-4 flex flex-col md:flex-row gap-3 items-stretch md:items-center justify-between">
        <form onSubmit={handleSearchSubmit} className="flex-1 flex gap-2">
          <div className="relative flex-1">
            <Search className="w-4 h-4 text-slate-400 absolute left-3.5 top-1/2 -translate-y-1/2" />
            <input
              type="text"
              value={searchTerm}
              onChange={(e) => setSearchTerm(e.target.value)}
              placeholder="Search by filename or vehicle model..."
              className="w-full pl-10 pr-4 py-2 rounded-xl bg-navy-950 border border-navy-700 text-sm text-white placeholder-slate-500 focus:outline-none focus:border-hyundai-red"
            />
          </div>
          <button
            type="submit"
            className="px-4 py-2 rounded-xl bg-navy-800 hover:bg-navy-700 text-sm font-medium text-white border border-navy-600"
          >
            Search
          </button>
        </form>

        <div className="flex flex-wrap gap-2">
          <select
            value={modelFilter}
            onChange={(e) => setModelFilter(e.target.value)}
            className="px-3 py-2 rounded-xl bg-navy-950 border border-navy-700 text-xs text-slate-200 focus:outline-none focus:border-hyundai-red"
          >
            <option value="">All Models</option>
            {distinctModels.map((m) => (
              <option key={m} value={m}>
                {m}
              </option>
            ))}
          </select>

          <select
            value={statusFilter}
            onChange={(e) => setStatusFilter(e.target.value)}
            className="px-3 py-2 rounded-xl bg-navy-950 border border-navy-700 text-xs text-slate-200 focus:outline-none focus:border-hyundai-red"
          >
            <option value="">All Statuses</option>
            <option value="completed">Processed</option>
            <option value="processing">Processing</option>
            <option value="failed">Failed</option>
          </select>
        </div>
      </div>

      {/* Documents Table */}
      <div className="bg-navy-900 border border-navy-700/80 rounded-2xl overflow-hidden">
        {loading ? (
          <div className="py-12 flex flex-col items-center gap-2 text-slate-400">
            <Loader2 className="w-6 h-6 animate-spin text-hyundai-red" />
            <span className="text-sm">Loading uploaded brochures...</span>
          </div>
        ) : documents.length === 0 ? (
          <div className="py-12 text-center text-slate-400 px-4">
            <FileText className="w-10 h-10 mx-auto mb-2 text-slate-600" />
            <p className="text-sm font-medium text-slate-300">No brochures found</p>
            <p className="text-xs mt-1">
              Upload your Hyundai PDF brochures above to power RAG search and comparisons.
            </p>
          </div>
        ) : (
          <div className="overflow-x-auto">
            <table className="w-full text-left border-collapse">
              <thead>
                <tr className="border-b border-navy-700/80 bg-navy-950/60 text-[11px] uppercase tracking-wider text-slate-400">
                  <th className="py-3.5 px-4 font-semibold">Document Name</th>
                  <th className="py-3.5 px-4 font-semibold">Vehicle Model</th>
                  <th className="py-3.5 px-4 font-semibold">Status</th>
                  <th className="py-3.5 px-4 font-semibold">Pages / Chunks</th>
                  <th className="py-3.5 px-4 font-semibold">Size</th>
                  <th className="py-3.5 px-4 font-semibold">Upload Date</th>
                  <th className="py-3.5 px-4 font-semibold text-right">Actions</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-navy-800/80 text-sm">
                {documents.map((doc) => (
                  <tr key={doc.id} className="hover:bg-navy-800/40 transition-colors">
                    <td className="py-3.5 px-4">
                      <div className="flex items-center gap-2.5">
                        <FileText className="w-4 h-4 text-hyundai-red shrink-0" />
                        <div className="min-w-0">
                          <p className="font-medium text-white truncate max-w-[240px]">
                            {doc.original_filename}
                          </p>
                          {doc.error_message && (
                            <p className="text-xs text-red-400 truncate max-w-[240px]">
                              {doc.error_message}
                            </p>
                          )}
                        </div>
                      </div>
                    </td>
                    <td className="py-3.5 px-4 text-slate-200 font-medium">{doc.vehicle_model}</td>
                    <td className="py-3.5 px-4">
                      <StatusBadge status={doc.processing_status} />
                    </td>
                    <td className="py-3.5 px-4 text-slate-300 text-xs">
                      {doc.page_count} pages · {doc.chunk_count} chunks
                    </td>
                    <td className="py-3.5 px-4 text-slate-400 text-xs">
                      {formatFileSize(doc.file_size)}
                    </td>
                    <td className="py-3.5 px-4 text-slate-400 text-xs">
                      {new Date(doc.upload_timestamp).toLocaleString()}
                    </td>
                    <td className="py-3.5 px-4">
                      <div className="flex items-center justify-end gap-1.5">
                        <button
                          type="button"
                          onClick={() => handleViewDetail(doc.id)}
                          title="View Details"
                          className="p-2 rounded-lg bg-navy-800 hover:bg-navy-700 text-slate-300 hover:text-white transition-colors"
                        >
                          <Eye className="w-4 h-4" />
                        </button>
                        {doc.processing_status === 'failed' && (
                          <button
                            type="button"
                            disabled={busyId === doc.id}
                            onClick={() => handleRetry(doc.id)}
                            title="Retry Processing"
                            className="p-2 rounded-lg bg-amber-500/15 hover:bg-amber-500/25 text-amber-300 transition-colors"
                          >
                            <RefreshCw
                              className={`w-4 h-4 ${busyId === doc.id ? 'animate-spin' : ''}`}
                            />
                          </button>
                        )}
                        <button
                          type="button"
                          disabled={busyId === doc.id}
                          onClick={() => handleDelete(doc)}
                          title="Delete Document"
                          className="p-2 rounded-lg bg-red-500/15 hover:bg-red-500/25 text-red-300 transition-colors"
                        >
                          <Trash2 className="w-4 h-4" />
                        </button>
                      </div>
                    </td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        )}
      </div>

      {/* Document Details Modal */}
      {detailModal && (
        <div className="fixed inset-0 z-50 bg-black/75 backdrop-blur-sm flex items-center justify-center p-4">
          <div className="bg-navy-900 border border-navy-700 rounded-2xl max-w-3xl w-full max-h-[85vh] flex flex-col overflow-hidden shadow-2xl">
            <div className="px-6 py-4 border-b border-navy-700 flex items-center justify-between">
              <h2 className="text-base font-bold text-white">Document Inspection</h2>
              <button
                type="button"
                onClick={() => setDetailModal(null)}
                className="p-1.5 rounded-lg text-slate-400 hover:text-white hover:bg-navy-800"
              >
                <X className="w-5 h-5" />
              </button>
            </div>
            <div className="p-6 overflow-y-auto space-y-5">
              {detailLoading || !detailModal.document ? (
                <div className="py-10 flex justify-center">
                  <Loader2 className="w-6 h-6 animate-spin text-hyundai-red" />
                </div>
              ) : (
                <>
                  <div className="grid grid-cols-2 sm:grid-cols-3 gap-4 bg-navy-950/70 p-4 rounded-xl border border-navy-800 text-xs">
                    <div>
                      <p className="text-slate-400">Filename</p>
                      <p className="text-white font-semibold mt-0.5 break-all">
                        {detailModal.document.original_filename}
                      </p>
                    </div>
                    <div>
                      <p className="text-slate-400">Vehicle Model</p>
                      <p className="text-white font-semibold mt-0.5">
                        {detailModal.document.vehicle_model}
                      </p>
                    </div>
                    <div>
                      <p className="text-slate-400">Status</p>
                      <div className="mt-1">
                        <StatusBadge status={detailModal.document.processing_status} />
                      </div>
                    </div>
                    <div>
                      <p className="text-slate-400">Pages / Chunks</p>
                      <p className="text-white font-medium mt-0.5">
                        {detailModal.document.page_count} / {detailModal.document.chunk_count}
                      </p>
                    </div>
                    <div>
                      <p className="text-slate-400">File Size</p>
                      <p className="text-white font-medium mt-0.5">
                        {formatFileSize(detailModal.document.file_size)}
                      </p>
                    </div>
                    <div>
                      <p className="text-slate-400">Storage Path</p>
                      <p className="text-slate-300 font-mono text-[11px] mt-0.5 truncate">
                        {detailModal.document.storage_path}
                      </p>
                    </div>
                  </div>

                  <div>
                    <h3 className="text-xs font-semibold uppercase tracking-wider text-slate-400 mb-3">
                      Indexed Text Chunks Preview ({detailModal.chunks_preview.length} shown)
                    </h3>
                    {detailModal.chunks_preview.length === 0 ? (
                      <p className="text-sm text-slate-400">No indexed chunks available.</p>
                    ) : (
                      <div className="space-y-3">
                        {detailModal.chunks_preview.map((chunk) => (
                          <div
                            key={chunk.id}
                            className="p-3.5 rounded-xl bg-navy-950 border border-navy-800 text-xs"
                          >
                            <div className="flex items-center justify-between text-slate-400 mb-1.5">
                              <span className="font-semibold text-blue-300">
                                Page {chunk.page_number} · Chunk #{chunk.chunk_number}
                              </span>
                              <span>{chunk.vehicle_model}</span>
                            </div>
                            <p className="text-slate-200 whitespace-pre-wrap leading-relaxed">
                              {chunk.content}
                            </p>
                          </div>
                        ))}
                      </div>
                    )}
                  </div>
                </>
              )}
            </div>
          </div>
        </div>
      )}
    </div>
  );
}
