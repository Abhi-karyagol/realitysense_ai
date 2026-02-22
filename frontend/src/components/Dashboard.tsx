import { useEffect, useState } from 'react';
import { Line } from 'react-chartjs-2';
import {
  Chart as ChartJS,
  CategoryScale,
  LinearScale,
  PointElement,
  LineElement,
  Title,
  Tooltip,
  Legend,
  Filler
} from 'chart.js';
import { supabase } from '../lib/supabase';
import { useAuth } from '../contexts/AuthContext';
import { TrendingUp, Activity, Brain, Heart } from 'lucide-react';

ChartJS.register(
  CategoryScale,
  LinearScale,
  PointElement,
  LineElement,
  Title,
  Tooltip,
  Legend,
  Filler
);

interface Analytics {
  productivity_trend: number;
  health_score: number;
  risk_factors: string[];
  recommendations: string[];
}

interface DailyLog {
  date: string;
  productivity_score: number;
  mood_score: number;
  sleep_hours: number;
}

export function Dashboard() {
  const { user } = useAuth();
  const [analytics, setAnalytics] = useState<Analytics | null>(null);
  const [recentLogs, setRecentLogs] = useState<DailyLog[]>([]);
  const [loading, setLoading] = useState(true);

  useEffect(() => {
    loadDashboardData();
  }, [user]);

  const loadDashboardData = async () => {
    if (!user) return;

    try {
      const { data: analyticsData } = await supabase
        .from('user_analytics')
        .select('*')
        .eq('user_id', user.id)
        .maybeSingle();

      if (analyticsData) {
        setAnalytics({
          productivity_trend: analyticsData.productivity_trend || 0,
          health_score: analyticsData.health_score || 0,
          risk_factors: analyticsData.risk_factors || [],
          recommendations: analyticsData.recommendations || []
        });
      } else {
        await supabase.from('user_analytics').insert({
          user_id: user.id,
          productivity_trend: 75,
          health_score: 80,
          risk_factors: ['Low sleep detected'],
          recommendations: ['Increase sleep hours', 'Regular exercise']
        });
        setAnalytics({
          productivity_trend: 75,
          health_score: 80,
          risk_factors: ['Low sleep detected'],
          recommendations: ['Increase sleep hours', 'Regular exercise']
        });
      }

      const { data: logsData } = await supabase
        .from('daily_logs')
        .select('date, productivity_score, mood_score, sleep_hours')
        .eq('user_id', user.id)
        .order('date', { ascending: false })
        .limit(7);

      if (logsData) {
        setRecentLogs(logsData.reverse());
      }
    } catch (error) {
      console.error('Error loading dashboard:', error);
    } finally {
      setLoading(false);
    }
  };

  const chartData = {
    labels: recentLogs.map(log => new Date(log.date).toLocaleDateString('en-US', { month: 'short', day: 'numeric' })),
    datasets: [
      {
        label: 'Productivity',
        data: recentLogs.map(log => log.productivity_score || 0),
        borderColor: 'rgb(147, 51, 234)',
        backgroundColor: 'rgba(147, 51, 234, 0.1)',
        fill: true,
        tension: 0.4
      },
      {
        label: 'Mood',
        data: recentLogs.map(log => log.mood_score || 0),
        borderColor: 'rgb(34, 197, 94)',
        backgroundColor: 'rgba(34, 197, 94, 0.1)',
        fill: true,
        tension: 0.4
      },
      {
        label: 'Sleep (hrs)',
        data: recentLogs.map(log => log.sleep_hours || 0),
        borderColor: 'rgb(249, 115, 22)',
        backgroundColor: 'rgba(249, 115, 22, 0.1)',
        fill: true,
        tension: 0.4
      }
    ]
  };

  const chartOptions = {
    responsive: true,
    maintainAspectRatio: false,
    plugins: {
      legend: {
        labels: {
          color: '#e5e7eb'
        }
      },
      tooltip: {
        backgroundColor: 'rgba(17, 24, 39, 0.9)',
        titleColor: '#fff',
        bodyColor: '#e5e7eb'
      }
    },
    scales: {
      y: {
        ticks: { color: '#9ca3af' },
        grid: { color: 'rgba(156, 163, 175, 0.1)' }
      },
      x: {
        ticks: { color: '#9ca3af' },
        grid: { color: 'rgba(156, 163, 175, 0.1)' }
      }
    }
  };

  if (loading) {
    return (
      <div className="flex items-center justify-center h-96">
        <div className="text-white">Loading...</div>
      </div>
    );
  }

  return (
    <div className="space-y-6">
      <div className="grid grid-cols-1 md:grid-cols-2 lg:grid-cols-4 gap-6">
        <div className="bg-gradient-to-br from-purple-600 to-pink-600 rounded-lg p-6 shadow-lg">
          <div className="flex items-center justify-between">
            <div>
              <p className="text-purple-100 text-sm font-medium">Productivity</p>
              <h3 className="text-3xl font-bold text-white mt-2">
                {analytics?.productivity_trend || 0}%
              </h3>
            </div>
            <TrendingUp className="w-12 h-12 text-white opacity-80" />
          </div>
        </div>

        <div className="bg-gradient-to-br from-green-600 to-emerald-600 rounded-lg p-6 shadow-lg">
          <div className="flex items-center justify-between">
            <div>
              <p className="text-green-100 text-sm font-medium">Health Score</p>
              <h3 className="text-3xl font-bold text-white mt-2">
                {analytics?.health_score || 0}%
              </h3>
            </div>
            <Heart className="w-12 h-12 text-white opacity-80" />
          </div>
        </div>

        <div className="bg-gradient-to-br from-orange-600 to-red-600 rounded-lg p-6 shadow-lg">
          <div className="flex items-center justify-between">
            <div>
              <p className="text-orange-100 text-sm font-medium">Risk Factors</p>
              <h3 className="text-3xl font-bold text-white mt-2">
                {analytics?.risk_factors?.length || 0}
              </h3>
            </div>
            <Activity className="w-12 h-12 text-white opacity-80" />
          </div>
        </div>

        <div className="bg-gradient-to-br from-blue-600 to-cyan-600 rounded-lg p-6 shadow-lg">
          <div className="flex items-center justify-between">
            <div>
              <p className="text-blue-100 text-sm font-medium">Simulations</p>
              <h3 className="text-3xl font-bold text-white mt-2">AI Ready</h3>
            </div>
            <Brain className="w-12 h-12 text-white opacity-80" />
          </div>
        </div>
      </div>

      <div className="bg-gray-800 rounded-lg p-6 shadow-lg border border-gray-700">
        <h2 className="text-2xl font-bold text-white mb-6">Weekly Trends</h2>
        <div style={{ height: '300px' }}>
          <Line data={chartData} options={chartOptions} />
        </div>
      </div>

      {analytics && (
        <div className="grid grid-cols-1 md:grid-cols-2 gap-6">
          <div className="bg-gray-800 rounded-lg p-6 shadow-lg border border-red-500/20">
            <h3 className="text-xl font-bold text-white mb-4 flex items-center gap-2">
              <Activity className="w-5 h-5 text-red-400" />
              Risk Factors
            </h3>
            <ul className="space-y-2">
              {analytics.risk_factors.length > 0 ? (
                analytics.risk_factors.map((risk, index) => (
                  <li key={index} className="text-gray-300 flex items-start gap-2">
                    <span className="text-red-400 mt-1">•</span>
                    {risk}
                  </li>
                ))
              ) : (
                <li className="text-gray-400">No risk factors detected</li>
              )}
            </ul>
          </div>

          <div className="bg-gray-800 rounded-lg p-6 shadow-lg border border-green-500/20">
            <h3 className="text-xl font-bold text-white mb-4 flex items-center gap-2">
              <Brain className="w-5 h-5 text-green-400" />
              AI Recommendations
            </h3>
            <ul className="space-y-2">
              {analytics.recommendations.length > 0 ? (
                analytics.recommendations.map((rec, index) => (
                  <li key={index} className="text-gray-300 flex items-start gap-2">
                    <span className="text-green-400 mt-1">•</span>
                    {rec}
                  </li>
                ))
              ) : (
                <li className="text-gray-400">No recommendations available</li>
              )}
            </ul>
          </div>
        </div>
      )}
    </div>
  );
}
