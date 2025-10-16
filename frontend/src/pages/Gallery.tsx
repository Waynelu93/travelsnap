import { useState, useEffect } from 'react'
import { galleryAPI } from '../services/api'

interface GeneratedImage {
  id: number
  url: string
  place_id: number
  place_name: string
  place_address: string
  place_city: string | null
  source_photo_url: string
  created_at: string
}

interface PlaceGroup {
  place_id: number
  place_name: string
  place_address: string
  place_city: string | null
  images: GeneratedImage[]
}

interface GalleryResponse {
  grouped: boolean
  images?: GeneratedImage[]
  places?: PlaceGroup[]
}

export default function Gallery() {
  const [images, setImages] = useState<GeneratedImage[]>([])
  const [groupedPlaces, setGroupedPlaces] = useState<PlaceGroup[]>([])
  const [selectedImage, setSelectedImage] = useState<GeneratedImage | null>(null)
  const [loading, setLoading] = useState(true)
  const [groupByPlace, setGroupByPlace] = useState(false)

  useEffect(() => {
    loadGallery()
  }, [groupByPlace])

  const loadGallery = async () => {
    setLoading(true)
    try {
      const data: GalleryResponse = await galleryAPI.getGallery(groupByPlace)
      if (data.grouped && data.places) {
        setGroupedPlaces(data.places)
        setImages([])
      } else if (data.images) {
        setImages(data.images)
        setGroupedPlaces([])
      }
    } catch (error) {
      console.error('Failed to load gallery:', error)
    } finally {
      setLoading(false)
    }
  }

  const handleDelete = async (imageId: number) => {
    if (!confirm('确定要删除这张照片吗？')) return

    try {
      await galleryAPI.deleteImage(imageId)
      loadGallery()
      setSelectedImage(null)
    } catch (error) {
      console.error('Delete failed:', error)
      alert('删除失败，请重试')
    }
  }

  const handleDownload = (url: string, filename: string) => {
    const a = document.createElement('a')
    a.href = url
    a.download = filename
    a.click()
  }

  if (loading) {
    return (
      <div className="flex items-center justify-center h-64">
        <div className="inline-block animate-spin rounded-full h-12 w-12 border-b-2 border-primary-600"></div>
      </div>
    )
  }

  const totalImages = groupByPlace 
    ? groupedPlaces.reduce((sum, place) => sum + place.images.length, 0)
    : images.length

  return (
    <div className="px-4 py-6">
      <div className="flex justify-between items-center mb-6">
        <h1 className="text-3xl font-bold text-gray-900">我的画廊 ({totalImages})</h1>
        <button
          onClick={() => setGroupByPlace(!groupByPlace)}
          className="px-4 py-2 bg-gray-200 text-gray-700 rounded-md hover:bg-gray-300 transition-colors"
        >
          {groupByPlace ? '显示全部' : '按景点分组'}
        </button>
      </div>

      {totalImages === 0 ? (
        <div className="bg-white rounded-lg shadow p-8 text-center text-gray-500">
          <p>还没有生成的照片</p>
          <p className="text-sm mt-2">去生成页面创建您的第一张AI打卡照片吧！</p>
        </div>
      ) : groupByPlace ? (
        <div className="space-y-8">
          {groupedPlaces.map((place) => (
            <div key={place.place_id} className="bg-white rounded-lg shadow p-6">
              <div className="mb-4 border-b pb-3">
                <h2 className="text-2xl font-bold text-primary-600">{place.place_name}</h2>
                <p className="text-gray-600 mt-1">{place.place_address}</p>
                {place.place_city && (
                  <p className="text-sm text-gray-500 mt-1">城市: {place.place_city}</p>
                )}
                <p className="text-sm text-gray-400 mt-2">{place.images.length} 张照片</p>
              </div>
              <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
                {place.images.map((image) => (
                  <div
                    key={image.id}
                    className="rounded-lg overflow-hidden cursor-pointer hover:shadow-lg transition-shadow border"
                    onClick={() => setSelectedImage(image)}
                  >
                    <img
                      src={image.url}
                      alt={image.place_name}
                      className="w-full h-48 object-cover"
                    />
                    <div className="p-3 bg-gray-50">
                      <p className="text-xs text-gray-600">
                        {new Date(image.created_at).toLocaleDateString('zh-CN')}
                      </p>
                    </div>
                  </div>
                ))}
              </div>
            </div>
          ))}
        </div>
      ) : (
        <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
          {images.map((image) => (
            <div
              key={image.id}
              className="bg-white rounded-lg shadow overflow-hidden cursor-pointer hover:shadow-lg transition-shadow"
              onClick={() => setSelectedImage(image)}
            >
              <img
                src={image.url}
                alt={image.place_name}
                className="w-full h-64 object-cover"
              />
              <div className="p-4">
                <h3 className="font-semibold text-lg">{image.place_name}</h3>
                <p className="text-sm text-gray-600 mt-1">{image.place_address}</p>
                {image.place_city && (
                  <p className="text-xs text-gray-500 mt-1">城市: {image.place_city}</p>
                )}
                <p className="text-xs text-gray-400 mt-2">
                  {new Date(image.created_at).toLocaleDateString('zh-CN')}
                </p>
              </div>
            </div>
          ))}
        </div>
      )}

      {/* Image Modal */}
      {selectedImage && (
        <div
          className="fixed inset-0 bg-black bg-opacity-75 flex items-center justify-center z-50 p-4"
          onClick={() => setSelectedImage(null)}
        >
          <div
            className="bg-white rounded-lg max-w-4xl w-full max-h-[90vh] overflow-auto"
            onClick={(e) => e.stopPropagation()}
          >
            <div className="p-6">
              <div className="flex justify-between items-start mb-4">
                <div>
                  <h2 className="text-2xl font-bold">{selectedImage.place_name}</h2>
                  <p className="text-gray-600 mt-1">{selectedImage.place_address}</p>
                </div>
                <button
                  onClick={() => setSelectedImage(null)}
                  className="text-gray-400 hover:text-gray-600"
                >
                  <svg className="w-6 h-6" fill="none" viewBox="0 0 24 24" stroke="currentColor">
                    <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M6 18L18 6M6 6l12 12" />
                  </svg>
                </button>
              </div>

              <img
                src={selectedImage.url}
                alt={selectedImage.place_name}
                className="w-full rounded-lg"
              />

              <div className="mt-4 flex gap-4">
                <button
                  onClick={() => handleDownload(selectedImage.url, `${selectedImage.place_name}.jpg`)}
                  className="flex-1 px-4 py-2 bg-primary-600 text-white rounded-md hover:bg-primary-700"
                >
                  下载照片
                </button>
                <button
                  onClick={() => handleDelete(selectedImage.id)}
                  className="flex-1 px-4 py-2 bg-red-600 text-white rounded-md hover:bg-red-700"
                >
                  删除照片
                </button>
              </div>

              <div className="mt-4 text-sm text-gray-500">
                <p>生成时间: {new Date(selectedImage.created_at).toLocaleString('zh-CN')}</p>
              </div>
            </div>
          </div>
        </div>
      )}
    </div>
  )
}

