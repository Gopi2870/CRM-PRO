import React from 'react';

interface EmptyStateProps {
  title: string;
  description?: string;
}

export const EmptyState: React.FC<EmptyStateProps> = ({ title, description }) => (
  <div className="py-12 px-4 text-center">
    <p className="text-sm font-medium text-slate-700 dark:text-slate-300">{title}</p>
    {description && <p className="text-xs text-slate-500 mt-1">{description}</p>}
  </div>
);
