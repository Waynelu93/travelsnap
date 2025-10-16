import { useState, useEffect } from 'react'
import { placesAPI } from '../services/api'

interface CacheStats {
  entries: number
  hits: number
  misses: number
  sets: number
  deletes: number
  expirations: number
  hit_rate: number
  total_requests: number
}

const CacheManager = () => {
  const [stats, setStats] = useState<CacheStats | null>(null)
  const [loading, setLoading] = useState(false)
  const [message, setMessage] = useState<{ type: 'success' | 'error', text: string } | null>(null)

  const fetchStats = async () => {
    try {
      const data = await placesAPI.getCacheStats()
      setStats(data)
    } catch (error) {
      console.error('Error fetching cache stats:', error)
      setMessage({ type: 'error', text: 'Failed to fetch cache stats' })
    }
  }

  useEffect(() => {
    fetchStats()
  }, [])

  const handleClearCache = async (prefix?: string) => {
    setLoading(true)
    setMessage(null)
    try {
      const response = await placesAPI.clearCache(prefix)
      setMessage({ type: 'success', text: response.message })
      await fetchStats()
    } catch (error) {
      console.error('Error clearing cache:', error)
      setMessage({ type: 'error', text: 'Failed to clear cache' })
    } finally {
      setLoading(false)
    }
  }

  const handleCleanup = async () => {
    setLoading(true)
    setMessage(null)
    try {
      const response = await placesAPI.cleanupCache()
      setMessage({ type: 'success', text: response.message })
      await fetchStats()
    } catch (error) {
      console.error('Error cleaning up cache:', error)
      setMessage({ type: 'error', text: 'Failed to cleanup cache' })
    } finally {
      setLoading(false)
    }
  }

  const cacheTypes = [
    { prefix: 'place_search', label: 'Search Results' },
    { prefix: 'place_details', label: 'Place Details' },
    { prefix: 'place_photos', label: 'Google Maps Photos' },
    { prefix: 'search_images', label: 'Google Search Images' },
    { prefix: 'place_by_coords', label: 'Coordinate Lookups' },
    { prefix: 'place_by_cid', label: 'CID Lookups' },
  ]

  if (!stats) {
    return (
      <div className="p-6 bg-white rounded-lg shadow">
        <div className="animate-pulse">
          <div className="h-8 bg-gray-200 rounded w-1/4 mb-4"></div>
          <div className="space-y-3">
            <div className="h-4 bg-gray-200 rounded w-full"></div>
            <div className="h-4 bg-gray-200 rounded w-5/6"></div>
            <div className="h-4 bg-gray-200 rounded w-4/6"></div>
          </div>
        </div>
      </div>
    )
  }

  return (
    <div className="p-6 bg-white rounded-lg shadow">
      <div className="flex justify-between items-center mb-6">
        <h2 className="text-2xl font-bold text-gray-800">Cache Management</h2>
        <button
          onClick={fetchStats}
          className="px-4 py-2 text-sm bg-blue-50 text-blue-600 rounded-lg hover:bg-blue-100 transition-colors"
        >
          Refresh Stats
        </button>
      </div>

      {message && (
        <div
          className={`mb-4 p-4 rounded-lg ${
            message.type === 'success' ? 'bg-green-50 text-green-800' : 'bg-red-50 text-red-800'
          }`}
        >
          {message.text}
        </div>
      )}

      {/* Cache Statistics */}
      <div className="mb-8">
        <h3 className="text-lg font-semibold text-gray-700 mb-4">Cache Statistics</h3>
        <div className="grid grid-cols-2 md:grid-cols-4 gap-4">
          <div className="p-4 bg-blue-50 rounded-lg">
            <div className="text-sm text-blue-600 font-medium">Hit Rate</div>
            <div className="text-2xl font-bold text-blue-900">{stats.hit_rate}%</div>
          </div>
          <div className="p-4 bg-green-50 rounded-lg">
            <div className="text-sm text-green-600 font-medium">Cache Entries</div>
            <div className="text-2xl font-bold text-green-900">{stats.entries}</div>
          </div>
          <div className="p-4 bg-purple-50 rounded-lg">
            <div className="text-sm text-purple-600 font-medium">Cache Hits</div>
            <div className="text-2xl font-bold text-purple-900">{stats.hits}</div>
          </div>
          <div className="p-4 bg-orange-50 rounded-lg">
            <div className="text-sm text-orange-600 font-medium">Cache Misses</div>
            <div className="text-2xl font-bold text-orange-900">{stats.misses}</div>
          </div>
        </div>

        <div className="mt-4 grid grid-cols-2 md:grid-cols-4 gap-4">
          <div className="p-4 bg-gray-50 rounded-lg">
            <div className="text-sm text-gray-600 font-medium">Total Requests</div>
            <div className="text-xl font-bold text-gray-900">{stats.total_requests}</div>
          </div>
          <div className="p-4 bg-gray-50 rounded-lg">
            <div className="text-sm text-gray-600 font-medium">Cache Sets</div>
            <div className="text-xl font-bold text-gray-900">{stats.sets}</div>
          </div>
          <div className="p-4 bg-gray-50 rounded-lg">
            <div className="text-sm text-gray-600 font-medium">Cache Deletes</div>
            <div className="text-xl font-bold text-gray-900">{stats.deletes}</div>
          </div>
          <div className="p-4 bg-gray-50 rounded-lg">
            <div className="text-sm text-gray-600 font-medium">Expirations</div>
            <div className="text-xl font-bold text-gray-900">{stats.expirations}</div>
          </div>
        </div>
      </div>

      {/* Cache Actions */}
      <div className="mb-8">
        <h3 className="text-lg font-semibold text-gray-700 mb-4">Cache Actions</h3>
        
        <div className="space-y-4">
          {/* Cleanup Expired */}
          <div className="p-4 bg-yellow-50 rounded-lg">
            <div className="flex justify-between items-center">
              <div>
                <div className="font-medium text-gray-900">Cleanup Expired Entries</div>
                <div className="text-sm text-gray-600">Remove only expired cache entries</div>
              </div>
              <button
                onClick={handleCleanup}
                disabled={loading}
                className="px-4 py-2 bg-yellow-600 text-white rounded-lg hover:bg-yellow-700 transition-colors disabled:opacity-50"
              >
                {loading ? 'Processing...' : 'Cleanup'}
              </button>
            </div>
          </div>

          {/* Clear All Cache */}
          <div className="p-4 bg-red-50 rounded-lg">
            <div className="flex justify-between items-center">
              <div>
                <div className="font-medium text-gray-900">Clear All Cache</div>
                <div className="text-sm text-gray-600">Remove all cached entries</div>
              </div>
              <button
                onClick={() => handleClearCache()}
                disabled={loading}
                className="px-4 py-2 bg-red-600 text-white rounded-lg hover:bg-red-700 transition-colors disabled:opacity-50"
              >
                {loading ? 'Processing...' : 'Clear All'}
              </button>
            </div>
          </div>
        </div>
      </div>

      {/* Clear Specific Cache Types */}
      <div>
        <h3 className="text-lg font-semibold text-gray-700 mb-4">Clear Specific Cache Types</h3>
        <div className="grid grid-cols-1 md:grid-cols-2 gap-3">
          {cacheTypes.map((type) => (
            <button
              key={type.prefix}
              onClick={() => handleClearCache(type.prefix)}
              disabled={loading}
              className="p-3 text-left bg-gray-50 hover:bg-gray-100 rounded-lg transition-colors disabled:opacity-50 border border-gray-200"
            >
              <div className="font-medium text-gray-900">{type.label}</div>
              <div className="text-sm text-gray-500">Clear {type.prefix}</div>
            </button>
          ))}
        </div>
      </div>

      {/* Cache Performance Indicator */}
      <div className="mt-8 p-4 bg-gradient-to-r from-blue-50 to-purple-50 rounded-lg">
        <h3 className="text-lg font-semibold text-gray-700 mb-2">Performance Analysis</h3>
        <div className="text-sm text-gray-600">
          {stats.hit_rate >= 70 ? (
            <span className="text-green-600 font-medium">
              ✓ Excellent cache performance! Cache is working effectively.
            </span>
          ) : stats.hit_rate >= 40 ? (
            <span className="text-yellow-600 font-medium">
              ⚠ Good cache performance. Consider reviewing cache usage patterns.
            </span>
          ) : stats.total_requests < 10 ? (
            <span className="text-blue-600 font-medium">
              ℹ Not enough data yet. Cache performance will improve with more usage.
            </span>
          ) : (
            <span className="text-orange-600 font-medium">
              ⚠ Low cache hit rate. Users may be querying unique places frequently.
            </span>
          )}
        </div>
      </div>
    </div>
  )
}

export default CacheManager


