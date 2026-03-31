'use client';

import dynamic from 'next/dynamic';
const Plot = dynamic(() => import('react-plotly.js'), { ssr: false });

interface TimeSeriesChartProps {
  title?: string;
  data: { x: string[]; y: number[]; name?: string }[];
  yTitle?: string;
  height?: number;
}

export default function TimeSeriesChart({ title, data, yTitle, height = 350 }: TimeSeriesChartProps) {
  return (
    <div className="bg-white rounded-xl border border-gray-100 p-4">
      {title && <h3 className="text-sm font-semibold text-gray-700 mb-2">{title}</h3>}
      <Plot
        data={data.map((d) => ({
          x: d.x,
          y: d.y,
          name: d.name || '',
          type: 'scatter' as const,
          mode: 'lines+markers' as const,
          marker: { size: 4 },
          line: { width: 2 },
        }))}
        layout={{
          height,
          margin: { t: 10, b: 40, l: 50, r: 20 },
          yaxis: { title: yTitle, gridcolor: '#f3f4f6' },
          xaxis: { gridcolor: '#f3f4f6' },
          paper_bgcolor: 'transparent',
          plot_bgcolor: 'transparent',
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
