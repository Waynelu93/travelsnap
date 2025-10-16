import { useState, useEffect } from 'react'
import { useNavigate } from 'react-router-dom'
import { uploadAPI, placesAPI, generateAPI, photoSetsAPI } from '../services/api'

interface Upload {
  id: number
  filename: string
  original_filename: string
  url: string
}

interface Place {
  id: number
  place_id: string
  name: string
  address: string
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
}

interface PlacePhoto {
  photo_reference: string
  url: string
  is_custom?: boolean
  is_search_result?: boolean
  id?: number
  title?: string
}

type SelectionMode = 'single' | 'set'

interface Keywords {
  weather?: string
  mood?: string
  outfit?: string
}

export default function Generate() {
  const navigate = useNavigate()
  const [uploads, setUploads] = useState<Upload[]>([])
  const [photoSets, setPhotoSets] = useState<PhotoSet[]>([])
  const [places, setPlaces] = useState<Place[]>([])
  const [mode, setMode] = useState<SelectionMode>('single')
  const [selectedUpload, setSelectedUpload] = useState<number | null>(null)
  const [selectedPhotoSet, setSelectedPhotoSet] = useState<number | null>(null)
  const [selectedPlace, setSelectedPlace] = useState<number | null>(null)
  const [placePhotos, setPlacePhotos] = useState<PlacePhoto[]>([])
  const [selectedPlacePhotos, setSelectedPlacePhotos] = useState<PlacePhoto[]>([])
  const [loadingPhotos, setLoadingPhotos] = useState(false)
  const [photosOffset, setPhotosOffset] = useState(0)
  const [hasMorePhotos, setHasMorePhotos] = useState(false)
  const [totalPhotos, setTotalPhotos] = useState(0)
  const [generating, setGenerating] = useState(false)
  const [previewImage, setPreviewImage] = useState<string | null>(null)
  const [keywords, setKeywords] = useState<Keywords>({})
  const [useTwoStep, setUseTwoStep] = useState(true) // New state for generation mode
  
  // Keyword options
  const weatherOptions = ['晴天', '多云', '阴天', '雨天', '雪天', '雾天', '日出', '日落', '夜晚']
  const moodOptions = ['开心', '兴奋', '放松', '浪漫', '神秘', '庄严', '活力', '宁静', '冒险']
  const outfitOptions = ['休闲装', '正装', '运动装', '夏装', '冬装', '民族服饰', '旗袍', '礼服', '户外装']

  useEffect(() => {
    loadData()
  }, [])

  useEffect(() => {
    if (selectedPlace) {
      loadPlacePhotos(selectedPlace, 0, true)
    } else {
      setPlacePhotos([])
      setSelectedPlacePhotos([])
      setPhotosOffset(0)
      setHasMorePhotos(false)
      setTotalPhotos(0)
    }
  }, [selectedPlace])

  const loadData = async () => {
    try {
      const [uploadsData, photoSetsData, placesData] = await Promise.all([
        uploadAPI.getUploads(),
        photoSetsAPI.getPhotoSets(),
        placesAPI.getSavedLists(),
      ])
      setUploads(uploadsData)
      setPhotoSets(photoSetsData)
      setPlaces(placesData)
    } catch (error) {
      console.error('Failed to load data:', error)
    }
  }

  const loadPlacePhotos = async (placeId: number, offset: number = 0, reset: boolean = false) => {
    setLoadingPhotos(true)
    if (reset) {
      setSelectedPlacePhotos([])
      setPlacePhotos([])
    }
    try {
      const data = await placesAPI.getPlacePhotos(placeId, offset, 15)
      console.log('Place photos response:', {
        photos_count: data.photos?.length || 0,
        has_more: data.has_more,
        total: data.total,
        offset: offset
      })
      if (reset) {
        setPlacePhotos(data.photos || [])
      } else {
        setPlacePhotos(prev => [...prev, ...(data.photos || [])])
      }
      setHasMorePhotos(data.has_more || false)
      setTotalPhotos(data.total || 0)
      setPhotosOffset(offset + (data.photos?.length || 0))
    } catch (error) {
      console.error('Failed to load place photos:', error)
      alert('加载景点照片失败，请重试')
    } finally {
      setLoadingPhotos(false)
    }
  }

  const handleLoadMorePhotos = () => {
    if (selectedPlace && !loadingPhotos) {
      loadPlacePhotos(selectedPlace, photosOffset, false)
    }
  }

  const togglePlacePhoto = (photo: PlacePhoto) => {
    setSelectedPlacePhotos(prev => {
      const isSelected = prev.some(p => p.photo_reference === photo.photo_reference)
      if (isSelected) {
        return prev.filter(p => p.photo_reference !== photo.photo_reference)
      } else {
        return [...prev, photo]
      }
    })
  }

  const handleGenerate = async () => {
    if (mode === 'single' && !selectedUpload) {
      alert('请选择照片')
      return
    }
    if (mode === 'set' && !selectedPhotoSet) {
      alert('请选择相册')
      return
    }
    if (!selectedPlace) {
      alert('请选择景点')
      return
    }

    setGenerating(true)
    try {
      // Extract photo references and URLs from selected photos
      const placePhotoRefs = selectedPlacePhotos.length > 0 
        ? selectedPlacePhotos.map(p => p.photo_reference) 
        : null
      
      const placePhotoUrls = selectedPlacePhotos.length > 0
        ? selectedPlacePhotos.map(p => p.url)
        : null
      
      // Prepare keywords (only send if any are set)
      const keywordsToSend = (keywords.weather || keywords.mood || keywords.outfit) ? keywords : null
      
      const result = await generateAPI.generateImage(
        mode === 'single' ? selectedUpload : null,
        mode === 'set' ? selectedPhotoSet : null,
        selectedPlace,
        placePhotoRefs,
        keywordsToSend,
        placePhotoUrls,
        useTwoStep
      )
      
      // Handle single or multiple results
      if (result.count) {
        alert(`成功生成 ${result.count} 张照片！`)
      } else {
        alert('生成成功！')
      }
      navigate('/gallery')
    } catch (error) {
      console.error('Generation failed:', error)
      alert('生成失败，请重试')
    } finally {
      setGenerating(false)
    }
  }

  const hasPhotos = uploads.length > 0 || photoSets.length > 0
  
  if (!hasPhotos || places.length === 0) {
    return (
      <div className="px-4 py-6">
        <h1 className="text-3xl font-bold text-gray-900 mb-6">生成打卡照片</h1>
        <div className="bg-yellow-50 border border-yellow-200 rounded-lg p-6">
          <h3 className="text-lg font-semibold text-yellow-800 mb-2">准备工作</h3>
          <p className="text-yellow-700 mb-4">在开始生成之前，您需要：</p>
          <ul className="list-disc list-inside text-yellow-700 space-y-2">
            {!hasPhotos && <li>上传至少一张个人照片或创建照片相册</li>}
            {places.length === 0 && <li>保存至少一个景点</li>}
          </ul>
          <div className="mt-6 space-x-4">
            {!hasPhotos && (
              <>
                <button
                  onClick={() => navigate('/upload')}
                  className="px-4 py-2 bg-primary-600 text-white rounded-md hover:bg-primary-700"
                >
                  去上传照片
                </button>
                <button
                  onClick={() => navigate('/photo-sets')}
                  className="px-4 py-2 bg-blue-600 text-white rounded-md hover:bg-blue-700"
                >
                  创建相册
                </button>
              </>
            )}
            {places.length === 0 && (
              <button
                onClick={() => navigate('/places')}
                className="px-4 py-2 bg-primary-600 text-white rounded-md hover:bg-primary-700"
              >
                去添加景点
              </button>
            )}
          </div>
        </div>
      </div>
    )
  }

  return (
    <div className="px-4 py-6">
      <h1 className="text-3xl font-bold text-gray-900 mb-6">生成打卡照片</h1>

      <div className="space-y-6">
        {/* Step 1: Select Place */}
        <div className="bg-white rounded-lg shadow p-6">
          <h2 className="text-xl font-semibold mb-4">1. 选择景点</h2>
          <div className="space-y-3">
            {places.map((place) => (
              <div
                key={place.id}
                onClick={() => setSelectedPlace(place.id)}
                className={`p-4 rounded-lg border-2 cursor-pointer transition-colors ${
                  selectedPlace === place.id
                    ? 'border-primary-500 bg-primary-50'
                    : 'border-gray-200 hover:border-gray-300'
                }`}
              >
                <h3 className="font-semibold">{place.name}</h3>
                <p className="text-sm text-gray-600 mt-1">{place.address}</p>
              </div>
            ))}
          </div>
        </div>

        {/* Step 2: Select Place Photo Background */}
        {selectedPlace && (
          <div className="bg-white rounded-lg shadow p-6">
            <h2 className="text-xl font-semibold mb-4">2. 选择景点背景照片</h2>
            {loadingPhotos ? (
              <div className="flex items-center justify-center py-8">
                <svg className="animate-spin h-8 w-8 text-primary-600" fill="none" viewBox="0 0 24 24">
                  <circle className="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" strokeWidth="4"></circle>
                  <path className="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4zm2 5.291A7.962 7.962 0 014 12H0c0 3.042 1.135 5.824 3 7.938l3-2.647z"></path>
                </svg>
              </div>
            ) : placePhotos.length === 0 ? (
              <div className="text-center py-8 text-gray-500">
                <p>该景点暂无照片</p>
              </div>
            ) : (
              <div className="grid grid-cols-2 md:grid-cols-3 lg:grid-cols-5 gap-4">
                {placePhotos.map((photo, idx) => {
                  const isSelected = selectedPlacePhotos.some(p => p.photo_reference === photo.photo_reference)
                  return (
                    <div
                      key={idx}
                      onClick={() => togglePlacePhoto(photo)}
                      className={`relative group cursor-pointer rounded-lg overflow-hidden border-2 transition-all ${
                        isSelected
                          ? 'border-primary-500 ring-2 ring-primary-200'
                          : 'border-gray-200 hover:border-gray-300'
                      }`}
                    >
                      <img
                        src={photo.url}
                        alt={`景点照片 ${idx + 1}`}
                        className="w-full h-32 object-cover"
                      />
                      {/* Photo source badges */}
                      {photo.is_custom && (
                        <div className="absolute top-2 right-2 bg-green-600 text-white text-xs px-2 py-0.5 rounded-full font-medium">
                          自定义
                        </div>
                      )}
                      {photo.is_search_result && (
                        <div className="absolute top-2 right-2 bg-blue-600 text-white text-xs px-2 py-0.5 rounded-full font-medium">
                          搜索结果
                        </div>
                      )}
                      {/* Selection indicator */}
                      <div className={`absolute top-2 left-2 w-6 h-6 rounded-md border-2 flex items-center justify-center transition-colors ${
                        isSelected 
                          ? 'bg-primary-600 border-primary-600' 
                          : 'bg-white border-gray-300'
                      }`}>
                        {isSelected && (
                          <svg className="w-4 h-4 text-white" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                            <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={3} d="M5 13l4 4L19 7" />
                          </svg>
                        )}
                      </div>
                      {/* Preview button */}
                      <button
                        onClick={(e) => {
                          e.stopPropagation()
                          setPreviewImage(photo.url)
                        }}
                        className="absolute top-2 right-2 bg-black bg-opacity-50 hover:bg-opacity-75 rounded-full p-1.5 opacity-0 group-hover:opacity-100 transition-opacity"
                        title="预览照片"
                      >
                        <svg className="w-5 h-5 text-white" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                          <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M15 12a3 3 0 11-6 0 3 3 0 016 0z" />
                          <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M2.458 12C3.732 7.943 7.523 5 12 5c4.478 0 8.268 2.943 9.542 7-1.274 4.057-5.064 7-9.542 7-4.477 0-8.268-2.943-9.542-7z" />
                        </svg>
                      </button>
                    </div>
                  )
                })}
              </div>
            )}
            <div className="mt-4">
              <p className="text-sm text-gray-500">
                <strong>可选：</strong>选择 0 张、1 张或多张景点照片作为背景。<strong>每张背景照片将生成一张新图片。</strong>不选择则AI会生成完整场景。点击照片可选择/取消选择，悬停可显示预览按钮。
                {selectedPlacePhotos.length > 0 && (
                  <span className="block mt-1 text-primary-600 font-medium">
                    已选择 {selectedPlacePhotos.length} 张照片 → 将生成 {selectedPlacePhotos.length} 张图片
                  </span>
                )}
              </p>
              
              {/* Debug Info */}
              {placePhotos.length > 0 && (
                <p className="text-xs text-gray-400 mt-2">
                  已加载: {placePhotos.length} 张照片 | 总共: {totalPhotos} 张 | 
                  {hasMorePhotos ? ' ✓ 有更多照片可加载' : ' ✗ 已加载全部照片'}
                </p>
              )}
              
              {/* Load More Button */}
              {hasMorePhotos && (
                <div className="mt-4 text-center">
                  <button
                    onClick={handleLoadMorePhotos}
                    disabled={loadingPhotos}
                    className="px-6 py-2 bg-blue-600 text-white rounded-md hover:bg-blue-700 disabled:opacity-50 disabled:cursor-not-allowed transition-colors"
                  >
                    {loadingPhotos ? (
                      <span className="flex items-center justify-center">
                        <svg className="animate-spin -ml-1 mr-2 h-4 w-4 text-white" fill="none" viewBox="0 0 24 24">
                          <circle className="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" strokeWidth="4"></circle>
                          <path className="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4zm2 5.291A7.962 7.962 0 014 12H0c0 3.042 1.135 5.824 3 7.938l3-2.647z"></path>
                        </svg>
                        加载中...
                      </span>
                    ) : (
                      `加载更多照片 (已加载 ${placePhotos.length} / ${totalPhotos})`
                    )}
                  </button>
                </div>
              )}
            </div>
          </div>
        )}

        {/* Step 3: Select Keywords (Optional) */}
        {selectedPlace && (
          <div className="bg-white rounded-lg shadow p-6">
            <h2 className="text-xl font-semibold mb-4">3. 选择关键词（可选）</h2>
            <p className="text-sm text-gray-600 mb-4">选择天气、氛围和服装关键词来定制生成的照片</p>
            
            <div className="space-y-4">
              {/* Weather Keywords */}
              <div>
                <label className="block text-sm font-medium text-gray-700 mb-2">天气</label>
                <div className="flex flex-wrap gap-2">
                  {weatherOptions.map((option) => (
                    <button
                      key={option}
                      onClick={() => setKeywords(prev => ({ ...prev, weather: prev.weather === option ? undefined : option }))}
                      className={`px-3 py-1.5 rounded-full text-sm transition-colors ${
                        keywords.weather === option
                          ? 'bg-blue-600 text-white'
                          : 'bg-gray-200 text-gray-700 hover:bg-gray-300'
                      }`}
                    >
                      {option}
                    </button>
                  ))}
                </div>
              </div>

              {/* Mood Keywords */}
              <div>
                <label className="block text-sm font-medium text-gray-700 mb-2">氛围/心情</label>
                <div className="flex flex-wrap gap-2">
                  {moodOptions.map((option) => (
                    <button
                      key={option}
                      onClick={() => setKeywords(prev => ({ ...prev, mood: prev.mood === option ? undefined : option }))}
                      className={`px-3 py-1.5 rounded-full text-sm transition-colors ${
                        keywords.mood === option
                          ? 'bg-green-600 text-white'
                          : 'bg-gray-200 text-gray-700 hover:bg-gray-300'
                      }`}
                    >
                      {option}
                    </button>
                  ))}
                </div>
              </div>

              {/* Outfit Keywords */}
              <div>
                <label className="block text-sm font-medium text-gray-700 mb-2">服装</label>
                <div className="flex flex-wrap gap-2">
                  {outfitOptions.map((option) => (
                    <button
                      key={option}
                      onClick={() => setKeywords(prev => ({ ...prev, outfit: prev.outfit === option ? undefined : option }))}
                      className={`px-3 py-1.5 rounded-full text-sm transition-colors ${
                        keywords.outfit === option
                          ? 'bg-purple-600 text-white'
                          : 'bg-gray-200 text-gray-700 hover:bg-gray-300'
                      }`}
                    >
                      {option}
                    </button>
                  ))}
                </div>
              </div>

              {/* Selected Keywords Summary */}
              {(keywords.weather || keywords.mood || keywords.outfit) && (
                <div className="mt-4 p-3 bg-blue-50 rounded-lg">
                  <p className="text-sm font-medium text-blue-900 mb-1">已选择的关键词：</p>
                  <div className="flex flex-wrap gap-2">
                    {keywords.weather && (
                      <span className="px-2 py-1 bg-blue-600 text-white text-xs rounded">
                        天气: {keywords.weather}
                      </span>
                    )}
                    {keywords.mood && (
                      <span className="px-2 py-1 bg-green-600 text-white text-xs rounded">
                        氛围: {keywords.mood}
                      </span>
                    )}
                    {keywords.outfit && (
                      <span className="px-2 py-1 bg-purple-600 text-white text-xs rounded">
                        服装: {keywords.outfit}
                      </span>
                    )}
                  </div>
                </div>
              )}
            </div>
          </div>
        )}

        {/* Step 3.5: Select Generation Mode */}
        {selectedPlace && (
          <div className="bg-white rounded-lg shadow p-6">
            <h2 className="text-xl font-semibold mb-4">3.5. 选择生成模式</h2>
            <p className="text-sm text-gray-600 mb-4">选择AI如何生成照片</p>
            
            <div className="space-y-3">
              {/* Two-Step Mode */}
              <div
                onClick={() => setUseTwoStep(true)}
                className={`p-4 rounded-lg border-2 cursor-pointer transition-colors ${
                  useTwoStep
                    ? 'border-primary-500 bg-primary-50'
                    : 'border-gray-200 hover:border-gray-300'
                }`}
              >
                <div className="flex items-start gap-3">
                  <div className={`mt-1 w-5 h-5 rounded-full border-2 flex items-center justify-center ${
                    useTwoStep ? 'border-primary-600' : 'border-gray-300'
                  }`}>
                    {useTwoStep && (
                      <div className="w-3 h-3 rounded-full bg-primary-600"></div>
                    )}
                  </div>
                  <div className="flex-1">
                    <h3 className="font-semibold text-gray-900">两步法（推荐） - 更好的面部和发型效果</h3>
                    <p className="text-sm text-gray-600 mt-1">
                      第一步：在景点生成带有占位符人物的照片<br />
                      第二步：替换面部和发型为您的照片<br />
                      <span className="text-primary-600 font-medium">✓ 需要景点背景照片</span> | 
                      <span className="text-primary-600 font-medium ml-1">✓ 更精准的面部和发型匹配</span> | 
                      <span className="text-amber-600 font-medium ml-1">⚠️ 需要2次API调用</span>
                    </p>
                  </div>
                </div>
              </div>

              {/* One-Step Mode */}
              <div
                onClick={() => setUseTwoStep(false)}
                className={`p-4 rounded-lg border-2 cursor-pointer transition-colors ${
                  !useTwoStep
                    ? 'border-primary-500 bg-primary-50'
                    : 'border-gray-200 hover:border-gray-300'
                }`}
              >
                <div className="flex items-start gap-3">
                  <div className={`mt-1 w-5 h-5 rounded-full border-2 flex items-center justify-center ${
                    !useTwoStep ? 'border-primary-600' : 'border-gray-300'
                  }`}>
                    {!useTwoStep && (
                      <div className="w-3 h-3 rounded-full bg-primary-600"></div>
                    )}
                  </div>
                  <div className="flex-1">
                    <h3 className="font-semibold text-gray-900">一步法（快速） - 直接生成</h3>
                    <p className="text-sm text-gray-600 mt-1">
                      直接生成包含您的面部的照片在景点环境中<br />
                      <span className="text-green-600 font-medium">✓ 只需1次API调用</span> | 
                      <span className="text-green-600 font-medium ml-1">✓ 更快速</span> | 
                      <span className="text-gray-500 ml-1">○ 不需要景点背景照片</span>
                    </p>
                  </div>
                </div>
              </div>
            </div>

            {/* Warning for two-step without place photos */}
            {useTwoStep && selectedPlacePhotos.length === 0 && (
              <div className="mt-4 p-3 bg-amber-50 border border-amber-200 rounded-lg">
                <p className="text-sm text-amber-800">
                  <strong>⚠️ 注意：</strong>两步法需要选择至少一张景点背景照片（在步骤2中选择）。如果不选择背景照片，生成将失败。
                </p>
              </div>
            )}
          </div>
        )}

        {/* Step 4: Select Photo or Photo Set */}
        {selectedPlace && (
          <div className="bg-white rounded-lg shadow p-6">
            <h2 className="text-xl font-semibold mb-4">4. 选择你的照片</h2>
          
          {/* Mode Toggle */}
          <div className="flex gap-2 mb-4 bg-gray-100 p-1 rounded-lg">
            <button
              onClick={() => {
                setMode('single')
                setSelectedPhotoSet(null)
              }}
              className={`flex-1 py-2 px-4 rounded-md transition-colors ${
                mode === 'single'
                  ? 'bg-white text-primary-600 shadow'
                  : 'text-gray-600 hover:text-gray-900'
              }`}
            >
              单张照片
            </button>
            <button
              onClick={() => {
                setMode('set')
                setSelectedUpload(null)
              }}
              className={`flex-1 py-2 px-4 rounded-md transition-colors ${
                mode === 'set'
                  ? 'bg-white text-primary-600 shadow'
                  : 'text-gray-600 hover:text-gray-900'
              }`}
            >
              照片相册 {photoSets.length > 0 && `(${photoSets.length})`}
            </button>
          </div>

          {/* Single Photo Mode */}
          {mode === 'single' && (
            <div className="grid grid-cols-2 gap-4">
              {uploads.length === 0 ? (
                <div className="col-span-2 text-center py-8 text-gray-500">
                  <p>还没有上传的照片</p>
                  <button
                    onClick={() => navigate('/upload')}
                    className="mt-4 px-4 py-2 bg-primary-600 text-white rounded-md hover:bg-primary-700"
                  >
                    去上传照片
                  </button>
                </div>
              ) : (
                uploads.map((upload) => (
                  <div
                    key={upload.id}
                    onClick={() => setSelectedUpload(upload.id)}
                    className={`relative group cursor-pointer rounded-lg overflow-hidden border-2 ${
                      selectedUpload === upload.id
                        ? 'border-primary-500 ring-2 ring-primary-200'
                        : 'border-gray-200'
                    }`}
                  >
                    <div className="relative">
                      <img
                        src={upload.url}
                        alt={upload.original_filename}
                        className="w-full h-32 object-cover"
                      />
                      <button
                        onClick={(e) => {
                          e.stopPropagation()
                          setPreviewImage(upload.url)
                        }}
                        className="absolute top-2 right-2 bg-black bg-opacity-50 hover:bg-opacity-75 rounded-full p-1.5 opacity-0 group-hover:opacity-100 transition-opacity"
                        title="预览照片"
                      >
                        <svg className="w-5 h-5 text-white" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                          <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M15 12a3 3 0 11-6 0 3 3 0 016 0z" />
                          <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M2.458 12C3.732 7.943 7.523 5 12 5c4.478 0 8.268 2.943 9.542 7-1.274 4.057-5.064 7-9.542 7-4.477 0-8.268-2.943-9.542-7z" />
                        </svg>
                      </button>
                    </div>
                    <div className="p-2 bg-gray-50">
                      <p className="text-xs text-gray-600 truncate">{upload.original_filename}</p>
                    </div>
                  </div>
                ))
              )}
            </div>
          )}

          {/* Photo Set Mode */}
          {mode === 'set' && (
            <div className="space-y-3">
              {photoSets.length === 0 ? (
                <div className="text-center py-8 text-gray-500">
                  <p>还没有创建照片相册</p>
                  <p className="text-sm mt-2">相册可以包含2-5张照片，生成更准确的AI照片</p>
                  <button
                    onClick={() => navigate('/photo-sets')}
                    className="mt-4 px-4 py-2 bg-blue-600 text-white rounded-md hover:bg-blue-700"
                  >
                    创建相册
                  </button>
                </div>
              ) : (
                photoSets.map((photoSet) => (
                  <div
                    key={photoSet.id}
                    onClick={() => setSelectedPhotoSet(photoSet.id)}
                    className={`cursor-pointer rounded-lg border-2 p-3 ${
                      selectedPhotoSet === photoSet.id
                        ? 'border-primary-500 bg-primary-50'
                        : 'border-gray-200 hover:border-gray-300'
                    }`}
                  >
                    <div className="flex items-center gap-3">
                      <div className="flex gap-1">
                        {photoSet.images.slice(0, 3).map((img, idx) => (
                          <div key={idx} className="relative group/thumb">
                            <img
                              src={img.url}
                              alt={img.original_filename}
                              className="w-12 h-12 object-cover rounded"
                            />
                            <button
                              onClick={(e) => {
                                e.stopPropagation()
                                setPreviewImage(img.url)
                              }}
                              className="absolute top-0.5 right-0.5 bg-black bg-opacity-50 hover:bg-opacity-75 rounded-full p-0.5 opacity-0 group-hover/thumb:opacity-100 transition-opacity"
                              title="预览照片"
                            >
                              <svg className="w-3 h-3 text-white" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M15 12a3 3 0 11-6 0 3 3 0 016 0z" />
                                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M2.458 12C3.732 7.943 7.523 5 12 5c4.478 0 8.268 2.943 9.542 7-1.274 4.057-5.064 7-9.542 7-4.477 0-8.268-2.943-9.542-7z" />
                              </svg>
                            </button>
                          </div>
                        ))}
                        {photoSet.images.length > 3 && (
                          <div className="w-12 h-12 bg-gray-200 rounded flex items-center justify-center text-xs text-gray-600">
                            +{photoSet.images.length - 3}
                          </div>
                        )}
                      </div>
                      <div className="flex-1">
                        <h3 className="font-semibold text-sm">{photoSet.name}</h3>
                        <p className="text-xs text-gray-500">{photoSet.image_count} 张照片</p>
                      </div>
                    </div>
                  </div>
                ))
              )}
            </div>
          )}
        </div>
        )}

        {/* Generate Button */}
        {selectedPlace && ((mode === 'single' && selectedUpload) || (mode === 'set' && selectedPhotoSet)) && (
          <div className="bg-white rounded-lg shadow p-6">
            <button
              onClick={handleGenerate}
              disabled={generating}
              className="w-full py-4 bg-primary-600 text-white rounded-lg hover:bg-primary-700 disabled:opacity-50 disabled:cursor-not-allowed text-lg font-semibold"
            >
              {generating ? (
                <span className="flex items-center justify-center">
                  <svg className="animate-spin -ml-1 mr-3 h-5 w-5 text-white" fill="none" viewBox="0 0 24 24">
                    <circle className="opacity-25" cx="12" cy="12" r="10" stroke="currentColor" strokeWidth="4"></circle>
                    <path className="opacity-75" fill="currentColor" d="M4 12a8 8 0 018-8V0C5.373 0 0 5.373 0 12h4zm2 5.291A7.962 7.962 0 014 12H0c0 3.042 1.135 5.824 3 7.938l3-2.647z"></path>
                  </svg>
                  生成中...
                </span>
              ) : (
                '生成打卡照片'
              )}
            </button>
            <p className="mt-4 text-sm text-gray-600 text-center">
              {selectedPlacePhotos.length > 0 ? (
                <>
                  <strong className="text-primary-600">将生成 {selectedPlacePhotos.length} 张图片</strong>
                  <br />
                  {mode === 'set' 
                    ? `每张背景照片都会将您的照片相册中的人物自然地合成进去。使用多张照片可以获得更准确的效果。`
                    : `每张背景照片都会将您的照片中的人物自然地合成进去。`
                  }
                </>
              ) : (
                mode === 'set'
                  ? 'AI将生成完整场景，将您的照片相册中的人物放置在景点环境中'
                  : 'AI将生成完整场景，将您的照片中的人物放置在景点环境中'
              )}
            </p>
          </div>
        )}
      </div>

      {/* Preview Modal */}
      {previewImage && (
        <div
          className="fixed inset-0 bg-black bg-opacity-75 flex items-center justify-center z-50 p-4"
          onClick={() => setPreviewImage(null)}
        >
          <div className="relative max-w-7xl max-h-[90vh] w-full h-full flex items-center justify-center">
            <button
              onClick={() => setPreviewImage(null)}
              className="absolute top-4 right-4 bg-white rounded-full p-2 hover:bg-gray-100 transition-colors z-10"
              title="关闭预览"
            >
              <svg className="w-6 h-6 text-gray-800" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M6 18L18 6M6 6l12 12" />
              </svg>
            </button>
            <img
              src={previewImage}
              alt="照片预览"
              className="max-w-full max-h-full object-contain rounded-lg shadow-2xl"
              onClick={(e) => e.stopPropagation()}
            />
          </div>
        </div>
      )}
    </div>
  )
}

