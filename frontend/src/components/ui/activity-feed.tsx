'use client';

import React, { useState } from 'react';
import { ArrowUpRight, ArrowDownRight, Package, Calendar } from 'lucide-react';

interface ActivityFeedProps {
  sales: any[];
  expenses: any[];
  inventory: any[];
}

export function ActivityFeed({ sales = [], expenses = [], inventory = [] }: ActivityFeedProps) {
  // Combine all activities
  const salesActivities = sales.map(s => ({
    id: `sale-${s.id}`,
    type: 'sale',
    title: `Product Sold: ${s.product?.name || 'Item'}`,
    subtitle: `Qty: ${s.quantity} units • SKU: ${s.product?.sku || 'N/A'}`,
    value: `+₹${parseFloat(s.total_price).toFixed(2)}`,
    valueClass: 'text-[var(--state-success)] font-semibold',
    date: new Date(s.sale_date || s.created_at),
    icon: ArrowUpRight,
    iconClass: 'text-[var(--state-success)] bg-[var(--state-success-bg)] border-[var(--state-success-border)]'
  }));

  const expenseActivities = expenses.map(e => ({
    id: `exp-${e.id}`,
    type: 'expense',
    title: `Expense Logged: ${e.category}`,
    subtitle: e.description || 'Facility operations cost',
    value: `-₹${parseFloat(e.amount).toFixed(2)}`,
    valueClass: 'text-[var(--state-error)] font-semibold',
    date: new Date(e.expense_date || e.created_at),
    icon: ArrowDownRight,
    iconClass: 'text-[var(--state-error)] bg-[var(--state-error-bg)] border-[var(--state-error-border)]'
  }));

  const inventoryActivities = inventory.map(i => ({
    id: `inv-${i.id}`,
    type: 'inventory',
    title: `Stock Adjust: ${i.product?.name || 'Item'}`,
    subtitle: `Stock Level: ${i.quantity_on_hand} Units • Reorder Point: ${i.reorder_point}`,
    value: `${i.quantity_on_hand} Qty`,
    valueClass: 'text-[var(--primary-purple)] font-semibold',
    date: new Date(i.last_updated),
    icon: Package,
    iconClass: 'text-[var(--primary-purple)] bg-[var(--primary-purple-subtle)] border-[var(--primary-purple)]/25'
  }));

  const [filter, setFilter] = useState<'all' | 'sale' | 'expense' | 'inventory'>('all');

  // Combine and sort by date descending
  const combined = [...salesActivities, ...expenseActivities, ...inventoryActivities];
  const filtered = filter === 'all' 
    ? combined 
    : combined.filter(act => act.type === filter);

  const sortedActivities = filtered
    .sort((a, b) => b.date.getTime() - a.date.getTime())
    .slice(0, 8);

  const tabs = [
    { id: 'all', label: 'All Operations' },
    { id: 'sale', label: 'Sales Feed' },
    { id: 'expense', label: 'Expenses' },
    { id: 'inventory', label: 'Inventory Logs' }
  ] as const;

  return (
    <div className="space-y-4">
      {/* Adaptive Segmented Controls */}
      <div className="flex p-1 bg-[var(--bg-surface-elevated)] border border-[var(--border-app)] rounded-xl w-full overflow-x-auto gap-1">
        {tabs.map((tab) => (
          <button
            key={tab.id}
            onClick={() => setFilter(tab.id)}
            className={`flex-1 min-w-[80px] text-xs font-medium py-1.5 px-3 rounded-lg transition-all cursor-pointer whitespace-nowrap text-center ${
              filter === tab.id
                ? 'bg-[var(--bg-card)] text-[var(--primary-purple)] font-semibold shadow-xs border border-[var(--border-app)]'
                : 'text-[var(--text-secondary)] hover:text-[var(--text-primary)]'
            }`}
          >
            {tab.label}
          </button>
        ))}
      </div>

      <div className="space-y-2.5">
        {sortedActivities.length > 0 ? (
          sortedActivities.map((act) => {
            const Icon = act.icon;
            return (
              <div key={act.id} className="flex justify-between items-center p-3.5 bg-[var(--bg-card)] rounded-xl border border-[var(--border-app)] hover:border-[var(--primary-purple)]/40 shadow-2xs hover:shadow-xs transition-all">
                <div className="flex items-center gap-3 min-w-0">
                  <div className={`p-2 rounded-xl border ${act.iconClass} shrink-0`}>
                    <Icon size={15} />
                  </div>
                  <div className="min-w-0">
                    <span className="text-xs font-semibold text-[var(--text-primary)] block truncate">{act.title}</span>
                    <span className="text-[11px] text-[var(--text-secondary)] block truncate mt-0.5">{act.subtitle}</span>
                  </div>
                </div>
                <div className="text-right shrink-0 ml-3">
                  <span className={`text-xs font-mono block ${act.valueClass}`}>{act.value}</span>
                  <span className="text-[10px] text-[var(--text-muted)] block mt-0.5 flex items-center justify-end gap-1">
                    <Calendar size={10} />
                    {act.date.toLocaleDateString()}
                  </span>
                </div>
              </div>
            );
          })
        ) : (
          <div className="text-center py-8 text-xs text-[var(--text-muted)] bg-[var(--bg-surface-elevated)] rounded-xl border border-dashed border-[var(--border-app)]">
            No recent activity detected in this segment.
          </div>
        )}
      </div>
    </div>
  );
}
