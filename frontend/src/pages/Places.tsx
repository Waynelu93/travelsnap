import { useState, useEffect } from 'react'
import { placesAPI } from '../services/api'
import ImportPlacesModal from '../components/ImportPlacesModal'

interface Place {
  id?: number
  place_id: string
  name: string
  address: string
  city: string | null
  latitude: string
  longitude: string
  photo_reference: string | null
}

export default function Places() {
  const [savedPlaces, setSavedPlaces] = useState<Place[]>([])
  const [searchQuery, setSearchQuery] = useState('')
  const [searchResults, setSearchResults] = useState<Place[]>([])
  const [loading, setLoading] = useState(false)
  const [showImportModal, setShowImportModal] = useState(false)
  const [groupByCity, setGroupByCity] = useState(true)
  const [selectedPlaceForUpload, setSelectedPlaceForUpload] = useState<number | null>(null)
  const [uploadingPhoto, setUploadingPhoto] = useState(false)

  useEffect(() => {
    loadSavedPlaces()
  }, [])

  const loadSavedPlaces = async () => {
    try {
      const places = await placesAPI.getSavedLists()
      setSavedPlaces(places)
    } catch (error) {
      console.error('Failed to load saved places:', error)
    }
  }

  const handleSearch = async (e: React.FormEvent) => {
    e.preventDefault()
    if (!searchQuery.trim()) return

    setLoading(true)
    try {
      const results = await placesAPI.searchPlaces(searchQuery)
      setSearchResults(results)
    } catch (error) {
      console.error('Search failed:', error)
      alert('搜索失败，请重试')
    } finally {
      setLoading(false)
    }
  }

  const handleSavePlace = async (place: Place) => {
    try {
      await placesAPI.savePlace(place)
      loadSavedPlaces()
      alert('景点保存成功！')
    } catch (error) {
      console.error('Failed to save place:', error)
      alert('保存失败，请重试')
    }
  }

  const handleDeletePlace = async (placeId: number) => {
    if (!confirm('确定要删除这个景点吗？')) return

    try {
      await placesAPI.deletePlace(placeId)
      loadSavedPlaces()
    } catch (error) {
      console.error('Failed to delete place:', error)
      alert('删除失败，请重试')
    }
  }

  const handleDeleteAllPlaces = async () => {
    if (savedPlaces.length === 0) {
      alert('没有景点需要删除')
      return
    }

    const confirmed = confirm(`确定要删除所有 ${savedPlaces.length} 个景点吗？此操作不可撤销。`)
    if (!confirmed) return

    try {
      const result = await placesAPI.deleteAllPlaces()
      loadSavedPlaces()
      alert(result.message)
    } catch (error) {
      console.error('Failed to delete all places:', error)
      alert('删除失败，请重试')
    }
  }

  const handleImportSuccess = () => {
    loadSavedPlaces()
  }

  const handleUploadPlacePhoto = async (placeId: number, file: File) => {
    setUploadingPhoto(true)
    try {
      await placesAPI.uploadPlacePhoto(placeId, file)
      alert('景点照片上传成功！')
      setSelectedPlaceForUpload(null)
    } catch (error) {
      console.error('Failed to upload place photo:', error)
      alert('上传失败，请重试')
    } finally {
      setUploadingPhoto(false)
    }
  }

  // Group places by city
  const groupedPlaces = savedPlaces.reduce((acc, place) => {
    const city = place.city || '未分类'
    if (!acc[city]) {
      acc[city] = []
    }
    acc[city].push(place)
    return acc
  }, {} as Record<string, Place[]>)

  return (
    <div className="px-4 py-6">
      <div className="flex justify-between items-center mb-6">
        <h1 className="text-3xl font-bold text-gray-900">景点管理</h1>
        <div className="flex gap-3">
          {savedPlaces.length > 0 && (
            <button
              onClick={handleDeleteAllPlaces}
              className="flex items-center gap-2 px-4 py-2 bg-red-600 text-white rounded-md hover:bg-red-700 transition-colors"
            >
              <svg className="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M19 7l-.867 12.142A2 2 0 0116.138 21H7.862a2 2 0 01-1.995-1.858L5 7m5 4v6m4-6v6m1-10V4a1 1 0 00-1-1h-4a1 1 0 00-1 1v3M4 7h16" />
              </svg>
              删除所有景点
            </button>
          )}
          <button
            onClick={() => setShowImportModal(true)}
            className="flex items-center gap-2 px-4 py-2 bg-green-600 text-white rounded-md hover:bg-green-700 transition-colors"
          >
            <svg className="w-5 h-5" fill="none" stroke="currentColor" viewBox="0 0 24 24">
              <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M12 4v16m8-8H4" />
            </svg>
            从 Google Maps 导入
          </button>
        </div>
      </div>

      {/* Search Form */}
      <div className="bg-white rounded-lg shadow p-6 mb-6">
        <form onSubmit={handleSearch} className="flex gap-4">
          <input
            type="text"
            value={searchQuery}
            onChange={(e) => setSearchQuery(e.target.value)}
            placeholder="搜索景点（例如：埃菲尔铁塔）"
            className="flex-1 rounded-md border-gray-300 shadow-sm focus:border-primary-500 focus:ring-primary-500"
          />
          <button
            type="submit"
            disabled={loading}
            className="px-6 py-2 bg-primary-600 text-white rounded-md hover:bg-primary-700 disabled:opacity-50"
          >
            {loading ? '搜索中...' : '搜索'}
          </button>
        </form>
      </div>

      {/* Search Results */}
      {searchResults.length > 0 && (
        <div className="mb-8">
          <h2 className="text-xl font-semibold mb-4">搜索结果</h2>
          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
            {searchResults.map((place) => (
              <div key={place.place_id} className="bg-white rounded-lg shadow p-4">
                <h3 className="font-semibold text-lg mb-2">{place.name}</h3>
                <p className="text-sm text-gray-600 mb-4">{place.address}</p>
                <button
                  onClick={() => handleSavePlace(place)}
                  className="w-full px-4 py-2 bg-green-600 text-white rounded-md hover:bg-green-700"
                >
                  保存景点
                </button>
              </div>
            ))}
          </div>
        </div>
      )}

      {/* Saved Places */}
      <div>
        <div className="flex justify-between items-center mb-4">
          <h2 className="text-xl font-semibold">我的景点 ({savedPlaces.length})</h2>
          <button
            onClick={() => setGroupByCity(!groupByCity)}
            className="px-4 py-2 bg-gray-200 text-gray-700 rounded-md hover:bg-gray-300 transition-colors text-sm"
          >
            {groupByCity ? '显示全部' : '按城市分组'}
          </button>
        </div>
        {savedPlaces.length === 0 ? (
          <div className="bg-white rounded-lg shadow p-8 text-center text-gray-500">
            <p>还没有保存的景点</p>
            <p className="text-sm mt-2">使用上面的搜索框来查找并保存景点</p>
          </div>
        ) : groupByCity ? (
          <div className="space-y-6">
            {Object.entries(groupedPlaces).map(([city, places]) => (
              <div key={city} className="bg-white rounded-lg shadow p-4">
                <h3 className="text-lg font-semibold mb-3 text-primary-600 border-b pb-2">{city} ({places.length})</h3>
                <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
                  {places.map((place) => (
                    <div key={place.id} className="border rounded-lg p-3">
                      <h4 className="font-semibold mb-1">{place.name}</h4>
                      <p className="text-sm text-gray-600 mb-3">{place.address}</p>
                      <div className="flex gap-2">
                        <button
                          onClick={() => setSelectedPlaceForUpload(place.id!)}
                          className="flex-1 px-3 py-1.5 bg-blue-600 text-white rounded text-sm hover:bg-blue-700"
                        >
                          上传照片
                        </button>
                        <button
                          onClick={() => handleDeletePlace(place.id!)}
                          className="flex-1 px-3 py-1.5 bg-red-600 text-white rounded text-sm hover:bg-red-700"
                        >
                          删除
                        </button>
                      </div>
                    </div>
                  ))}
                </div>
              </div>
            ))}
          </div>
        ) : (
          <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-4">
            {savedPlaces.map((place) => (
              <div key={place.id} className="bg-white rounded-lg shadow p-4">
                <h3 className="font-semibold text-lg mb-2">{place.name}</h3>
                <p className="text-sm text-gray-600 mb-1">{place.address}</p>
                {place.city && <p className="text-xs text-gray-500 mb-3">城市: {place.city}</p>}
                <div className="flex gap-2">
                  <button
                    onClick={() => setSelectedPlaceForUpload(place.id!)}
                    className="flex-1 px-4 py-2 bg-blue-600 text-white rounded-md hover:bg-blue-700"
                  >
                    上传照片
                  </button>
                  <button
                    onClick={() => handleDeletePlace(place.id!)}
                    className="flex-1 px-4 py-2 bg-red-600 text-white rounded-md hover:bg-red-700"
                  >
                    删除
                  </button>
                </div>
              </div>
            ))}
          </div>
        )}
      </div>

      {/* Import Modal */}
      <ImportPlacesModal
        isOpen={showImportModal}
        onClose={() => setShowImportModal(false)}
        onSuccess={handleImportSuccess}
      />

      {/* Upload Photo Modal */}
      {selectedPlaceForUpload && (
        <div className="fixed inset-0 bg-black bg-opacity-50 flex items-center justify-center z-50">
          <div className="bg-white rounded-lg p-6 max-w-md w-full mx-4">
            <h3 className="text-xl font-bold mb-4">上传景点照片</h3>
            <p className="text-gray-600 mb-4">
              上传自定义的景点照片，可以在生成照片时作为背景使用。
            </p>
            <input
              type="file"
              accept="image/*"
              onChange={(e) => {
                const file = e.target.files?.[0]
                if (file) {
                  handleUploadPlacePhoto(selectedPlaceForUpload, file)
                }
              }}
              disabled={uploadingPhoto}
              className="w-full mb-4"
            />
            <div className="flex gap-3">
              <button
                onClick={() => setSelectedPlaceForUpload(null)}
                disabled={uploadingPhoto}
                className="flex-1 px-4 py-2 bg-gray-200 text-gray-700 rounded-md hover:bg-gray-300 disabled:opacity-50"
              >
                取消
              </button>
            </div>
          </div>
        </div>
      )}
    </div>
  )
}

