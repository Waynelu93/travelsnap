import { useState, useEffect } from 'react'
import { photoSetsAPI, uploadAPI } from '../services/api'

interface Upload {
  id: number
  filename: string
  original_filename: string
  url: string
}

interface PhotoSetImage {
  id: number
  filename: string
  original_filename: string
  url: string
  order: number
}

interface PhotoSet {
  id: number
  name: string
  description: string | null
  images: PhotoSetImage[]
  image_count: number
  created_at: string
  updated_at: string
}

export default function PhotoSets() {
  const [photoSets, setPhotoSets] = useState<PhotoSet[]>([])
  const [uploads, setUploads] = useState<Upload[]>([])
  const [showModal, setShowModal] = useState(false)
  const [editingSet, setEditingSet] = useState<PhotoSet | null>(null)
  const [formName, setFormName] = useState('')
  const [formDescription, setFormDescription] = useState('')
  const [selectedUploadIds, setSelectedUploadIds] = useState<number[]>([])
  const [loading, setLoading] = useState(false)

  useEffect(() => {
    loadData()
  }, [])

  const loadData = async () => {
    try {
      const [photoSetsData, uploadsData] = await Promise.all([
        photoSetsAPI.getPhotoSets(),
        uploadAPI.getUploads(),
      ])
      setPhotoSets(photoSetsData)
      setUploads(uploadsData)
    } catch (error) {
      console.error('Failed to load data:', error)
      alert('加载数据失败')
    }
  }

  const openCreateModal = () => {
    setEditingSet(null)
    setFormName('')
    setFormDescription('')
    setSelectedUploadIds([])
    setShowModal(true)
  }

  const openEditModal = (photoSet: PhotoSet) => {
    setEditingSet(photoSet)
    setFormName(photoSet.name)
    setFormDescription(photoSet.description || '')
    setSelectedUploadIds(photoSet.images.map(img => img.id))
    setShowModal(true)
  }

  const closeModal = () => {
    setShowModal(false)
    setEditingSet(null)
    setFormName('')
    setFormDescription('')
    setSelectedUploadIds([])
  }

  const toggleUploadSelection = (uploadId: number) => {
    setSelectedUploadIds(prev => {
      if (prev.includes(uploadId)) {
        return prev.filter(id => id !== uploadId)
      } else {
        if (prev.length >= 5) {
          alert('最多只能选择5张照片')
          return prev
        }
        return [...prev, uploadId]
      }
    })
  }

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault()

    if (!formName.trim()) {
      alert('请输入相册名称')
      return
    }

    if (selectedUploadIds.length < 2 || selectedUploadIds.length > 5) {
      alert('请选择2-5张照片')
      return
    }

    setLoading(true)
    try {
      if (editingSet) {
        await photoSetsAPI.updatePhotoSet(editingSet.id, {
          name: formName,
          description: formDescription || null,
          upload_ids: selectedUploadIds,
        })
        alert('相册更新成功！')
      } else {
        await photoSetsAPI.createPhotoSet(formName, formDescription || null, selectedUploadIds)
        alert('相册创建成功！')
      }
      closeModal()
      loadData()
    } catch (error) {
      console.error('Failed to save photo set:', error)
      alert('保存失败，请重试')
    } finally {
      setLoading(false)
    }
  }

  const handleDelete = async (photoSetId: number) => {
    if (!confirm('确定要删除这个相册吗？')) return

    try {
      await photoSetsAPI.deletePhotoSet(photoSetId)
      alert('删除成功！')
      loadData()
    } catch (error) {
      console.error('Failed to delete photo set:', error)
      alert('删除失败，请重试')
    }
  }

  return (
    <div className="px-4 py-6">
      <div className="flex justify-between items-center mb-6">
        <h1 className="text-3xl font-bold text-gray-900">照片相册</h1>
        <button
          onClick={openCreateModal}
          className="px-4 py-2 bg-primary-600 text-white rounded-md hover:bg-primary-700"
        >
          创建新相册
        </button>
      </div>

      {photoSets.length === 0 ? (
        <div className="bg-white rounded-lg shadow p-8 text-center text-gray-500">
          <p>还没有创建相册</p>
          <p className="text-sm mt-2">创建相册可以将2-5张自拍照片组合，生成更准确的AI照片</p>
        </div>
      ) : (
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
          {photoSets.map((photoSet) => (
            <div key={photoSet.id} className="bg-white rounded-lg shadow overflow-hidden">
              {/* Photo Grid */}
              <div className="grid grid-cols-2 gap-1 p-2 bg-gray-50">
                {photoSet.images.slice(0, 4).map((image, idx) => (
                  <img
                    key={idx}
                    src={image.url}
                    alt={image.original_filename}
                    className="w-full h-32 object-cover rounded"
                  />
                ))}
                {photoSet.images.length === 5 && (
                  <div className="col-span-2">
                    <img
                      src={photoSet.images[4].url}
                      alt={photoSet.images[4].original_filename}
                      className="w-full h-32 object-cover rounded"
                    />
                  </div>
                )}
              </div>

              {/* Details */}
              <div className="p-4">
                <h3 className="text-lg font-semibold text-gray-900">{photoSet.name}</h3>
                {photoSet.description && (
                  <p className="text-sm text-gray-600 mt-1">{photoSet.description}</p>
                )}
                <p className="text-xs text-gray-500 mt-2">
                  {photoSet.image_count} 张照片
                </p>
                <div className="mt-4 flex gap-2">
                  <button
                    onClick={() => openEditModal(photoSet)}
                    className="flex-1 px-3 py-2 text-sm bg-blue-600 text-white rounded hover:bg-blue-700"
                  >
                    编辑
                  </button>
                  <button
                    onClick={() => handleDelete(photoSet.id)}
                    className="flex-1 px-3 py-2 text-sm bg-red-600 text-white rounded hover:bg-red-700"
                  >
                    删除
                  </button>
                </div>
              </div>
            </div>
          ))}
        </div>
      )}

      {/* Modal */}
      {showModal && (
        <div className="fixed inset-0 bg-black bg-opacity-50 flex items-center justify-center z-50 p-4" onClick={(e) => {
          if (e.target === e.currentTarget) closeModal()
        }}>
          <div className="bg-white rounded-lg shadow-xl max-w-4xl w-full max-h-[90vh] overflow-y-auto">
            <div className="p-6">
              <h2 className="text-2xl font-bold mb-4">
                {editingSet ? '编辑相册' : '创建新相册'}
              </h2>

              <form onSubmit={handleSubmit}>
                {/* Name Input */}
                <div className="mb-4">
                  <label className="block text-sm font-medium text-gray-700 mb-2">
                    相册名称 <span className="text-red-500">*</span>
                  </label>
                  <input
                    type="text"
                    value={formName}
                    onChange={(e) => setFormName(e.target.value)}
                    className="w-full px-3 py-2 border border-gray-300 rounded-md focus:outline-none focus:ring-2 focus:ring-primary-500"
                    placeholder="例如：我的自拍照"
                    maxLength={100}
                    required
                  />
                </div>

                {/* Description Input */}
                <div className="mb-4">
                  <label className="block text-sm font-medium text-gray-700 mb-2">
                    描述（可选）
                  </label>
                  <textarea
                    value={formDescription}
                    onChange={(e) => setFormDescription(e.target.value)}
                    className="w-full px-3 py-2 border border-gray-300 rounded-md focus:outline-none focus:ring-2 focus:ring-primary-500"
                    rows={2}
                    placeholder="简单描述这个相册"
                  />
                </div>

                {/* Photo Selection */}
                <div className="mb-6">
                  <label className="block text-sm font-medium text-gray-700 mb-2">
                    选择照片 <span className="text-red-500">*</span>
                    <span className="ml-2 text-xs text-gray-500">
                      （已选择 {selectedUploadIds.length}/5，需要2-5张）
                    </span>
                  </label>
                  
                  {uploads.length === 0 ? (
                    <div className="text-center py-8 bg-gray-50 rounded-lg">
                      <p className="text-gray-500">还没有上传的照片</p>
                    </div>
                  ) : (
                    <div className="grid grid-cols-3 md:grid-cols-4 gap-3">
                      {uploads.map((upload) => (
                        <div
                          key={upload.id}
                          onClick={() => toggleUploadSelection(upload.id)}
                          className={`relative cursor-pointer rounded-lg overflow-hidden border-2 ${
                            selectedUploadIds.includes(upload.id)
                              ? 'border-primary-500 ring-2 ring-primary-200'
                              : 'border-gray-200 hover:border-gray-300'
                          }`}
                        >
                          <img
                            src={upload.url}
                            alt={upload.original_filename}
                            className="w-full h-24 object-cover"
                          />
                          {selectedUploadIds.includes(upload.id) && (
                            <div className="absolute inset-0 bg-primary-600 bg-opacity-20 flex items-center justify-center">
                              <div className="bg-primary-600 text-white rounded-full w-8 h-8 flex items-center justify-center">
                                ✓
                              </div>
                            </div>
                          )}
                        </div>
                      ))}
                    </div>
                  )}
                </div>

                {/* Buttons */}
                <div className="flex gap-3">
                  <button
                    type="button"
                    onClick={closeModal}
                    className="flex-1 px-4 py-2 border border-gray-300 text-gray-700 rounded-md hover:bg-gray-50"
                    disabled={loading}
                  >
                    取消
                  </button>
                  <button
                    type="submit"
                    className="flex-1 px-4 py-2 bg-primary-600 text-white rounded-md hover:bg-primary-700 disabled:opacity-50"
                    disabled={loading || selectedUploadIds.length < 2 || selectedUploadIds.length > 5}
                  >
                    {loading ? '保存中...' : (editingSet ? '保存修改' : '创建相册')}
                  </button>
                </div>
              </form>
            </div>
          </div>
        </div>
      )}
    </div>
  )
}

