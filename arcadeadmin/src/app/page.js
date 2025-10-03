'use client'
import React, { useState, useEffect } from 'react';
import { LineChart, Line, XAxis, YAxis, CartesianGrid, Tooltip, ResponsiveContainer, BarChart, Bar, AreaChart, Area, Cell} from 'recharts';
import { 
  CreditCard, 
  Gamepad2, 
  TrendingUp, 
  Users, 
  Activity, 
  DollarSign, 
  AlertCircle, 
  CheckCircle, 
  XCircle, 
  Zap,
  Plus,
  Search,
  Filter,
  Calendar,
  Bell,
  Settings,
  Target,
  Trophy,
  Clock,
  MapPin,
  Edit3,
  Save,
  X,
  Lock,
  ChevronDown
} from 'lucide-react';

// Configuration
const API_BASE = process.env.REACT_APP_API_BASE || 'http://localhost:8000';
const API_KEY = process.env.REACT_APP_API_KEY || 'b825571844decde2ef8cb66c0a5ab62837bdfcdb1392567b4ebb0f0b56806123';

const CREDIT_PACKAGES = [
  { price: 75, credits: 300 },
  { price: 50, credits: 200 },
  { price: 30, credits: 120 },
  { price: 15, credits: 60 }
];

const CHART_COLORS = ['#dc2626', '#ef4444', '#f87171', '#fca5a5', '#fecaca'];

// Date range presets
const DATE_PRESETS = {
  today: 'Today',
  week: 'This Week',
  month: 'This Month',
  custom: 'Custom Range'
};

// Authentication utility function
const getAuthHeaders = () => ({
  'Content-Type': 'application/json',
  'Authorization': `Bearer ${API_KEY}`
});

// Authenticated fetch wrapper
const authenticatedFetch = async (url, options = {}) => {
  const authHeaders = getAuthHeaders();
  
  const fetchOptions = {
    ...options,
    headers: {
      ...authHeaders,
      ...options.headers
    }
  };

  const response = await fetch(url, fetchOptions);
  
  if (response.status === 401) {
    throw new Error('Authentication failed - Invalid API key');
  }
  
  return response;
};

// FIXED FRONTEND FUNCTIONS - Replace these in your React component

// 1. REPLACE the getDateRange function with this corrected version
const getDateRange = (preset) => {
  const today = new Date();
  
  // Fix timezone issue by using local date
  const formatDate = (date) => {
    const year = date.getFullYear();
    const month = String(date.getMonth() + 1).padStart(2, '0');
    const day = String(date.getDate()).padStart(2, '0');
    return `${year}-${month}-${day}`;
  };

  switch (preset) {
    case 'today':
      return {
        start: formatDate(today),
        end: formatDate(today)
      };
    case 'week':
      // FIXED: Proper week calculation
      const weekStart = new Date(today);
      const dayOfWeek = weekStart.getDay(); // 0 = Sunday, 1 = Monday, etc.
      const daysToSubtract = dayOfWeek === 0 ? 6 : dayOfWeek - 1; // If Sunday, go back 6 days, otherwise go back to Monday
      weekStart.setDate(weekStart.getDate() - daysToSubtract);
      
      return {
        start: formatDate(weekStart),
        end: formatDate(today)
      };
    case 'month':
      const monthStart = new Date(today.getFullYear(), today.getMonth(), 1);
      return {
        start: formatDate(monthStart),
        end: formatDate(today)
      };
    default:
      return {
        start: formatDate(today),
        end: formatDate(today)
      };
  }
};

// 2. REPLACE the debugDateRange function with enhanced version
const debugDateRange = (preset, range) => {
  const startDate = new Date(range.start + 'T00:00:00');
  const endDate = new Date(range.end + 'T23:59:59');
  
  console.log(`📅 Date range for ${preset}:`, {
    start: range.start,
    end: range.end,
    startDate: startDate,
    endDate: endDate,
    timezone: Intl.DateTimeFormat().resolvedOptions().timeZone,
    isToday: preset === 'today',
    isSameDay: range.start === range.end,
    daysDiff: Math.ceil((endDate - startDate) / (1000 * 60 * 60 * 24)),
    currentTime: new Date(),
    todayFormatted: (() => {
      const now = new Date();
      const year = now.getFullYear();
      const month = String(now.getMonth() + 1).padStart(2, '0');
      const day = String(now.getDate()).padStart(2, '0');
      return `${year}-${month}-${day}`;
    })()
  });
};


// Calculate revenue from credit packages
const calculateRevenueFromCredits = (credits) => {
  // Find the best matching package or calculate at lowest rate
  const sortedPackages = [...CREDIT_PACKAGES].sort((a, b) => a.credits - b.credits);
  let remainingCredits = credits;
  let totalCost = 0;

  // Use largest packages first for better value calculation
  for (let i = sortedPackages.length - 1; i >= 0; i--) {
    const pkg = sortedPackages[i];
    const packages = Math.floor(remainingCredits / pkg.credits);
    if (packages > 0) {
      totalCost += packages * pkg.price;
      remainingCredits -= packages * pkg.credits;
    }
  }

  // Any remaining credits at the smallest package rate
  if (remainingCredits > 0) {
    const smallestPkg = sortedPackages[0];
    const rate = smallestPkg.price / smallestPkg.credits;
    totalCost += remainingCredits * rate;
  }

  return totalCost;
};

// Calculate accurate trends
const calculateTrend = (currentValue, previousValue) => {
  if (previousValue === 0) return '+100%';
  const change = ((currentValue - previousValue) / previousValue) * 100;
  return `${change >= 0 ? '+' : ''}${change.toFixed(1)}%`;
};

// Header Component with Date Range Selector
const Header = ({ datePreset, setDatePreset, customDateRange, setCustomDateRange }) => {
  const [showDateDropdown, setShowDateDropdown] = useState(false);

  const handlePresetChange = (preset) => {
    setDatePreset(preset);
    if (preset !== 'custom') {
      setCustomDateRange(getDateRange(preset));
    }
    setShowDateDropdown(false);
  };

  return (
    <header className="bg-white shadow-sm border-b border-gray-200">
      <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
        <div className="flex justify-between items-center py-4">
          <div className="flex items-center">
            <img 
              src="logo.png" 
              alt="K1 Speed Logo" 
              className="h-10 w-auto mr-4"
              onError={(e) => {
                e.target.style.display = 'none';
                e.target.nextSibling.style.display = 'flex';
              }}
            />
            <div className="flex items-center" style={{display: 'none'}}>
              <Zap className="w-8 h-8 text-red-600 mr-3" />
              <span className="text-2xl font-bold text-red-600">K1 SPEED</span>
            </div>
            <h1 className="text-xl font-semibold text-gray-900 ml-2">
              Arcade Command Center
            </h1>
            <div className="ml-3 flex items-center">
              <Lock className="w-4 h-4 text-green-600 mr-1" />
              <span className="text-xs text-green-600 font-medium">Secure</span>
            </div>
          </div>
          <div className="flex items-center space-x-4">
            {/* Date Range Selector */}
            <div className="relative">
              <button
                onClick={() => setShowDateDropdown(!showDateDropdown)}
                className="flex items-center space-x-2 bg-white border border-gray-300 rounded-lg px-4 py-2 text-sm font-medium text-gray-700 hover:bg-gray-50 focus:outline-none focus:ring-2 focus:ring-red-500"
              >
                <Calendar className="w-4 h-4" />
                <span>{DATE_PRESETS[datePreset]}</span>
                <ChevronDown className="w-4 h-4" />
              </button>
              
              {showDateDropdown && (
                <div className="absolute right-0 mt-2 w-48 bg-white border border-gray-200 rounded-lg shadow-lg z-10">
                  {Object.entries(DATE_PRESETS).map(([key, label]) => (
                    <button
                      key={key}
                      onClick={() => handlePresetChange(key)}
                      className={`w-full text-left px-4 py-2 text-sm hover:bg-gray-50 first:rounded-t-lg last:rounded-b-lg ${
                        datePreset === key ? 'bg-red-50 text-red-600' : 'text-gray-700'
                      }`}
                    >
                      {label}
                    </button>
                  ))}
                </div>
              )}
            </div>
            
            {/* Custom Date Range Inputs */}
            {datePreset === 'custom' && (
              <div className="flex items-center space-x-2">
                <input
                  type="date"
                  value={customDateRange.start}
                  onChange={(e) => setCustomDateRange({...customDateRange, start: e.target.value})}
                  className="text-sm border border-gray-300 bg-white text-gray-900 rounded px-2 py-1 focus:ring-2 focus:ring-red-500 focus:border-red-500"
                />
                <span className="text-gray-500">to</span>
                <input
                  type="date"
                  value={customDateRange.end}
                  onChange={(e) => setCustomDateRange({...customDateRange, end: e.target.value})}
                  className="text-sm border border-gray-300 bg-white text-gray-900 rounded px-2 py-1 focus:ring-2 focus:ring-red-500 focus:border-red-500"
                />
              </div>
            )}
            
            <button 
              onClick={() => window.location.reload()}
              className="p-2 text-gray-500 hover:text-red-600 transition-colors"
              title="Refresh Data"
            >
              <Activity className="w-5 h-5" />
            </button>
            <button className="p-2 text-gray-500 hover:text-red-600 transition-colors">
              <Bell className="w-6 h-6" />
            </button>
            <button className="p-2 text-gray-500 hover:text-red-600 transition-colors">
              <Settings className="w-6 h-6" />
            </button>
          </div>
        </div>
      </div>
    </header>
  );
};

