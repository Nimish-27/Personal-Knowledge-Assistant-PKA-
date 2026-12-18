'use client'

import { useState, useRef } from 'react'
import { motion, AnimatePresence } from 'framer-motion'
import { 
  Upload, 
  X, 
  FileText, 
  File, 
  Image as ImageIcon,
  CheckCircle2,
  AlertCircle,
  Loader2
} from 'lucide-react'

interface FileType {
  id: string
  name: string
  extensions: string[]
  icon: string
  iconType?: 'emoji' | 'image'
}

interface UploadModalProps {
  isOpen: boolean
  onClose: () => void
  onUploadSuccess: () => void
}

interface UploadResult {
  chunks: number
  total_chars: number
  extraction_method: string | null
}

export default function UploadModal({ isOpen, onClose, onUploadSuccess }: UploadModalProps) {
  const [selectedType, setSelectedType] = useState<string>('')
  const [selectedFile, setSelectedFile] = useState<File | null>(null)
  const [uploading, setUploading] = useState(false)
  const [uploadStatus, setUploadStatus] = useState<'idle' | 'success' | 'error'>('idle')
  const [errorMessage, setErrorMessage] = useState('')
  const [uploadResult, setUploadResult] = useState<UploadResult | null>(null)
  const fileInputRef = useRef<HTMLInputElement>(null)

  const fileTypes: FileType[] = [
    {
      id: 'pdf',
      name: 'PDF',
      extensions: ['.pdf'],
      icon: '/icons/pdf-icon.svg',
      iconType: 'image'
    },
    {
      id: 'docx',
      name: 'DOCX',
      extensions: ['.docx', '.doc'],
      icon: '/icons/word-icon.svg',
      iconType: 'image'
    },
    {
      id: 'txt',
      name: 'TXT',
      extensions: ['.txt'],
      icon: '/icons/txt-icon.svg',
      iconType: 'image'
    },
    {
      id: 'md',
      name: 'Markdown',
      extensions: ['.md', '.markdown'],
      icon: '/icons/markdown-icon.svg',
      iconType: 'image'
    },
    {
      id: 'image',
      name: 'Image',
      extensions: ['.jpg', '.jpeg', '.png', '.bmp', '.tiff', '.gif'],
      icon: '/icons/image-icon.svg',
      iconType: 'image'
    }
  ]

  const handleTypeSelect = (typeId: string) => {
    setSelectedType(typeId)
    setSelectedFile(null)
    setUploadStatus('idle')
    setErrorMessage('')
  }

  const handleFileChange = (e: React.ChangeEvent<HTMLInputElement>) => {
    const file = e.target.files?.[0]
    if (!file) return

    // Validate file extension
    const fileExt = '.' + file.name.split('.').pop()?.toLowerCase()
    const selectedTypeObj = fileTypes.find(t => t.id === selectedType)
    
    if (selectedTypeObj && !selectedTypeObj.extensions.includes(fileExt)) {
      setErrorMessage(
        `Invalid file type. Expected: ${selectedTypeObj.extensions.join(', ')}`
      )
      setUploadStatus('error')
      return
    }

    setSelectedFile(file)
    setUploadStatus('idle')
    setErrorMessage('')
  }

  const handleUpload = async () => {
    if (!selectedFile || !selectedType) return

    setUploading(true)
    setUploadStatus('idle')
    setErrorMessage('')

    try {
      const formData = new FormData()
      formData.append('file', selectedFile)
      formData.append('file_type', selectedType)

      const response = await fetch('/api/upload', {
        method: 'POST',
        body: formData
      })

      if (!response.ok) {
        const error = await response.json()
        throw new Error(error.detail || 'Upload failed')
      }

      const result = await response.json()
      setUploadResult(result)
      setUploadStatus('success')
      onUploadSuccess()

    } catch (error) {
      console.error('Upload error:', error)
      setErrorMessage(error instanceof Error ? error.message : 'Upload failed')
      setUploadStatus('error')
    } finally {
      setUploading(false)
    }
  }

  const handleClose = () => {
    setSelectedType('')
    setSelectedFile(null)
    setUploadStatus('idle')
    setErrorMessage('')
    setUploadResult(null)
    onClose()
  }

  const getFileIcon = () => {
    const type = fileTypes.find(t => t.id === selectedType)
    if (!type) return <span className="text-3xl">📄</span>
    
    if (type.iconType === 'image') {
      return <img src={type.icon} alt={type.name} className="w-8 h-8" />
    }
    return <span className="text-3xl">{type.icon}</span>
  }

  if (!isOpen) return null

  return (
    <AnimatePresence>
      <motion.div
        initial={{ opacity: 0 }}
        animate={{ opacity: 1 }}
        exit={{ opacity: 0 }}
        className="fixed inset-0 bg-black/60 backdrop-blur-sm z-50 flex items-center justify-center p-4"
        onClick={handleClose}
      >
        <motion.div
          initial={{ scale: 0.9, opacity: 0 }}
          animate={{ scale: 1, opacity: 1 }}
          exit={{ scale: 0.9, opacity: 0 }}
          onClick={(e) => e.stopPropagation()}
          className="bg-gradient-to-br from-slate-900 to-slate-800 rounded-2xl shadow-2xl border border-slate-700 max-w-2xl w-full max-h-[90vh] overflow-y-auto"
        >
          {/* Header */}
          <div className="flex items-center justify-between p-6 border-b border-slate-700">
            <div className="flex items-center gap-3">
              <div className="w-10 h-10 rounded-lg bg-gradient-to-br from-blue-500 to-purple-600 flex items-center justify-center">
                <Upload className="w-5 h-5 text-white" />
              </div>
              <div>
                <h2 className="text-xl font-bold text-white">Add Knowledge</h2>
                <p className="text-sm text-slate-400">Upload documents to your knowledge base</p>
              </div>
            </div>
            <button
              onClick={handleClose}
              className="text-slate-400 hover:text-white transition-colors"
            >
              <X className="w-6 h-6" />
            </button>
          </div>

          {/* Content */}
          <div className="p-6 space-y-6">
            {/* Step 1: File Type Selection */}
            <div>
              <label className="block text-sm font-medium text-slate-300 mb-3">
                1. Select File Type
              </label>
              <div className="grid grid-cols-5 gap-3">
                {fileTypes.map((type) => (
                  <button
                    key={type.id}
                    onClick={() => handleTypeSelect(type.id)}
                    className={`
                      p-4 rounded-xl border-2 transition-all
                      ${selectedType === type.id
                        ? 'border-blue-500 bg-blue-500/10'
                        : 'border-slate-600 hover:border-slate-500 bg-slate-800/50'
                      }
                    `}
                  >
                    <div className="text-3xl mb-2 flex items-center justify-center h-12">
                      {type.iconType === 'image' ? (
                        <img src={type.icon} alt={type.name} className="w-10 h-10" />
                      ) : (
                        type.icon
                      )}
                    </div>
                    <div className="text-xs font-medium text-slate-300">{type.name}</div>
                  </button>
                ))}
              </div>
              {selectedType && (
                <p className="mt-2 text-xs text-slate-400">
                  Allowed: {fileTypes.find(t => t.id === selectedType)?.extensions.join(', ')}
                </p>
              )}
            </div>

            {/* Step 2: File Selection */}
            {selectedType && (
              <motion.div
                initial={{ opacity: 0, y: 10 }}
                animate={{ opacity: 1, y: 0 }}
              >
                <label className="block text-sm font-medium text-slate-300 mb-3">
                  2. Choose File
                </label>
                <div
                  onClick={() => fileInputRef.current?.click()}
                  className="border-2 border-dashed border-slate-600 rounded-xl p-8 text-center cursor-pointer hover:border-blue-500 transition-colors"
                >
                  <input
                    ref={fileInputRef}
                    type="file"
                    onChange={handleFileChange}
                    accept={fileTypes.find(t => t.id === selectedType)?.extensions.join(',')}
                    className="hidden"
                  />
                  {selectedFile ? (
                    <div className="flex items-center justify-center gap-3">
                      <div className="text-4xl">{getFileIcon()}</div>
                      <div className="text-left">
                        <div className="text-white font-medium">{selectedFile.name}</div>
                        <div className="text-sm text-slate-400">
                          {(selectedFile.size / 1024).toFixed(2)} KB
                        </div>
                      </div>
                    </div>
                  ) : (
                    <>
                      <Upload className="w-12 h-12 text-slate-400 mx-auto mb-3" />
                      <p className="text-slate-300 mb-1">Click to select file</p>
                      <p className="text-xs text-slate-500">
                        or drag and drop
                      </p>
                    </>
                  )}
                </div>
              </motion.div>
            )}

            {/* Upload Status */}
            {uploadStatus === 'success' && (
              <motion.div
                initial={{ opacity: 0, y: 10 }}
                animate={{ opacity: 1, y: 0 }}
                className="bg-green-500/10 border border-green-500/50 rounded-lg p-4"
              >
                <div className="flex items-start gap-3">
                  <CheckCircle2 className="w-5 h-5 text-green-500 flex-shrink-0 mt-0.5" />
                  <div className="flex-1">
                    <div className="text-green-400 font-medium mb-1">
                      Processing Complete!
                    </div>
                    {uploadResult && (
                      <div className="text-sm text-green-300/80 space-y-1">
                        <div>• Created {uploadResult.chunks} chunks</div>
                        <div>• {uploadResult.total_chars} characters processed</div>
                        {uploadResult.extraction_method && <div>• Method: {uploadResult.extraction_method}</div>}
                      </div>
                    )}
                  </div>
                </div>
              </motion.div>
            )}

            {uploadStatus === 'error' && (
              <motion.div
                initial={{ opacity: 0, y: 10 }}
                animate={{ opacity: 1, y: 0 }}
                className="bg-red-500/10 border border-red-500/50 rounded-lg p-4"
              >
                <div className="flex items-start gap-3">
                  <AlertCircle className="w-5 h-5 text-red-500 flex-shrink-0 mt-0.5" />
                  <div className="flex-1">
                    <div className="text-red-400 font-medium mb-1">Upload Failed</div>
                    <div className="text-sm text-red-300/80">{errorMessage}</div>
                  </div>
                </div>
              </motion.div>
            )}
          </div>

          {/* Footer */}
          <div className="flex items-center justify-end gap-3 p-6 border-t border-slate-700">
            <button
              onClick={handleClose}
              disabled={uploading}
              className="px-4 py-2 rounded-lg text-slate-300 hover:bg-slate-700 transition-colors disabled:opacity-50"
            >
              {uploadStatus === 'success' ? 'Done' : 'Cancel'}
            </button>
            <button
              onClick={handleUpload}
              disabled={!selectedFile || uploading || uploadStatus === 'success'}
              className="px-6 py-2 rounded-lg bg-gradient-to-r from-blue-600 to-purple-600 text-white font-medium hover:from-blue-700 hover:to-purple-700 transition-all disabled:opacity-50 disabled:cursor-not-allowed flex items-center gap-2"
            >
              {uploading ? (
                <>
                  <Loader2 className="w-4 h-4 animate-spin" />
                  Uploading...
                </>
              ) : (
                <>
                  <Upload className="w-4 h-4" />
                  Upload
                </>
              )}
            </button>
          </div>
        </motion.div>
      </motion.div>
    </AnimatePresence>
  )
}
