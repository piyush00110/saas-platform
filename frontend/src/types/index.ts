/** Frontend TypeScript types */

// User & Auth
export interface User {
  id: string;
  email: string;
  name: string;
  role: 'super_admin' | 'store_admin' | 'customer';
  status: 'active' | 'suspended' | 'banned' | 'pending_verification';
  email_verified_at?: string;
  avatar_url?: string;
  phone?: string;
  timezone: string;
  locale: string;
  last_login_at?: string;
  created_at: string;
  updated_at: string;
}

export interface AuthTokens {
  access_token: string;
  refresh_token: string;
  token_type: 'bearer';
  expires_in: number;
  user: User;
}

// Plans
export interface Plan {
  id: string;
  name: string;
  slug: string;
  description?: string;
  price_inr: number;
  billing_cycle: 'monthly' | 'yearly';
  max_products: number;
  max_storage_mb: number;
  max_orders_per_month: number;
  max_staff_accounts: number;
  features: Record<string, any>;
  is_active: boolean;
  is_popular: boolean;
  sort_order: number;
  trial_days: number;
  created_at: string;
  updated_at: string;
}

export interface PlanWithSubscription extends Plan {
  subscription?: Subscription;
}

// Stores
export interface Store {
  id: string;
  owner_id: string;
  subscription_id?: string;
  name: string;
  slug: string;
  custom_domain?: string;
  domain_status: 'pending' | 'active' | 'failed' | 'revoked';
  domain_verified_at?: string;
  domain_ssl_enabled: boolean;
  theme_config: ThemeConfig;
  seo: SEOConfig;
  currency: string;
  timezone: string;
  locale: string;
  is_live: boolean;
  maintenance_mode: boolean;
  total_orders: number;
  total_revenue: number;
  created_at: string;
  updated_at: string;
}

export interface ThemeConfig {
  colors: {
    primary: string;
    secondary: string;
    accent: string;
    background?: string;
    surface?: string;
    text?: string;
    text_muted?: string;
    border?: string;
  };
  typography: {
    heading: string;
    body: string;
  };
  border_radius: 'none' | 'sm' | 'md' | 'lg' | 'full';
  button_style: 'rounded' | 'square' | 'pill';
  layout?: 'modern' | 'classic' | 'minimal';
}

export interface SEOConfig {
  meta_title?: string;
  meta_description?: string;
  og_title?: string;
  og_description?: string;
  og_image?: string;
  twitter_card?: string;
  canonical_url?: string;
  robots?: string;
  structured_data?: Record<string, any>;
}

// Categories
export interface Category {
  id: string;
  store_id: string;
  parent_id?: string;
  name: string;
  slug: string;
  description?: string;
  image_url?: string;
  sort_order: number;
  is_active: boolean;
  seo: SEOConfig;
  created_at: string;
  updated_at: string;
  children?: Category[];
}

// Products
export interface ProductVariant {
  name: string;
  sku?: string;
  price: number;
  compare_at_price?: number;
  quantity: number;
  attributes: Record<string, string>;
  image_url?: string;
  is_active: boolean;
}

export interface Product {
  id: string;
  store_id: string;
  category_id?: string;
  name: string;
  slug: string;
  description?: string;
  short_description?: string;
  price: number;
  compare_at_price?: number;
  cost_price?: number;
  sku?: string;
  barcode?: string;
  track_inventory: boolean;
  quantity: number;
  low_stock_threshold: number;
  allow_backorder: boolean;
  variants: ProductVariant[];
  images: string[];
  category?: Category;
  is_active: boolean;
  is_featured: boolean;
  seo: SEOConfig;
  published_at?: string;
  created_at: string;
  updated_at: string;
}

// Orders
export type OrderStatus = 
  | 'pending' 
  | 'confirmed' 
  | 'processing' 
  | 'packed' 
  | 'shipped' 
  | 'delivered' 
  | 'cancelled' 
  | 'returned' 
  | 'refunded';

export type PaymentStatus = 
  | 'pending' 
  | 'paid' 
  | 'failed' 
  | 'refunded' 
  | 'partially_refunded';

export type PaymentMode = 'razorpay' | 'cod' | 'bank_transfer';

export interface OrderAddress {
  name: string;
  phone: string;
  address_line1: string;
  address_line2?: string;
  city: string;
  state: string;
  postal_code: string;
  country: string;
}

export interface OrderItem {
  product_id: string;
  product_name: string;
  product_slug: string;
  variant_name?: string;
  variant_attributes: Record<string, string>;
  quantity: number;
  price: number;
  total: number;
  image_url?: string;
}