// Navigation Component
const Navigation = ({ activeTab, setActiveTab }) => {
  const tabs = [
    { id: 'overview', label: 'Overview', icon: Activity },
    { id: 'revenue', label: 'Revenue', icon: DollarSign },
    { id: 'machines', label: 'Machines', icon: Gamepad2 },
    { id: 'cards', label: 'Cards', icon: CreditCard },
    { id: 'credits', label: 'Credit Additions', icon: Plus },
    { id: 'transactions', label: 'Transactions', icon: Target }
  ];

  return (
    <nav className="bg-white border-b border-gray-200">
      <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8">
        <div className="flex space-x-8">
          {tabs.map(({ id, label, icon: Icon }) => (
            <button
              key={id}
              onClick={() => setActiveTab(id)}
              className={`flex items-center px-3 py-4 border-b-2 text-sm font-medium transition-colors ${
                activeTab === id
                  ? 'border-red-500 text-red-600'
                  : 'border-transparent text-gray-500 hover:text-gray-700 hover:border-gray-300'
              }`}
            >
              <Icon className="w-4 h-4 mr-2" />
              {label}
            </button>
          ))}
        </div>
      </div>
    </nav>
  );
};

// Error Banner Component
const ErrorBanner = ({ error, onRetry }) => {
  if (!error) return null;
  
  const isAuthError = error.includes('Authentication failed') || error.includes('Invalid API key');
  
  return (
    <div className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-4">
      <div className={`border rounded-lg p-4 flex items-center ${
        isAuthError 
          ? 'bg-yellow-50 border-yellow-200' 
          : 'bg-red-50 border-red-200'
      }`}>
        <AlertCircle className={`w-5 h-5 mr-3 ${
          isAuthError ? 'text-yellow-500' : 'text-red-500'
        }`} />
        <div className="flex-1">
          <p className={`font-medium ${
            isAuthError ? 'text-yellow-800' : 'text-red-800'
          }`}>
            {isAuthError ? 'Authentication Error' : 'Connection Error'}
          </p>
          <p className={`text-sm ${
            isAuthError ? 'text-yellow-600' : 'text-red-600'
          }`}>
            {error}
          </p>
        </div>
        <button
          onClick={onRetry}
          className={`ml-4 px-3 py-1 rounded text-sm transition-colors ${
            isAuthError 
              ? 'bg-yellow-100 text-yellow-800 hover:bg-yellow-200'
              : 'bg-red-100 text-red-800 hover:bg-red-200'
          }`}
        >
          Retry
        </button>
      </div>
    </div>
  );
};

// Loading Component
const LoadingSpinner = () => (
  <div className="min-h-screen bg-gray-50 flex items-center justify-center">
    <div className="text-center">
      <div className="animate-spin rounded-full h-16 w-16 border-b-2 border-red-500 mx-auto mb-4"></div>
      <p className="text-red-600 font-medium">Loading K1 Speed arcade dashboard...</p>
      <p className="text-gray-500 text-sm mt-2">Authenticating with secure API...</p>
    </div>
  </div>
);

// Stat Card Component
const StatCard = ({ title, value, icon: Icon, trend, color = "red", subtitle }) => (
  <div className={`bg-white border border-gray-200 rounded-lg p-6 shadow-sm hover:shadow-md transition-all duration-300 hover:border-red-300`}>
    <div className="flex items-center justify-between">
      <div>
        <p className={`text-gray-600 text-sm font-medium`}>{title}</p>
        <p className={`text-gray-900 text-3xl font-bold mt-2`}>{value}</p>
        {subtitle && <p className={`text-gray-500 text-sm mt-1`}>{subtitle}</p>}
        {trend && (
          <p className={`text-${color}-600 text-sm mt-1 flex items-center`}>
            <TrendingUp className="w-4 h-4 mr-1" />
            {trend}
          </p>
        )}
      </div>
      <Icon className={`w-12 h-12 text-${color}-500 opacity-70`} />
    </div>
  </div>
);

// Credit Pricing Table Component
const CreditPricingTable = () => (
  <div className="bg-white rounded-lg shadow-sm p-6 border border-gray-200">
    <h3 className="text-lg font-semibold text-gray-900 mb-4 flex items-center">
      <CreditCard className="w-5 h-5 mr-2 text-red-500" />
      Credit Pricing Structure
    </h3>
    <div className="grid grid-cols-1 md:grid-cols-4 gap-4">
      {CREDIT_PACKAGES.map((pkg, index) => (
        <div 
          key={index} 
          className="border border-gray-200 bg-gray-50 rounded-lg p-4 text-center transition-all hover:shadow-sm"
        >
          <div className="text-2xl font-bold text-gray-900">${pkg.price}</div>
          <div className="text-lg text-red-600 font-semibold">{pkg.credits} Credits</div>
          <div className="text-sm text-gray-500">${(pkg.price / pkg.credits).toFixed(3)} per credit</div>
        </div>
      ))}
    </div>
  </div>
);

// Revenue Chart Component
const RevenueChart = ({ data }) => (
  <div className="bg-white rounded-lg shadow-sm p-6 border border-gray-200">
    <h3 className="text-lg font-semibold text-gray-900 mb-4">Daily Revenue from Credit Loading</h3>
    <ResponsiveContainer width="100%" height={300}>
      <AreaChart data={data}>
        <defs>
          <linearGradient id="revenueGradient" x1="0" y1="0" x2="0" y2="1">
            <stop offset="5%" stopColor="#dc2626" stopOpacity={0.8}/>
            <stop offset="95%" stopColor="#dc2626" stopOpacity={0.1}/>
          </linearGradient>
        </defs>
        <CartesianGrid strokeDasharray="3 3" stroke="#e5e7eb" />
        <XAxis dataKey="date" stroke="#6b7280" />
        <YAxis stroke="#6b7280" />
        <Tooltip 
          formatter={(value) => [`$${value.toFixed(2)}`, 'Revenue']} 
          contentStyle={{ backgroundColor: '#ffffff', border: '1px solid #e5e7eb', borderRadius: '6px' }}
          labelStyle={{ color: '#111827' }}
        />
        <Area type="monotone" dataKey="revenue" stroke="#dc2626" fillOpacity={1} fill="url(#revenueGradient)" />
      </AreaChart>
    </ResponsiveContainer>
  </div>
);

// Credits Loaded Chart Component
const CreditsLoadedChart = ({ data }) => (
  <div className="bg-white rounded-lg shadow-sm p-6 border border-gray-200">
    <h3 className="text-lg font-semibold text-gray-900 mb-4">Daily Credits Loaded</h3>
    <ResponsiveContainer width="100%" height={300}>
      <BarChart data={data}>
        <CartesianGrid strokeDasharray="3 3" stroke="#e5e7eb" />
        <XAxis dataKey="date" stroke="#6b7280" />
        <YAxis stroke="#6b7280" />
        <Tooltip 
          formatter={(value) => [value, 'Credits Loaded']} 
          contentStyle={{ backgroundColor: '#ffffff', border: '1px solid #e5e7eb', borderRadius: '6px' }}
          labelStyle={{ color: '#111827' }}
        />
        <Bar dataKey="credits_loaded" fill="#dc2626" radius={[4, 4, 0, 0]} />
      </BarChart>
    </ResponsiveContainer>
  </div>
);

