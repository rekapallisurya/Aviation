'use client';

import { useQuery } from '@tanstack/react-query';
import DashboardLayout from '@/components/layout/DashboardLayout';
import StatCard from '@/components/cards/StatCard';
import TimeSeriesChart from '@/components/charts/TimeSeriesChart';
import BarChart from '@/components/charts/BarChart';
import GlobalFilterBar from '@/components/filters/GlobalFilterBar';
import api from '@/lib/api';
import { useState } from 'react';
import { Plane, TrendingUp, Users, MapPin } from 'lucide-react';

export default function AirlinesPage() {
  const [filters, setFilters] = useState<Record<string, string>>({});
  const [selectedAirline, setSelectedAirline] = useState<string | null>(null);

  const { data: airlines, isLoading } = useQuery({
    queryKey: ['airlines', filters],
    queryFn: () => api.getAirlines(filters),
  });

  const { data: financialSummary } = useQuery({
    queryKey: ['airline-financial', selectedAirline],
    queryFn: () => api.getAirlineFinancialSummary(selectedAirline!),
    enabled: !!selectedAirline,
  });

  const { data: riskScore } = useQuery({
    queryKey: ['airline-risk', selectedAirline],
    queryFn: () => api.getAirlineRiskScore(selectedAirline!),
    enabled: !!selectedAirline,
  });

  return (
    <DashboardLayout>
      <div className="space-y-6">
        <div>
          <h1 className="text-2xl font-bold text-gray-900">Airlines</h1>
          <p className="text-sm text-gray-500 mt-1">
            Track performance, financials, and risk across global carriers
          </p>
        </div>

        <GlobalFilterBar onFilterChange={setFilters} />

        {/* KPI */}
        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
          <StatCard title="Total Airlines" value={airlines?.total ?? '—'} icon={Plane} />
          <StatCard title="Active Routes" value={airlines?.active_routes ?? '—'} icon={MapPin} />
          <StatCard title="Avg Load Factor" value={airlines?.avg_load_factor ? `${airlines.avg_load_factor}%` : '—'} icon={TrendingUp} />
          <StatCard title="Passengers (YTD)" value={airlines?.total_passengers ? `${(airlines.total_passengers / 1e6).toFixed(1)}M` : '—'} icon={Users} />
        </div>

        {/* Airline table */}
        <div className="bg-white rounded-xl border border-gray-100 overflow-hidden">
          <div className="overflow-x-auto">
            <table className="w-full text-sm">
              <thead className="bg-gray-50 text-gray-600 text-xs uppercase tracking-wide">
                <tr>
                  <th className="px-4 py-3 text-left">Airline</th>
                  <th className="px-4 py-3 text-left">ICAO</th>
                  <th className="px-4 py-3 text-left">Country</th>
                  <th className="px-4 py-3 text-left">Segment</th>
                  <th className="px-4 py-3 text-right">Fleet Size</th>
                  <th className="px-4 py-3 text-right">Revenue ($M)</th>
                  <th className="px-4 py-3 text-center">Actions</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-gray-100">
                {(airlines?.items ?? []).map((airline: any) => (
                  <tr
                    key={airline.id}
                    className={`hover:bg-gray-50 cursor-pointer ${selectedAirline === airline.id ? 'bg-aviation-50' : ''}`}
                    onClick={() => setSelectedAirline(airline.id)}
                  >
                    <td className="px-4 py-3 font-medium text-gray-900">{airline.name}</td>
                    <td className="px-4 py-3 text-gray-500 font-mono">{airline.icao_code}</td>
                    <td className="px-4 py-3 text-gray-500">{airline.country_name}</td>
                    <td className="px-4 py-3">
                      <span className="px-2 py-0.5 bg-aviation-50 text-aviation-700 rounded text-xs font-medium">
                        {airline.segment}
                      </span>
                    </td>
                    <td className="px-4 py-3 text-right text-gray-700">{airline.fleet_size ?? '—'}</td>
                    <td className="px-4 py-3 text-right text-gray-700">
                      {airline.revenue ? `$${(airline.revenue / 1e6).toFixed(0)}M` : '—'}
                    </td>
                    <td className="px-4 py-3 text-center">
                      <button
                        onClick={(e) => { e.stopPropagation(); setSelectedAirline(airline.id); }}
                        className="text-aviation-600 hover:text-aviation-800 text-xs font-medium"
                      >
                        Details
                      </button>
                    </td>
                  </tr>
                ))}
                {isLoading && (
                  <tr>
                    <td colSpan={7} className="px-4 py-8 text-center text-gray-400">
                      Loading airlines…
                    </td>
                  </tr>
                )}
              </tbody>
            </table>
          </div>
        </div>

        {/* Airline detail */}
        {selectedAirline && financialSummary && (
          <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
            <TimeSeriesChart
              title="Revenue Trend"
              data={[
                {
                  x: financialSummary.trend?.dates ?? [],
                  y: financialSummary.trend?.revenue ?? [],
                  name: 'Revenue',
                },
              ]}
              yTitle="USD"
            />
            <div className="bg-white rounded-xl border border-gray-100 p-5">
              <h3 className="text-sm font-semibold text-gray-700 mb-4">Risk Profile</h3>
              {riskScore && (
                <div className="space-y-4">
                  <div className="flex items-center gap-4">
                    <div
                      className={`text-3xl font-bold ${
                        riskScore.overall_score > 70
                          ? 'text-red-600'
                          : riskScore.overall_score > 40
                          ? 'text-yellow-600'
                          : 'text-green-600'
                      }`}
                    >
                      {riskScore.overall_score}
                    </div>
                    <span className="text-sm text-gray-500">/ 100 risk score</span>
                  </div>
                  {Object.entries(riskScore.factors ?? {}).map(([factor, score]: any) => (
                    <div key={factor} className="space-y-1">
                      <div className="flex justify-between text-xs">
                        <span className="text-gray-600 capitalize">{factor.replace('_', ' ')}</span>
                        <span className="font-medium">{score}</span>
                      </div>
                      <div className="w-full bg-gray-100 rounded-full h-1.5">
                        <div
                          className={`h-1.5 rounded-full ${score > 70 ? 'bg-red-500' : score > 40 ? 'bg-yellow-500' : 'bg-green-500'}`}
                          style={{ width: `${score}%` }}
                        />
                      </div>
                    </div>
                  ))}
                </div>
              )}
            </div>
          </div>
        )}
      </div>
    </DashboardLayout>
  );
}