export interface Order {
  id: string;
  store_id: string;
  order_number: string;
  customer_email: string;
  customer_name: string;
  customer_phone?: string;
  billing_address: OrderAddress;
  shipping_address: OrderAddress;
  items: OrderItem[];
  subtotal: number;
  discount_amount: number;
  shipping_amount: number;
  tax_amount: number;
  total_amount: number;
  currency: string;
  order_status: OrderStatus;
  payment_status: PaymentStatus;
  payment_mode?: PaymentMode;
  payment_id?: string;
  razorpay_order_id?: string;
  razorpay_payment_id?: string;
  coupon_code?: string;
  coupon_discount: number;
  customer_note?: string;
  internal_note?: string;
  tracking_number?: string;
  tracking_url?: string;
  shipped_at?: string;
  delivered_at?: string;
  cancelled_at?: string;
  cancellation_reason?: string;
  created_at: string;
  updated_at: string;
}

export interface OrderStatusHistory {
  id: string;
  order_id: string;
  from_status?: OrderStatus;
  to_status: OrderStatus;
  changed_by?: string;
  note?: string;
  created_at: string;
}

// Subscriptions
export type SubscriptionStatus = 
  | 'active' 
  | 'past_due' 
  | 'cancelled' 
  | 'expired' 
  | 'trialing' 
  | 'paused';

export interface Subscription {
  id: string;
  user_id: string;
  plan_id: string;
  status: SubscriptionStatus;
  current_period_start: string;
  current_period_end: string;
  trial_end?: string;
  cancelled_at?: string;
  cancel_at_period_end: boolean;
  provider_subscription_id?: string;
  provider_customer_id?: string;
  products_used: number;
  storage_used_mb: number;
  orders_this_month: number;
  staff_count: number;
  created_at: string;
  updated_at: string;
}

// Coupons
export interface Coupon {
  id: string;
  store_id?: string;
  code: string;
  name: string;
  description?: string;
  discount_type: 'percentage' | 'fixed_amount';
  discount_value: number;
  min_order_amount: number;
  max_discount_amount?: number;
  usage_limit?: number;
  usage_count: number;
  per_customer_limit: number;
  starts_at: string;
  expires_at?: string;
  is_active: boolean;
  applicable_products: string[];
  applicable_categories: string[];
  created_at: string;
  updated_at: string;
}

// Payments
export interface PlatformPayment {
  id: string;
  user_id: string;
  subscription_id?: string;
  order_id?: string;
  amount: number;
  currency: string;
  provider: string;
  provider_payment_id?: string;
  provider_order_id?: string;
  status: PaymentStatus;
  payload: Record<string, any>;
  processed_at?: string;
  created_at: string;
}

// Analytics
export interface StoreAnalyticsDaily {
  id: string;
  store_id: string;
  date: string;
  visitors: number;
  sessions: number;
  pageviews: number;
  orders_count: number;
  revenue: number;
  conversion_rate?: number;
  avg_order_value?: number;
}

export interface PlatformAnalyticsDaily {
  id: string;
  date: string;
  total_users: number;
  new_users: number;
  active_stores: number;
  new_stores: number;
  total_orders: number;
  total_revenue: number;
  mrr: number;
  arr: number;
  churned_stores: number;
}

// API Responses
export interface PaginatedResponse<T> {
  items: T[];
  total: number;
  page: number;
  per_page: number;
  total_pages: number;
  has_next: boolean;
  has_prev: boolean;
}

export interface ApiError {
  error: {
    code: string;
    message: string;
    details: Record<string, any>;
  };
}

export interface ApiSuccess<T> {
  success: true;
  message: string;
  data: T;
}

// Form Types
export interface LoginForm {
  email: string;
  password: string;
  remember_me?: boolean;
}

export interface RegisterForm {
  email: string;
  password: string;
  name: string;
  phone?: string;
}

export interface StoreForm {
  name: string;
  slug: string;
  theme_config: ThemeConfig;
  seo: SEOConfig;
}

export interface ProductForm {
  name: string;
  slug: string;
  description?: string;
  short_description?: string;
  price: number;
  compare_at_price?: number;
  cost_price?: number;
  sku?: string;
  barcode?: string;
  track_inventory: boolean;
  quantity: number;
  low_stock_threshold: number;
  allow_backorder: boolean;
  variants: ProductVariant[];
  images: string[];
  category_id?: string;
  is_active: boolean;
  is_featured: boolean;
  seo: SEOConfig;
}

export interface CategoryForm {
  name: string;
  slug: string;
  description?: string;
  image_url?: string;
  parent_id?: string;
  sort_order: number;
  is_active: boolean;
  seo: SEOConfig;
}

// UI State
export interface Toast {
  id: string;
  type: 'success' | 'error' | 'warning' | 'info' | 'loading';
  message: string;
  duration?: number;
}

export interface ModalProps {
  isOpen: boolean;
  onClose: () => void;
  title?: string;
  children: React.ReactNode;
  size?: 'sm' | 'md' | 'lg' | 'xl' | 'full';
}

export interface TableColumn<T> {
  key: string;
  header: string;
  render?: (item: T) => React.ReactNode;
  sortable?: boolean;
  className?: string;
}

export interface SelectOption {
  value: string;
  label: string;
  disabled?: boolean;
}