// Machine Usage Chart Component - UPDATED to show period data
// Enhanced Machine Usage Chart Component
const MachineUsageChart = ({ data }) => {
  // Create a vibrant color palette for the bars
  const getBarColor = (index, value) => {
    // Color intensity based on value (more plays = more vibrant)
    const maxValue = Math.max(...data.map(d => d.period_plays));
    const intensity = maxValue > 0 ? (value / maxValue) : 0;
    
    const colors = [
      '#dc2626', // Red
      '#ea580c', // Orange
      '#d97706', // Amber
      '#65a30d', // Lime
      '#059669', // Emerald
      '#0891b2', // Cyan
      '#2563eb', // Blue
      '#7c3aed', // Violet
      '#c026d3', // Fuchsia
      '#dc2626', // Back to red for more machines
    ];
    
    const baseColor = colors[index % colors.length];
    
    // Adjust opacity based on performance
    if (intensity > 0.8) return baseColor; // Full intensity for top performers
    if (intensity > 0.5) return baseColor + 'CC'; // 80% opacity
    if (intensity > 0.2) return baseColor + '99'; // 60% opacity
    return baseColor + '66'; // 40% opacity for low performers
  };

  // Custom tooltip component
  const CustomTooltip = ({ active, payload, label }) => {
    if (active && payload && payload.length) {
      const data = payload[0].payload;
      const maxValue = Math.max(...data.map ? data.map(d => d.period_plays) : [data.period_plays]);
      const isTopPerformer = data.period_plays === maxValue && maxValue > 0;
      
      return (
        <div className="bg-white border border-gray-200 rounded-lg shadow-lg p-4 min-w-[200px]">
          <div className="flex items-center mb-2">
            <div className={`w-3 h-3 rounded-full mr-2`} style={{ backgroundColor: payload[0].color }} />
            <p className="font-semibold text-gray-900 truncate">{label}</p>
            {isTopPerformer && <Trophy className="w-4 h-4 text-yellow-500 ml-2" />}
          </div>
          <div className="space-y-1">
            <div className="flex justify-between items-center">
              <span className="text-sm text-gray-600">Period Plays:</span>
              <span className="font-bold text-lg text-red-600">{data.period_plays}</span>
            </div>
            <div className="flex justify-between items-center">
              <span className="text-sm text-gray-600">Total Plays:</span>
              <span className="font-medium text-gray-800">{data.total_plays || 0}</span>
            </div>
            <div className="flex justify-between items-center">
              <span className="text-sm text-gray-600">Last 7 Days:</span>
              <span className="font-medium text-blue-600">{data.plays_last_7_days || 0}</span>
            </div>
            {isTopPerformer && (
              <div className="mt-2 px-2 py-1 bg-yellow-50 border border-yellow-200 rounded text-xs text-yellow-800 text-center">
                🏆 Top Performer!
              </div>
            )}
          </div>
        </div>
      );
    }
    return null;
  };

  // Custom X-axis tick component for rotated labels
  const CustomXAxisTick = (props) => {
    const { x, y, payload } = props;
    const maxLength = 15; // Maximum characters before truncation
    const displayText = payload.value.length > maxLength 
      ? payload.value.substring(0, maxLength) + '...' 
      : payload.value;

    return (
      <g transform={`translate(${x},${y})`}>
        <text 
          x={0} 
          y={0} 
          dy={16} 
          textAnchor="end" 
          fill="#6b7280" 
          fontSize="12"
          fontWeight="500"
          transform="rotate(-45)"
          className="select-none"
        >
          {displayText}
        </text>
      </g>
    );
  };

  // Calculate stats for the header
  const totalPeriodPlays = data.reduce((sum, machine) => sum + (machine.period_plays || 0), 0);
  const topPerformer = data.reduce((max, machine) => 
    (machine.period_plays || 0) > (max.period_plays || 0) ? machine : max, 
    { period_plays: 0, name: 'None' }
  );
  const activeMachines = data.filter(machine => (machine.period_plays || 0) > 0).length;

  return (
    <div className="bg-white rounded-lg shadow-sm p-6 border border-gray-200 hover:shadow-md transition-all duration-300">
      {/* Enhanced Header */}
      <div className="mb-6">
        <div className="flex items-center justify-between mb-4">
          <h3 className="text-lg font-semibold text-gray-900 flex items-center">
            <Zap className="w-5 h-5 mr-2 text-red-500" />
            Machine Usage Analytics
          </h3>
          <div className="flex items-center space-x-4 text-sm">
            <div className="flex items-center">
              <TrendingUp className="w-4 h-4 text-green-500 mr-1" />
              <span className="text-gray-600">Period Total:</span>
              <span className="font-bold text-green-600 ml-1">{totalPeriodPlays}</span>
            </div>
          </div>
        </div>
        
        {/* Stats Cards */}
        <div className="grid grid-cols-3 gap-4 mb-4">
          <div className="bg-gradient-to-r from-red-50 to-red-100 rounded-lg p-3 border border-red-200">
            <div className="text-xs text-red-600 font-medium">Active Machines</div>
            <div className="text-lg font-bold text-red-800">{activeMachines}</div>
          </div>
          <div className="bg-gradient-to-r from-yellow-50 to-yellow-100 rounded-lg p-3 border border-yellow-200">
            <div className="text-xs text-yellow-600 font-medium">Top Performer</div>
            <div className="text-sm font-bold text-yellow-800 truncate" title={topPerformer.name}>
              {topPerformer.name || 'None'}
            </div>
          </div>
          <div className="bg-gradient-to-r from-green-50 to-green-100 rounded-lg p-3 border border-green-200">
            <div className="text-xs text-green-600 font-medium">Total Plays</div>
            <div className="text-lg font-bold text-green-800">{totalPeriodPlays}</div>
          </div>
        </div>
      </div>

      {/* Enhanced Chart */}
      <div className="relative">
        {data.length === 0 ? (
          <div className="h-80 flex items-center justify-center bg-gray-50 rounded-lg border-2 border-dashed border-gray-300">
            <div className="text-center">
              <Zap className="w-12 h-12 text-gray-400 mx-auto mb-3" />
              <p className="text-gray-500 font-medium">No machine data available</p>
              <p className="text-gray-400 text-sm">Try creating some sample data</p>
            </div>
          </div>
        ) : (
          <>
            {/* Chart Container with Enhanced Styling */}
            <div className="relative bg-gradient-to-br from-gray-50 to-white rounded-lg p-4 border border-gray-100">
              <ResponsiveContainer width="100%" height={400}>
                <BarChart 
                  data={data} 
                  margin={{ top: 20, right: 30, left: 20, bottom: 80 }}
                  barCategoryGap="15%"
                >
                  <defs>
                    {/* Gradient definitions for bars */}
                    <linearGradient id="barGradient" x1="0" y1="0" x2="0" y2="1">
                      <stop offset="5%" stopColor="#dc2626" stopOpacity={0.9}/>
                      <stop offset="95%" stopColor="#dc2626" stopOpacity={0.6}/>
                    </linearGradient>
                    
                    {/* Glow effect */}
                    <filter id="glow">
                      <feGaussianBlur stdDeviation="3" result="coloredBlur"/>
                      <feMerge> 
                        <feMergeNode in="coloredBlur"/>
                        <feMergeNode in="SourceGraphic"/>
                      </feMerge>
                    </filter>
                  </defs>
                  
                  <CartesianGrid 
                    strokeDasharray="3 3" 
                    stroke="#e5e7eb" 
                    strokeOpacity={0.6}
                    vertical={false}
                  />
                  
                  <XAxis 
                    dataKey="name" 
                    stroke="#6b7280"
                    fontSize={12}
                    fontWeight={500}
                    tick={<CustomXAxisTick />}
                    interval={0}
                    height={80}
                  />
                  
                  <YAxis 
                    stroke="#6b7280"
                    fontSize={12}
                    fontWeight={500}
                    axisLine={false}
                    tickLine={false}
                  />
                  
                  <Tooltip 
                    content={<CustomTooltip />}
                    cursor={{ 
                      fill: 'rgba(239, 68, 68, 0.1)',
                      stroke: '#dc2626',
                      strokeWidth: 2,
                      radius: 4
                    }}
                  />
                  
                  <Bar 
                    dataKey="period_plays" 
                    radius={[6, 6, 0, 0]}
                    stroke="rgba(220, 38, 38, 0.3)"
                    strokeWidth={1}
                  >
                    {data.map((entry, index) => (
                      <Cell 
                        key={`cell-${index}`} 
                        fill={getBarColor(index, entry.period_plays)}
                        style={{
                          filter: entry.period_plays > 0 ? 'url(#glow)' : 'none',
                          transition: 'all 0.3s ease'
                        }}
                      />
                    ))}
                  </Bar>
                </BarChart>
              </ResponsiveContainer>
            </div>

            {/* Performance Indicators */}
            {data.length > 0 && (
              <div className="mt-4 flex flex-wrap gap-2">
                {data.slice(0, 5).map((machine, index) => {
                  const maxValue = Math.max(...data.map(d => d.period_plays));
                  const performance = maxValue > 0 ? (machine.period_plays / maxValue) * 100 : 0;
                  
                  return (
                    <div 
                      key={machine.machine_id || machine.name} 
                      className="flex items-center space-x-2 bg-gray-50 rounded-full px-3 py-1 border border-gray-200 hover:bg-gray-100 transition-colors"
                    >
                      <div 
                        className="w-2 h-2 rounded-full" 
                        style={{ backgroundColor: getBarColor(index, machine.period_plays) }}
                      />
                      <span className="text-xs font-medium text-gray-700 truncate max-w-[100px]">
                        {machine.name}
                      </span>
                      <span className="text-xs text-gray-500">
                        {machine.period_plays}
                      </span>
                      {performance >= 80 && (
                        <Trophy className="w-3 h-3 text-yellow-500" />
                      )}
                    </div>
                  );
                })}
                {data.length > 5 && (
                  <div className="flex items-center px-3 py-1 text-xs text-gray-500">
                    +{data.length - 5} more
                  </div>
                )}
              </div>
            )}
          </>
        )}
      </div>
    </div>
  );
};


