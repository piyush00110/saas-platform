/** Super Admin Overview Page */

'use client';

import { 
  Users, 
  Store, 
  ShoppingBag, 
  CreditCard, 
  TrendingUp,
  DollarSign,
  Activity,
  ArrowUpRight,
  ArrowDownRight,
  Globe,
} from 'lucide-react';
import Link from 'next/link';
import { Card } from '@/components/ui/Card';
import { Button } from '@/components/ui/Button';
import { Badge } from '@/components/ui/Badge';
import { Table } from '@/components/ui/Table';
import { formatCurrency, formatNumber } from '@/lib/utils';

const stats = [
  {
    name: 'Total Users',
    value: '12,345',
    change: '+12.5%',
    changeType: 'increase',
    icon: Users,
    color: 'text-blue-500',
    bgColor: 'bg-blue-100 dark:bg-blue-900/30',
  },
  {
    name: 'Active Stores',
    value: '8,932',
    change: '+8.2%',
    changeType: 'increase',
    icon: Store,
    color: 'text-green-500',
    bgColor: 'bg-green-100 dark:bg-green-900/30',
  },
  {
    name: 'Total Orders',
    value: '1,234,567',
    change: '+15.3%',
    changeType: 'increase',
    icon: ShoppingBag,
    color: 'text-purple-500',
    bgColor: 'bg-purple-100 dark:bg-purple-900/30',
  },
  {
    name: 'Monthly Revenue',
    value: '₹12.4 Cr',
    change: '+22.1%',
    changeType: 'increase',
    icon: DollarSign,
    color: 'text-orange-500',
    bgColor: 'bg-orange-100 dark:bg-orange-900/30',
  },
];

const recentStores = [
  { id: 'store-001', name: 'Fashion Forward', owner: 'Priya Sharma', plan: 'Growth', status: 'active', domain: 'fashion-forward.shopflow.io', created: '2024-01-15' },
  { id: 'store-002', name: 'TechGadgets Pro', owner: 'Rajesh Kumar', plan: 'Scale', status: 'active', domain: 'techgadgetspro.com', created: '2024-01-14' },
  { id: 'store-003', name: 'Home Decor Hub', owner: 'Anita Desai', plan: 'Starter', status: 'active', domain: 'homedecorhub.shopflow.io', created: '2024-01-13' },
  { id: 'store-004', name: 'Organic Living', owner: 'Vikram Singh', plan: 'Growth', status: 'trial', domain: 'organicliving.shopflow.io', created: '2024-01-13' },
  { id: 'store-005', name: 'Pet Paradise', owner: 'Neha Patel', plan: 'Starter', status: 'active', domain: 'petparadise.shopflow.io', created: '2024-01-12' },
];

const recentUsers = [
  { id: 'user-001', name: 'Amit Shah', email: 'amit@example.com', role: 'store_admin', status: 'active', store: 'Fashion Forward', joined: '2024-01-15' },
  { id: 'user-002', name: 'Sneha Reddy', email: 'sneha@example.com', role: 'store_admin', status: 'active', store: 'TechGadgets Pro', joined: '2024-01-14' },
  { id: 'user-003', name: 'Karan Mehta', email: 'karan@example.com', role: 'customer', status: 'active', store: '-', joined: '2024-01-14' },
  { id: 'user-004', name: 'Divya Nair', email: 'divya@example.com', role: 'store_admin', status: 'trial', store: 'Organic Living', joined: '2024-01-13' },
  { id: 'user-005', name: 'Rohit Gupta', email: 'rohit@example.com', role: 'customer', status: 'pending', store: '-', joined: '2024-01-12' },
];

