/** Dropdown menu component */

import { 
  Fragment, 
  ReactNode, 
  useState, 
  useRef, 
  useEffect, 
  useCallback 
} from 'react';
import { createPortal } from 'react-dom';
import { ChevronDown, Check } from 'lucide-react';
import { clsx } from 'clsx';
import { Button, ButtonProps } from './Button';

export interface DropdownItem {
  label: string;
  value?: string;
  onClick?: () => void;
  icon?: ReactNode;
  disabled?: boolean;
  dangerous?: boolean;
  shortcut?: string;
}

export interface DropdownProps {
  trigger: ReactNode;
  items: DropdownItem[];
  align?: 'left' | 'right';
  offset?: number;
  closeOnClick?: boolean;
}

export function Dropdown({ 
  trigger, 
  items, 
  align = 'right', 
  offset = 4,
  closeOnClick = true,
}: DropdownProps) {
  const [isOpen, setIsOpen] = useState(false);
  const dropdownRef = useRef<HTMLDivElement>(null);
  const triggerRef = useRef<HTMLButtonElement>(null);
  
  const handleToggle = useCallback(() => setIsOpen(prev => !prev), []);
  const handleClose = useCallback(() => setIsOpen(false), []);
  
  const handleItemClick = useCallback((item: DropdownItem) => {
    if (item.onClick) item.onClick();
    if (closeOnClick) setIsOpen(false);
  }, [closeOnClick]);
  
  // Close on outside click
  useEffect(() => {
    const handleClickOutside = (event: MouseEvent) => {
      if (
        dropdownRef.current && !dropdownRef.current.contains(event.target as Node) &&
        triggerRef.current && !triggerRef.current.contains(event.target as Node)
      ) {
        setIsOpen(false);
      }
    };
    
    if (isOpen) {
      document.addEventListener('mousedown', handleClickOutside);
    }
    return () => document.removeEventListener('mousedown', handleClickOutside);
  }, [isOpen]);
  
  // Close on Escape
  useEffect(() => {
    const handleEscape = (event: KeyboardEvent) => {
      if (event.key === 'Escape') setIsOpen(false);
    };
    
    if (isOpen) {
      document.addEventListener('keydown', handleEscape);
    }
    return () => document.removeEventListener('keydown', handleEscape);
  }, [isOpen]);
  
  return (
    <div className="relative inline-block">
      <div ref={triggerRef} onClick={() => setIsOpen(!isOpen)}>
        {trigger}
      </div>
      
      {isOpen && createPortal(
        <div
          ref={dropdownRef}
          className={clsx(
            'fixed z-50 mt-1 min-w-[8rem] origin-top',
            'rounded-lg border border-input bg-popover text-popover-foreground shadow-lg',
            'data-[state=open]:animate-in data-[state=closed]:animate-out',
            'data-[state=closed]:fade-out-0 data-[state=open]:fade-in-0',
            'data-[state=closed]:zoom-out-95 data-[state=open]:zoom-in-95',
            align === 'right' ? 'right-0' : 'left-0'
          )}
          style={{ marginTop: offset }}
          role="menu"
          aria-orientation="vertical"
        >
          <div className="p-1">
            {items.map((item, index) => (
              <button
                key={item.value || index}
                type="button"
                role="menuitem"
                disabled={item.disabled}
                onClick={() => handleItemClick(item)}
                className={clsx(
                  'flex w-full items-center px-3 py-2 text-sm rounded-md',
                  'focus:bg-accent focus:text-accent-foreground',
                  'data-[disabled]:pointer-events-none data-[disabled]:opacity-50',
                  item.dangerous && 'text-destructive focus:text-destructive'
                )}
                onClick={() => handleItemClick(item)}
              >
                {item.icon && <span className="mr-2 h-4 w-4">{item.icon}</span>}
                <span className="flex-1">{item.label}</span>
                {item.shortcut && (
                  <span className="ml-auto text-xs text-muted-foreground">{item.shortcut}</span>
                )}
              </button>
            ))}
          </div>
        </div>
      , document.body)}
    </div>
  );
}