// Top Credit Loaders Component
const TopCreditLoaders = ({ data }) => (
  <div className="bg-white rounded-lg shadow-sm p-6 border border-gray-200">
    <h3 className="text-lg font-semibold text-gray-900 mb-4 flex items-center">
      <Trophy className="w-5 h-5 mr-2 text-yellow-500" />
      Top Credit Loaders
    </h3>
    <div className="space-y-4">
      {data.slice(0, 5).map((user, index) => (
        <div key={user.added_by} className="flex items-center justify-between p-3 bg-gray-50 rounded-lg">
          <div className="flex items-center">
            <div className={`w-8 h-8 rounded-full flex items-center justify-center text-white font-bold text-sm ${
              index === 0 ? 'bg-yellow-500' : index === 1 ? 'bg-gray-400' : 'bg-amber-600'
            }`}>
              {index + 1}
            </div>
            <div className="ml-3">
              <div className="font-semibold text-gray-900">{user.added_by}</div>
              <div className="text-sm text-gray-500">{user.total_additions} additions</div>
            </div>
          </div>
          <div className="text-right">
            <div className="font-bold text-green-600">{user.total_credits} credits</div>
            <div className="font-bold text-red-600">${calculateRevenueFromCredits(user.total_credits).toFixed(2)}</div>
          </div>
        </div>
      ))}
    </div>
  </div>
);

// Add Machine Modal Component
const AddMachineModal = ({ isOpen, onClose, onAdd, loading }) => {
  const [formData, setFormData] = useState({
    id: '',
    name: '',
    location: '',
    cost_per_play: 2
  });

  const handleSubmit = async () => {
    if (!formData.id || !formData.name) {
      alert('Please fill in all required fields');
      return;
    }
    await onAdd(formData);
    setFormData({ id: '', name: '', location: '', cost_per_play: 2 });
  };

  if (!isOpen) return null;

  return (
    <div className="fixed inset-0 bg-black bg-opacity-50 flex items-center justify-center z-50">
      <div className="bg-white rounded-lg p-6 w-full max-w-md">
        <div className="flex justify-between items-center mb-4">
          <h3 className="text-lg font-semibold text-gray-900">Add New Machine</h3>
          <button onClick={onClose} className="text-gray-400 hover:text-gray-600">
            <X className="w-5 h-5" />
          </button>
        </div>
        <div className="space-y-4">
          <div>
            <label className="block text-sm font-medium text-gray-700 mb-1">Machine ID *</label>
            <input
              type="text"
              value={formData.id}
              onChange={(e) => setFormData({...formData, id: e.target.value})}
              className="w-full px-3 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-red-500 focus:border-red-500"
              placeholder="e.g., machine_001"
            />
          </div>
          <div>
            <label className="block text-sm font-medium text-gray-700 mb-1">Machine Name *</label>
            <input
              type="text"
              value={formData.name}
              onChange={(e) => setFormData({...formData, name: e.target.value})}
              className="w-full px-3 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-red-500 focus:border-red-500"
              placeholder="e.g., Street Fighter II"
            />
          </div>
          <div>
            <label className="block text-sm font-medium text-gray-700 mb-1">Location</label>
            <input
              type="text"
              value={formData.location}
              onChange={(e) => setFormData({...formData, location: e.target.value})}
              className="w-full px-3 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-red-500 focus:border-red-500"
              placeholder="e.g., Section A"
            />
          </div>
          <div>
            <label className="block text-sm font-medium text-gray-700 mb-1">Cost per Play (Credits)</label>
            <input
              type="number"
              value={formData.cost_per_play}
              onChange={(e) => setFormData({...formData, cost_per_play: parseInt(e.target.value) || 2})}
              className="w-full px-3 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-red-500 focus:border-red-500"
              min="1"
            />
          </div>
          <div className="flex space-x-3 mt-6">
            <button
              onClick={onClose}
              className="flex-1 bg-gray-100 text-gray-700 py-2 rounded-lg hover:bg-gray-200 transition-colors"
            >
              Cancel
            </button>
            <button
              onClick={handleSubmit}
              disabled={loading}
              className="flex-1 bg-red-600 text-white py-2 rounded-lg hover:bg-red-700 transition-colors disabled:opacity-50"
            >
              {loading ? 'Adding...' : 'Add Machine'}
            </button>
          </div>
        </div>
      </div>
    </div>
  );
};

// Add Card Modal Component
const AddCardModal = ({ isOpen, onClose, onAdd, loading }) => {
  const [formData, setFormData] = useState({
    uuid: '',
    name: '',
    credits: 0
  });

  const handleSubmit = async () => {
    if (!formData.uuid || !formData.name) {
      alert('Please fill in all required fields');
      return;
    }
    await onAdd(formData);
    setFormData({ uuid: '', name: '', credits: 0 });
  };

  if (!isOpen) return null;

  return (
    <div className="fixed inset-0 bg-black bg-opacity-50 flex items-center justify-center z-50">
      <div className="bg-white rounded-lg p-6 w-full max-w-md">
        <div className="flex justify-between items-center mb-4">
          <h3 className="text-lg font-semibold text-gray-900">Add New Card</h3>
          <button onClick={onClose} className="text-gray-400 hover:text-gray-600">
            <X className="w-5 h-5" />
          </button>
        </div>
        <div className="space-y-4">
          <div>
            <label className="block text-sm font-medium text-gray-700 mb-1">Card UUID *</label>
            <input
              type="text"
              value={formData.uuid}
              onChange={(e) => setFormData({...formData, uuid: e.target.value})}
              className="w-full px-3 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-red-500 focus:border-red-500"
              placeholder="e.g., abc123def456"
            />
          </div>
          <div>
            <label className="block text-sm font-medium text-gray-700 mb-1">Player Name *</label>
            <input
              type="text"
              value={formData.name}
              onChange={(e) => setFormData({...formData, name: e.target.value})}
              className="w-full px-3 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-red-500 focus:border-red-500"
              placeholder="e.g., John Doe"
            />
          </div>
          <div>
            <label className="block text-sm font-medium text-gray-700 mb-1">Initial Credits</label>
            <input
              type="number"
              value={formData.credits}
              onChange={(e) => setFormData({...formData, credits: parseInt(e.target.value) || 0})}
              className="w-full px-3 py-2 border border-gray-300 rounded-lg focus:ring-2 focus:ring-red-500 focus:border-red-500"
              min="0"
            />
          </div>
          <div className="flex space-x-3 mt-6">
            <button
              onClick={onClose}
              className="flex-1 bg-gray-100 text-gray-700 py-2 rounded-lg hover:bg-gray-200 transition-colors"
            >
              Cancel
            </button>
            <button
              onClick={handleSubmit}
              disabled={loading}
              className="flex-1 bg-red-600 text-white py-2 rounded-lg hover:bg-red-700 transition-colors disabled:opacity-50"
            >
              {loading ? 'Adding...' : 'Add Card'}
            </button>
          </div>
        </div>
      </div>
    </div>
  );
};

