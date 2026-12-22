/** Custom React hooks */

import { useState, useEffect, useCallback, useRef } from 'react';
import { useQuery, useMutation, useQueryClient, QueryKey } from '@tanstack/react-query';
import { toast } from 'react-hot-toast';
import type { PaginatedResponse, PaginationParams } from '@/types';
import { apiGet, apiPost, apiPatch, apiDelete, getErrorMessage } from '@/lib/api';

// Local storage hook
export function useLocalStorage<T>(key: string, initialValue: T) {
  const [storedValue, setStoredValue] = useState<T>(() => {
    if (typeof window === 'undefined') return initialValue;
    try {
      const item = window.localStorage.getItem(key);
      return item ? JSON.parse(item) : initialValue;
    } catch {
      return initialValue;
    }
  });
  
  const setValue = (value: T | ((val: T) => T)) => {
    try {
      const valueToStore = value instanceof Function ? value(storedValue) : value;
      setStoredValue(valueToStore);
      if (typeof window !== 'undefined') {
        window.localStorage.setItem(key, JSON.stringify(valueToStore));
      }
    } catch (error) {
      console.error(error);
    }
  };
  
  return [storedValue, setValue] as const;
}

// Debounce hook
export function useDebounce<T>(value: T, delay: number): T {
  const [debouncedValue, setDebouncedValue] = useState(value);
  
  useEffect(() => {
    const handler = setTimeout(() => setDebouncedValue(value), delay);
    return () => clearTimeout(handler);
  }, [value, delay]);
  
  return debouncedValue;
}

// Media query hook
export function useMediaQuery(query: string): boolean {
  const [matches, setMatches] = useState(false);
  
  useEffect(() => {
    const media = window.matchMedia(query);
    if (media.matches !== matches) setMatches(media.matches);
    const listener = () => setMatches(media.matches);
    media.addEventListener('change', listener);
    return () => media.removeEventListener('change', listener);
  }, [matches, query]);
  
  return matches;
}

// Breakpoint hooks
export const useIsMobile = () => useMediaQuery('(max-width: 767px)');
export const useIsTablet = () => useMediaQuery('(min-width: 768px) and (max-width: 1023px)');
export const useIsDesktop = () => useMediaQuery('(min-width: 1024px)');

// Click outside hook
export function useClickOutside(ref: React.RefObject<HTMLElement>, handler: () => void) {
  useEffect(() => {
    const listener = (event: MouseEvent | TouchEvent) => {
      if (!ref.current || ref.current.contains(event.target as Node)) return;
      handler();
    };
    document.addEventListener('mousedown', listener);
    document.addEventListener('touchstart', listener);
    return () => {
      document.removeEventListener('mousedown', listener);
      document.removeEventListener('touchstart', listener);
    };
  }, [ref, handler]);
}

// Intersection observer hook
export function useIntersectionObserver(
  ref: React.RefObject<Element>,
  options: IntersectionObserverInit = {}
) {
  const [isIntersecting, setIsIntersecting] = useState(false);
  
  useEffect(() => {
    const element = ref.current;
    if (!element) return;
    
    const observer = new IntersectionObserver(([entry]) => {
      setIsIntersecting(entry.isIntersecting);
    }, options);
    
    observer.observe(element);
    return () => observer.disconnect();
  }, [ref, options]);
  
  return isIntersecting;
}

// Window size hook
export function useWindowSize() {
  const [size, setSize] = useState({ width: 0, height: 0 });
  
  useEffect(() => {
    const handleResize = () => setSize({ width: window.innerWidth, height: window.innerHeight });
    handleResize();
    window.addEventListener('resize', handleResize);
    return () => window.removeEventListener('resize', handleResize);
  }, []);
  
  return size;
}

// Scroll position hook
export function useScrollPosition() {
  const [scrollPosition, setScrollPosition] = useState(0);
  
  useEffect(() => {
    const handleScroll = () => setScrollPosition(window.scrollY);
    window.addEventListener('scroll', handleScroll, { passive: true });
    return () => window.removeEventListener('scroll', handleScroll);
  }, []);
  
  return scrollPosition;
}

// Copy to clipboard hook
export function useCopyToClipboard() {
  const [copied, setCopied] = useState(false);
  
  const copy = useCallback(async (text: string) => {
    try {
      await navigator.clipboard.writeText(text);
      setCopied(true);
      setTimeout(() => setCopied(false), 2000);
      return true;
    } catch {
      setCopied(false);
      return false;
    }
  }, []);
  
  return { copied, copy };
}

// Toggle hook
export function useToggle(initialValue = false) {
  const [value, setValue] = useState(initialValue);
  const toggle = useCallback(() => setValue(v => !v), []);
  return [value, toggle, setValue] as const;
}

// Counter hook
export function useCounter(initialValue = 0, step = 1) {
  const [count, setCount] = useState(initialValue);
  const increment = useCallback(() => setCount(c => c + step), [step]);
  const decrement = useCallback(() => setCount(c => c - step), [step]);
  const reset = useCallback(() => setCount(initialValue), [initialValue]);
  return { count, increment, decrement, reset, setCount };
}

