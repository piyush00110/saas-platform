/** Auth utilities */

import { getSession, signIn, signOut } from 'next-auth/react';
import { useSession } from 'next-auth/react';
import { useRouter } from 'next/navigation';
import { useEffect } from 'react';
import type { User } from '@/types';

// Get current session on server
export async function getServerSession() {
  return await getSession();
}

// Get current user on client
export function useUser(): { user: User | null; isLoading: boolean } {
  const { data: session, status } = useSession();
  
  return {
    user: session?.user as User | null,
    isLoading: status === 'loading',
  };
}

// Require authentication
export function useRequireAuth(redirectTo: string = '/login') {
  const { user, isLoading } = useUser();
  const router = useRouter();
  
  useEffect(() => {
    if (!isLoading && !user) {
      router.push(redirectTo);
    }
  }, [user, isLoading, router, redirectTo]);
  
  return { user, isLoading };
}

// Require specific role
export function useRequireRole(roles: string[], redirectTo: string = '/') {
  const { user, isLoading } = useUser();
  const router = useRouter();
  
  useEffect(() => {
    if (!isLoading) {
      if (!user) {
        router.push('/login');
      } else if (!roles.includes(user.role)) {
        router.push(redirectTo);
      }
    }
  }, [user, isLoading, router, roles, redirectTo]);
  
  return { user, isLoading, hasRole: user ? roles.includes(user.role) : false };
}

// Check if user is super admin
export function useIsSuperAdmin() {
  const { user } = useUser();
  return user?.role === 'super_admin';
}

// Check if user is store admin
export function useIsStoreAdmin() {
  const { user } = useUser();
  return user?.role === 'store_admin' || user?.role === 'super_admin';
}

// Login function
export async function login(email: string, password: string, callbackUrl?: string) {
  const result = await signIn('credentials', {
    email,
    password,
    redirect: false,
    callbackUrl: callbackUrl || '/dashboard',
  });
  
  if (result?.error) {
    throw new Error(result.error);
  }
  
  return result;
}

// Register function
export async function register(data: {
  email: string;
  password: string;
  name: string;
  phone?: string;
}) {
  const response = await fetch('/api/auth/register', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify(data),
  });
  
  if (!response.ok) {
    const error = await response.json();
    throw new Error(error.error?.message || 'Registration failed');
  }
  
  return response.json();
}

// Logout function
export async function logout(callbackUrl?: string) {
  await signOut({ callbackUrl: callbackUrl || '/' });
}

// Get access token
export async function getAccessToken(): Promise<string | null> {
  const session = await getSession();
  return session?.accessToken || null;
}

// Refresh token
export async function refreshAccessToken(): Promise<string | null> {
  const session = await getSession();
  if (!session?.refreshToken) return null;
  
  const response = await fetch('/api/auth/refresh', {
    method: 'POST',
    headers: { 'Content-Type': 'application/json' },
    body: JSON.stringify({ refresh_token: session.refreshToken }),
  });
  
  if (!response.ok) return null;
  
  const data = await response.json();
  return data.access_token;
}

// Check permission
export function hasPermission(user: User | null, permission: string): boolean {
  if (!user) return false;
  
  // Super admin has all permissions
  if (user.role === 'super_admin') return true;
  
  // Store admin permissions
  if (user.role === 'store_admin') {
    const storeAdminPermissions = [
      'store:read',
      'store:write',
      'products:read',
      'products:write',
      'orders:read',
      'orders:write',
      'categories:read',
      'categories:write',
      'coupons:read',
      'coupons:write',
      'analytics:read',
    ];
    return storeAdminPermissions.includes(permission);
  }
  
  return false;
}

// Get user's store ID
export function getUserStoreId(user: User | null): string | null {
  // This would typically come from the session or user metadata
  // For now, return null and let the store context handle it
  return null;
}