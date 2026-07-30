'use client'

import React, { createContext, useContext, useState, useEffect, useCallback } from 'react'
import { useRouter } from 'next/navigation'
import apiClient from '@/lib/api-client'
import { getToken, setToken, removeToken, getUser, setUser, removeUser } from '@/lib/auth'
import type { User, LoginRequest, RegisterRequest } from '@/types/auth'

interface AuthContextType {
  user: User | null
  token: string | null
  loading: boolean
  login: (data: LoginRequest) => Promise<void>
  register: (data: RegisterRequest) => Promise<void>
  logout: () => void
}

const AuthContext = createContext<AuthContextType>({
  user: null, token: null, loading: true,
  login: async () => {}, register: async () => {}, logout: () => {},
})

export const useAuth = () => useContext(AuthContext)

export default function AuthProvider({ children }: { children: React.ReactNode }) {
  const [user, setUserState] = useState<User | null>(null)
  const [token, setTokenState] = useState<string | null>(null)
  const [loading, setLoading] = useState(true)
  const router = useRouter()

  useEffect(() => {
    const savedToken = getToken()
    const savedUser = getUser()
    if (savedToken && savedUser) {
      setTokenState(savedToken)
      setUserState(savedUser)
    }
    setLoading(false)
  }, [])

  const login = useCallback(async (data: LoginRequest) => {
    const res = await apiClient.post('/api/v1/auth/login', data)
    const { access_token, user: userData } = res.data
    setToken(access_token)
    setUser(userData)
    setTokenState(access_token)
    setUserState(userData)
    router.push('/dashboard')
  }, [router])

  const register = useCallback(async (data: RegisterRequest) => {
    const res = await apiClient.post('/api/v1/auth/register', data)
    const { access_token, user: userData } = res.data
    setToken(access_token)
    setUser(userData)
    setTokenState(access_token)
    setUserState(userData)
    router.push('/dashboard')
  }, [router])

  const logout = useCallback(() => {
    removeToken()
    removeUser()
    setTokenState(null)
    setUserState(null)
    router.push('/login')
  }, [router])

  return (
    <AuthContext.Provider value={{ user, token, loading, login, register, logout }}>
      {children}
    </AuthContext.Provider>
  )
}
