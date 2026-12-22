/** Badge component */

import { HTMLAttributes, forwardRef } from 'react';
import { clsx } from 'clsx';

export interface BadgeProps extends HTMLAttributes<HTMLSpanElement> {
  variant?: 'default' | 'secondary' | 'outline' | 'success' | 'warning' | 'error' | 'info';
  size?: 'sm' | 'md' | 'lg';
  dot?: boolean;
}

export const Badge = forwardRef<HTMLSpanElement, BadgeProps>(
  ({ className, variant = 'default', size = 'md', dot = false, children, ...props }, ref) => {
    const variants = {
      default: 'bg-primary text-primary-foreground hover:bg-primary/80',
      secondary: 'bg-secondary text-secondary-foreground hover:bg-secondary/80',
      outline: 'text-foreground border-border',
      success: 'bg-green-100 text-green-800 dark:bg-green-900 dark:text-green-200',
      warning: 'bg-yellow-100 text-yellow-800 dark:bg-yellow-900 dark:text-yellow-200',
      error: 'bg-red-100 text-red-800 dark:bg-red-900 dark:text-red-200',
      info: 'bg-blue-100 text-blue-800 dark:bg-blue-900 dark:text-blue-200',
    };
    
    const sizes = {
      sm: 'px-2 py-0.5 text-xs',
      md: 'px-2.5 py-0.5 text-sm',
      lg: 'px-3 py-1 text-base',
    };
    
    return (
      <span
        ref={ref}
        className={clsx(
          'inline-flex items-center font-semibold rounded-full',
          variants[variant],
          sizes[size],
          className
        )}
        {...props}
      >
        {dot && (
          <span className={clsx(
            'mr-1.5 h-1.5 w-1.5 rounded-full',
            variant === 'success' && 'bg-green-500',
            variant === 'warning' && 'bg-yellow-500',
            variant === 'error' && 'bg-red-500',
            variant === 'info' && 'bg-blue-500',
            variant === 'default' && 'bg-primary',
            variant === 'secondary' && 'bg-secondary',
            variant === 'outline' && 'bg-foreground',
          )} />
        )}
        {children}
      </span>
    );
  }
);

Badge.displayName = 'Badge';

// Status badge for orders, subscriptions, etc.
export interface StatusBadgeProps {
  status: string;
  size?: 'sm' | 'md' | 'lg';
  showLabel?: boolean;
}

export function StatusBadge({ status, size = 'md', showLabel = true }: StatusBadgeProps) {
  const statusConfig: Record<string, { variant: BadgeProps['variant']; label: string }> = {
    active: { variant: 'success', label: 'Active' },
    pending: { variant: 'warning', label: 'Pending' },
    confirmed: { variant: 'info', label: 'Confirmed' },
    processing: { variant: 'info', label: 'Processing' },
    packed: { variant: 'info', label: 'Packed' },
    shipped: { variant: 'info', label: 'Shipped' },
    delivered: { variant: 'success', label: 'Delivered' },
    cancelled: { variant: 'error', label: 'Cancelled' },
    returned: { variant: 'warning', label: 'Returned' },
    refunded: { variant: 'secondary', label: 'Refunded' },
    trialing: { variant: 'info', label: 'Trialing' },
    past_due: { variant: 'warning', label: 'Past Due' },
    expired: { variant: 'secondary', label: 'Expired' },
    paid: { variant: 'success', label: 'Paid' },
    failed: { variant: 'error', label: 'Failed' },
    partially_refunded: { variant: 'warning', label: 'Partially Refunded' },
  };
  
  const config = statusConfig[status] || { variant: 'secondary', label: status };
  
  return (
    <Badge variant={config.variant} size={size} dot>
      {showLabel ? config.label : null}
    </Badge>
  );
}

// Pill badge for tags, categories
export interface PillBadgeProps extends HTMLAttributes<HTMLSpanElement> {
  removable?: boolean;
  onRemove?: () => void;
  icon?: React.ReactNode;
}

export const PillBadge = forwardRef<HTMLSpanElement, PillBadgeProps>(
  ({ className, removable, onRemove, icon, children, ...props }, ref) => {
    return (
      <span
        ref={ref}
        className={clsx(
          'inline-flex items-center gap-1 px-2.5 py-0.5 rounded-full',
          'bg-secondary text-secondary-foreground',
          'text-sm font-medium',
          removable && 'pr-1',
          className
        )}
        {...props}
      >
        {icon && <span className="mr-1">{icon}</span>}
        {children}
        {removable && (
          <button
            type="button"
            onClick={onRemove}
            className="ml-1 p-0.5 rounded-full hover:bg-primary/20 text-secondary-foreground/70"
            aria-label="Remove"
          >
            <svg className="h-3 w-3" viewBox="0 0 20 20" fill="currentColor">
              <path d="M4.293 4.293a1 1 0 011.414 0L10 8.586l4.293-4.293a1 1 0 111.414 1.414L11.414 10l4.293 4.293a1 1 0 01-1.414 1.414L10 11.414l-4.293 4.293a1 1 0 01-1.414-1.414L8.586 10 4.293 5.707a1 1 0 010-1.414z" />
            </svg>
          </button>
        )}
      </span>
    );
  }
);

PillBadge.displayName = 'PillBadge';