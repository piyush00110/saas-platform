/** Avatar component */

import { HTMLAttributes, forwardRef } from 'react';
import { clsx } from 'clsx';

export interface AvatarProps extends HTMLAttributes<HTMLDivElement> {
  src?: string;
  alt?: string;
  fallback?: string;
  size?: 'xs' | 'sm' | 'md' | 'lg' | 'xl' | '2xl';
  shape?: 'circle' | 'square';
  status?: 'online' | 'offline' | 'busy' | 'away';
  statusPosition?: 'bottom-right' | 'bottom-left' | 'top-right' | 'top-left';
}

export const Avatar = forwardRef<HTMLDivElement, AvatarProps>(
  ({ 
    className, 
    src, 
    alt, 
    fallback, 
    size = 'md', 
    shape = 'circle', 
    status, 
    statusPosition = 'bottom-right',
    children,
    ...props 
  }, ref) => {
    const sizes = {
      xs: 'h-6 w-6 text-xs',
      sm: 'h-8 w-8 text-sm',
      md: 'h-10 w-10 text-base',
      lg: 'h-12 w-12 text-lg',
      xl: 'h-16 w-16 text-xl',
      '2xl': 'h-24 w-24 text-2xl',
    };
    
    const shapes = {
      circle: 'rounded-full',
      square: 'rounded-lg',
    };
    
    const statusSizes = {
      xs: 'h-1.5 w-1.5',
      sm: 'h-2 w-2',
      md: 'h-2.5 w-2.5',
      lg: 'h-3 w-3',
      xl: 'h-4 w-4',
      '2xl': 'h-5 w-5',
    };
    
    const statusPositions = {
      'bottom-right': 'bottom-0 right-0',
      'bottom-left': 'bottom-0 left-0',
      'top-right': 'top-0 right-0',
      'top-left': 'top-0 left-0',
    };
    
    const getInitials = (name: string) => {
      return name
        .split(' ')
        .map(part => part[0])
        .join('')
        .toUpperCase()
        .slice(0, 2);
    };
    
    const fallbackContent = fallback || (alt ? getInitials(alt) : '?');
    
    return (
      <div
        ref={ref}
        className={clsx(
          'relative inline-flex items-center justify-center',
          'bg-muted flex-shrink-0 overflow-hidden',
          sizes[size],
          shapes[shape],
          className
        )}
        {...props}
      >
        {src ? (
          <img
            src={src}
            alt={alt || ''}
            className="h-full w-full object-cover"
            onError={(e) => {
              e.currentTarget.style.display = 'none';
            }}
          />
        ) : children ? (
          children
        ) : (
          <span className="font-medium text-muted-foreground">
            {fallbackContent}
          </span>
        )}
        {status && (
          <span
            className={clsx(
              'absolute border-2 border-background rounded-full',
              statusSizes[size],
              statusPositions[statusPosition]
            )}
            style={{
              backgroundColor: 
                status === 'online' ? '#22c55e' :
                status === 'busy' ? '#ef4444' :
                status === 'away' ? '#f59e0b' :
                '#94a3b8',
            }}
            aria-label={`Status: ${status}`}
          />
        )}
      </div>
    );
  }
);

Avatar.displayName = 'Avatar';

// Avatar Group for stacked avatars
export interface AvatarGroupProps extends HTMLAttributes<HTMLDivElement> {
  max?: number;
  size?: 'xs' | 'sm' | 'md' | 'lg' | 'xl' | '2xl';
  shape?: 'circle' | 'square';
}

export function AvatarGroup({ 
  className, 
  children, 
  max = 5, 
  size = 'md', 
  shape = 'circle',
  ...props 
}: AvatarGroupProps) {
  const avatars = Array.isArray(children) ? children : [children];
  const visibleAvatars = avatars.slice(0, max);
  const remainingCount = avatars.length - max;
  
  return (
    <div className={clsx('flex -space-x-2', className)} {...props}>
      {visibleAvatars.map((avatar, index) => (
        <div key={index} className="relative z-[auto]">
          {React.cloneElement(avatar as any, { size, shape })}
        ))}
      }
      {remainingCount > 0 && (
        <div
          className={clsx(
            'flex items-center justify-center font-medium text-muted-foreground bg-muted',
            'border-2 border-background',
            'rounded-full'
          )}
          style={{ ...getSizeStyles(size) }}
        >
          +{remainingCount}
        </div>
      )}
    </div>
  );
}

function getSizeStyles(size: AvatarProps['size']) {
  const styles: Record<string, React.CSSProperties> = {
    xs: { width: 24, height: 24, fontSize: '10px' },
    sm: { width: 32, height: 32, fontSize: '12px' },
    md: { width: 40, height: 40, fontSize: '14px' },
    lg: { width: 48, height: 48, fontSize: '16px' },
    xl: { width: 64, height: 64, fontSize: '20px' },
    '2xl': { width: 96, height: 96, fontSize: '24px' },
  };
  return styles[size] || styles.md;
}

// Avatar with fallback to initials
export interface AvatarWithFallbackProps extends Omit<AvatarProps, 'fallback' | 'children'> {
  name?: string;
}

export function AvatarWithFallback({ name, src, alt, size = 'md', shape = 'circle', ...props }: AvatarWithFallbackProps) {
  return (
    <Avatar
      src={src}
      alt={alt || name}
      fallback={name}
      size={size}
      shape={shape}
      {...props}
    />
  );
}