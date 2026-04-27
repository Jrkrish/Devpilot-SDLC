"use client";

export default function Loading() {
  return (
    <div className="min-h-screen flex items-center justify-center bg-[#030014]">
      <div className="text-center">
        <div className="inline-block animate-spin rounded-full h-16 w-16 border-t-4 border-b-4 border-violet-500 mb-4"></div>
        <p className="text-white/50 text-lg">Loading DevPilot...</p>
      </div>
    </div>
  );
}

export function ComponentLoader() {
  return (
    <div className="flex items-center justify-center p-8">
      <div className="inline-block animate-spin rounded-full h-8 w-8 border-t-2 border-b-2 border-violet-500"></div>
    </div>
  );
}

export function ButtonLoader() {
  return (
    <div className="inline-block animate-spin rounded-full h-4 w-4 border-t-2 border-b-2 border-white"></div>
  );
}