// Dropdown Menu with submenu support
export interface DropdownMenuProps {
  trigger: ReactNode;
  items: (DropdownItem | DropdownGroup)[];
  align?: 'left' | 'right';
}

export interface DropdownGroup {
  label: string;
  items: DropdownItem[];
}

export function DropdownMenu({ trigger, items, align = 'right' }: DropdownMenuProps) {
  const [isOpen, setIsOpen] = useState(false);
  const dropdownRef = useRef<HTMLDivElement>(null);
  const triggerRef = useRef<HTMLButtonElement>(null);
  
  const handleToggle = () => setIsOpen(!isOpen);
  const handleClose = () => setIsOpen(false);
  
  useEffect(() => {
    const handleClickOutside = (event: MouseEvent) => {
      if (
        dropdownRef.current && !dropdownRef.current.contains(event.target as Node) &&
        triggerRef.current && !triggerRef.current.contains(event.target as Node)
      ) {
        setIsOpen(false);
      }
    };
    
    if (isOpen) {
      document.addEventListener('mousedown', handleClickOutside);
    }
    return () => document.removeEventListener('mousedown', handleClickOutside);
  }, [isOpen]);
  
  return (
    <div className="relative inline-block">
      <div ref={triggerRef} onClick={handleToggle}>
        {trigger}
      </div>
      
      {isOpen && createPortal(
        <div
          ref={dropdownRef}
          className={clsx(
            'fixed z-50 mt-1.5 min-w-[12rem] origin-top',
            'rounded-lg border border-input bg-popover text-popover-foreground shadow-lg',
            'data-[state=open]:animate-in data-[state=closed]:animate-out',
            'data-[state=closed]:fade-out-0 data-[state=open]:fade-in-0',
            'data-[state=closed]:zoom-out-95 data-[state=open]:zoom-in-95',
            align === 'right' ? 'right-0' : 'left-0'
          )}
          role="menu"
        >
          <div className="p-1">
            {items.map((item, index) => {
              if ('label' in item) {
                // Group
                return (
                  <div key={index} className="py-1">
                    <div className="px-3 py-1.5 text-xs font-semibold text-muted-foreground uppercase tracking-wider">
                      {item.label}
                    </div>
                    {item.items.map((subItem, subIndex) => (
                      <button
                        key={subItem.value || subIndex}
                        type="button"
                        role="menuitem"
                        disabled={subItem.disabled}
                        onClick={() => { if (subItem.onClick) subItem.onClick(); setIsOpen(false); }}
                        className={clsx(
                          'flex w-full items-center px-3 py-2 text-sm rounded-md',
                          'focus:bg-accent focus:text-accent-foreground',
                          'data-[disabled]:pointer-events-none data-[disabled]:opacity-50',
                          subItem.dangerous && 'text-destructive'
                        )}
                        onClick={() => { if (subItem.onClick) subItem.onClick(); setIsOpen(false); }}
                      >
                        {subItem.icon && <span className="mr-2 h-4 w-4">{subItem.icon}</span>}
                        <span className="flex-1">{subItem.label}</span>
                        {subItem.shortcut && <span className="ml-auto text-xs text-muted-foreground">{subItem.shortcut}</span>}
                      </button>
                    ))}
                  </div>
                );
              }
              
              return (
                <button
                  key={item.value || index}
                  type="button"
                  role="menuitem"
                  disabled={item.disabled}
                  onClick={() => { if (item.onClick) item.onClick(); setIsOpen(false); }}
                  className={clsx(
                    'flex w-full items-center px-3 py-2 text-sm rounded-md',
                    'focus:bg-accent focus:text-accent-foreground',
                    'data-[disabled]:pointer-events-none data-[disabled]:opacity-50',
                    item.dangerous && 'text-destructive'
                  )}
                  onClick={() => { if (item.onClick) item.onClick(); setIsOpen(false); }}
                >
                  {item.icon && <span className="mr-2 h-4 w-4">{item.icon}</span>}
                  <span className="flex-1">{item.label}</span>
                  {item.shortcut && <span className="ml-auto text-xs text-muted-foreground">{item.shortcut}</span>}
                </button>
              );
            })}
          </div>
        </div>
      , document.body)}
    </div>
  );
}

