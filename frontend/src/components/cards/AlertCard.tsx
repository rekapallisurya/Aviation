'use client';

interface AlertCardProps {
  severity: 'critical' | 'warning' | 'info';
  title: string;
  message: string;
  timestamp?: string;
  onDismiss?: () => void;
}

const SEVERITY_STYLES = {
  critical: 'border-red-500 bg-red-50 text-red-800',
  warning: 'border-yellow-500 bg-yellow-50 text-yellow-800',
  info: 'border-blue-500 bg-blue-50 text-blue-800',
};

export default function AlertCard({ severity, title, message, timestamp, onDismiss }: AlertCardProps) {
  return (
    <div className={`border-l-4 rounded-r-lg p-4 ${SEVERITY_STYLES[severity]}`}>
      <div className="flex justify-between items-start">
        <div>
          <h4 className="font-semibold text-sm">{title}</h4>
          <p className="mt-1 text-sm opacity-80">{message}</p>
          {timestamp && <p className="mt-1 text-xs opacity-60">{timestamp}</p>}
        </div>
        {onDismiss && (
          <button onClick={onDismiss} className="text-current opacity-50 hover:opacity-100 text-lg leading-none">
            &times;
          </button>
        )}
      </div>
    </div>
  );
}
