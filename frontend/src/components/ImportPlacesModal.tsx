import { useState } from 'react'
import { placesAPI } from '../services/api'

interface ImportPlacesModalProps {
  isOpen: boolean
  onClose: () => void
  onSuccess: () => void
}

export default function ImportPlacesModal({ isOpen, onClose, onSuccess }: ImportPlacesModalProps) {
  const [importType, setImportType] = useState<'urls' | 'ids'>('urls')
  const [inputText, setInputText] = useState('')
  const [loading, setLoading] = useState(false)
  const [error, setError] = useState<string | null>(null)
  const [result, setResult] = useState<any>(null)

  if (!isOpen) return null

  const handleImport = async () => {
    if (!inputText.trim()) {
      setError('请输入内容')
      return
    }

    setLoading(true)
    setError(null)
    setResult(null)

    try {
      // Split by newlines and filter empty lines
      const lines = inputText
        .split('\n')
        .map(line => line.trim())
        .filter(line => line.length > 0)

      if (lines.length === 0) {
        setError('没有找到有效的输入')
        setLoading(false)
        return
      }

      let response
      if (importType === 'urls') {
        response = await placesAPI.importFromUrls(lines)
      } else {
        response = await placesAPI.importFromIds(lines)
      }

      setResult(response)
      setInputText('')
      onSuccess()
    } catch (err: any) {
      console.error('Import failed:', err)
      setError(err.response?.data?.detail || '导入失败，请检查输入格式')
    } finally {
      setLoading(false)
    }
  }

  const handleClose = () => {
    setInputText('')
    setError(null)
    setResult(null)
    onClose()
  }

  const exampleUrls = `示例（每行一个链接）：
https://maps.app.goo.gl/abc123 （推荐：最新分享格式）
https://www.google.com/maps/place/Eiffel+Tower/@48.8583701,2.2944813,17z/data=!3m1!4b1
https://goo.gl/maps/xyz789
https://maps.google.com/maps?cid=10281693854903705568`

  const exampleIds = `示例（每行一个 Place ID）：
ChIJLU7jZClu5kcR4PcOOO6p3I0
ChIJ51cu8IcbXokRiRtXIothAS4
ChIJN1t_tDeuEmsRUsoyG83frY4`

  return (
    <div className="fixed inset-0 bg-black bg-opacity-50 flex items-center justify-center z-50 p-4">
      <div className="bg-white rounded-lg shadow-xl max-w-2xl w-full max-h-[90vh] overflow-y-auto">
        <div className="p-6">
          {/* Header */}
          <div className="flex justify-between items-center mb-4">
            <h2 className="text-2xl font-bold text-gray-900">导入 Google Maps 地点</h2>
            <button
              onClick={handleClose}
              className="text-gray-400 hover:text-gray-600"
            >
              <svg className="w-6 h-6" fill="none" stroke="currentColor" viewBox="0 0 24 24">
                <path strokeLinecap="round" strokeLinejoin="round" strokeWidth={2} d="M6 18L18 6M6 6l12 12" />
              </svg>
            </button>
          </div>

          {/* Import Type Selector */}
          <div className="mb-4">
            <div className="flex gap-4 mb-2">
              <button
                onClick={() => setImportType('urls')}
                className={`px-4 py-2 rounded-md ${
                  importType === 'urls'
                    ? 'bg-primary-600 text-white'
                    : 'bg-gray-200 text-gray-700 hover:bg-gray-300'
                }`}
              >
                通过链接导入
              </button>
              <button
                onClick={() => setImportType('ids')}
                className={`px-4 py-2 rounded-md ${
                  importType === 'ids'
                    ? 'bg-primary-600 text-white'
                    : 'bg-gray-200 text-gray-700 hover:bg-gray-300'
                }`}
              >
                通过 Place ID 导入
              </button>
            </div>
          </div>

          {/* Instructions */}
          <div className="mb-4 p-4 bg-blue-50 rounded-md">
            <h3 className="font-semibold text-blue-900 mb-2">
              {importType === 'urls' ? '如何获取 Google Maps 链接：' : '如何获取 Place ID：'}
            </h3>
            {importType === 'urls' ? (
              <ol className="list-decimal list-inside text-sm text-blue-800 space-y-1">
                <li>打开 Google Maps (maps.google.com)</li>
                <li>在"已保存"中找到您保存的地点</li>
                <li>点击地点，然后点击"分享"</li>
                <li>复制链接并粘贴到下方（每行一个）</li>
              </ol>
            ) : (
              <ol className="list-decimal list-inside text-sm text-blue-800 space-y-1">
                <li>打开 Google Maps 并搜索地点</li>
                <li>在 URL 中查找 "ChIJ" 开头的字符串</li>
                <li>或者使用 Places API 获取 Place ID</li>
                <li>每行粘贴一个 Place ID</li>
              </ol>
            )}
          </div>

          {/* Input Area */}
          <div className="mb-4">
            <label className="block text-sm font-medium text-gray-700 mb-2">
              {importType === 'urls' ? '粘贴 Google Maps 链接：' : '粘贴 Place IDs：'}
            </label>
            <textarea
              value={inputText}
              onChange={(e) => setInputText(e.target.value)}
              placeholder={importType === 'urls' ? exampleUrls : exampleIds}
              className="w-full h-48 px-3 py-2 border border-gray-300 rounded-md focus:outline-none focus:ring-2 focus:ring-primary-500 font-mono text-sm"
            />
          </div>

          {/* Error Message */}
          {error && (
            <div className="mb-4 p-3 bg-red-50 border border-red-200 rounded-md text-red-700 text-sm">
              {error}
            </div>
          )}

          {/* Success Message */}
          {result && (
            <div className="mb-4 p-3 bg-green-50 border border-green-200 rounded-md text-green-700">
              <p className="font-semibold">{result.message}</p>
              {result.saved_places && result.saved_places.length > 0 && (
                <ul className="mt-2 text-sm space-y-1">
                  {result.saved_places.map((place: any, index: number) => (
                    <li key={index}>✓ {place.name}</li>
                  ))}
                </ul>
              )}
            </div>
          )}

          {/* Action Buttons */}
          <div className="flex gap-3 justify-end">
            <button
              onClick={handleClose}
              className="px-4 py-2 border border-gray-300 rounded-md text-gray-700 hover:bg-gray-50"
            >
              关闭
            </button>
            <button
              onClick={handleImport}
              disabled={loading || !inputText.trim()}
              className="px-6 py-2 bg-primary-600 text-white rounded-md hover:bg-primary-700 disabled:opacity-50 disabled:cursor-not-allowed"
            >
              {loading ? '导入中...' : '开始导入'}
            </button>
          </div>
        </div>
      </div>
    </div>
  )
}