// Form validation hook
export function useFormValidation<T extends Record<string, any>>(
  initialValues: T,
  validate: (values: T) => Partial<Record<keyof T, string>>
) {
  const [values, setValues] = useState(initialValues);
  const [errors, setErrors] = useState<Partial<Record<keyof T, string>>>({});
  const [touched, setTouched] = useState<Partial<Record<keyof T, boolean>>>({});
  
  const handleChange = (name: keyof T, value: any) => {
    setValues(prev => ({ ...prev, [name]: value }));
    if (touched[name]) {
      const newErrors = validate({ ...values, [name]: value });
      setErrors(prev => ({ ...prev, [name]: newErrors[name] }));
    }
  };
  
  const handleBlur = (name: keyof T) => {
    setTouched(prev => ({ ...prev, [name]: true }));
    const newErrors = validate(values);
    setErrors(newErrors);
  };
  
  const validateAll = () => {
    const newErrors = validate(values);
    setErrors(newErrors);
    setTouched(Object.keys(values).reduce((acc, key) => ({ ...acc, [key]: true }), {}));
    return Object.keys(newErrors).length === 0;
  };
  
  const reset = () => {
    setValues(initialValues);
    setErrors({});
    setTouched({});
  };
  
  return { values, errors, touched, handleChange, handleBlur, validateAll, reset, setValues };
}

// Async query hooks
export function useApiQuery<T>(key: QueryKey, url: string, params?: Record<string, any>) {
  return useQuery({
    queryKey: [...key, params],
    queryFn: () => apiGet<T>(url, params),
    staleTime: 60000,
  });
}

export function usePaginatedQuery<T>(
  key: QueryKey,
  url: string,
  pagination: PaginationParams = {}
) {
  return useQuery({
    queryKey: [...key, pagination],
    queryFn: () => apiGet<PaginatedResponse<T>>(url, pagination),
    staleTime: 30000,
    placeholderData: (previous) => previous,
  });
}

// Mutation hooks with toast
export function useApiMutation<TData, TVariables>(
  mutationFn: (variables: TVariables) => Promise<TData>,
  options: {
    onSuccess?: (data: TData) => void;
    onError?: (error: Error) => void;
    successMessage?: string;
    errorMessage?: string;
    invalidateKeys?: QueryKey[];
  } = {}
) {
  const queryClient = useQueryClient();
  
  return useMutation({
    mutationFn,
    onSuccess: (data) => {
      if (options.successMessage) toast.success(options.successMessage);
      if (options.onSuccess) options.onSuccess(data);
      if (options.invalidateKeys) {
        options.invalidateKeys.forEach(key => queryClient.invalidateQueries({ queryKey: key }));
      }
    },
    onError: (error: Error) => {
      const message = options.errorMessage || getErrorMessage(error);
      toast.error(message);
      if (options.onError) options.onError(error);
    },
  });
}

// Specific mutation hooks
export function useCreateMutation<T, TVariables>(
  url: string,
  options?: { successMessage?: string; errorMessage?: string; invalidateKeys?: QueryKey[] }
) {
  return useApiMutation<T, TVariables>(
    (variables) => apiPost<T>(url, variables),
    options
  );
}

export function useUpdateMutation<T, TVariables>(
  url: string,
  options?: { successMessage?: string; errorMessage?: string; invalidateKeys?: QueryKey[] }
) {
  return useApiMutation<T, TVariables>(
    (variables) => apiPatch<T>(url, variables),
    options
  );
}

export function useDeleteMutation<T>(
  url: string,
  options?: { successMessage?: string; errorMessage?: string; invalidateKeys?: QueryKey[] }
) {
  return useApiMutation<T, void>(
    () => apiDelete<T>(url),
    options
  );
}

// Infinite scroll hook
export function useInfiniteQuery<T>(
  key: QueryKey,
  fetchFn: (pageParam: number) => Promise<PaginatedResponse<T>>,
  getNextPageParam: (lastPage: PaginatedResponse<T>) => number | undefined
) {
  return useQuery({
    queryKey: key,
    queryFn: ({ pageParam = 1 }) => fetchFn(pageParam),
    getNextPageParam,
    initialPageParam: 1,
  });
}

// Keyboard shortcuts
export function useKeyboardShortcut(keys: string, callback: () => void) {
  useEffect(() => {
    const handler = (event: KeyboardEvent) => {
      const pressedKeys = [];
      if (event.ctrlKey || event.metaKey) pressedKeys.push('mod');
      if (event.shiftKey) pressedKeys.push('shift');
      if (event.altKey) pressedKeys.push('alt');
      pressedKeys.push(event.key.toLowerCase());
      
      if (pressedKeys.join('+') === keys.toLowerCase()) {
        event.preventDefault();
        callback();
      }
    };
    
    window.addEventListener('keydown', handler);
    return () => window.removeEventListener('keydown', handler);
  }, [keys, callback]);
}

// Previous value hook
export function usePrevious<T>(value: T): T | undefined {
  const ref = useRef<T>();
  useEffect(() => { ref.current = value; }, [value]);
  return ref.current;
}

// Render count hook (for debugging)
export function useRenderCount() {
  const count = useRef(0);
  count.current += 1;
  return count.current;
}

// On mount hook
export function useOnMount(callback: () => void) {
  useEffect(() => { callback(); }, []);
}

// On unmount hook
export function useOnUnmount(callback: () => void) {
  useEffect(() => () => callback(), []);
}

// Interval hook
export function useInterval(callback: () => void, delay: number | null) {
  const savedCallback = useRef(callback);
  useEffect(() => { savedCallback.current = callback; }, [callback]);
  useEffect(() => {
    if (delay === null) return;
    const id = setInterval(() => savedCallback.current(), delay);
    return () => clearInterval(id);
  }, [delay]);
}

// Timeout hook
export function useTimeout(callback: () => void, delay: number | null) {
  const savedCallback = useRef(callback);
  useEffect(() => { savedCallback.current = callback; }, [callback]);
  useEffect(() => {
    if (delay === null) return;
    const id = setTimeout(() => savedCallback.current(), delay);
    return () => clearTimeout(id);
  }, [delay]);
}