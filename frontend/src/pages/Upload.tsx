import { useState, useEffect } from 'react'
import { uploadAPI } from '../services/api'

interface UploadedImage {
  id: number
  filename: string
  original_filename: string
  url: string
  size: number
  created_at: string
}

export default function Upload() {
  const [uploads, setUploads] = useState<UploadedImage[]>([])
  const [uploading, setUploading] = useState(false)
  const [dragActive, setDragActive] = useState(false)

  useEffect(() => {
    loadUploads()
  }, [])

  const loadUploads = async () => {
    try {
      const data = await uploadAPI.getUploads()
      setUploads(data)
    } catch (error) {
      console.error('Failed to load uploads:', error)
    }
  }

  const handleFileSelect = async (files: FileList | null) => {
    if (!files || files.length === 0) return

    const file = files[0]
    
    // Validate file type
    if (!file.type.startsWith('image/')) {
      alert('请上传图片文件')
      return
    }

    // Validate file size (10MB)
    if (file.size > 10 * 1024 * 1024) {
      alert('文件大小不能超过10MB')
      return
    }

    setUploading(true)
    try {
      await uploadAPI.uploadPhoto(file)
      loadUploads()
      alert('上传成功！')
    } catch (error) {
      console.error('Upload failed:', error)
      alert('上传失败，请重试')
    } finally {
      setUploading(false)
    }
  }

  const handleDelete = async (uploadId: number) => {
    if (!confirm('确定要删除这张照片吗？')) return

    try {
      await uploadAPI.deleteUpload(uploadId)
      loadUploads()
    } catch (error) {
      console.error('Delete failed:', error)
      alert('删除失败，请重试')
    }
  }

  const handleDrag = (e: React.DragEvent) => {
    e.preventDefault()
    e.stopPropagation()
    if (e.type === 'dragenter' || e.type === 'dragover') {
      setDragActive(true)
    } else if (e.type === 'dragleave') {
      setDragActive(false)
    }
  }

  const handleDrop = (e: React.DragEvent) => {
    e.preventDefault()
    e.stopPropagation()
    setDragActive(false)
    handleFileSelect(e.dataTransfer.files)
  }

  return (
    <div className="px-4 py-6">
      <h1 className="text-3xl font-bold text-gray-900 mb-6">上传照片</h1>

      {/* Upload Area */}
      <div
        className={`mb-8 border-2 border-dashed rounded-lg p-12 text-center ${
          dragActive ? 'border-primary-500 bg-primary-50' : 'border-gray-300'
        }`}
        onDragEnter={handleDrag}
        onDragLeave={handleDrag}
        onDragOver={handleDrag}
        onDrop={handleDrop}
      >
        <svg
          className="mx-auto h-12 w-12 text-gray-400"
          stroke="currentColor"
          fill="none"
          viewBox="0 0 48 48"
        >
          <path
            d="M28 8H12a4 4 0 00-4 4v20m32-12v8m0 0v8a4 4 0 01-4 4H12a4 4 0 01-4-4v-4m32-4l-3.172-3.172a4 4 0 00-5.656 0L28 28M8 32l9.172-9.172a4 4 0 015.656 0L28 28m0 0l4 4m4-24h8m-4-4v8m-12 4h.02"
            strokeWidth={2}
            strokeLinecap="round"
            strokeLinejoin="round"
          />
        </svg>
        <p className="mt-4 text-sm text-gray-600">
          拖拽照片到这里，或者
          <label className="mx-1 text-primary-600 hover:text-primary-500 cursor-pointer">
            点击上传
            <input
              type="file"
              className="hidden"
              accept="image/*"
              onChange={(e) => handleFileSelect(e.target.files)}
              disabled={uploading}
            />
          </label>
        </p>
        <p className="mt-1 text-xs text-gray-500">支持 JPG, PNG 格式，最大 10MB</p>
        {uploading && (
          <div className="mt-4">
            <div className="inline-block animate-spin rounded-full h-8 w-8 border-b-2 border-primary-600"></div>
            <p className="mt-2 text-sm text-gray-600">上传中...</p>
          </div>
        )}
      </div>

      {/* Uploaded Images */}
      <div>
        <h2 className="text-xl font-semibold mb-4">我的照片 ({uploads.length})</h2>
        {uploads.length === 0 ? (
          <div className="bg-white rounded-lg shadow p-8 text-center text-gray-500">
            <p>还没有上传的照片</p>
          </div>
        ) : (
          <div className="grid grid-cols-2 md:grid-cols-3 lg:grid-cols-4 gap-4">
            {uploads.map((upload) => (
              <div key={upload.id} className="bg-white rounded-lg shadow overflow-hidden">
                <img
                  src={upload.url}
                  alt={upload.original_filename}
                  className="w-full h-48 object-cover"
                />
                <div className="p-3">
                  <p className="text-sm text-gray-600 truncate">{upload.original_filename}</p>
                  <p className="text-xs text-gray-400 mt-1">
                    {(upload.size / 1024 / 1024).toFixed(2)} MB
                  </p>
                  <button
                    onClick={() => handleDelete(upload.id)}
                    className="mt-2 w-full px-3 py-1 text-sm bg-red-600 text-white rounded hover:bg-red-700"
                  >
                    删除
                  </button>
                </div>
              </div>
            ))}
          </div>
        )}
      </div>
    </div>
  )
}

