'use client';

import { useCallback, useState } from 'react';

interface FilterOption { label: string; value: string }

interface GlobalFilterBarProps {
  regions?: FilterOption[];
  countries?: FilterOption[];
  regulators?: FilterOption[];
  segments?: FilterOption[];
  onFilterChange?: (filters: Record<string, string>) => void;
}

export default function GlobalFilterBar({
  regions = [],
  countries = [],
  regulators = [],
  segments = [
    { label: 'Full-Service', value: 'full_service' },
    { label: 'Low-Cost', value: 'low_cost' },
    { label: 'Cargo', value: 'cargo' },
    { label: 'Regional', value: 'regional' },
    { label: 'Charter', value: 'charter' },
  ],
  onFilterChange,
}: GlobalFilterBarProps) {
  const [filters, setFilters] = useState<Record<string, string>>({});

  const update = useCallback(
    (key: string, value: string) => {
      const next = { ...filters, [key]: value };
      if (!value) delete next[key];
      setFilters(next);
      onFilterChange?.(next);
    },
    [filters, onFilterChange]
  );

  const select = (name: string, options: FilterOption[], placeholder: string) => (
    <select
      value={filters[name] || ''}
      onChange={(e) => update(name, e.target.value)}
      className="px-3 py-1.5 bg-white border border-gray-200 rounded-lg text-sm text-gray-700 focus:outline-none focus:ring-2 focus:ring-aviation-500"
    >
      <option value="">{placeholder}</option>
      {options.map((o) => (
        <option key={o.value} value={o.value}>
          {o.label}
        </option>
      ))}
    </select>
  );

  return (
    <div className="flex flex-wrap items-center gap-3 p-4 bg-white rounded-xl border border-gray-100 shadow-sm">
      <span className="text-xs font-semibold text-gray-500 uppercase tracking-wide">Filters</span>
      {regions.length > 0 && select('region', regions, 'All Regions')}
      {countries.length > 0 && select('country', countries, 'All Countries')}
      {regulators.length > 0 && select('regulator', regulators, 'All Regulators')}
      {select('segment', segments, 'All Segments')}

      <input
        type="date"
        value={filters.date_from || ''}
        onChange={(e) => update('date_from', e.target.value)}
        className="px-3 py-1.5 border border-gray-200 rounded-lg text-sm text-gray-700 focus:outline-none focus:ring-2 focus:ring-aviation-500"
      />
      <span className="text-gray-400 text-xs">to</span>
      <input
        type="date"
        value={filters.date_to || ''}
        onChange={(e) => update('date_to', e.target.value)}
        className="px-3 py-1.5 border border-gray-200 rounded-lg text-sm text-gray-700 focus:outline-none focus:ring-2 focus:ring-aviation-500"
      />

      {Object.keys(filters).length > 0 && (
        <button
          onClick={() => { setFilters({}); onFilterChange?.({}); }}
          className="ml-auto text-xs text-aviation-600 hover:text-aviation-800 font-medium"
        >
          Clear All
        </button>
      )}
    </div>
  );
}
