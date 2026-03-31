'use client';

import Link from 'next/link';

interface NewsCardProps {
  title: string;
  summary: string;
  source: string;
  date?: string;
  sentiment?: number | null;
  href?: string;
}

export default function NewsCard({ title, summary, source, date, sentiment, href }: NewsCardProps) {
  const sentimentLabel =
    sentiment == null ? null : sentiment > 0.3 ? 'Positive' : sentiment < -0.3 ? 'Negative' : 'Neutral';
  const sentimentColor =
    sentiment == null ? '' : sentiment > 0.3 ? 'text-green-600' : sentiment < -0.3 ? 'text-red-600' : 'text-gray-500';

  const card = (
    <div className="bg-white rounded-xl border border-gray-100 p-5 hover:shadow-md transition-shadow cursor-pointer">
      <div className="flex items-center gap-2 text-xs text-gray-500 mb-2">
        <span className="font-medium text-aviation-600">{source}</span>
        {date && <span>· {date}</span>}
        {sentimentLabel && <span className={`ml-auto font-semibold ${sentimentColor}`}>{sentimentLabel}</span>}
      </div>
      <h4 className="font-semibold text-gray-900 text-sm leading-snug line-clamp-2">{title}</h4>
      <p className="mt-1.5 text-xs text-gray-500 line-clamp-2">{summary}</p>
    </div>
  );

  return href ? <Link href={href}>{card}</Link> : card;
}
