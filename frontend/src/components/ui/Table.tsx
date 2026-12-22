/** Table component */

import { 
  HTMLAttributes, 
  forwardRef, 
  ReactNode,
  useState,
  useMemo 
} from 'react';
import { ChevronUp, ChevronDown, ChevronsUpDown } from 'lucide-react';
import { clsx } from 'clsx';
import { Button } from './Button';
import { Checkbox } from './Checkbox';

export interface Column<T> {
  key: string;
  header: string;
  render?: (item: T, index: number) => ReactNode;
  sortable?: boolean;
  className?: string;
  headerClassName?: string;
  cellClassName?: string;
  width?: string;
}

export interface TableProps<T> {
  columns: Column<T>[];
  data: T[];
  keyExtractor: (item: T) => string;
  sortBy?: string;
  sortOrder?: 'asc' | 'desc';
  onSort?: (key: string) => void;
  onRowClick?: (item: T) => void;
  selectable?: boolean;
  selectedKeys?: string[];
  onSelectionChange?: (keys: string[]) => void;
  loading?: boolean;
  emptyMessage?: string;
  className?: string;
  rowClassName?: (item: T) => string;
  pagination?: {
    page: number;
    perPage: number;
    total: number;
    onPageChange: (page: number) => void;
    onPerPageChange: (perPage: number) => void;
  };
}

