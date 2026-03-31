'use client';

import { useQuery } from '@tanstack/react-query';
import DashboardLayout from '@/components/layout/DashboardLayout';
import StatCard from '@/components/cards/StatCard';
import TimeSeriesChart from '@/components/charts/TimeSeriesChart';
import BarChart from '@/components/charts/BarChart';
import PieChart from '@/components/charts/PieChart';
import GlobalFilterBar from '@/components/filters/GlobalFilterBar';
import api from '@/lib/api';
import { useState } from 'react';
import { DollarSign, TrendingUp, TrendingDown, PieChart as PieIcon } from 'lucide-react';

export default function FinancialsPage() {
  const [filters, setFilters] = useState<Record<string, string>>({});

  const { data: market } = useQuery({
    queryKey: ['market-overview', filters],
    queryFn: () => api.getMarketOverview(filters),
  });

  const { data: financials, isLoading } = useQuery({
    queryKey: ['financials', filters],
    queryFn: () => api.getFinancials({ ...filters, limit: 30 }),
  });

  const { data: anomalies } = useQuery({
    queryKey: ['anomalies'],
    queryFn: () => api.getAnomalies(),
  });

  return (
    <DashboardLayout>
      <div className="space-y-6">
        <div>
          <h1 className="text-2xl font-bold text-gray-900">Financial Analytics</h1>
          <p className="text-sm text-gray-500 mt-1">
            Revenue, profitability, risk scoring, and market-level indicators
          </p>
        </div>

        <GlobalFilterBar onFilterChange={setFilters} />

        {/* KPI */}
        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
          <StatCard title="Market Cap (Avg)" value={market?.avg_market_cap ? `$${(market.avg_market_cap / 1e9).toFixed(1)}B` : '—'} icon={DollarSign} />
          <StatCard title="Avg Profit Margin" value={market?.avg_profit_margin ? `${market.avg_profit_margin.toFixed(1)}%` : '—'} icon={TrendingUp} change={market?.margin_change} />
          <StatCard title="Avg Debt-to-Equity" value={market?.avg_debt_equity?.toFixed(2) ?? '—'} icon={TrendingDown} />
          <StatCard title="Avg Load Factor" value={market?.avg_load_factor ? `${market.avg_load_factor.toFixed(1)}%` : '—'} icon={PieIcon} />
        </div>

        {/* Chart row */}
        <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
          <TimeSeriesChart
            title="Industry Revenue Trend"
            data={[
              {
                x: market?.revenue_trend?.dates ?? [],
                y: market?.revenue_trend?.values ?? [],
                name: 'Revenue',
              },
            ]}
            yTitle="USD ($B)"
          />
          <PieChart
            title="Revenue by Segment"
            labels={market?.segment_revenue?.labels ?? []}
            values={market?.segment_revenue?.values ?? []}
          />
        </div>

        {/* Financial data table */}
        <div className="bg-white rounded-xl border border-gray-100 overflow-hidden">
          <h3 className="text-sm font-semibold text-gray-700 px-5 pt-4 pb-2">Airline Financial Data</h3>
          <div className="overflow-x-auto">
            <table className="w-full text-sm">
              <thead className="bg-gray-50 text-gray-600 text-xs uppercase tracking-wide">
                <tr>
                  <th className="px-4 py-3 text-left">Airline</th>
                  <th className="px-4 py-3 text-right">Revenue</th>
                  <th className="px-4 py-3 text-right">Net Income</th>
                  <th className="px-4 py-3 text-right">Profit Margin</th>
                  <th className="px-4 py-3 text-right">Load Factor</th>
                  <th className="px-4 py-3 text-right">Debt/Equity</th>
                  <th className="px-4 py-3 text-left">Period</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-gray-100">
                {(financials?.items ?? []).map((f: any) => (
                  <tr key={f.id} className="hover:bg-gray-50">
                    <td className="px-4 py-3 font-medium text-gray-900">{f.airline_name}</td>
                    <td className="px-4 py-3 text-right text-gray-700">
                      {f.revenue ? `$${(f.revenue / 1e6).toFixed(0)}M` : '—'}
                    </td>
                    <td className={`px-4 py-3 text-right font-medium ${f.net_income >= 0 ? 'text-green-600' : 'text-red-600'}`}>
                      {f.net_income != null ? `$${(f.net_income / 1e6).toFixed(0)}M` : '—'}
                    </td>
                    <td className="px-4 py-3 text-right text-gray-700">
                      {f.profit_margin != null ? `${f.profit_margin.toFixed(1)}%` : '—'}
                    </td>
                    <td className="px-4 py-3 text-right text-gray-700">
                      {f.load_factor != null ? `${f.load_factor.toFixed(1)}%` : '—'}
                    </td>
                    <td className="px-4 py-3 text-right text-gray-700">
                      {f.debt_to_equity != null ? f.debt_to_equity.toFixed(2) : '—'}
                    </td>
                    <td className="px-4 py-3 text-gray-500">{f.period}</td>
                  </tr>
                ))}
                {isLoading && (
                  <tr>
                    <td colSpan={7} className="px-4 py-8 text-center text-gray-400">Loading…</td>
                  </tr>
                )}
              </tbody>
            </table>
          </div>
        </div>

        {/* Anomaly list */}
        {anomalies && anomalies.length > 0 && (
          <div className="bg-white rounded-xl border border-gray-100 p-5">
            <h3 className="text-sm font-semibold text-gray-700 mb-3">Detected Anomalies</h3>
            <div className="space-y-2">
              {anomalies.map((a: any, idx: number) => (
                <div key={idx} className="flex items-center gap-3 text-sm">
                  <span className="h-2 w-2 rounded-full bg-red-500 flex-shrink-0" />
                  <span className="text-gray-700">{a.description}</span>
                  <span className="text-xs text-gray-400 ml-auto">{a.detected_at}</span>
                </div>
              ))}
            </div>
          </div>
        )}
      </div>
    </DashboardLayout>
  );
}
