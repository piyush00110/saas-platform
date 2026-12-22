/** Dashboard layout with sidebar */

'use client';

import { useState } from 'react';
import Link from 'next/link';
import { usePathname } from 'next/navigation';
import { 
  LayoutDashboard, 
  Store, 
  Package, 
  ShoppingBag, 
  Users, 
  Settings, 
  BarChart,
  CreditCard,
  Globe,
  Bell,
  Menu,
  X,
  ChevronLeft,
  ChevronRight,
  LogOut,
} from 'lucide-react';
import { Button } from '@/components/ui/Button';
import { Avatar, AvatarFallback } from '@/components/ui/Avatar';
import { DropdownMenu, DropdownItem } from '@/components/ui/Dropdown';
import { cn } from '@/lib/utils';
import { useAuth } from '@/lib/auth';

const navigation = [
  { name: 'Dashboard', href: '/dashboard', icon: LayoutDashboard },
  { name: 'Store', href: '/dashboard/store', icon: Store },
  { name: 'Products', href: '/dashboard/products', icon: Package },
  { name: 'Orders', href: '/dashboard/orders', icon: ShoppingBag },
  { name: 'Customers', href: '/dashboard/customers', icon: Users },
  { name: 'Analytics', href: '/dashboard/analytics', icon: BarChart },
  { name: 'Payments', href: '/dashboard/payments', icon: CreditCard },
  { name: 'Domains', href: '/dashboard/domains', icon: Globe },
  { name: 'Settings', href: '/dashboard/settings', icon: Settings },
];

export default function DashboardLayout({ children }: { children: React.ReactNode }) {
  const pathname = usePathname();
  const [sidebarOpen, setSidebarOpen] = useState(false);
  const [collapsed, setCollapsed] = useState(false);
  const { user } = useAuth();
  
  const userMenuItems: DropdownItem[] = [
    { label: 'Profile', icon: <User className="h-4 w-4" />, onClick: () => {} },
    { label: 'Settings', icon: <Settings className="h-4 w-4" />, onClick: () => {} },
    { label: 'Switch Store', icon: <Globe className="h-4 w-4" />, onClick: () => {} },
    { label: 'Logout', icon: <LogOut className="h-4 w-4" />, onClick: () => {}, dangerous: true },
  ];

  return (
    <div className="min-h-screen bg-background">
      {/* Mobile sidebar overlay */}
      {sidebarOpen && (
        <div 
          className="fixed inset-0 z-40 bg-black/50 lg:hidden"
          onClick={() => setSidebarOpen(false)}
          aria-hidden="true"
        />
      )}

      {/* Sidebar */}
      <aside
        className={cn(
          'fixed left-0 top-0 z-50 h-screen bg-card border-r transition-all duration-300 lg:relative lg:z-auto',
          collapsed ? 'w-16' : 'w-64'
        )}
      >
        {/* Logo */}
        <div className={cn('flex h-16 items-center justify-between px-4 border-b', collapsed && 'justify-center')}>
          <Link href="/dashboard" className="flex items-center gap-2 font-bold text-xl">
            <Store className="h-8 w-8 text-primary" />
            {!collapsed && <span>ShopFlow</span>}
          </Link>
          {!collapsed && (
            <Button
              variant="ghost"
              size="icon"
              onClick={() => setCollapsed(!collapsed)}
              className="h-8 w-8"
              aria-label={collapsed ? 'Expand sidebar' : 'Collapse sidebar'}
            >
              {collapsed ? <ChevronRight className="h-4 w-4" /> : <ChevronLeft className="h-4 w-4" />}
            </Button>
          )}
        </div>

        {/* Navigation */}
        <nav className="flex-1 p-4 space-y-1 overflow-y-auto" aria-label="Main navigation">
          {navigation.map((item) => {
            const isActive = pathname === item.href || pathname.startsWith(item.href + '/');
            return (
              <Link
                key={item.name}
                href={item.href}
                className={cn(
                  'flex items-center gap-3 px-3 py-2.5 rounded-lg text-sm font-medium transition-colors',
                  isActive
                    ? 'bg-primary text-primary-foreground'
                    : 'text-muted-foreground hover:bg-accent hover:text-accent-foreground',
                  )}
                >
                  <item.icon className="h-5 w-5 shrink-0" aria-hidden="true" />
                  {!collapsed && <span>{item.name}</span>}
                </Link>
              );
            })}
        </nav>

        {/* User menu */}
        <div className={cn('p-4 border-t', collapsed && 'justify-center')}>
          <DropdownMenu
            trigger={
              <Button
                variant="ghost"
                className={cn('w-full justify-start gap-3', collapsed && 'justify-center px-2')}
              >
                <Avatar className="h-8 w-8">
                  <AvatarFallback>{user?.name?.charAt(0).toUpperCase() || 'U'}</AvatarFallback>
                </Avatar>
                {!collapsed && (
                  <div className="flex-1 text-left min-w-0">
                    <p className="text-sm font-medium truncate">{user?.name}</p>
                    <p className="text-xs text-muted-foreground truncate">{user?.email}</p>
                  </div>
                )}
              </Button>
            }
            items={[
              { label: 'Profile', icon: <User className="h-4 w-4" />, onClick: () => {} },
              { label: 'Settings', icon: <Settings className="h-4 w-4" />, onClick: () => {} },
              { label: 'Switch Store', icon: <Globe className="h-4 w-4" />, onClick: () => {} },
              { label: 'Logout', icon: <LogOut className="h-4 w-4" />, onClick: () => {}, dangerous: true },
            ]}
          />
        </div>
      </aside>

      {/* Mobile menu button */}
      <button
        className="lg:hidden fixed bottom-4 right-4 z-50"
        onClick={() => setSidebarOpen(true)}
        aria-label="Open menu"
      >
        <Button size="lg" className="rounded-full h-14 w-14 shadow-lg">
          <Menu className="h-6 w-6" />
        </Button>
      </button>

      {/* Main content */}
      <main
        className={cn(
          'lg:ml-64 transition-all duration-300 min-h-screen',
          collapsed ? 'lg:ml-16' : ''
        )}
      >
        {/* Top bar */}
        <header className="sticky top-0 z-30 h-16 bg-background/95 backdrop-blur-sm border-b">
          <div className="container h-full flex items-center justify-between px-4">
            <div className="flex items-center gap-4">
              <h1 className="text-xl font-semibold">
                {navigation.find(n => pathname === n.href || pathname.startsWith(n.href + '/'))?.name || 'Dashboard'}
              </h1>
            </div>
            
            <div className="flex items-center gap-4">
              <Button variant="ghost" size="icon" className="relative">
                <Bell className="h-5 w-5" />
                <span className="absolute top-1 right-1 h-2 w-2 bg-red-500 rounded-full" />
              </Button>
              
              <div className="hidden sm:block w-px h-6 bg-border" />
              
              <DropdownMenu
                trigger={
                  <Button variant="ghost" className="gap-2">
                    <Avatar className="h-8 w-8">
                      <AvatarFallback>U</AvatarFallback>
                    </Avatar>
                    <span className="hidden sm:block">User</span>
                  </Button>
                }
                items={[
                  { label: 'Profile', icon: <User className="h-4 w-4" />, onClick: () => {} },
                  { label: 'Settings', icon: <Settings className="h-4 w-4" />, onClick: () => {} },
                  { label: 'Logout', icon: <LogOut className="h-4 w-4" />, onClick: () => {}, dangerous: true },
                ]}
              />
            </div>
          </div>
        </header>

        {/* Page content */}
        <div className="container py-6">
          {children}
        </div>
      </main>
    </div>
  );
}