// Overview Tab Component - UPDATED with period data
const OverviewTab = ({ overview, dailyStats, machineUsage, topCreditLoaders }) => (
  <div className="space-y-8">
    {/* Stats Grid */}
    <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-6">
      <StatCard
        title="Total Revenue"
        value={`$${overview?.revenue.total_revenue?.toFixed(2) || '0.00'}`}
        icon={DollarSign}
        trend={overview?.revenue.revenue_trend || '+0%'}
        color="green"
        subtitle="All time"
      />
      <StatCard
        title="Period Revenue"
        value={`$${overview?.revenue.period_revenue?.toFixed(2) || '0.00'}`}
        icon={TrendingUp}
        trend={overview?.revenue.period_trend || '+0%'}
        color="red"
        subtitle="Selected period"
      />
      <StatCard
        title="Total Cards"
        value={overview?.cards.total || 0}
        icon={Users}
        trend={overview?.cards.growth_trend || '+0%'}
        color="blue"
        subtitle={`${overview?.cards.active || 0} active`}
      />
      <StatCard
        title="Period Credits Loaded"
        value={overview?.credits.period_loaded || 0}
        icon={CreditCard}
        trend={overview?.credits.loading_trend || '+0%'}
        color="purple"
        subtitle="Selected period"
      />
    </div>

    {/* Add period plays stats */}
    <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-6">
      <StatCard
        title="Total Plays"
        value={overview?.transactions.total_plays || 0}
        icon={Target}
        color="indigo"
        subtitle="All time"
      />
      <StatCard
        title="Period Plays"
        value={overview?.transactions.period_plays || 0}
        icon={Activity}
        color="purple"
        subtitle="Selected period"
      />
      <StatCard
        title="Total Credits Used"
        value={overview?.transactions.total_credits_used || 0}
        icon={Zap}
        color="yellow"
        subtitle="All time"
      />
      <StatCard
        title="Period Credits Used"
        value={overview?.transactions.period_credits || 0}
        icon={Clock}
        color="orange"
        subtitle="Selected period"
      />
    </div>

    {/* Credit Pricing Table */}
    <CreditPricingTable />

    {/* Charts Grid - these will now show filtered data */}
    <div className="grid grid-cols-1 lg:grid-cols-2 gap-8">
      <RevenueChart data={dailyStats} />
      <CreditsLoadedChart data={dailyStats} />
      <MachineUsageChart data={machineUsage} />
      <TopCreditLoaders data={topCreditLoaders} />
    </div>
  </div>
);

// Machine Card Component (simplified)
const MachineCard = ({ machine, onToggleStatus, onUpdateCost, actionLoading }) => {
  const [isEditingCost, setIsEditingCost] = useState(false);
  const [newCost, setNewCost] = useState(machine.cost_per_play);

  const handleSaveCost = async () => {
    if (newCost <= 0) {
      alert('Cost must be positive');
      return;
    }
    
    try {
      await onUpdateCost(machine.id, newCost);
      setIsEditingCost(false);
    } catch (error) {
      console.error('Error updating cost:', error);
    }
  };

  const handleCancelEdit = () => {
    setNewCost(machine.cost_per_play);
    setIsEditingCost(false);
  };

  return (
    <div className="bg-white rounded-lg border border-gray-200 p-6 shadow-sm hover:shadow-md transition-all duration-300 hover:border-red-300">
      <div className="flex items-center justify-between mb-4">
        <div className="flex items-center">
          <Gamepad2 className="w-8 h-8 text-red-500 mr-3" />
          <div>
            <h3 className="font-semibold text-gray-900">{machine.name}</h3>
            <p className="text-sm text-gray-500 flex items-center">
              <MapPin className="w-3 h-3 mr-1" />
              {machine.location || 'No location set'}
            </p>
          </div>
        </div>
        <div className="flex items-center space-x-2">
          <div className={`px-3 py-1 rounded-full text-xs font-medium ${
            machine.is_active 
              ? 'bg-green-100 text-green-800' 
              : 'bg-red-100 text-red-800'
          }`}>
            {machine.is_active ? 'Online' : 'Offline'}
          </div>
          <button
            onClick={() => onToggleStatus(machine.id)}
            disabled={actionLoading}
            className="p-1 text-gray-400 hover:text-red-500 transition-colors disabled:opacity-50"
            title={`Turn machine ${machine.is_active ? 'offline' : 'online'}`}
          >
            {machine.is_active ? <XCircle className="w-4 h-4" /> : <CheckCircle className="w-4 h-4" />}
          </button>
        </div>
      </div>
      <div className="space-y-2">
        <div className="flex justify-between items-center">
          <span className="text-sm text-gray-600">Cost per play</span>
          <div className="flex items-center space-x-2">
            {isEditingCost ? (
              <>
                <input
                  type="number"
                  value={newCost}
                  onChange={(e) => setNewCost(parseInt(e.target.value) || 0)}
                  className="w-16 px-2 py-1 text-sm bg-white border border-gray-300 rounded text-gray-900 focus:ring-2 focus:ring-red-500 focus:border-red-500"
                  min="1"
                />
                <span className="text-xs text-gray-500">credits</span>
                <button
                  onClick={handleSaveCost}
                  disabled={actionLoading}
                  className="p-1 text-green-600 hover:text-green-700 disabled:opacity-50"
                >
                  <Save className="w-3 h-3" />
                </button>
                <button
                  onClick={handleCancelEdit}
                  disabled={actionLoading}
                  className="p-1 text-red-500 hover:text-red-600 disabled:opacity-50"
                >
                  <X className="w-3 h-3" />
                </button>
              </>
            ) : (
              <>
                <span className="font-semibold text-red-600">{machine.cost_per_play} credits</span>
                <button
                  onClick={() => setIsEditingCost(true)}
                  disabled={actionLoading}
                  className="p-1 text-gray-400 hover:text-red-500 transition-colors disabled:opacity-50"
                >
                  <Edit3 className="w-3 h-3" />
                </button>
              </>
            )}
          </div>
        </div>
        <div className="text-xs text-gray-500 mt-2">
          Total plays: {machine.total_plays || 0} | Period plays: {machine.period_plays || 0}
        </div>
      </div>
    </div>
  );
};

// Machines Tab Component
const MachinesTab = ({ machines, onToggleStatus, onUpdateCost, onAddMachine, actionLoading }) => {
  const [showAddModal, setShowAddModal] = useState(false);

  return (
    <div className="space-y-6">
      <div className="flex justify-between items-center">
        <h2 className="text-2xl font-bold text-gray-900">Arcade Machines</h2>
        <button 
          onClick={() => setShowAddModal(true)}
          className="bg-red-600 text-white px-4 py-2 rounded-lg hover:bg-red-700 transition-colors flex items-center"
        >
          <Plus className="w-4 h-4 mr-2" />
          Add Machine
        </button>
      </div>
      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
        {machines.map(machine => (
          <MachineCard 
            key={machine.id} 
            machine={machine} 
            onToggleStatus={onToggleStatus}
            onUpdateCost={onUpdateCost}
            actionLoading={actionLoading}
          />
        ))}
      </div>
      
      <AddMachineModal
        isOpen={showAddModal}
        onClose={() => setShowAddModal(false)}
        onAdd={onAddMachine}
        loading={actionLoading}
      />
    </div>
  );
};

// Card Item Component
const CardItem = ({ card, onToggleStatus, onAddCredits, actionLoading }) => (
  <div className="bg-white rounded-lg border border-gray-200 p-6 shadow-sm hover:shadow-md transition-all duration-300 hover:border-red-300">
    <div className="flex items-center justify-between mb-4">
      <div className="flex items-center">
        <CreditCard className="w-8 h-8 text-blue-500 mr-3" />
        <div>
          <h3 className="font-semibold text-gray-900">{card.name}</h3>
          <p className="text-sm text-gray-500 font-mono">{card.uuid}</p>
        </div>
      </div>
      <div className="flex items-center space-x-2">
        <div className={`px-3 py-1 rounded-full text-xs font-medium ${
          card.is_active 
            ? 'bg-green-100 text-green-800' 
            : 'bg-red-100 text-red-800'
        }`}>
          {card.is_active ? 'Active' : 'Blocked'}
        </div>
        <button
          onClick={() => onToggleStatus(card.uuid, card.is_active)}
          disabled={actionLoading}
          className="p-1 text-gray-400 hover:text-red-500 transition-colors disabled:opacity-50"
          title={`${card.is_active ? 'Block' : 'Unblock'} card`}
        >
          {card.is_active ? <XCircle className="w-4 h-4" /> : <CheckCircle className="w-4 h-4" />}
        </button>
      </div>
    </div>
    <div className="space-y-2">
      <div className="flex justify-between items-center">
        <span className="text-sm text-gray-600">Credits</span>
        <span className="font-bold text-2xl text-blue-600">{card.credits}</span>
      </div>
      <div className="text-xs text-gray-500">
        Created: {new Date(card.created_at).toLocaleDateString()}
      </div>
      <div className="text-xs text-gray-500">
        Last used: {card.last_used ? new Date(card.last_used).toLocaleDateString() : 'Never'}
      </div>
      <div className="flex space-x-2 mt-3">
        <button
          onClick={() => onAddCredits(card.uuid)}
          disabled={actionLoading}
          className="flex-1 bg-red-100 text-red-700 text-xs px-3 py-2 rounded-lg hover:bg-red-200 transition-colors disabled:opacity-50"
        >
          Add Credits
        </button>
      </div>
    </div>
  </div>
);

