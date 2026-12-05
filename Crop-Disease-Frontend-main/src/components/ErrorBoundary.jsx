import { Component } from 'react'

export default class ErrorBoundary extends Component {
  constructor(props) {
    super(props)
    this.state = { hasError: false, message: '' }
  }

  static getDerivedStateFromError(error) {
    return {
      hasError: true,
      message: error?.message || 'Unexpected rendering error.',
    }
  }

  render() {
    if (this.state.hasError) {
      return (
        <div className="flex min-h-screen items-center justify-center bg-[#02120c] px-4 text-emerald-50">
          <div className="max-w-md rounded-3xl border border-rose-400/35 bg-emerald-950/80 p-8 text-center shadow-2xl">
            <div className="text-4xl">⚠️</div>
            <h1 className="mt-4 text-2xl font-extrabold text-white">
              Something went wrong
            </h1>
            <p className="mt-2 text-sm text-emerald-200/80">
              {this.state.message}
            </p>
            <button
              type="button"
              onClick={async () => {
                try {
                  sessionStorage.removeItem('cropcare_chunk_reloaded')
                  if ('caches' in window) {
                    const keys = await caches.keys()
                    await Promise.all(keys.map((k) => caches.delete(k)))
                  }
                } catch {
                  // Ignore cache errors
                }
                this.setState({ hasError: false, message: '' })
                window.location.reload()
              }}
              className="mt-6 rounded-xl bg-gradient-to-r from-emerald-400 to-lime-400 px-6 py-2.5 text-sm font-extrabold text-emerald-950"
            >
              Reload CropCare AI
            </button>
          </div>
        </div>
      )
    }

    return this.props.children
  }
}
