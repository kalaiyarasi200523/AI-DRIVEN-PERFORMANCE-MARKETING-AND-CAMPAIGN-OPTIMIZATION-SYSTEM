import React, { useEffect, useState } from 'react';
import DashboardLayout from './layouts/DashboardLayout';
import OverviewDashboard from './pages/OverviewDashboard';
import CampaignManagement from './pages/CampaignManagement';
import CampaignAnalytics from './pages/CampaignAnalytics';
import AiPredictions from './pages/AiPredictions';
import AnomalyDetection from './pages/AnomalyDetection';
import BudgetOptimization from './pages/BudgetOptimization';
import CreativeAnalysis from './pages/CreativeAnalysis';
import AiRecommendations from './pages/AiRecommendations';
import CampaignStrategy from './pages/CampaignStrategy';
import Reports from './pages/Reports';
import SettingsPage from './pages/SettingsPage';
import { api } from './services/api';

export default function App() {
  const [activeTab, setActiveTab] = useState('overview');
  const [backendHealthy, setBackendHealthy] = useState(false);

  useEffect(() => {
    let mounted = true;
    const checkHealth = async () => {
      try {
        const res = await api.health();
        if (mounted) setBackendHealthy(res.status === 'healthy');
      } catch {
        if (mounted) setBackendHealthy(false);
      }
    };
    checkHealth();
    const timer = setInterval(checkHealth, 30000);
    return () => {
      mounted = false;
      clearInterval(timer);
    };
  }, []);

  const renderPage = () => {
    switch (activeTab) {
      case 'overview':
        return <OverviewDashboard onNavigate={setActiveTab} />;
      case 'campaigns':
        return <CampaignManagement />;
      case 'analytics':
        return <CampaignAnalytics />;
      case 'predictions':
        return <AiPredictions />;
      case 'anomalies':
        return <AnomalyDetection />;
      case 'budget':
        return <BudgetOptimization />;
      case 'creatives':
        return <CreativeAnalysis />;
      case 'recommendations':
        return <AiRecommendations />;
      case 'strategy':
        return <CampaignStrategy />;
      case 'reports':
        return <Reports />;
      case 'settings':
        return <SettingsPage />;
      default:
        return <OverviewDashboard onNavigate={setActiveTab} />;
    }
  };

  return (
    <DashboardLayout
      activeTab={activeTab}
      onSelectTab={setActiveTab}
      backendHealthy={backendHealthy}
    >
      {renderPage()}
    </DashboardLayout>
  );
}
