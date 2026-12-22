/** Tabs component */

import * as React from 'react';
import { clsx } from 'clsx';

interface TabsProps {
  children: React.ReactNode;
  defaultValue?: string;
  value?: string;
  onValueChange?: (value: string) => void;
  className?: string;
}

export const Tabs = React.forwardRef<HTMLDivElement, TabsProps>(
  ({ children, defaultValue, value, onValueChange, className }, ref) => {
    const [internalValue, setInternalValue] = React.useState(defaultValue || '');
    const controlled = value !== undefined;
    const currentValue = controlled ? value : internalValue;

    return (
      <div ref={ref} className={clsx('space-y-4', className)}>
        {React.Children.map(children, child => {
          if (!React.isValidElement(child)) return child;
          
          if (child.type === TabsList) {
            return React.cloneElement(child, { 
              value: currentValue, 
              onValueChange: (v: string) => {
                if (!controlled) setInternalValue(v);
                onValueChange?.(v);
              }
            });
          }
          
          if (child.type === TabsContent) {
            return React.cloneElement(child, { 
              value: currentValue 
            });
          }
          
          return child;
        })}
    </div>
  );
});

Tabs.displayName = 'Tabs';

interface TabsListProps {
  children: React.ReactNode;
  className?: string;
  value: string;
  onValueChange: (value: string) => void;
}

export const TabsList = React.forwardRef<HTMLDivElement, TabsListProps>(
  ({ children, className, value, onValueChange }, ref) => {
    return (
      <div
        ref={ref}
        className={clsx(
          'inline-flex h-10 items-center justify-center rounded-lg bg-muted p-1 text-muted-foreground',
          className
        )}
        role="tablist"
        aria-orientation="horizontal"
      >
        {React.Children.map(children, child => {
          if (!React.isValidElement(child)) return child;
          return React.cloneElement(child, { 
            value,
            onValueChange,
          });
        })}
      </div>
    );
  });
);

TabsList.displayName = 'TabsList';

interface TabsTriggerProps {
  value: string;
  children: React.ReactNode;
  disabled?: boolean;
  className?: string;
  value: string;
  onValueChange: (value: string) => void;
}

export const TabsTrigger = React.forwardRef<HTMLButtonElement, TabsTriggerProps>(
  ({ value, children, disabled, className, value: _, onValueChange: __ }, ref) => {
    const context = React.useContext(TabsContext);
    if (!context) {
      throw new Error('TabsTrigger must be used within Tabs');
    }
    
    const isActive = context.value === value;
    
    return (
      <button
        ref={ref}
        type="button"
        role="tab"
        aria-selected={isActive}
        aria-controls={`${value}-panel`}
        id={`${value}-trigger`}
        disabled={disabled}
        onClick={() => !disabled && context.onValueChange(value)}
        className={clsx(
          'inline-flex items-center justify-center whitespace-nowrap rounded-sm px-3 py-1.5 text-sm font-medium transition-all',
          'focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring focus-visible:ring-offset-2',
          'disabled:pointer-events-none disabled:opacity-50',
          isActive
            ? 'bg-background text-foreground shadow-sm'
            : 'text-muted-foreground hover:text-foreground hover:bg-accent',
          className
        )}
      >
        {children}
      </button>
    );
  });
);

TabsTrigger.displayName = 'TabsTrigger';

interface TabsContentProps {
  value: string;
  children: React.ReactNode;
  className?: string;
  value: string;
}

const TabsContext = React.createContext<{
  value: string;
  onValueChange: (value: string) => void;
} | null>(null);

export const TabsContent = React.forwardRef<HTMLDivElement, TabsContentProps>(
  ({ value, children, className, value: _, onValueChange: __ }, ref) => {
    const context = React.useContext(TabsContext);
    if (!context) {
      throw new Error('TabsContent must be used within Tabs');
    }
    
    const isActive = context.value === value;
    
    if (!isActive) return null;
    
    return (
      <div
        ref={ref}
        id={`${value}-panel`}
        role="tabpanel"
        aria-labelledby={`${value}-trigger`}
        className={clsx('mt-2 ring-offset-background focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring focus-visible:ring-offset-2', className)}
      >
        {children}
      </div>
    );
  });
);

TabsContent.displayName = 'TabsContent';

// Create context provider wrapper
export function TabsProvider({ children, defaultValue, value, onValueChange }: TabsProps) {
  const [internalValue, setInternalValue] = React.useState(defaultValue || '');
  const controlled = value !== undefined;
  const currentValue = controlled ? value : internalValue;

  const handleValueChange = React.useCallback((v: string) => {
    if (!controlled) setInternalValue(v);
    onValueChange?.(v);
  }, [controlled, onValueChange]);

  return (
    <TabsContext.Provider value={{ value: currentValue, onValueChange: handleValueChange }}>
      <div className="space-y-4">{children}</div>
    </TabsContext.Provider>
  );
}