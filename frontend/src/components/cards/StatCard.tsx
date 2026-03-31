'use client';

import { LucideIcon } from 'lucide-react';

interface StatCardProps {
  title: string;
  value: string | number;
  change?: number | null;
  icon?: LucideIcon;
  color?: string;
}

export default function StatCard({ title, value, change, icon: Icon, color = 'aviation' }: StatCardProps) {
  const positive = change != null && change >= 0;
  return (
    <div className="bg-white rounded-xl shadow-sm border border-gray-100 p-5 hover:shadow-md transition-shadow">
      <div className="flex items-start justify-between">
        <div>
          <p className="text-sm text-gray-500 font-medium">{title}</p>
          <p className="mt-1 text-2xl font-bold text-gray-900">{value}</p>
          {change != null && (
            <p className={`mt-1 text-xs font-medium ${positive ? 'text-green-600' : 'text-red-600'}`}>
              {positive ? '▲' : '▼'} {Math.abs(change).toFixed(1)}%
            </p>
          )}
        </div>
        {Icon && (
          <div className={`p-2.5 rounded-lg bg-${color}-50`}>
            <Icon className={`h-5 w-5 text-${color}-600`} />
          </div>
        )}
      </div>
    </div>
  );
}
