export interface LoginRequest {
  email: string;
  password: string;
}

export interface AuthResponse {
  token: string;
  refresh_token: string;
  user: User;
}

export interface User {
  id: string;
  username: string;
  email: string;
  active: boolean;
  role: string;
  has_github_linked: boolean;
  github_username?: string;
  github_email?: string;
  avatar_url?: string;
  created_at: string;
  updated_at: string;
}

export interface AuthState {
  user: User | null;
  isAuthenticated: boolean;
  isLoading: boolean;
  isHydrated: boolean;
  login: (token: string, refresh_token: string, user: User) => void;
  logout: () => void;
  setLoading: (loading: boolean) => void;
  setHydrated: (hydrated: boolean) => void;
  setIsAuthenticated: (isAuthenticated: boolean) => void;
}
