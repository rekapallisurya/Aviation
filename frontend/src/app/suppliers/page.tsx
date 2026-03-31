'use client';

import { useQuery } from '@tanstack/react-query';
import DashboardLayout from '@/components/layout/DashboardLayout';
import StatCard from '@/components/cards/StatCard';
import BarChart from '@/components/charts/BarChart';
import PieChart from '@/components/charts/PieChart';
import api from '@/lib/api';
import { useState } from 'react';
import { Factory, Package, Wrench, AlertTriangle } from 'lucide-react';

export default function SuppliersPage() {
  const [selectedSupplier, setSelectedSupplier] = useState<string | null>(null);

  const { data: ecosystem } = useQuery({
    queryKey: ['supplier-ecosystem'],
    queryFn: () => api.getSupplierEcosystem(),
  });

  const { data: suppliers, isLoading } = useQuery({
    queryKey: ['suppliers'],
    queryFn: () => api.getSuppliers({ limit: 50 }),
  });

  const { data: parts } = useQuery({
    queryKey: ['parts', selectedSupplier],
    queryFn: () => api.getSpareParts({ supplier_id: selectedSupplier, limit: 20 }),
    enabled: !!selectedSupplier,
  });

  const { data: mro } = useQuery({
    queryKey: ['mro'],
    queryFn: () => api.getMROEvents({ limit: 10 }),
  });

  return (
    <DashboardLayout>
      <div className="space-y-6">
        <div>
          <h1 className="text-2xl font-bold text-gray-900">Supply Chain &amp; MRO</h1>
          <p className="text-sm text-gray-500 mt-1">
            Supplier ecosystem, spare parts inventory, and maintenance events
          </p>
        </div>

        {/* KPI */}
        <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-4 gap-4">
          <StatCard title="Suppliers" value={ecosystem?.total_suppliers ?? '—'} icon={Factory} />
          <StatCard title="Spare Parts" value={ecosystem?.total_parts ?? '—'} icon={Package} />
          <StatCard title="MRO Events" value={ecosystem?.total_mro_events ?? '—'} icon={Wrench} />
          <StatCard title="Risk Alerts" value={ecosystem?.risk_alerts ?? '—'} icon={AlertTriangle} />
        </div>

        {/* Charts */}
        <div className="grid grid-cols-1 lg:grid-cols-2 gap-6">
          <BarChart
            title="Top Suppliers by Revenue"
            data={[
              {
                x: ecosystem?.top_suppliers?.map((s: any) => s.name) ?? [],
                y: ecosystem?.top_suppliers?.map((s: any) => s.revenue) ?? [],
              },
            ]}
            yTitle="Revenue ($M)"
          />
          <PieChart
            title="Suppliers by Category"
            labels={ecosystem?.category_distribution?.labels ?? []}
            values={ecosystem?.category_distribution?.values ?? []}
          />
        </div>

        {/* Supplier table */}
        <div className="bg-white rounded-xl border border-gray-100 overflow-hidden">
          <div className="overflow-x-auto">
            <table className="w-full text-sm">
              <thead className="bg-gray-50 text-gray-600 text-xs uppercase tracking-wide">
                <tr>
                  <th className="px-4 py-3 text-left">Supplier</th>
                  <th className="px-4 py-3 text-left">Country</th>
                  <th className="px-4 py-3 text-left">Category</th>
                  <th className="px-4 py-3 text-right">Revenue ($M)</th>
                  <th className="px-4 py-3 text-right">Parts Supplied</th>
                  <th className="px-4 py-3 text-center">Actions</th>
                </tr>
              </thead>
              <tbody className="divide-y divide-gray-100">
                {(suppliers?.items ?? []).map((s: any) => (
                  <tr key={s.id} className="hover:bg-gray-50 cursor-pointer" onClick={() => setSelectedSupplier(s.id)}>
                    <td className="px-4 py-3 font-medium text-gray-900">{s.name}</td>
                    <td className="px-4 py-3 text-gray-500">{s.country_name}</td>
                    <td className="px-4 py-3">
                      <span className="px-2 py-0.5 bg-aviation-50 text-aviation-700 rounded text-xs font-medium">{s.category}</span>
                    </td>
                    <td className="px-4 py-3 text-right text-gray-700">{s.revenue ? `$${(s.revenue / 1e6).toFixed(0)}M` : '—'}</td>
                    <td className="px-4 py-3 text-right text-gray-700">{s.parts_count ?? '—'}</td>
                    <td className="px-4 py-3 text-center">
                      <button className="text-aviation-600 hover:text-aviation-800 text-xs font-medium">View Parts</button>
                    </td>
                  </tr>
                ))}
                {isLoading && (
                  <tr><td colSpan={6} className="px-4 py-8 text-center text-gray-400">Loading…</td></tr>
                )}
              </tbody>
            </table>
          </div>
        </div>

        {/* Selected supplier parts */}
        {selectedSupplier && parts && (
          <div className="bg-white rounded-xl border border-gray-100 p-5">
            <h3 className="text-sm font-semibold text-gray-700 mb-3">Spare Parts Catalog</h3>
            <div className="grid grid-cols-1 sm:grid-cols-2 lg:grid-cols-3 gap-3">
              {(parts.items ?? []).map((p: any) => (
                <div key={p.id} className="border border-gray-100 rounded-lg p-3">
                  <p className="text-sm font-medium text-gray-900">{p.part_number}</p>
                  <p className="text-xs text-gray-500 mt-1">{p.description}</p>
                  <div className="flex justify-between mt-2 text-xs text-gray-400">
                    <span>Stock: {p.quantity_in_stock ?? '—'}</span>
                    <span>${p.unit_price?.toFixed(2) ?? '—'}</span>
                  </div>
                </div>
              ))}
            </div>
          </div>
        )}

        {/* MRO Events */}
        <div className="bg-white rounded-xl border border-gray-100 p-5">
          <h3 className="text-sm font-semibold text-gray-700 mb-3">Recent MRO Events</h3>
          <div className="space-y-3">
            {(mro?.items ?? []).map((e: any) => (
              <div key={e.id} className="flex items-start gap-3 pb-3 border-b border-gray-50 last:border-0">
                <Wrench className="h-4 w-4 text-aviation-500 mt-0.5 flex-shrink-0" />
                <div>
                  <p className="text-sm font-medium text-gray-800">{e.description}</p>
                  <div className="flex gap-3 mt-1 text-xs text-gray-400">
                    <span>{e.event_type}</span>
                    <span>{e.airline_name}</span>
                    <span>{e.scheduled_date}</span>
                  </div>
                </div>
              </div>
            ))}
          </div>
        </div>
      </div>
    </DashboardLayout>
  );
}