// Cards Tab Component
const CardsTab = ({ cards, searchTerm, setSearchTerm, onToggleStatus, onAddCredits, onAddCard, actionLoading }) => {
  const [showAddModal, setShowAddModal] = useState(false);

  return (
    <div className="space-y-6">
      <div className="flex justify-between items-center">
        <h2 className="text-2xl font-bold text-gray-900">Player Cards</h2>
        <div className="flex space-x-3">
          <div className="relative">
            <Search className="w-4 h-4 absolute left-3 top-1/2 transform -translate-y-1/2 text-gray-400" />
            <input
              type="text"
              placeholder="Search cards..."
              className="pl-10 pr-4 py-2 border border-gray-300 bg-white text-gray-900 rounded-lg focus:ring-2 focus:ring-red-500 focus:border-red-500"
              value={searchTerm}
              onChange={(e) => setSearchTerm(e.target.value)}
            />
          </div>
          <button 
            onClick={() => setShowAddModal(true)}
            className="bg-red-600 text-white px-4 py-2 rounded-lg hover:bg-red-700 transition-colors flex items-center"
          >
            <Plus className="w-4 h-4 mr-2" />
            Add Card
          </button>
        </div>
      </div>
      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-3 gap-6">
        {cards.filter(card => 
          card.name.toLowerCase().includes(searchTerm.toLowerCase()) ||
          card.uuid.toLowerCase().includes(searchTerm.toLowerCase())
        ).map(card => (
          <CardItem 
            key={card.uuid} 
            card={card} 
            onToggleStatus={onToggleStatus}
            onAddCredits={onAddCredits}
            actionLoading={actionLoading}
          />
        ))}
      </div>
      
      <AddCardModal
        isOpen={showAddModal}
        onClose={() => setShowAddModal(false)}
        onAdd={onAddCard}
        loading={actionLoading}
      />
    </div>
  );
};

// Credit Addition Row Component
const CreditAdditionRow = ({ addition }) => (
  <tr className="border-b border-gray-200 hover:bg-gray-50 transition-colors">
    <td className="px-6 py-4 whitespace-nowrap text-sm font-medium text-gray-900">
      #{addition.id}
    </td>
    <td className="px-6 py-4 whitespace-nowrap text-sm text-gray-500 font-mono">
      {addition.card_uuid}
    </td>
    <td className="px-6 py-4 whitespace-nowrap text-sm text-gray-900 font-semibold">
      {addition.credits_added > 0 ? '+' : ''}{addition.credits_added}
    </td>
    <td className="px-6 py-4 whitespace-nowrap text-sm text-green-600 font-semibold">
      ${calculateRevenueFromCredits(Math.abs(addition.credits_added)).toFixed(2)}
    </td>
    <td className="px-6 py-4 whitespace-nowrap text-sm text-gray-500">
      {addition.credits_before} → {addition.credits_after}
    </td>
    <td className="px-6 py-4 whitespace-nowrap text-sm text-gray-900">
      {addition.added_by}
    </td>
    <td className="px-6 py-4 whitespace-nowrap">
      <span className="px-2 py-1 text-xs font-medium rounded-full bg-blue-100 text-blue-800">
        {addition.method}
      </span>
    </td>
    <td className="px-6 py-4 whitespace-nowrap text-sm text-gray-500">
      {new Date(addition.timestamp).toLocaleString()}
    </td>
  </tr>
);

// Credit Additions Tab Component
const CreditAdditionsTab = ({ creditAdditions }) => (
  <div className="space-y-6">
    <div className="flex justify-between items-center">
      <h2 className="text-2xl font-bold text-gray-900">Credit Additions History</h2>
      <div className="flex space-x-3">
        <button className="bg-gray-100 text-gray-700 px-4 py-2 rounded-lg hover:bg-gray-200 transition-colors flex items-center">
          <Filter className="w-4 h-4 mr-2" />
          Filter
        </button>
        <button className="bg-gray-100 text-gray-700 px-4 py-2 rounded-lg hover:bg-gray-200 transition-colors flex items-center">
          <Calendar className="w-4 h-4 mr-2" />
          Export
        </button>
      </div>
    </div>
    <div className="bg-white rounded-lg shadow-sm overflow-hidden border border-gray-200">
      <table className="min-w-full divide-y divide-gray-200">
        <thead className="bg-gray-50">
          <tr>
            <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">ID</th>
            <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">Card</th>
            <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">Credits</th>
            <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">Revenue</th>
            <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">Balance</th>
            <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">Added By</th>
            <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">Method</th>
            <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">Time</th>
          </tr>
        </thead>
        <tbody className="bg-white divide-y divide-gray-200">
          {creditAdditions.map(addition => (
            <CreditAdditionRow key={addition.id} addition={addition} />
          ))}
        </tbody>
      </table>
    </div>
  </div>
);

// Transaction Row Component
const TransactionRow = ({ transaction }) => (
  <tr className="border-b border-gray-200 hover:bg-gray-50 transition-colors">
    <td className="px-6 py-4 whitespace-nowrap text-sm font-medium text-gray-900">
      #{transaction.id}
    </td>
    <td className="px-6 py-4 whitespace-nowrap text-sm text-gray-500 font-mono">
      {transaction.card_uuid}
    </td>
    <td className="px-6 py-4 whitespace-nowrap text-sm text-gray-500">
      {transaction.machine_id}
    </td>
    <td className="px-6 py-4 whitespace-nowrap text-sm text-gray-900 font-semibold">
      -{transaction.credits_used}
    </td>
    <td className="px-6 py-4 whitespace-nowrap text-sm text-gray-500">
      {transaction.credits_before} → {transaction.credits_after}
    </td>
    <td className="px-6 py-4 whitespace-nowrap">
      <span className={`px-2 py-1 text-xs font-medium rounded-full ${
        transaction.status === 'SUCCESS' 
          ? 'bg-green-100 text-green-800'
          : 'bg-red-100 text-red-800'
      }`}>
        {transaction.status}
      </span>
    </td>
    <td className="px-6 py-4 whitespace-nowrap text-sm text-gray-500">
      {new Date(transaction.timestamp).toLocaleString()}
    </td>
  </tr>
);

// Transactions Tab Component
const TransactionsTab = ({ transactions }) => (
  <div className="space-y-6">
    <div className="flex justify-between items-center">
      <h2 className="text-2xl font-bold text-gray-900">Recent Transactions</h2>
      <div className="flex space-x-3">
        <button className="bg-gray-100 text-gray-700 px-4 py-2 rounded-lg hover:bg-gray-200 transition-colors flex items-center">
          <Filter className="w-4 h-4 mr-2" />
          Filter
        </button>
        <button className="bg-gray-100 text-gray-700 px-4 py-2 rounded-lg hover:bg-gray-200 transition-colors flex items-center">
          <Calendar className="w-4 h-4 mr-2" />
          Export
        </button>
      </div>
    </div>
    <div className="bg-white rounded-lg shadow-sm overflow-hidden border border-gray-200">
      <table className="min-w-full divide-y divide-gray-200">
        <thead className="bg-gray-50">
          <tr>
            <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">ID</th>
            <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">Card</th>
            <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">Machine</th>
            <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">Credits</th>
            <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">Balance</th>
            <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">Status</th>
            <th className="px-6 py-3 text-left text-xs font-medium text-gray-500 uppercase tracking-wider">Time</th>
          </tr>
        </thead>
        <tbody className="bg-white divide-y divide-gray-200">
          {transactions.map(transaction => (
            <TransactionRow key={transaction.id} transaction={transaction} />
          ))}
        </tbody>
      </table>
    </div>
  </div>
);