export function Table<T>({
  columns,
  data,
  keyExtractor,
  sortBy,
  sortOrder,
  onSort,
  onRowClick,
  selectable = false,
  selectedKeys = [],
  onSelectionChange,
  loading = false,
  emptyMessage = 'No data available',
  className,
  rowClassName,
  pagination,
}: TableProps<T>) {
  const [sortColumn, setSortColumn] = useState(sortBy);
  const [sortDirection, setSortDirection] = useState<'asc' | 'desc'>(sortOrder || 'asc');
  
  const handleSort = (key: string) => {
    if (onSort) {
      onSort(key);
    } else {
      if (sortColumn === key) {
        setSortDirection(d => d === 'asc' ? 'desc' : 'asc');
      } else {
        setSortColumn(key);
        setSortDirection('asc');
      }
    }
  };
  
  const sortedData = useMemo(() => {
    if (!sortColumn || !onSort) return data;
    return [...data].sort((a, b) => {
      const aVal = (a as any)[sortColumn];
      const bVal = (b as any)[sortColumn];
      if (aVal < bVal) return sortDirection === 'asc' ? -1 : 1;
      if (aVal > bVal) return sortDirection === 'asc' ? 1 : -1;
      return 0;
    });
  }, [data, sortColumn, sortDirection]);
  
  const isSelected = (key: string) => selectedKeys.includes(key);
  const isAllSelected = data.length > 0 && data.every(item => isSelected(keyExtractor(item)));
  const isIndeterminate = data.length > 0 && data.some(item => isSelected(keyExtractor(item))) && !isAllSelected;
  
  const handleSelectAll = () => {
    if (onSelectionChange) {
      if (isAllSelected) {
        onSelectionChange([]);
      } else {
        onSelectionChange(data.map(keyExtractor));
      }
    }
  };
  
  const handleSelectRow = (key: string) => {
    if (onSelectionChange) {
      if (isSelected(key)) {
        onSelectionChange(selectedKeys.filter(k => k !== key));
      } else {
        onSelectionChange([...selectedKeys, key]);
      }
    }
  };
  
  if (loading) {
    return (
      <div className="overflow-x-auto">
        <table className="w-full">
          <thead>
            <tr>
              {columns.map(col => (
                <th key={col.key} className="h-12 px-4 text-left">
                  <div className="animate-pulse h-4 bg-muted rounded w-3/4" />
                </th>
              ))}
            </tr>
          </thead>
          <tbody>
            {Array.from({ length: 5 }).map((_, i) => (
              <tr key={i}>
                {columns.map(() => (
                  <td key={Math.random()} className="p-4">
                    <div className="animate-pulse h-4 bg-muted rounded w-full" />
                  </td>
                ))}
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    );
  }
  
  return (
    <div className={clsx('overflow-x-auto', className)}>
      <table className="w-full caption-bottom text-sm">
        <thead className="[&_tr]:border-b">
          <tr>
            {selectable && (
              <th className="h-12 px-4 text-left">
                <Checkbox
                  checked={isAllSelected}
                  indeterminate={isIndeterminate}
                  onCheckedChange={handleSelectAll}
                  aria-label="Select all"
                />
              </th>
            )}
            {columns.map(column => (
              <th
                key={column.key}
                className={clsx(
                  'h-12 px-4 text-left align-middle font-medium text-muted-foreground',
                  column.sortable && 'cursor-pointer select-none hover:bg-muted',
                  column.headerClassName
                )}
                style={{ width: column.width }}
                onClick={column.sortable ? () => handleSort(column.key) : undefined}
              >
                <div className="flex items-center gap-1">
                  {column.header}
                  {column.sortable && (
                    <span className="flex">
                      {sortColumn === column.key ? (
                        sortDirection === 'asc' ? (
                          <ChevronUp className="h-4 w-4" />
                        ) : (
                          <ChevronDown className="h-4 w-4" />
                        )
                      ) : (
                        <ChevronsUpDown className="h-4 w-4 text-muted-foreground/50" />
                      )}
                    </span>
                  )}
                </div>
              </th>
            ))}
          </tr>
        </thead>
        <tbody className="[&_tr:last-child]:border-0">
          {sortedData.length === 0 ? (
            <tr>
              <td colSpan={columns.length + (selectable ? 1 : 0)} className="h-24 text-center text-muted-foreground">
                {emptyMessage}
              </td>
            </tr>
          ) : (
            sortedData.map((item, index) => {
              const key = keyExtractor(item);
              return (
                <tr
                  key={key}
                  className={clsx(
                    'border-b transition-colors hover:bg-muted/50 data-[state=selected]:bg-muted',
                    onRowClick && 'cursor-pointer',
                    rowClassName?.(item)
                  )}
                  onClick={onRowClick ? () => onRowClick(item) : undefined}
                  data-state={isSelected(key) ? 'selected' : undefined}
                >
                  {selectable && (
                    <td className="p-4">
                      <Checkbox
                        checked={isSelected(key)}
                        onCheckedChange={() => handleSelectRow(key)}
                        aria-label={`Select row ${index + 1}`}
                      />
                    </td>
                  )}
                  {columns.map(column => (
                    <td
                      key={column.key}
                      className={clsx('p-4 align-middle', column.cellClassName)}
                    >
                      {column.render 
                        ? column.render(item, index)
                        : (item as any)[column.key] ?? '-'
                      }
                    </td>
                  ))}
                </tr>
              );
            })}
        </tbody>
      </table>
      
      {pagination && (
        <div className="flex items-center justify-between px-4 py-3 border-t">
          <div className="text-sm text-muted-foreground">
            Showing {(pagination.page - 1) * pagination.perPage + 1} to{' '}
            {Math.min(pagination.page * pagination.perPage, pagination.total)} of{' '}
            {pagination.total} results
          </div>
          <div className="flex items-center gap-2">
            <select
              value={pagination.perPage}
              onChange={e => pagination.onPerPageChange(Number(e.target.value))}
              className="h-8 rounded-lg border border-input bg-background px-2 py-1 text-sm"
            >
              {[10, 20, 50, 100].map(n => (
                <option key={n} value={n}>{n} per page</option>
              ))}
            </select>
            <Button
              variant="outline"
              size="sm"
              onClick={() => pagination.onPageChange(pagination.page - 1)}
              disabled={pagination.page === 1}
            >
              Previous
            </Button>
            <Button
              variant="outline"
              size="sm"
              onClick={() => pagination.onPageChange(pagination.page + 1)}
              disabled={pagination.page * pagination.perPage >= pagination.total}
            >
              Next
            </Button>
          </div>
        </div>
      )}
    </div>
  );
}

Table.displayName = 'Table';

// Checkbox component (simple version)
export interface CheckboxProps {
  checked?: boolean;
  indeterminate?: boolean;
  onCheckedChange?: (checked: boolean) => void;
  disabled?: boolean;
  className?: string;
  'aria-label'?: string;
}

export function Checkbox({
  checked = false,
  indeterminate = false,
  onCheckedChange,
  disabled = false,
  className,
  'aria-label': ariaLabel,
  ...props
}: CheckboxProps) {
  return (
    <label className="inline-flex items-center cursor-pointer">
      <input
        type="checkbox"
        checked={checked}
        disabled={disabled}
        onChange={e => onCheckedChange?.(e.target.checked)}
        className="sr-only peer"
        {...props}
      />
      <div
        className={clsx(
          'relative h-4 w-4 shrink-0 rounded border-2 border-input',
          'peer-focus-visible:outline-none peer-focus-visible:ring-2 peer-focus-visible:ring-ring peer-focus-visible:ring-offset-2',
          'peer-disabled:cursor-not-allowed peer-disabled:opacity-50',
          checked && 'bg-primary border-primary',
          indeterminate && 'bg-primary border-primary',
          className
        )}
        aria-label={ariaLabel}
        aria-checked={checked}
        aria-disabled={disabled}
      >
        {checked && (
          <svg className="absolute top-1/2 left-1/2 -translate-x-1/2 -translate-y-1/2 h-3 w-3 text-primary-foreground" viewBox="0 0 20 20" fill="currentColor">
            <path fillRule="evenodd" d="M16.707 5.293a1 1 0 010 1.414l-8 8a1 1 0 01-1.414 0l-4-4a1 1 0 011.414-1.414L8 12.586l7.293-7.293a1 1 0 011.414 0z" clipRule="evenodd" />
          </svg>
        )}
        {indeterminate && !checked && (
          <svg className="absolute top-1/2 left-1/2 -translate-x-1/2 -translate-y-1/2 h-3 w-3 text-primary-foreground" viewBox="0 0 20 20" fill="currentColor">
            <path fillRule="evenodd" d="M10 18a8 8 0 100-16 8 8 0 000 16zm-1-11a1 1 0 012 0v2H9V7a1 1 0 112 0v2h1a1 1 0 110 2H9v2a1 1 0 01-2 0v-2H6a1 1 0 010-2h2V7a1 1 0 012 0z" clipRule="evenodd" />
          </svg>
        )}
      </div>
    </label>
  );
}