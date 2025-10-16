import { createContext, useContext, useState, useEffect, ReactNode } from 'react'
import { apiClient } from '../services/api'

interface User {
  id: number
  email: string
  name: string
  picture: string
}

interface AuthContextType {
  token: string | null
  user: User | null
  setToken: (token: string | null) => void
  logout: () => void
}

const AuthContext = createContext<AuthContextType | undefined>(undefined)

export function AuthProvider({ children }: { children: ReactNode }) {
  const [token, setTokenState] = useState<string | null>(() => {
    const savedToken = localStorage.getItem('token')
    // Set the authorization header immediately on initialization
    if (savedToken) {
      apiClient.defaults.headers.common['Authorization'] = `Bearer ${savedToken}`
    }
    return savedToken
  })
  const [user, setUser] = useState<User | null>(null)

  const setToken = (newToken: string | null) => {
    setTokenState(newToken)
    if (newToken) {
      localStorage.setItem('token', newToken)
      apiClient.defaults.headers.common['Authorization'] = `Bearer ${newToken}`
    } else {
      localStorage.removeItem('token')
      delete apiClient.defaults.headers.common['Authorization']
    }
  }

  const logout = () => {
    setToken(null)
    setUser(null)
  }

  useEffect(() => {
    if (token) {
      // Fetch user profile
      apiClient.get('/api/auth/profile')
        .then(response => setUser(response.data))
        .catch((error) => {
          console.error('Failed to fetch user profile:', error)
          console.error('Response:', error.response?.data)
          // Token might be invalid, clear it
          logout()
        })
    }
  }, [token])

  return (
    <AuthContext.Provider value={{ token, user, setToken, logout }}>
      {children}
    </AuthContext.Provider>
  )
}

export function useAuth() {
  const context = useContext(AuthContext)
  if (context === undefined) {
    throw new Error('useAuth must be used within an AuthProvider')
  }
  return context
}

