/** Select component */

import { 
  forwardRef, 
  SelectHTMLAttributes, 
  useState, 
  useRef, 
  useEffect,
  ReactNode 
} from 'react';
import { ChevronDown, ChevronUp, Check } from 'lucide-react';
import { createPortal } from 'react-dom';
import { clsx } from 'clsx';
import { cn } from '@/lib/utils';

export interface SelectOption {
  value: string;
  label: string;
  disabled?: boolean;
  icon?: ReactNode;
}

export interface SelectProps extends Omit<SelectHTMLAttributes<HTMLSelectElement>, 'onChange'> {
  label?: string;
  error?: string;
  helperText?: string;
  placeholder?: string;
  options: SelectOption[];
  multiple?: boolean;
  searchable?: boolean;
  clearable?: boolean;
  onChange?: (value: string | string[]) => void;
  value?: string | string[];
}

export const Select = forwardRef<HTMLDivElement, SelectProps>(
  ({ 
    className, 
    label, 
    error, 
    helperText, 
    placeholder = 'Select an option',
    options,
    multiple = false,
    searchable = false,
    clearable = false,
    onChange,
    value,
    disabled = false,
    id,
    ...props 
  }, ref) => {
    const selectId = id || label?.toLowerCase().replace(/\s+/g, '-');
    const [isOpen, setIsOpen] = useState(false);
    const [searchQuery, setSearchQuery] = useState('');
    const dropdownRef = useRef<HTMLDivElement>(null);
    const triggerRef = useRef<HTMLButtonElement>(null);
    
    const isArrayValue = Array.isArray(value);
    const selectedValues = isArrayValue ? value : value ? [value] : [];
    
    const filteredOptions = options.filter(opt => 
      opt.label.toLowerCase().includes(searchQuery.toLowerCase()) && !opt.disabled
    );
    
    const handleToggle = () => {
      if (!disabled) setIsOpen(!isOpen);
    };
    
    const handleSelect = (optionValue: string) => {
      if (multiple) {
        const newValues = selectedValues.includes(optionValue)
          ? selectedValues.filter(v => v !== optionValue)
          : [...selectedValues, optionValue];
        onChange?.(newValues);
      } else {
        onChange?.(optionValue);
        setIsOpen(false);
      }
    };
    
    const handleClear = (e: React.MouseEvent) => {
      e.stopPropagation();
      onChange?.(multiple ? [] : '');
    };
    
    const handleKeyDown = (e: React.KeyboardEvent) => {
      if (e.key === 'Escape') setIsOpen(false);
      if (e.key === 'Enter' || e.key === ' ') {
        e.preventDefault();
        handleToggle();
      }
    };
    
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
    
    const selectedOptions = options.filter(opt => selectedValues.includes(opt.value));
    
    const triggerContent = (
      <div className="relative">
        <button
          ref={triggerRef}
          type="button"
          onClick={handleToggle}
          onKeyDown={handleKeyDown}
          disabled={disabled}
          className={cn(
            'flex items-center justify-between w-full h-10 px-3 py-2 text-sm',
            'border border-input bg-background rounded-lg',
            'focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring focus-visible:ring-offset-2',
            'disabled:cursor-not-allowed disabled:opacity-50',
            'hover:bg-accent/50',
            error && 'border-destructive',
            className
          )}
          aria-haspopup="listbox"
          aria-expanded={isOpen}
          aria-labelledby={label ? `${selectId}-label` : undefined}
        >
          {selectedValues.length === 0 ? (
            <span className="text-muted-foreground">{placeholder}</span>
          ) : multiple ? (
            <div className="flex flex-wrap gap-1">
              {selectedOptions.slice(0, 3).map(opt => (
                <span key={opt.value} className="inline-flex items-center px-2 py-0.5 rounded text-xs bg-primary/10 text-primary">
                  {opt.label}
                  <button
                    type="button"
                    onClick={e => { e.stopPropagation(); handleSelect(opt.value); }}
                    className="ml-1 text-primary/70 hover:text-primary"
                    aria-label={`Remove ${opt.label}`}
                  >
                    <span className="sr-only">Remove</span>
                    <svg className="h-3 w-3" viewBox="0 0 20 20" fill="currentColor">
                      <path d="M4.293 4.293a1 1 0 011.414 0L10 8.586l4.293-4.293a1 1 0 111.414 1.414L11.414 10l4.293 4.293a1 1 0 01-1.414 1.414L10 11.414l-4.293 4.293a1 1 0 01-1.414-1.414L8.586 10 4.293 5.707a1 1 0 010-1.414z" />
                    </svg>
                  </button>
                </span>
              ))}
              {selectedOptions.length > 3 && (
                <span className="px-2 py-0.5 rounded text-xs text-muted-foreground">
                  +{selectedOptions.length - 3} more
                </span>
              )}
            </div>
          ) : (
            <span>{selectedOptions[0]?.label || placeholder}</span>
          )}
          <div className={cn(
            'ml-2 flex h-5 items-center',
            isOpen && 'rotate-180'
          )}>
            {isOpen ? <ChevronUp className="h-4 w-4" /> : <ChevronDown className="h-4 w-4" />}
          </div>
        </button>
        
        {clearable && selectedValues.length > 0 && !disabled && (
          <button
            type="button"
            onClick={handleClear}
            className="absolute right-8 top-1/2 -translate-y-1/2 text-muted-foreground hover:text-foreground"
            aria-label="Clear selection"
          >
            <svg className="h-4 w-4" viewBox="0 0 20 20" fill="currentColor">
              <path d="M4.293 4.293a1 1 0 011.414 0L10 8.586l4.293-4.293a1 1 0 111.414 1.414L11.414 10l4.293 4.293a1 1 0 01-1.414 1.414L10 11.414l-4.293 4.293a1 1 0 01-1.414-1.414L8.586 10 4.293 5.707a1 1 0 010-1.414z" />
            </svg>
          </button>
        )}
      </div>
    );
    
    const dropdownContent = isOpen ? (
      <div
        ref={dropdownRef}
        className="absolute z-50 mt-1 w-full max-h-60 overflow-auto rounded-lg border border-input bg-popover text-popover-foreground shadow-lg"
        role="listbox"
        aria-label={label}
      >
        {searchable && (
          <div className="p-2 border-b">
            <input
              type="text"
              value={searchQuery}
              onChange={e => setSearchQuery(e.target.value)}
              placeholder="Search options..."
              className="w-full h-8 px-3 py-1 text-sm border border-input bg-background rounded-lg focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring"
              autoFocus
            />
          </div>
        )}
        {filteredOptions.length === 0 ? (
          <div className="py-4 px-3 text-center text-sm text-muted-foreground">
            No options found
          </div>
        ) : (
          filteredOptions.map(option => (
            <div
              key={option.value}
              role="option"
              aria-selected={selectedValues.includes(option.value)}
              aria-disabled={option.disabled}
              onClick={() => !option.disabled && handleSelect(option.value)}
              className={cn(
                'flex items-center px-3 py-2 text-sm cursor-pointer',
                'hover:bg-accent focus:bg-accent',
                selectedValues.includes(option.value) && 'bg-accent text-accent-foreground',
                option.disabled && 'opacity-50 cursor-not-allowed'
              )}
            >
              {option.icon && <span className="mr-2">{option.icon}</span>}
              <span className="flex-1">{option.label}</span>
              {selectedValues.includes(option.value) && (
                <Check className="h-4 w-4" />
              )}
            </div>
          ))}
        )}
      </div>
    );
    
    return (
      <div ref={ref} className="w-full" {...props}>
        {label && (
          <label htmlFor={selectId} className="block text-sm font-medium mb-1.5">
            {label}
          </label>
        )}
        {triggerContent}
        {createPortal(dropdownContent, document.body)}
        {error && (
          <p className="mt-1.5 text-sm text-destructive" role="alert">{error}</p>
        )}
        {helperText && !error && (
          <p className="mt-1.5 text-sm text-muted-foreground">{helperText}</p>
        )}
      </div>
    );
  }
);

