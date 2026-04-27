"use client";

import { Component, ReactNode } from "react";

interface Props {
  children: ReactNode;
}

interface State {
  hasError: boolean;
  error?: Error;
}

export default class ErrorBoundary extends Component<Props, State> {
  constructor(props: Props) {
    super(props);
    this.state = { hasError: false };
  }

  static getDerivedStateFromError(error: Error): State {
    return { hasError: true, error };
  }

  componentDidCatch(error: Error, errorInfo: any) {
    console.error("Error caught by boundary:", error, errorInfo);
  }

  render() {
    if (this.state.hasError) {
      return (
        <div className="min-h-[400px] flex items-center justify-center">
          <div className="max-w-md w-full bg-[#0f0f23] border border-red-500/30 rounded-2xl p-8">
            <div className="text-center">
              <div className="w-16 h-16 mx-auto mb-4 rounded-full bg-red-500/10 flex items-center justify-center text-3xl">
                ⚠️
              </div>
              <h1 className="text-xl font-bold text-white mb-2">Something went wrong</h1>
              <p className="text-white/50 text-sm mb-2">
                {this.state.error?.message || "An unexpected error occurred in this panel."}
              </p>
              <p className="text-white/30 text-xs mb-6">
                Other tabs are unaffected. Try regenerating or refreshing.
              </p>
              <button
                onClick={() => this.setState({ hasError: false, error: undefined })}
                className="px-5 py-2 bg-white/10 hover:bg-white/20 text-white rounded-lg transition-colors text-sm mr-3"
              >
                Retry
              </button>
              <button
                onClick={() => window.location.reload()}
                className="px-5 py-2 bg-red-500/20 hover:bg-red-500/30 text-red-400 rounded-lg transition-colors text-sm"
              >
                Refresh Page
              </button>
            </div>
          </div>
        </div>
      );
    }

    return this.props.children;
  }
}
