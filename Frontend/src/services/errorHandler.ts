/**
 * Error handling and logging utility for API calls and component errors
 */

export interface ApiError {
  status: number;
  detail: string;
  error_id?: string;
  timestamp?: string;
}

export interface ErrorContextType {
  error: ApiError | null;
  setError: (error: ApiError | null) => void;
  clearError: () => void;
}

class ErrorHandler {
  private static instance: ErrorHandler;

  private constructor() {}

  static getInstance(): ErrorHandler {
    if (!ErrorHandler.instance) {
      ErrorHandler.instance = new ErrorHandler();
    }
    return ErrorHandler.instance;
  }

  /**
   * Parse API response error
   */
  parseApiError(error: any): ApiError {
    if (error.response) {
      // Server responded with error status
      const data = error.response.data;
      return {
        status: error.response.status,
        detail: data?.detail || error.message || 'An error occurred',
        error_id: data?.error_id,
        timestamp: data?.timestamp,
      };
    } else if (error.request) {
      // Request made but no response
      return {
        status: 0,
        detail: 'No response from server. Please check your connection.',
        error_id: 'NO_RESPONSE',
      };
    } else {
      // Error in request setup
      return {
        status: 0,
        detail: error.message || 'An unknown error occurred',
        error_id: 'REQUEST_ERROR',
      };
    }
  }

  /**
   * Log error with context
   */
  logError(error: Error | ApiError, context?: Record<string, any>) {
    const errorLog = {
      timestamp: new Date().toISOString(),
      message: 'message' in error ? error.message : error.detail,
      context,
      userAgent: navigator.userAgent,
      url: window.location.href,
    };

    console.error('[IntelliLearn Error]', errorLog);

    // In production, send to error tracking service
    if (process.env.NODE_ENV === 'production') {
      this.sendToErrorService(errorLog);
    }
  }

  /**
   * Send error to external service (Sentry, LogRocket, etc.)
   */
  private sendToErrorService(errorLog: any) {
    // TODO: Implement error tracking service integration
    // Example: Sentry.captureException(error);
  }

  /**
   * Format error message for UI
   */
  formatErrorMessage(error: ApiError): string {
    switch (error.status) {
      case 400:
        return error.detail || 'Invalid request. Please check your input.';
      case 401:
        return 'Authentication failed. Please log in.';
      case 403:
        return 'You do not have permission to perform this action.';
      case 404:
        return 'Resource not found.';
      case 429:
        return 'Too many requests. Please wait before trying again.';
      case 500:
        return 'Server error. Please try again later.';
      case 0:
        return error.detail;
      default:
        return error.detail || 'An unexpected error occurred.';
    }
  }

  /**
   * Retry failed request with exponential backoff
   */
  async retryWithBackoff<T>(
    fn: () => Promise<T>,
    maxRetries: number = 3,
    delay: number = 1000
  ): Promise<T> {
    for (let attempt = 0; attempt < maxRetries; attempt++) {
      try {
        return await fn();
      } catch (error) {
        if (attempt === maxRetries - 1) {
          throw error;
        }
        await new Promise((resolve) =>
          setTimeout(resolve, delay * Math.pow(2, attempt))
        );
      }
    }
    throw new Error('Max retries exceeded');
  }

  /**
   * Handle network timeout
   */
  isTimeoutError(error: any): boolean {
    return (
      error.code === 'ECONNABORTED' ||
      error.message?.includes('timeout') ||
      (error.response?.status >= 500 && error.response?.status < 600)
    );
  }

  /**
   * Handle rate limiting
   */
  isRateLimitError(error: any): boolean {
    return error.response?.status === 429;
  }
}

export default ErrorHandler.getInstance();