const platformStats = [
  { date: '2024-01-01', users: 10200, stores: 7800, orders: 1200000, revenue: 105000000 },
  { date: '2024-01-08', users: 10800, stores: 8100, orders: 1215000, revenue: 110000000 },
  { date: '2024-01-15', users: 11500, stores: 8500, orders: 1230000, revenue: 118000000 },
  { date: '2024-01-22', users: 12000, stores: 8750, orders: 1240000, revenue: 121000000 },
  { date: '2024-01-29', users: 12345, stores: 8932, orders: 1234567, revenue: 124000000 },
];

export default function SuperAdminOverviewPage() {
  return (
    <div className="space-y-6">
      {/* Page Header */}
      <div className="flex flex-col sm:flex-row sm:items-center sm:justify-between gap-4">
        <div>
          <h1 className="text-2xl font-bold">Platform Overview</h1>
          <p className="text-muted-foreground">Real-time platform metrics and insights.</p>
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

        {/* Charts & Tables */}
        <div className="grid gap-6 lg:grid-cols-3">
          {/* Revenue Chart */}
          <Card className="lg:col-span-2">
            <div className="p-6">
              <div className="flex items-center justify-between mb-6">
                <h3 className="text-lg font-semibold">Platform Revenue</h3>
                <select className="text-sm border border-input bg-background px-3 py-1.5 rounded-lg">
                  <option>Last 7 days</option>
                  <option>Last 30 days</option>
                  <option>Last 90 days</option>
                </select>
              </div>
              <div className="h-80 flex items-center justify-center bg-muted/50 rounded-lg">
                <div className="text-center text-muted-foreground">
                  <TrendingUp className="h-12 w-12 mx-auto mb-4 text-muted-foreground/50" />
                  <p>Revenue chart would be rendered here</p>
                  <p className="text-sm mt-2">Integrate with Recharts or Chart.js</p>
                </div>
              </div>
            </Card>

            {/* Platform Health */}
            <Card>
              <div className="p-6">
                <h3 className="text-lg font-semibold mb-4 flex items-center gap-2">
                  <Activity className="h-5 w-5" /> Platform Health
                </h3>
                <div className="space-y-4">
                  <div className="flex items-center justify-between p-4 bg-green-50 dark:bg-green-900/20 rounded-lg">
                    <div className="flex items-center gap-3">
                      <div className="w-3 h-3 rounded-full bg-green-500" />
                      <div>
                        <p className="font-medium">API Status</p>
                        <p className="text-sm text-muted-foreground">All systems operational</p>
                      </div>
                    </div>
                    <Badge variant="success">Healthy</Badge>
                  </div>
                  <div className="flex items-center justify-between p-4 bg-green-50 dark:bg-green-900/20 rounded-lg">
                    <div className="flex items-center gap-3">
                      <div className="w-3 h-3 rounded-full bg-green-500" />
                      <div>
                        <p className="font-medium">Database</p>
                        <p className="text-sm text-muted-foreground">Connection pool: 45/100</p>
                      </div>
                    </div>
                    <Badge variant="success">Normal</Badge>
                  </div>
                  <div className="flex items-center justify-between p-4 bg-green-50 dark:bg-green-900/20 rounded-lg">
                    <div className="flex items-center gap-3">
                      <div className="w-3 h-3 rounded-full bg-green-500" />
                      <div>
                        <p className="font-medium">Payment Gateway</p>
                        <p className="text-sm text-muted-foreground">Razorpay: Operational</p>
                      </div>
                    </div>
                    <Badge variant="success">Active</Badge>
                  </div>
                  <div className="flex items-center justify-between p-4 bg-yellow-50 dark:bg-yellow-900/20 rounded-lg">
                    <div className="flex items-center gap-3">
                      <div className="w-3 h-3 rounded-full bg-yellow-500" />
                      <div>
                        <p className="font-medium">Background Jobs</p>
                        <p className="text-sm text-muted-foreground">Queue: 23 pending</p>
                      </div>
                    </div>
                    <Badge variant="warning">Busy</Badge>
                  </div>
                </div>
              </Card>
            </div>

            {/* Recent Stores & Users */}
            <div className="grid gap-6 lg:grid-cols-2">
              {/* Recent Stores */}
              <Card>
                <div className="p-6">
                  <div className="flex items-center justify-between mb-6">
                    <h3 className="text-lg font-semibold">Recent Stores</h3>
                    <Link href="/super-admin/stores" className="text-sm text-primary hover:underline">View all →</Link>
                  </div>
                  <Table
                    columns={[
                      { key: 'name', header: 'Store', render: (row) => (
                        <div>
                          <p className="font-medium">{row.name}</p>
                          <p className="text-sm text-muted-foreground">{row.owner}</p>
                        </div>
                      )},
                      { key: 'plan', header: 'Plan' },
                      { key: 'status', header: 'Status', render: (row) => (
                        <Badge variant={getStatusVariant(row.status)}>{row.status}</Badge>
                      )},
                      { key: 'domain', header: 'Domain' },
                      { key: 'created', header: 'Created' },
                    ]}
                    data={recentStores}
                    keyExtractor={(row) => row.id}
                  />
                </Card>

                {/* Recent Users */}
                <Card>
                  <div className="p-6">
                    <div className="flex items-center justify-between mb-6">
                      <h3 className="text-lg font-semibold">Recent Users</h3>
                      <Link href="/super-admin/users" className="text-sm text-primary hover:underline">View all →</Link>
                    </div>
                    <Table
                      columns={[
                        { key: 'name', header: 'User', render: (row) => (
                          <div>
                            <p className="font-medium">{row.name}</p>
                            <p className="text-sm text-muted-foreground">{row.email}</p>
                          </div>
                        )},
                        { key: 'role', header: 'Role' },
                        { key: 'status', header: 'Status', render: (row) => (
                          <Badge variant={getStatusVariant(row.status)}>{row.status}</Badge>
                        )},
                        { key: 'store', header: 'Store' },
                        { key: 'joined', header: 'Joined' },
                      ]}
                      data={recentUsers}
                      keyExtractor={(row) => row.id}
                    />
                  </Card>
                </div>
              </div>

              {/* Platform Growth */}
              <Card className="lg:col-span-3">
                <div className="p-6">
                  <h3 className="text-lg font-semibold mb-6 flex items-center gap-2">
                    <TrendingUp className="h-5 w-5" /> Platform Growth (Last 30 Days)
                  </h3>
                  <div className="overflow-x-auto">
                    <table className="w-full">
                      <thead>
                        <tr className="border-b text-sm text-muted-foreground">
                          <th className="text-left py-3 px-4">Date</th>
                          <th className="text-right py-3 px-4">Users</th>
                          <th className="text-right py-3 px-4">Stores</th>
                          <th className="text-right py-3 px-4">Orders</th>
                          <th className="text-right py-3 px-4">Revenue</th>
                        </tr>
                      </thead>
                      <tbody>
                        {platformStats.map((stat) => (
                          <tr key={stat.date} className="border-b border-b/50">
                            <td className="py-4 px-4">{stat.date}</td>
                            <td className="py-4 px-4 text-right font-medium">{formatNumber(stat.users)}</td>
                            <td className="py-4 px-4 text-right font-medium">{formatNumber(stat.stores)}</td>
                            <td className="py-4 px-4 text-right font-medium">{formatNumber(stat.orders)}</td>
                            <td className="py-4 px-4 text-right font-medium">{formatCurrency(stat.revenue * 100)}</td>
                          </tr>
                        ))}
                      </tbody>
                    </table>
                  </div>
                </Card>
              </div>
            </div>
          </div>
        </div>
      </div>
    </div>
  );
}

function getStatusVariant(status: string) {
  const variants: Record<string, 'default' | 'secondary' | 'success' | 'warning' | 'error' | 'info'> = {
    active: 'success',
    trial: 'info',
    pending: 'warning',
    suspended: 'error',
    banned: 'error',
  };
  return variants[status] || 'default';
}