Select.displayName = 'Select';

// Simple native select for basic use cases
export interface NativeSelectProps extends SelectHTMLAttributes<HTMLSelectElement> {
  label?: string;
  error?: string;
  helperText?: string;
  options: SelectOption[];
}

export function NativeSelect({
  className,
  label,
  error,
  helperText,
  options,
  id,
  ...props
}: NativeSelectProps) {
  const selectId = id || label?.toLowerCase().replace(/\s+/g, '-');
  
  return (
    <div className="w-full">
      {label && (
        <label htmlFor={selectId} className="block text-sm font-medium mb-1.5">
          {label}
        </label>
      )}
      <select
        id={selectId}
        className={cn(
          'flex h-10 w-full rounded-lg border border-input bg-background px-3 py-2 text-sm ring-offset-background',
          'focus-visible:outline-none focus-visible:ring-2 focus-visible:ring-ring focus-visible:ring-offset-2',
          'disabled:cursor-not-allowed disabled:opacity-50',
          error && 'border-destructive focus-visible:ring-destructive',
          className
        )}
        {...props}
      >
        {options.map(option => (
          <option key={option.value} value={option.value} disabled={option.disabled}>
            {option.label}
          </option>
        ))}
      </select>
      {error && (
        <p className="mt-1.5 text-sm text-destructive" role="alert">{error}</p>
      )}
      {helperText && !error && (
        <p className="mt-1.5 text-sm text-muted-foreground">{helperText}</p>
      )}
    </div>
  );
}