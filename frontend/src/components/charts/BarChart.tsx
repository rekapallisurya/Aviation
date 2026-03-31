'use client';

import dynamic from 'next/dynamic';
const Plot = dynamic(() => import('react-plotly.js'), { ssr: false });

interface BarChartProps {
  title?: string;
  data: { x: string[]; y: number[]; name?: string }[];
  yTitle?: string;
  height?: number;
  horizontal?: boolean;
}

export default function BarChart({ title, data, yTitle, height = 350, horizontal = false }: BarChartProps) {
  return (
    <div className="bg-white rounded-xl border border-gray-100 p-4">
      {title && <h3 className="text-sm font-semibold text-gray-700 mb-2">{title}</h3>}
      <Plot
        data={data.map((d, i) => ({
          x: horizontal ? d.y : d.x,
          y: horizontal ? d.x : d.y,
          name: d.name || '',
          type: 'bar' as const,
          orientation: horizontal ? ('h' as const) : ('v' as const),
          marker: {
            color: ['#0e7490', '#0891b2', '#06b6d4', '#22d3ee'][i % 4],
          },
        }))}
        layout={{
          height,
          margin: { t: 10, b: 40, l: horizontal ? 120 : 50, r: 20 },
          yaxis: { title: horizontal ? undefined : yTitle, gridcolor: '#f3f4f6' },
          xaxis: { title: horizontal ? yTitle : undefined, gridcolor: '#f3f4f6' },
          paper_bgcolor: 'transparent',
          plot_bgcolor: 'transparent',
          barmode: 'group',
          showlegend: data.length > 1,
          legend: { orientation: 'h', y: -0.2 },
          font: { family: 'Inter, sans-serif', size: 12 },
        }}
        config={{ responsive: true, displayModeBar: false }}
        className="w-full"
      />
    </div>
  );
}
