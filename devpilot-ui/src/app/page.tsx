"use client";

import dynamic from 'next/dynamic';
import { Toaster } from 'react-hot-toast';
import Sidebar from "@/components/Sidebar";
import ErrorBoundary from "@/components/ErrorBoundary";
import { ProgressTracker } from "@/components/workflow/ProgressTracker";
import { ProjectRequirement } from "@/components/workflow/ProjectRequirement";
import { DesignDocuments } from "@/components/workflow/DesignDocuments";
import { CodeGeneration } from "@/components/workflow/CodeGeneration";
import { TestCases } from "@/components/workflow/TestCases";
import Deployment from "@/components/workflow/Deployment";
import ObservabilityDashboard from "@/components/workflow/ObservabilityDashboard";
import { useUIStore } from "@/lib/store/uiStore";

// Dynamic import for ShaderGradient (client-side only)
const ShaderBackground = dynamic(() => import('@/components/ShaderBackground'), {
  ssr: false,
  loading: () => <div className="fixed inset-0 bg-[#030014]" />
});

export default function Home() {
  const { activeTab, setActiveTab } = useUIStore();

  const renderTabContent = () => {
    switch (activeTab) {
      case 'requirements':
        return <ProjectRequirement />;
      case 'design':
        return <DesignDocuments />;
      case 'code':
        return <CodeGeneration />;
      case 'tests':
        return <TestCases />;
      case 'deployment':
        return <Deployment />;
      case 'observability':
        return <ObservabilityDashboard />;
      default:
        return <ProjectRequirement />;
    }
  };

  return (
    <>
      {/* Animated Shader Background */}
      <ShaderBackground />
      
      <Toaster
        position="top-right"
        toastOptions={{
          duration: 3000,
          style: {
            background: '#0f0f23',
            color: '#e2e8f0',
            border: '1px solid rgba(139, 92, 246, 0.3)',
            borderRadius: '16px',
          },
          success: {
            duration: 3000,
            iconTheme: {
              primary: '#10b981',
              secondary: '#fff',
            },
          },
          error: {
            duration: 4000,
            iconTheme: {
              primary: '#ef4444',
              secondary: '#fff',
            },
          },
        }}
      />
      <div className="min-h-screen relative z-10">
        <div className="flex">
          {/* Glass Sidebar */}
          <Sidebar activeTab={activeTab} setActiveTab={setActiveTab} />
          
          {/* Main Content Area */}
          <main className="flex-1 ml-72 min-h-screen">
            <div className="p-6 pt-8">
              {/* Progress Tracker */}
              <ProgressTracker />
              
              {/* Main Content Card - Glass Effect */}
              <div className="relative bg-[#0f0f23] border border-white/10 rounded-3xl shadow-2xl overflow-hidden">
                {/* Subtle gradient overlay */}
                <div className="absolute inset-0 bg-gradient-to-br from-purple-500/5 via-transparent to-blue-500/5 pointer-events-none" />
                
                <div className="relative p-8">
                  <ErrorBoundary>
                    {renderTabContent()}
                  </ErrorBoundary>
                </div>
              </div>
            </div>
          </main>
        </div>
      </div>
    </>
  );
}
