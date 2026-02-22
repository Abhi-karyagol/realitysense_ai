import { useEffect, useState } from 'react';
import { supabase } from '../lib/supabase';
import { useAuth } from '../contexts/AuthContext';
import { Brain, Play, TrendingUp, AlertTriangle, CheckCircle } from 'lucide-react';

interface Simulation {
  id: string;
  scenario_name: string;
  input_data: Record<string, unknown>;
  prediction_result: {
    future_productivity?: number;
    health_outlook?: string;
    success_probability?: number;
    timeline?: string;
  };
  risk_level: string;
  confidence_score: number;
  created_at: string;
}

export function Simulations() {
  const { user } = useAuth();
  const [simulations, setSimulations] = useState<Simulation[]>([]);
  const [loading, setLoading] = useState(false);
  const [running, setRunning] = useState(false);
  const [scenario, setScenario] = useState({
    name: '',
    study_hours: 4,
    sleep_hours: 7,
    exercise_hours: 1,
    work_hours: 8
  });

  useEffect(() => {
    loadSimulations();
  }, [user]);

  const loadSimulations = async () => {
    if (!user) return;

    setLoading(true);
    try {
      const { data, error } = await supabase
        .from('simulations')
        .select('*')
        .eq('user_id', user.id)
        .order('created_at', { ascending: false })
        .limit(10);

      if (error) throw error;
      setSimulations(data || []);
    } catch (error) {
      console.error('Error loading simulations:', error);
    } finally {
      setLoading(false);
    }
  };

  const runSimulation = async () => {
    if (!user || !scenario.name) return;

    setRunning(true);
    try {
      const totalHours = scenario.study_hours + scenario.sleep_hours + scenario.exercise_hours + scenario.work_hours;
      const sleepQuality = scenario.sleep_hours >= 7 ? 'good' : scenario.sleep_hours >= 5 ? 'fair' : 'poor';
      const workLifeBalance = totalHours <= 20 ? 'balanced' : 'overloaded';

      const productivityScore = Math.min(100,
        (scenario.study_hours / 6 * 30) +
        (scenario.sleep_hours / 8 * 30) +
        (scenario.exercise_hours / 2 * 20) +
        (scenario.work_hours <= 8 ? 20 : 10)
      );

      const successProbability = Math.min(95, productivityScore * 0.85 + (scenario.exercise_hours > 0 ? 10 : 0));

      let riskLevel = 'low';
      if (scenario.sleep_hours < 6 || totalHours > 22) riskLevel = 'high';
      else if (scenario.sleep_hours < 7 || totalHours > 20) riskLevel = 'medium';

      const prediction = {
        future_productivity: Math.round(productivityScore),
        health_outlook: sleepQuality === 'good' && scenario.exercise_hours >= 0.5 ? 'Excellent' : sleepQuality === 'fair' ? 'Good' : 'Needs Improvement',
        success_probability: Math.round(successProbability),
        timeline: workLifeBalance === 'balanced' ? 'Sustainable long-term' : 'Risk of burnout in 3-6 months',
        work_life_balance: workLifeBalance,
        sleep_quality: sleepQuality
      };

      const { error } = await supabase
        .from('simulations')
        .insert({
          user_id: user.id,
          scenario_name: scenario.name,
          input_data: scenario,
          prediction_result: prediction,
          risk_level: riskLevel,
          confidence_score: 0.85 + Math.random() * 0.1
        });

      if (error) throw error;

      await loadSimulations();
      setScenario({
        name: '',
        study_hours: 4,
        sleep_hours: 7,
        exercise_hours: 1,
        work_hours: 8
      });
    } catch (error) {
      console.error('Error running simulation:', error);
    } finally {
      setRunning(false);
    }
  };

  const getRiskColor = (risk: string) => {
    switch (risk) {
      case 'low': return 'text-green-400 bg-green-500/20';
      case 'medium': return 'text-yellow-400 bg-yellow-500/20';
      case 'high': return 'text-red-400 bg-red-500/20';
      default: return 'text-gray-400 bg-gray-500/20';
    }
  };

  const getRiskIcon = (risk: string) => {
    switch (risk) {
      case 'low': return <CheckCircle className="w-5 h-5" />;
      case 'medium': return <AlertTriangle className="w-5 h-5" />;
      case 'high': return <AlertTriangle className="w-5 h-5" />;
      default: return <Brain className="w-5 h-5" />;
    }
  };

  return (
    <div className="space-y-6">
      <div className="flex items-center justify-between">
        <h2 className="text-3xl font-bold text-white flex items-center gap-3">
          <Brain className="w-8 h-8 text-purple-400" />
          AI Simulations
        </h2>
      </div>

      <div className="bg-gradient-to-br from-purple-900/50 to-pink-900/50 rounded-lg p-6 shadow-lg border border-purple-500/30">
        <h3 className="text-xl font-bold text-white mb-4">Run New Simulation</h3>
        <p className="text-gray-300 mb-6">
          Create a scenario to predict your future outcomes based on daily habits and commitments.
        </p>

        <div className="grid grid-cols-1 md:grid-cols-2 gap-4 mb-6">
          <div className="md:col-span-2">
            <label className="block text-sm font-medium text-gray-300 mb-2">Scenario Name</label>
            <input
              type="text"
              value={scenario.name}
              onChange={(e) => setScenario({ ...scenario, name: e.target.value })}
              className="w-full px-4 py-2 bg-gray-800 border border-gray-600 rounded-lg text-white focus:outline-none focus:border-purple-500"
              placeholder="e.g., Exam Preparation, Career Switch, Fitness Goal"
            />
          </div>

          <div>
            <label className="block text-sm font-medium text-gray-300 mb-2">Study/Learning (hours/day)</label>
            <input
              type="number"
              step="0.5"
              value={scenario.study_hours}
              onChange={(e) => setScenario({ ...scenario, study_hours: parseFloat(e.target.value) })}
              className="w-full px-4 py-2 bg-gray-800 border border-gray-600 rounded-lg text-white focus:outline-none focus:border-purple-500"
            />
          </div>

          <div>
            <label className="block text-sm font-medium text-gray-300 mb-2">Sleep (hours/day)</label>
            <input
              type="number"
              step="0.5"
              value={scenario.sleep_hours}
              onChange={(e) => setScenario({ ...scenario, sleep_hours: parseFloat(e.target.value) })}
              className="w-full px-4 py-2 bg-gray-800 border border-gray-600 rounded-lg text-white focus:outline-none focus:border-purple-500"
            />
          </div>

          <div>
            <label className="block text-sm font-medium text-gray-300 mb-2">Exercise (hours/day)</label>
            <input
              type="number"
              step="0.5"
              value={scenario.exercise_hours}
              onChange={(e) => setScenario({ ...scenario, exercise_hours: parseFloat(e.target.value) })}
              className="w-full px-4 py-2 bg-gray-800 border border-gray-600 rounded-lg text-white focus:outline-none focus:border-purple-500"
            />
          </div>

          <div>
            <label className="block text-sm font-medium text-gray-300 mb-2">Work (hours/day)</label>
            <input
              type="number"
              step="0.5"
              value={scenario.work_hours}
              onChange={(e) => setScenario({ ...scenario, work_hours: parseFloat(e.target.value) })}
              className="w-full px-4 py-2 bg-gray-800 border border-gray-600 rounded-lg text-white focus:outline-none focus:border-purple-500"
            />
          </div>
        </div>

        <button
          onClick={runSimulation}
          disabled={running || !scenario.name}
          className="w-full py-3 bg-gradient-to-r from-purple-600 to-pink-600 text-white font-semibold rounded-lg hover:from-purple-700 hover:to-pink-700 transition disabled:opacity-50 disabled:cursor-not-allowed flex items-center justify-center gap-2"
        >
          <Play className="w-5 h-5" />
          {running ? 'Running AI Simulation...' : 'Run Simulation'}
        </button>
      </div>

      <div className="space-y-4">
        <h3 className="text-xl font-bold text-white">Previous Simulations</h3>
        {loading ? (
          <div className="text-gray-400">Loading...</div>
        ) : simulations.length > 0 ? (
          simulations.map((sim) => (
            <div key={sim.id} className="bg-gray-800 rounded-lg p-6 shadow-lg border border-gray-700">
              <div className="flex items-start justify-between mb-4">
                <div>
                  <h4 className="text-lg font-bold text-white">{sim.scenario_name}</h4>
                  <p className="text-sm text-gray-400">
                    {new Date(sim.created_at).toLocaleDateString()} at {new Date(sim.created_at).toLocaleTimeString()}
                  </p>
                </div>
                <div className={`flex items-center gap-2 px-3 py-1 rounded-lg ${getRiskColor(sim.risk_level)}`}>
                  {getRiskIcon(sim.risk_level)}
                  <span className="font-semibold capitalize">{sim.risk_level} Risk</span>
                </div>
              </div>

              <div className="grid grid-cols-1 md:grid-cols-3 gap-4 mb-4">
                <div className="bg-gray-900/50 rounded-lg p-4">
                  <div className="flex items-center gap-2 mb-2">
                    <TrendingUp className="w-5 h-5 text-purple-400" />
                    <span className="text-sm text-gray-400">Productivity</span>
                  </div>
                  <p className="text-2xl font-bold text-white">
                    {sim.prediction_result.future_productivity || 0}%
                  </p>
                </div>

                <div className="bg-gray-900/50 rounded-lg p-4">
                  <div className="flex items-center gap-2 mb-2">
                    <CheckCircle className="w-5 h-5 text-green-400" />
                    <span className="text-sm text-gray-400">Success Rate</span>
                  </div>
                  <p className="text-2xl font-bold text-white">
                    {sim.prediction_result.success_probability || 0}%
                  </p>
                </div>

                <div className="bg-gray-900/50 rounded-lg p-4">
                  <div className="flex items-center gap-2 mb-2">
                    <Brain className="w-5 h-5 text-blue-400" />
                    <span className="text-sm text-gray-400">Confidence</span>
                  </div>
                  <p className="text-2xl font-bold text-white">
                    {Math.round(sim.confidence_score * 100)}%
                  </p>
                </div>
              </div>

              <div className="space-y-2">
                <div className="flex items-start gap-2">
                  <span className="text-gray-400 min-w-32">Health Outlook:</span>
                  <span className="text-white font-medium">{sim.prediction_result.health_outlook}</span>
                </div>
                <div className="flex items-start gap-2">
                  <span className="text-gray-400 min-w-32">Timeline:</span>
                  <span className="text-white font-medium">{sim.prediction_result.timeline}</span>
                </div>
              </div>
            </div>
          ))
        ) : (
          <div className="bg-gray-800 rounded-lg p-8 text-center border border-gray-700">
            <Brain className="w-12 h-12 text-gray-600 mx-auto mb-4" />
            <p className="text-gray-400">No simulations yet. Run your first AI prediction above!</p>
          </div>
        )}
      </div>
    </div>
  );
}