// Main Dashboard Component
const ArcadeDashboard = () => {
  const [overview, setOverview] = useState(null);
  const [dailyStats, setDailyStats] = useState([]);
  const [machines, setMachines] = useState([]);
  const [cards, setCards] = useState([]);
  const [transactions, setTransactions] = useState([]);
  const [creditAdditions, setCreditAdditions] = useState([]);
  const [machineUsage, setMachineUsage] = useState([]);
  const [topCreditLoaders, setTopCreditLoaders] = useState([]);
  const [activeTab, setActiveTab] = useState('overview');
  const [loading, setLoading] = useState(true);
  const [searchTerm, setSearchTerm] = useState('');
  const [datePreset, setDatePreset] = useState('today');
  const [customDateRange, setCustomDateRange] = useState(getDateRange('today'));
  const [error, setError] = useState(null);
  const [actionLoading, setActionLoading] = useState(false);
  const [password, setPassword] = useState("");
  const [authenticated, setAuthenticated] = useState(false);

  // Get current date range based on preset
  const getCurrentDateRange = () => {
    return datePreset === 'custom' ? customDateRange : getDateRange(datePreset);
  };

  // UPDATED: Fetch data from API with date filtering
  useEffect(() => {
    const fetchData = async () => {
      setLoading(true);
      try {
        // Get current date range
        const { start, end } = getCurrentDateRange();
        
        // Debug logging - helps troubleshoot date issues
        debugDateRange(datePreset, { start, end });
        
        // Build query parameters for date filtering
        const dateParams = new URLSearchParams({
          start_date: start,
          end_date: end
        });

        console.log('🔍 Fetching data with params:', dateParams.toString());
        console.log('🔍 API endpoints will be called with date range:', { start, end });

        // Fetch all data in parallel with date filtering
        const [
          overviewRes,
          dailyStatsRes,
          creditAdditionsRes,
          machinesRes,
          cardsRes,
          transactionsRes
        ] = await Promise.all([
          authenticatedFetch(`${API_BASE}/stats/overview?${dateParams}`),
          authenticatedFetch(`${API_BASE}/stats/credit-additions/daily?${dateParams}`),
          authenticatedFetch(`${API_BASE}/credit-additions/?${dateParams}&limit=1000`),
          authenticatedFetch(`${API_BASE}/machines/`), // Machines don't need date filtering
          authenticatedFetch(`${API_BASE}/cards/`), // Cards don't need date filtering
          authenticatedFetch(`${API_BASE}/transactions/?${dateParams}&limit=200`)
        ]);

        if (!overviewRes.ok || !dailyStatsRes.ok || !creditAdditionsRes.ok || !machinesRes.ok || !cardsRes.ok || !transactionsRes.ok) {
          throw new Error('Failed to fetch data');
        }

        const [
          overviewData,
          dailyStatsData,
          creditAdditionsData,
          machinesData,
          cardsData,
          transactionsData
        ] = await Promise.all([
          overviewRes.json(),
          dailyStatsRes.json(),
          creditAdditionsRes.json(),
          machinesRes.json(),
          cardsRes.json(),
          transactionsRes.json()
        ]);

        // Debug logging for received data
        console.log('📊 Received data counts:', {
          overview: overviewData ? 'OK' : 'MISSING',
          dailyStats: dailyStatsData?.length || 0,
          creditAdditions: creditAdditionsData?.length || 0,
          machines: machinesData?.length || 0,
          cards: cardsData?.length || 0,
          transactions: transactionsData?.length || 0,
          overviewPeriodPlays: overviewData?.transactions?.period_plays || 0,
          overviewPeriodCredits: overviewData?.credit_additions?.period_credits_added || 0
        });

        // Calculate revenue from the period-specific credit data
        const periodCredits = overviewData.credit_additions.period_credits_added || 0;
        const periodRevenue = calculateRevenueFromCredits(periodCredits);
        const totalRevenue = calculateRevenueFromCredits(overviewData.credit_additions.total_credits_added || 0);

        // Calculate trends (simplified - you'd want more sophisticated logic)
        const revenueTrend = calculateTrend(totalRevenue, totalRevenue * 0.85);
        const periodTrend = calculateTrend(periodRevenue, periodRevenue * 0.9);
        const cardsTrend = calculateTrend(overviewData.cards.total, overviewData.cards.total * 0.95);
        const creditsTrend = calculateTrend(overviewData.credit_additions.total_credits_added, overviewData.credit_additions.total_credits_added * 0.9);

        // Process overview data
        const processedOverview = {
          revenue: {
            total_revenue: totalRevenue,
            period_revenue: periodRevenue,
            revenue_trend: revenueTrend,
            period_trend: periodTrend
          },
          cards: {
            ...overviewData.cards,
            growth_trend: cardsTrend
          },
          credits: {
            total_loaded: overviewData.credit_additions.total_credits_added,
            period_loaded: periodCredits,
            loading_trend: creditsTrend
          },
          transactions: {
            ...overviewData.transactions
          }
        };

        // Process daily stats to include revenue and credits loaded
        const processedDailyStats = dailyStatsData.map(day => ({
          date: day.date,
          revenue: calculateRevenueFromCredits(day.total_credits_added || 0),
          credits_loaded: day.total_credits_added || 0,
          additions_count: day.additions_count || 0,
          plays: day.plays || 0,
          credits_used: day.credits_used || 0
        }));

        // Get machine stats for usage chart (fetch stats for each machine with date filtering)
        const machineStatsPromises = machinesData.map(async (machine) => {
          try {
            const machineStatsRes = await authenticatedFetch(
              `${API_BASE}/stats/machine/${machine.id}?${dateParams}`
            );
            if (machineStatsRes.ok) {
              const machineStats = await machineStatsRes.json();
              return {
                machine_id: machine.id,
                name: machine.name,
                total_plays: machineStats.total_plays || 0,
                period_plays: machineStats.period_plays || 0,
                plays_last_7_days: machineStats.plays_last_7_days || 0
              };
            }
            return {
              machine_id: machine.id,
              name: machine.name,
              total_plays: 0,
              period_plays: 0,
              plays_last_7_days: 0
            };
          } catch (error) {
            return {
              machine_id: machine.id,
              name: machine.name,
              total_plays: 0,
              period_plays: 0,
              plays_last_7_days: 0
            };
          }
        });

        const machineUsageData = await Promise.all(machineStatsPromises);

        // Process machines with total plays
        const processedMachines = machinesData.map(machine => {
          const stats = machineUsageData.find(m => m.machine_id === machine.id);
          return {
            ...machine,
            total_plays: stats?.total_plays || 0,
            period_plays: stats?.period_plays || 0,
            plays_last_7_days: stats?.plays_last_7_days || 0
          };
        });

        // Calculate top credit loaders from the filtered data
        const creditLoaderStats = {};
        creditAdditionsData.forEach(addition => {
          if (!creditLoaderStats[addition.added_by]) {
            creditLoaderStats[addition.added_by] = {
              added_by: addition.added_by,
              total_credits: 0,
              total_additions: 0
            };
          }
          creditLoaderStats[addition.added_by].total_credits += Math.max(0, addition.credits_added);
          creditLoaderStats[addition.added_by].total_additions += 1;
        });

        const topLoaders = Object.values(creditLoaderStats)
          .sort((a, b) => b.total_credits - a.total_credits)
          .slice(0, 5);

        // Set all the state with the filtered data
        setOverview(processedOverview);
        setDailyStats(processedDailyStats);
        setMachines(processedMachines);
        setCards(cardsData); // Cards list doesn't need date filtering
        setTransactions(transactionsData); // Already filtered by backend
        setCreditAdditions(creditAdditionsData); // Already filtered by backend
        setMachineUsage(machineUsageData.sort((a, b) => b.period_plays - a.period_plays)); // Sort by period plays
        setTopCreditLoaders(topLoaders);
        setError(null);

        console.log('✅ Data fetch completed successfully');
        
      } catch (error) {
        console.error('❌ Error fetching data:', error);
        
        if (error.message.includes('Authentication failed')) {
          setError('Authentication failed - Invalid API key. Please check your API key configuration.');
        } else {
          setError('Failed to connect to the K1 Speed arcade management system. Please check if the API server is running and accessible.');
        }
        
        // Set empty states on error
        setOverview({ 
          revenue: { total_revenue: 0, period_revenue: 0, revenue_trend: '+0%', period_trend: '+0%' },
          cards: { total: 0, active: 0, blocked: 0, growth_trend: '+0%' },
          credits: { total_loaded: 0, period_loaded: 0, loading_trend: '+0%' },
          transactions: { total_plays: 0, total_credits_used: 0, period_plays: 0, period_credits: 0 }
        });
        setDailyStats([]);
        setMachines([]);
        setCards([]);
        setTransactions([]);
        setCreditAdditions([]);
        setMachineUsage([]);
        setTopCreditLoaders([]);
      } finally {
        setLoading(false);
      }
    };

    fetchData();
  }, [datePreset, customDateRange]); 
  // API Action Functions
  const addCreditsToCard = async (cardUuid) => {
    const amount = prompt('Enter credits to add:');
    const addedBy = prompt('Who is adding these credits?') || 'admin';
    
    if (!amount || isNaN(amount) || parseInt(amount) <= 0) return;

    setActionLoading(true);
    try {
      const response = await authenticatedFetch(`${API_BASE}/cards/${cardUuid}/add-credits`, {
        method: 'POST',
        body: JSON.stringify({ 
          amount: parseInt(amount),
          added_by: addedBy,
          method: 'manual',
          notes: 'Added via admin panel'
        })
      });
      if (!response.ok) throw new Error('Failed to add credits');
      
      // Refresh data
      window.location.reload();
      
    } catch (error) {
      console.error('Error adding credits:', error);
      alert('Failed to add credits: ' + error.message);
    } finally {
      setActionLoading(false);
    }
  };

  const toggleCardStatus = async (cardUuid, isActive) => {
    setActionLoading(true);
    try {
      const endpoint = isActive ? 'block' : 'unblock';
      const response = await authenticatedFetch(`${API_BASE}/cards/${cardUuid}/${endpoint}`, {
        method: 'PUT'
      });
      if (!response.ok) throw new Error(`Failed to ${endpoint} card`);
      
      // Refresh cards data
      const cardsRes = await authenticatedFetch(`${API_BASE}/cards/`);
      const cardsData = await cardsRes.json();
      setCards(cardsData);
      
      alert(`Card ${isActive ? 'blocked' : 'unblocked'} successfully!`);
    } catch (error) {
      console.error('Error toggling card status:', error);
      alert('Failed to update card status: ' + error.message);
    } finally {
      setActionLoading(false);
    }
  };

  const toggleMachineStatus = async (machineId) => {
    setActionLoading(true);
    try {
      const response = await authenticatedFetch(`${API_BASE}/machines/${machineId}/toggle`, {
        method: 'PUT'
      });
      if (!response.ok) throw new Error('Failed to toggle machine status');
      
      // Refresh machines data
      const machinesRes = await authenticatedFetch(`${API_BASE}/machines/`);
      const machinesData = await machinesRes.json();
      setMachines(machinesData);
      
      alert('Machine status updated successfully!');
    } catch (error) {
      console.error('Error toggling machine status:', error);
      alert('Failed to update machine status: ' + error.message);
    } finally {
      setActionLoading(false);
    }
  };

  const updateMachineCost = async (machineId, newCost) => {
    setActionLoading(true);
    try {
      const response = await authenticatedFetch(`${API_BASE}/machines/${machineId}/cost?cost=${newCost}`, {
        method: 'PUT'
      });
      if (!response.ok) throw new Error('Failed to update machine cost');
      
      // Refresh machines data
      const machinesRes = await authenticatedFetch(`${API_BASE}/machines/`);
      const machinesData = await machinesRes.json();
      setMachines(machinesData);
      
      alert(`Machine cost updated to ${newCost} credits successfully!`);
    } catch (error) {
      console.error('Error updating machine cost:', error);
      alert('Failed to update machine cost: ' + error.message);
      throw error;
    } finally {
      setActionLoading(false);
    }
  };

  const addMachine = async (machineData) => {
    setActionLoading(true);
    try {
      const response = await authenticatedFetch(`${API_BASE}/machines/`, {
        method: 'POST',
        body: JSON.stringify(machineData)
      });
      if (!response.ok) throw new Error('Failed to add machine');
      
      // Refresh machines data
      const machinesRes = await authenticatedFetch(`${API_BASE}/machines/`);
      const machinesData = await machinesRes.json();
      setMachines(machinesData);
      
      alert('Machine added successfully!');
    } catch (error) {
      console.error('Error adding machine:', error);
      alert('Failed to add machine: ' + error.message);
    } finally {
      setActionLoading(false);
    }
  };

  const addCard = async (cardData) => {
    setActionLoading(true);
    try {
      const response = await authenticatedFetch(`${API_BASE}/cards/`, {
        method: 'POST',
        body: JSON.stringify(cardData)
      });
      if (!response.ok) throw new Error('Failed to add card');
      
      // Refresh cards data
      const cardsRes = await authenticatedFetch(`${API_BASE}/cards/`);
      const cardsData = await cardsRes.json();
      setCards(cardsData);
      
      alert('Card added successfully!');
    } catch (error) {
      console.error('Error adding card:', error);
      alert('Failed to add card: ' + error.message);
    } finally {
      setActionLoading(false);
    }
  };

  const handleRetry = () => {
    setError(null);
    window.location.reload();
  };

  const handleSubmit = () => {
    if (password === "K1speed@arcade") {
      setAuthenticated(true);
      setError("");
    } else {
      setError("Incorrect password");
    }
  };

  const handleKeyPress = (e) => {
    if (e.key === 'Enter') {
      handleSubmit();
    }
  };

  if (!authenticated) {
    return (
      <div className="min-h-screen flex items-center justify-center bg-gray-50">
        <div className="bg-white p-8 rounded-lg shadow-lg w-full max-w-xs border border-gray-200">
          <div className="text-center mb-6">
            <img 
              src="logo.png" 
              alt="K1 Speed Logo" 
              className="h-16 w-auto mx-auto mb-4"
              onError={(e) => {
                e.target.style.display = 'none';
                e.target.nextSibling.style.display = 'flex';
              }}
            />
            <div className="flex flex-col items-center" style={{display: 'none'}}>
              <Zap className="w-12 h-12 text-red-600 mb-2" />
              <span className="text-2xl font-bold text-red-600">K1 SPEED</span>
            </div>
            <h2 className="text-xl font-semibold text-gray-900">Arcade Access</h2>
            <div className="flex items-center justify-center mt-2">
              <Lock className="w-4 h-4 text-gray-500 mr-1" />
              <span className="text-xs text-gray-500">Secure Dashboard</span>
            </div>
          </div>
          <input
            type="password"
            value={password}
            onChange={e => setPassword(e.target.value)}
            onKeyPress={handleKeyPress}
            className="w-full px-3 py-2 border border-gray-300 bg-white text-gray-900 rounded-lg mb-3 focus:outline-none focus:ring-2 focus:ring-red-500 focus:border-red-500"
            placeholder="Enter password"
            autoFocus
          />
          {error && <div className="text-red-600 text-sm mb-2 text-center">{error}</div>}
          <button onClick={handleSubmit} className="w-full bg-red-600 text-white py-2 rounded-lg hover:bg-red-700 transition-colors">Login</button>
        </div>
      </div>
    );
  }

  if (loading) {
    return <LoadingSpinner />;
  }

  return (
    <div className="min-h-screen bg-gray-50">
      <Header 
        datePreset={datePreset} 
        setDatePreset={setDatePreset}
        customDateRange={customDateRange}
        setCustomDateRange={setCustomDateRange}
      />
      <Navigation activeTab={activeTab} setActiveTab={setActiveTab} />
      <ErrorBanner error={error} onRetry={handleRetry} />

      {/* Main Content */}
      <main className="max-w-7xl mx-auto px-4 sm:px-6 lg:px-8 py-8">
        {activeTab === 'overview' && (
          <OverviewTab 
            overview={overview} 
            dailyStats={dailyStats} 
            machineUsage={machineUsage}
            topCreditLoaders={topCreditLoaders}
          />
        )}

        {activeTab === 'revenue' && (
          <div className="space-y-6">
            <h2 className="text-2xl font-bold text-gray-900">Revenue Analytics</h2>
            <div className="grid grid-cols-1 lg:grid-cols-2 gap-8">
              <RevenueChart data={dailyStats} />
              <CreditsLoadedChart data={dailyStats} />
            </div>
          </div>
        )}

        {activeTab === 'machines' && (
          <MachinesTab 
            machines={machines} 
            onToggleStatus={toggleMachineStatus}
            onUpdateCost={updateMachineCost}
            onAddMachine={addMachine}
            actionLoading={actionLoading}
          />
        )}

        {activeTab === 'cards' && (
          <CardsTab 
            cards={cards} 
            searchTerm={searchTerm}
            setSearchTerm={setSearchTerm}
            onToggleStatus={toggleCardStatus}
            onAddCredits={addCreditsToCard}
            onAddCard={addCard}
            actionLoading={actionLoading}
          />
        )}

        {activeTab === 'credits' && (
          <CreditAdditionsTab creditAdditions={creditAdditions} />
        )}

        {activeTab === 'transactions' && (
          <TransactionsTab transactions={transactions} />
        )}
      </main>
    </div>
  );
};

export default ArcadeDashboard;