'use client';

import dynamic from 'next/dynamic';
const Plot = dynamic(() => import('react-plotly.js'), { ssr: false });

interface PieChartProps {
  title?: string;
  labels: string[];
  values: number[];
  height?: number;
}

export default function PieChart({ title, labels, values, height = 300 }: PieChartProps) {
  return (
    <div className="bg-white rounded-xl border border-gray-100 p-4">
      {title && <h3 className="text-sm font-semibold text-gray-700 mb-2">{title}</h3>}
      <Plot
        data={[
          {
            type: 'pie' as const,
            labels,
            values,
            hole: 0.45,
            textinfo: 'percent' as const,
            hoverinfo: 'label+value+percent' as const,
            marker: {
              colors: [
                '#0e7490', '#0891b2', '#06b6d4', '#22d3ee',
                '#67e8f9', '#a5f3fc', '#155e75', '#164e63',
              ],
            },
          },
        ]}
        layout={{
          height,
          margin: { t: 10, b: 10, l: 10, r: 10 },
          paper_bgcolor: 'transparent',
          showlegend: true,
          legend: { orientation: 'h', y: -0.1 },
          font: { family: 'Inter, sans-serif', size: 11 },
        }}
        config={{ responsive: true, displayModeBar: false }}
        className="w-full"
      />
    </div>
  );
}
