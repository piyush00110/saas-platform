/** Dashboard overview page */

'use client';

import { 
  ShoppingBag, 
  Users, 
  CreditCard, 
  Package, 
  TrendingUp,
  ArrowUpRight,
  ArrowDownRight,
} from 'lucide-react';
import Link from 'next/link';
import { Card } from '@/components/ui/Card';
import { Button } from '@/components/ui/Button';
import { Badge } from '@/components/ui/Badge';
import { formatCurrency, formatNumber } from '@/lib/utils';

const stats = [
  {
    name: 'Total Orders',
    value: '1,234',
    change: '+12.5%',
    changeType: 'increase',
    icon: ShoppingBag,
    color: 'text-blue-500',
    bgColor: 'bg-blue-100 dark:bg-blue-900/30',
  },
  {
    name: 'Total Revenue',
    value: '₹12,45,678',
    change: '+8.2%',
    changeType: 'increase',
    icon: CreditCard,
    color: 'text-green-500',
    bgColor: 'bg-green-100 dark:bg-green-900/30',
  },
  {
    name: 'Active Customers',
    value: '2,890',
    change: '+5.1%',
    changeType: 'increase',
    icon: Users,
    color: 'text-purple-500',
    bgColor: 'bg-purple-100 dark:bg-purple-900/30',
  },
  {
    name: 'Products',
    value: '456',
    change: '+2.3%',
    changeType: 'increase',
    icon: Package,
    color: 'text-orange-500',
    bgColor: 'bg-orange-100 dark:bg-orange-900/30',
  },
];

const recentOrders = [
  { id: 'ORD-001', customer: 'Priya Sharma', email: 'priya@example.com', amount: 2499, status: 'delivered', date: '2024-01-15' },
  { id: 'ORD-002', customer: 'Rajesh Kumar', email: 'rajesh@example.com', amount: 1299, status: 'shipped', date: '2024-01-14' },
  { id: 'ORD-003', customer: 'Anita Desai', email: 'anita@example.com', amount: 3499, status: 'processing', date: '2024-01-14' },
  { id: 'ORD-004', customer: 'Vikram Singh', email: 'vikram@example.com', amount: 899, status: 'confirmed', date: '2024-01-13' },
  { id: 'ORD-005', customer: 'Neha Patel', email: 'neha@example.com', amount: 1999, status: 'pending', date: '2024-01-13' },
];

const topProducts = [
  { name: 'Organic Cotton T-Shirt', sales: 142, revenue: 283800 },
  { name: 'Handcrafted Leather Wallet', sales: 89, revenue: 267000 },
  { name: 'Organic Cotton Jeans', sales: 76, revenue: 228000 },
  { name: 'Ceramic Coffee Mug Set', sales: 156, revenue: 124800 },
  { name: 'Bamboo Cutting Board', sales: 203, revenue: 101500 },
];

