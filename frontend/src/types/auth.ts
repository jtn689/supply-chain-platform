export interface User {
  id: string
  tenant_id: string
  username: string
  display_name?: string
  phone?: string
  email?: string
  role_id: string
  status: string
  created_at: string
  updated_at: string
}

export interface LoginRequest {
  username: string
  password: string
}

export interface RegisterRequest {
  username: string
  password: string
  display_name?: string
  phone?: string
  email?: string
}

export interface AuthResponse {
  access_token: string
  token_type: string
  user: User
}
