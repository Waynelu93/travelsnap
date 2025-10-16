import axios from 'axios'

const API_BASE_URL = import.meta.env.VITE_API_URL || 'http://localhost:8000'

export const apiClient = axios.create({
  baseURL: API_BASE_URL,
  headers: {
    'Content-Type': 'application/json',
  },
})

// Auth API
export const authAPI = {
  getGoogleLoginUrl: async () => {
    const response = await apiClient.get('/api/auth/google/login')
    return response.data
  },
  getProfile: async () => {
    const response = await apiClient.get('/api/auth/profile')
    return response.data
  },
}

// Places API
export const placesAPI = {
  getSavedLists: async () => {
    const response = await apiClient.get('/api/places/saved-lists')
    return response.data
  },
  searchPlaces: async (query: string) => {
    const response = await apiClient.get('/api/places/search', {
      params: { query }
    })
    return response.data
  },
  savePlace: async (place: any) => {
    const response = await apiClient.post('/api/places/save', place)
    return response.data
  },
  deletePlace: async (placeId: number) => {
    const response = await apiClient.delete(`/api/places/${placeId}`)
    return response.data
  },
  deleteAllPlaces: async () => {
    const response = await apiClient.delete('/api/places/all')
    return response.data
  },
  importFromUrls: async (urls: string[]) => {
    const response = await apiClient.post('/api/places/import/urls', { urls })
    return response.data
  },
  importFromIds: async (placeIds: string[]) => {
    const response = await apiClient.post('/api/places/import/ids', { place_ids: placeIds })
    return response.data
  },
  getPlacePhotos: async (placeId: number, offset: number = 0, limit: number = 15) => {
    const response = await apiClient.get(`/api/places/${placeId}/photos`, {
      params: { offset, limit }
    })
    return response.data
  },
  uploadPlacePhoto: async (placeId: number, file: File) => {
    const formData = new FormData()
    formData.append('file', file)
    const response = await apiClient.post(`/api/places/${placeId}/photos/upload`, formData, {
      headers: {
        'Content-Type': 'multipart/form-data',
      },
    })
    return response.data
  },
  getCustomPlacePhotos: async (placeId: number) => {
    const response = await apiClient.get(`/api/places/${placeId}/photos/custom`)
    return response.data
  },
  deletePlacePhoto: async (placeId: number, photoId: number) => {
    const response = await apiClient.delete(`/api/places/${placeId}/photos/${photoId}`)
    return response.data
  },
  // Cache management
  getCacheStats: async () => {
    const response = await apiClient.get('/api/places/cache/stats')
    return response.data
  },
  clearCache: async (prefix?: string) => {
    const response = await apiClient.post('/api/places/cache/clear', { prefix })
    return response.data
  },
  cleanupCache: async () => {
    const response = await apiClient.post('/api/places/cache/cleanup')
    return response.data
  },
}

// Upload API
export const uploadAPI = {
  uploadPhoto: async (file: File) => {
    const formData = new FormData()
    formData.append('file', file)
    const response = await apiClient.post('/api/upload', formData, {
      headers: {
        'Content-Type': 'multipart/form-data',
      },
    })
    return response.data
  },
  getUploads: async () => {
    const response = await apiClient.get('/api/upload')
    return response.data
  },
  deleteUpload: async (uploadId: number) => {
    const response = await apiClient.delete(`/api/upload/${uploadId}`)
    return response.data
  },
}

// Photo Sets API
export const photoSetsAPI = {
  createPhotoSet: async (name: string, description: string | null, uploadIds: number[]) => {
    const response = await apiClient.post('/api/photo-sets', {
      name,
      description,
      upload_ids: uploadIds,
    })
    return response.data
  },
  getPhotoSets: async () => {
    const response = await apiClient.get('/api/photo-sets')
    return response.data
  },
  getPhotoSet: async (id: number) => {
    const response = await apiClient.get(`/api/photo-sets/${id}`)
    return response.data
  },
  updatePhotoSet: async (id: number, data: { name?: string; description?: string; upload_ids?: number[] }) => {
    const response = await apiClient.put(`/api/photo-sets/${id}`, data)
    return response.data
  },
  deletePhotoSet: async (id: number) => {
    const response = await apiClient.delete(`/api/photo-sets/${id}`)
    return response.data
  },
}

// Generate API
export const generateAPI = {
  generateImage: async (
    uploadId: number | null,
    photoSetId: number | null,
    placeId: number,
    placePhotoReferences: string[] | null = null,
    keywords: { weather?: string; mood?: string; outfit?: string } | null = null,
    placePhotoUrls: string[] | null = null,
    useTwoStep: boolean = true
  ) => {
    const response = await apiClient.post('/api/generate', {
      upload_id: uploadId,
      photo_set_id: photoSetId,
      place_id: placeId,
      place_photo_references: placePhotoReferences,
      place_photo_urls: placePhotoUrls,
      keywords: keywords,
      use_two_step: useTwoStep,
    })
    return response.data
  },
}

// Gallery API
export const galleryAPI = {
  getGallery: async (groupByPlace: boolean = false) => {
    const response = await apiClient.get('/api/gallery', {
      params: { group_by_place: groupByPlace }
    })
    return response.data
  },
  getImageDetail: async (imageId: number) => {
    const response = await apiClient.get(`/api/gallery/${imageId}`)
    return response.data
  },
  deleteImage: async (imageId: number) => {
    const response = await apiClient.delete(`/api/gallery/${imageId}`)
    return response.data
  },
}