export default function DashboardPage() {
  return (
    <div className="space-y-6">
      {/* Page Header */}
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold">Dashboard</h1>
          <p className="text-muted-foreground">Welcome back! Here's what's happening with your store.</p>
        </div>
        <div className="flex gap-2">
          <Button variant="outline">Export Report</Button>
          <Button>Refresh</Button>
        </div>
      </div>

      {/* Stats Cards */}
      <div className="grid gap-4 md:grid-cols-2 lg:grid-cols-4">
        {stats.map((stat) => (
          <Card key={stat.name} className="hover:shadow-lg transition-shadow">
            <div className="p-6">
              <div className="flex items-center justify-between">
                <div>
                  <p className="text-sm font-medium text-muted-foreground">{stat.name}</p>
                  <p className="text-2xl font-bold mt-1">{stat.value}</p>
                </div>
                <div className={cn('p-3 rounded-xl', stat.bgColor)}>
                  <stat.icon className={cn('h-6 w-6', stat.color)} />
                </div>
              </div>
              <div className="px-6 pb-6">
                <div className="flex items-center gap-2 text-sm">
                  {stat.changeType === 'increase' ? (
                    <ArrowUpRight className="h-4 w-4 text-green-500" />
                  ) : (
                    <ArrowDownRight className="h-4 w-4 text-red-500" />
                  )}
                  <span className={cn('font-medium', stat.changeType === 'increase' ? 'text-green-500' : 'text-red-500')}>
                    {stat.change}
                  </span>
                  <span className="text-muted-foreground">vs last month</span>
                </div>
              </div>
            </Card>
          ))}
        </div>

      {/* Charts & Recent Orders */}
      <div className="grid gap-6 lg:grid-cols-2">
        {/* Revenue Chart Placeholder */}
        <Card>
          <div className="p-6">
            <div className="flex items-center justify-between mb-6">
              <h3 className="text-lg font-semibold">Revenue Overview</h3>
              <select className="text-sm border border-input bg-background px-3 py-1.5 rounded-lg">
                <option>Last 7 days</option>
                <option>Last 30 days</option>
                <option>Last 90 days</option>
              </select>
            </div>
            <div className="h-64 flex items-center justify-center bg-muted/50 rounded-lg">
              <div className="text-center text-muted-foreground">
                <TrendingUp className="h-12 w-12 mx-auto mb-4 text-muted-foreground/50" />
                <p>Revenue chart would be rendered here</p>
                <p className="text-sm mt-2">Integrate with Recharts or Chart.js</p>
              </div>
            </div>
          </Card>

          {/* Top Products */}
          <Card>
            <div className="p-6">
              <h3 className="text-lg font-semibold mb-6">Top Products</h3>
              <div className="space-y-4">
                {topProducts.map((product, index) => (
                  <div key={index} className="flex items-center justify-between">
                    <div className="flex items-center gap-4">
                      <div className="w-8 h-8 rounded-lg bg-primary/10 flex items-center justify-center text-sm font-medium text-primary">
                        {index + 1}
                      </div>
                      <div>
                        <p className="font-medium">{product.name}</p>
                        <p className="text-sm text-muted-foreground">{formatNumber(product.sales)} units sold</p>
                      </div>
                    </div>
                    <div className="text-right">
                      <p className="font-semibold">{formatCurrency(product.revenue)}</p>
                      <p className="text-sm text-muted-foreground">{formatNumber(product.sales)} orders</p>
                    </div>
                  </div>
                ))}
              </div>
              <Link href="/dashboard/products" className="block text-center mt-4 text-sm text-primary hover:underline">
                View all products →
              </Link>
            </Card>
          </div>

        {/* Recent Orders */}
        <Card className="lg:col-span-2">
          <div className="p-6">
            <div className="flex items-center justify-between mb-6">
              <h3 className="text-lg font-semibold">Recent Orders</h3>
              <Link href="/dashboard/orders" className="text-sm text-primary hover:underline">
                View all →
              </Link>
            </div>
            <div className="overflow-x-auto">
              <table className="w-full">
                <thead>
                  <tr className="border-b text-sm text-muted-foreground">
                    <th className="text-left py-3 px-4">Order ID</th>
                    <th className="text-left py-3 px-4">Customer</th>
                    <th className="text-left py-3 px-4">Amount</th>
                    <th className="text-left py-3 px-4">Status</th>
                    <th className="text-left py-3 px-4">Date</th>
                  </tr>
                </thead>
                <tbody>
                  {recentOrders.map((order) => (
                    <tr key={order.id} className="border-b border-b/50">
                      <td className="py-4 px-4">
                        <code className="text-sm font-mono">{order.id}</code>
                      </td>
                      <td className="py-4 px-4">
                        <div>
                          <p className="font-medium">{order.customer}</p>
                          <p className="text-sm text-muted-foreground">{order.email}</p>
                        </div>
                      </td>
                      <td className="py-4 px-4 font-medium">{formatCurrency(order.amount * 100)}</td>
                      <td className="py-4 px-4">
                        <Badge variant={getStatusVariant(order.status)}>
                          {order.status.charAt(0).toUpperCase() + order.status.slice(1)}
                        </Badge>
                      </td>
                      <td className="py-4 px-4 text-sm text-muted-foreground">{order.date}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </Card>
        </div>
      </div>
    </div>
  );
}

function getStatusVariant(status: string) {
  const variants: Record<string, 'default' | 'secondary' | 'success' | 'warning' | 'error' | 'info'> = {
    delivered: 'success',
    shipped: 'info',
    processing: 'info',
    confirmed: 'info',
    pending: 'warning',
    cancelled: 'error',
    returned: 'warning',
    refunded: 'secondary',
  };
  return variants[status] || 'default';
}