// User menu dropdown
export function UserMenu({ 
  user, 
  onProfile, 
  onSettings, 
  onLogout,
  onSwitchStore,
}: {
  user: { name: string; email: string; avatar?: string; role: string };
  onProfile: () => void;
  onSettings: () => void;
  onLogout: () => void;
  onSwitchStore?: () => void;
}) {
  return (
    <DropdownMenu
      trigger={
        <Button variant="ghost" size="icon" className="relative h-9 w-9 rounded-full">
          {user.avatar ? (
            <img src={user.avatar} alt="" className="h-9 w-9 rounded-full" />
          ) : (
            <div className="flex h-9 w-9 items-center justify-center rounded-full bg-primary/10 text-primary font-medium">
              {user.name.charAt(0).toUpperCase()}
            </div>
          )}
        </Button>
      }
      items={[
        onSwitchStore && {
          label: 'Switch Store',
          icon: <svg className="h-4 w-4" viewBox="0 0 20 20" fill="currentColor"><path d="M10.707 2.293a1 1 0 00-1.414 0l-7 7a1 1 0 001.414 1.414L4 10.414V17a1 1 0 001 1h2a1 1 0 001-1v-2a1 1 0 011-1h2a1 1 0 011 1v2a1 1 0 001 1h2a1 1 0 001-1v-6.586l.293.293a1 1 0 001.414-1.414l-7-7a1 1 0 00-1.414 0z" /></svg>,
          onClick: onSwitchStore,
        },
        { label: 'Profile', icon: <svg className="h-4 w-4" viewBox="0 0 20 20" fill="currentColor"><path fillRule="evenodd" d="M18 10a8 8 0 11-16 0 8 8 0 0116 0zm-7-4a5 5 0 11-10 0 5 5 0 0110 0zm-2 13a5 5 0 01-4.546 2.914A6.002 6.002 0 0012 18c2.43 0 4.546-1.87 4.546-4.186z" clipRule="evenodd" /></svg>, onClick: onProfile },
        { label: 'Settings', icon: <svg className="h-4 w-4" viewBox="0 0 20 20" fill="currentColor"><path d="M10.707 2.293a1 1 0 00-1.414 0l-7 7a1 1 0 001.414 1.414L4 10.414V17a1 1 0 001 1h2a1 1 0 001-1v-2a1 1 0 011-1h2a1 1 0 011 1v2a1 1 0 001 1h2a1 1 0 001-1v-6.586l.293.293a1 1 0 001.414-1.414l-7-7a1 1 0 00-1.414 0z" /></svg>, onClick: onSettings },
        { label: 'Logout', icon: <svg className="h-4 w-4" viewBox="0 0 20 20" fill="currentColor"><path fillRule="evenodd" d="M3 3a1 1 0 00-1 1v12a1 1 0 102 0V4a1 1 0 011-1h6a1 1 0 110 2H5v7h7a1 1 0 110 2H5v3a1 1 0 01-2 0V4a2 2 0 012-2h6a2 2 0 012 2v12a2 2 0 01-2 2H5a2 2 0 01-2-2V4a1 1 0 011-1h6a1 1 0 110 2H5v7h7a1 1 0 110 2H5v3a1 1 0 11-2 0V4a2 2 0 012-2h6a2 2 0 012 2v12a2 2 0 01-2 2H5a2 2 0 01-2-2V4a1 1 0 011-1h6a1 1 0 110 2H3z" clipRule="evenodd" /></svg>, onClick: onLogout, dangerous: true },
      ].filter(Boolean)
    />
  );
}