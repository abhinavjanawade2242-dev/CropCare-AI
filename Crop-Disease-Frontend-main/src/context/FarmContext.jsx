/* eslint-disable react-refresh/only-export-components */
import { createContext, useCallback, useContext, useEffect, useState } from 'react'
import {
  createFarm,
  fetchCurrentUser,
  fetchFarms,
  getAuthToken,
  loginUser,
  logoutUser,
  registerUser,
  requestAuthOtp,
  resetPasswordWithOtp,
  setAuthToken,
  verifyEmailOtp,
} from '../api/client'

const FARM_KEY = 'cropcare_active_farm'

const DEFAULT_FARMS = [
  {
    id: 1,
    name: 'Default Farm',
    owner_name: 'Grower',
    location: 'Karnataka',
    role: 'farmer',
    area_acres: 2.0,
  },
]

const FarmContext = createContext({
  farms: DEFAULT_FARMS,
  activeFarm: 'Default Farm',
  setActiveFarm: () => {},
  userRole: 'farmer',
  authUser: null,
  requestOtp: async () => null,
  verifyOtp: async () => null,
  resetPassword: async () => null,
  login: async () => null,
  register: async () => null,
  logout: () => {},
  addFarm: async () => null,
  refreshFarms: async () => {},
})

export function FarmProvider({ children }) {
  const [farms, setFarms] = useState(DEFAULT_FARMS)
  const [authUser, setAuthUser] = useState(null)
  const [activeFarm, setActiveFarmState] = useState(() => {
    try {
      return localStorage.getItem(FARM_KEY) || 'Default Farm'
    } catch {
      return 'Default Farm'
    }
  })

  const refreshFarms = useCallback(async () => {
    try {
      const data = await fetchFarms()
      if (Array.isArray(data?.farms) && data.farms.length > 0) {
        setFarms(data.farms)
      }
    } catch {
      // Keep local fallback cleanly when offline
    }
  }, [])

  useEffect(() => {
    let cancelled = false
    if (getAuthToken()) {
      fetchCurrentUser()
        .then((res) => {
          if (!cancelled && res?.user) {
            setAuthUser(res.user)
          }
        })
        .catch(() => {
          setAuthToken('')
        })
    }
    fetchFarms()
      .then((data) => {
        if (!cancelled && Array.isArray(data?.farms) && data.farms.length > 0) {
          setFarms(data.farms)
        }
      })
      .catch(() => {})
    return () => {
      cancelled = true
    }
  }, [])

  const setActiveFarm = useCallback((name) => {
    const clean = (name || 'Default Farm').trim() || 'Default Farm'
    setActiveFarmState(clean)
    try {
      localStorage.setItem(FARM_KEY, clean)
    } catch {
      // Ignore quota errors
    }
  }, [])

  const requestOtp = useCallback(async (payload) => requestAuthOtp(payload), [])
  const verifyOtp = useCallback(async (payload) => verifyEmailOtp(payload), [])
  const resetPassword = useCallback(async (payload) => resetPasswordWithOtp(payload), [])

  const login = useCallback(
    async ({ identifier, password }) => {
      const res = await loginUser({ identifier, password })
      if (res?.access_token) {
        setAuthToken(res.access_token)
      }
      if (res?.user) {
        setAuthUser(res.user)
      }
      await refreshFarms()
      return res?.user || null
    },
    [refreshFarms]
  )

  const register = useCallback(
    async (payload) => {
      const res = await registerUser(payload)
      if (res?.access_token) {
        setAuthToken(res.access_token)
      }
      if (res?.user) {
        setAuthUser(res.user)
      }
      await refreshFarms()
      return res?.user || null
    },
    [refreshFarms]
  )

  const logout = useCallback(async () => {
    try {
      await logoutUser()
    } catch {
      // Clear local session state even if offline
    }
    setAuthToken('')
    setAuthUser(null)
    refreshFarms()
  }, [refreshFarms])

  const verifiedRole =
    authUser?.role === 'admin'
      ? 'admin'
      : authUser?.role === 'agronomist' && authUser?.is_verified
        ? 'agronomist'
        : 'farmer'

  const addFarm = useCallback(
    async ({ name, owner_name = '', location = '', area_acres = 1.0 }) => {
      const res = await createFarm({
        name,
        owner_name,
        location,
        role: verifiedRole,
        area_acres: Number(area_acres) || 1.0,
      })
      await refreshFarms()
      if (res?.farm?.name) {
        setActiveFarm(res.farm.name)
      }
      return res?.farm || null
    },
    [refreshFarms, setActiveFarm, verifiedRole]
  )

  return (
    <FarmContext.Provider
      value={{
        farms,
        activeFarm,
        setActiveFarm,
        userRole: verifiedRole,
        authUser,
        requestOtp,
        verifyOtp,
        resetPassword,
        login,
        register,
        logout,
        addFarm,
        refreshFarms,
      }}
    >
      {children}
    </FarmContext.Provider>
  )
}

export function useFarm() {
  return useContext(FarmContext)
}
