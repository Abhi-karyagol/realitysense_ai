import { useEffect, useState } from 'react';
import { supabase } from '../lib/supabase';
import { useAuth } from '../contexts/AuthContext';
import { Calendar, Plus, Trash2 } from 'lucide-react';

interface Log {
  id: string;
  date: string;
  study_hours: number;
  sleep_hours: number;
  mood_score: number;
  exercise_minutes: number;
  productivity_score: number;
  notes: string;
}

export function DailyLogs() {
  const { user } = useAuth();
  const [logs, setLogs] = useState<Log[]>([]);
  const [showForm, setShowForm] = useState(false);
  const [loading, setLoading] = useState(true);
  const [formData, setFormData] = useState({
    date: new Date().toISOString().split('T')[0],
    study_hours: 0,
    sleep_hours: 0,
    mood_score: 5,
    exercise_minutes: 0,
    productivity_score: 5,
    notes: ''
  });

  useEffect(() => {
    loadLogs();
  }, [user]);

  const loadLogs = async () => {
    if (!user) return;

    try {
      const { data, error } = await supabase
        .from('daily_logs')
        .select('*')
        .eq('user_id', user.id)
        .order('date', { ascending: false })
        .limit(30);

      if (error) throw error;
      setLogs(data || []);
    } catch (error) {
      console.error('Error loading logs:', error);
    } finally {
      setLoading(false);
    }
  };

  const handleSubmit = async (e: React.FormEvent) => {
    e.preventDefault();
    if (!user) return;

    try {
      const { error } = await supabase
        .from('daily_logs')
        .upsert({
          user_id: user.id,
          ...formData
        });

      if (error) throw error;

      await updateAnalytics();
      await loadLogs();
      setShowForm(false);
      setFormData({
        date: new Date().toISOString().split('T')[0],
        study_hours: 0,
        sleep_hours: 0,
        mood_score: 5,
        exercise_minutes: 0,
        productivity_score: 5,
        notes: ''
      });
    } catch (error) {
      console.error('Error saving log:', error);
    }
  };

  const updateAnalytics = async () => {
    if (!user) return;

    const { data: recentLogs } = await supabase
      .from('daily_logs')
      .select('*')
      .eq('user_id', user.id)
      .order('date', { ascending: false })
      .limit(7);

    if (recentLogs && recentLogs.length > 0) {
      const avgProductivity = recentLogs.reduce((sum, log) => sum + (log.productivity_score || 0), 0) / recentLogs.length;
      const avgSleep = recentLogs.reduce((sum, log) => sum + (log.sleep_hours || 0), 0) / recentLogs.length;
      const avgMood = recentLogs.reduce((sum, log) => sum + (log.mood_score || 0), 0) / recentLogs.length;

      const healthScore = ((avgSleep / 8) * 30 + (avgMood / 10) * 40 + (avgProductivity / 10) * 30);

      const riskFactors = [];
      if (avgSleep < 6) riskFactors.push('Low sleep detected');
      if (avgMood < 5) riskFactors.push('Low mood trend');
      if (avgProductivity < 5) riskFactors.push('Declining productivity');

      const recommendations = [];
      if (avgSleep < 7) recommendations.push('Aim for 7-8 hours of sleep');
      if (avgMood < 6) recommendations.push('Consider stress management activities');
      if (avgProductivity < 7) recommendations.push('Try time-blocking techniques');

      await supabase
        .from('user_analytics')
        .upsert({
          user_id: user.id,
          productivity_trend: avgProductivity * 10,
          health_score: healthScore,
          risk_factors: riskFactors,
          recommendations: recommendations,
          last_updated: new Date().toISOString()
        });
    }
  };

  const deleteLog = async (id: string) => {
    try {
      const { error } = await supabase
        .from('daily_logs')
        .delete()
        .eq('id', id);

      if (error) throw error;
      await loadLogs();
    } catch (error) {
      console.error('Error deleting log:', error);
    }
  };

  if (loading) {
    return <div className="text-white">Loading...</div>;
  }

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <h2 className="text-3xl font-bold text-white flex items-center gap-3">
          <Calendar className="w-8 h-8 text-purple-400" />
          Daily Logs
        </h2>
        <button
          onClick={() => setShowForm(!showForm)}
          className="flex items-center gap-2 px-4 py-2 bg-gradient-to-r from-purple-600 to-pink-600 text-white rounded-lg hover:from-purple-700 hover:to-pink-700 transition"
        >
          <Plus className="w-5 h-5" />
          New Log
        </button>
      </div>

      {showForm && (
        <div className="bg-gray-800 rounded-lg p-6 shadow-lg border border-purple-500/20">
          <h3 className="text-xl font-bold text-white mb-4">Add Daily Log</h3>
          <form onSubmit={handleSubmit} className="grid grid-cols-1 md:grid-cols-2 gap-4">
            <div>
              <label className="block text-sm font-medium text-gray-300 mb-2">Date</label>
              <input
                type="date"
                value={formData.date}
                onChange={(e) => setFormData({ ...formData, date: e.target.value })}
                className="w-full px-4 py-2 bg-gray-700 border border-gray-600 rounded-lg text-white focus:outline-none focus:border-purple-500"
                required
              />
            </div>

            <div>
              <label className="block text-sm font-medium text-gray-300 mb-2">Study Hours</label>
              <input
                type="number"
                step="0.5"
                value={formData.study_hours}
                onChange={(e) => setFormData({ ...formData, study_hours: parseFloat(e.target.value) })}
                className="w-full px-4 py-2 bg-gray-700 border border-gray-600 rounded-lg text-white focus:outline-none focus:border-purple-500"
                required
              />
            </div>

            <div>
              <label className="block text-sm font-medium text-gray-300 mb-2">Sleep Hours</label>
              <input
                type="number"
                step="0.5"
                value={formData.sleep_hours}
                onChange={(e) => setFormData({ ...formData, sleep_hours: parseFloat(e.target.value) })}
                className="w-full px-4 py-2 bg-gray-700 border border-gray-600 rounded-lg text-white focus:outline-none focus:border-purple-500"
                required
              />
            </div>

            <div>
              <label className="block text-sm font-medium text-gray-300 mb-2">Exercise (minutes)</label>
              <input
                type="number"
                value={formData.exercise_minutes}
                onChange={(e) => setFormData({ ...formData, exercise_minutes: parseInt(e.target.value) })}
                className="w-full px-4 py-2 bg-gray-700 border border-gray-600 rounded-lg text-white focus:outline-none focus:border-purple-500"
                required
              />
            </div>

            <div>
              <label className="block text-sm font-medium text-gray-300 mb-2">Mood Score (1-10)</label>
              <input
                type="number"
                min="1"
                max="10"
                value={formData.mood_score}
                onChange={(e) => setFormData({ ...formData, mood_score: parseInt(e.target.value) })}
                className="w-full px-4 py-2 bg-gray-700 border border-gray-600 rounded-lg text-white focus:outline-none focus:border-purple-500"
                required
              />
            </div>

            <div>
              <label className="block text-sm font-medium text-gray-300 mb-2">Productivity Score (1-10)</label>
              <input
                type="number"
                min="1"
                max="10"
                value={formData.productivity_score}
                onChange={(e) => setFormData({ ...formData, productivity_score: parseInt(e.target.value) })}
                className="w-full px-4 py-2 bg-gray-700 border border-gray-600 rounded-lg text-white focus:outline-none focus:border-purple-500"
                required
              />
            </div>

            <div className="md:col-span-2">
              <label className="block text-sm font-medium text-gray-300 mb-2">Notes</label>
              <textarea
                value={formData.notes}
                onChange={(e) => setFormData({ ...formData, notes: e.target.value })}
                className="w-full px-4 py-2 bg-gray-700 border border-gray-600 rounded-lg text-white focus:outline-none focus:border-purple-500"
                rows={3}
                placeholder="How was your day?"
              />
            </div>

            <div className="md:col-span-2 flex gap-4">
              <button
                type="submit"
                className="flex-1 py-2 bg-gradient-to-r from-purple-600 to-pink-600 text-white font-semibold rounded-lg hover:from-purple-700 hover:to-pink-700 transition"
              >
                Save Log
              </button>
              <button
                type="button"
                onClick={() => setShowForm(false)}
                className="px-6 py-2 bg-gray-700 text-white font-semibold rounded-lg hover:bg-gray-600 transition"
              >
                Cancel
              </button>
            </div>
          </form>
        </div>
      )}

      <div className="bg-gray-800 rounded-lg shadow-lg border border-gray-700 overflow-hidden">
        <div className="overflow-x-auto">
          <table className="w-full">
            <thead className="bg-gray-900">
              <tr>
                <th className="px-6 py-3 text-left text-xs font-medium text-gray-400 uppercase tracking-wider">Date</th>
                <th className="px-6 py-3 text-left text-xs font-medium text-gray-400 uppercase tracking-wider">Study</th>
                <th className="px-6 py-3 text-left text-xs font-medium text-gray-400 uppercase tracking-wider">Sleep</th>
                <th className="px-6 py-3 text-left text-xs font-medium text-gray-400 uppercase tracking-wider">Exercise</th>
                <th className="px-6 py-3 text-left text-xs font-medium text-gray-400 uppercase tracking-wider">Mood</th>
                <th className="px-6 py-3 text-left text-xs font-medium text-gray-400 uppercase tracking-wider">Productivity</th>
                <th className="px-6 py-3 text-left text-xs font-medium text-gray-400 uppercase tracking-wider">Actions</th>
              </tr>
            </thead>
            <tbody className="divide-y divide-gray-700">
              {logs.length > 0 ? (
                logs.map((log) => (
                  <tr key={log.id} className="hover:bg-gray-700/50 transition">
                    <td className="px-6 py-4 whitespace-nowrap text-sm text-gray-300">
                      {new Date(log.date).toLocaleDateString()}
                    </td>
                    <td className="px-6 py-4 whitespace-nowrap text-sm text-gray-300">{log.study_hours}h</td>
                    <td className="px-6 py-4 whitespace-nowrap text-sm text-gray-300">{log.sleep_hours}h</td>
                    <td className="px-6 py-4 whitespace-nowrap text-sm text-gray-300">{log.exercise_minutes}m</td>
                    <td className="px-6 py-4 whitespace-nowrap text-sm text-gray-300">
                      <span className={`px-2 py-1 rounded ${log.mood_score >= 7 ? 'bg-green-500/20 text-green-400' : log.mood_score >= 4 ? 'bg-yellow-500/20 text-yellow-400' : 'bg-red-500/20 text-red-400'}`}>
                        {log.mood_score}/10
                      </span>
                    </td>
                    <td className="px-6 py-4 whitespace-nowrap text-sm text-gray-300">
                      <span className={`px-2 py-1 rounded ${log.productivity_score >= 7 ? 'bg-green-500/20 text-green-400' : log.productivity_score >= 4 ? 'bg-yellow-500/20 text-yellow-400' : 'bg-red-500/20 text-red-400'}`}>
                        {log.productivity_score}/10
                      </span>
                    </td>
                    <td className="px-6 py-4 whitespace-nowrap text-sm">
                      <button
                        onClick={() => deleteLog(log.id)}
                        className="text-red-400 hover:text-red-300 transition"
                      >
                        <Trash2 className="w-5 h-5" />
                      </button>
                    </td>
                  </tr>
                ))
              ) : (
                <tr>
                  <td colSpan={7} className="px-6 py-8 text-center text-gray-400">
                    No logs yet. Start tracking your daily activities!
                  </td>
                </tr>
              )}
            </tbody>
          </table>
        </div>
      </div>
    </div>
  );
}
