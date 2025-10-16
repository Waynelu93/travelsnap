import { BrowserRouter as Router, Routes, Route, Navigate } from 'react-router-dom'
import { AuthProvider, useAuth } from './contexts/AuthContext'
import Layout from './components/Layout'
import Login from './pages/Login'
import AuthCallback from './pages/AuthCallback'
import Dashboard from './pages/Dashboard'
import Places from './pages/Places'
import Upload from './pages/Upload'
import PhotoSets from './pages/PhotoSets'
import Generate from './pages/Generate'
import Gallery from './pages/Gallery'

function PrivateRoute({ children }: { children: React.ReactNode }) {
  const { token } = useAuth()
  return token ? <>{children}</> : <Navigate to="/login" />
}

function App() {
  return (
    <Router>
      <AuthProvider>
        <Routes>
          <Route path="/login" element={<Login />} />
          <Route path="/auth/callback" element={<AuthCallback />} />
          
          <Route element={<Layout />}>
            <Route path="/" element={<PrivateRoute><Dashboard /></PrivateRoute>} />
            <Route path="/places" element={<PrivateRoute><Places /></PrivateRoute>} />
            <Route path="/upload" element={<PrivateRoute><Upload /></PrivateRoute>} />
            <Route path="/photo-sets" element={<PrivateRoute><PhotoSets /></PrivateRoute>} />
            <Route path="/generate" element={<PrivateRoute><Generate /></PrivateRoute>} />
            <Route path="/gallery" element={<PrivateRoute><Gallery /></PrivateRoute>} />
          </Route>
        </Routes>
      </AuthProvider>
    </Router>
  )
}

export default App

