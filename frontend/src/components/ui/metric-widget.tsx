import * as React from "react";
import { ArrowUpRight, ArrowDownRight, Minus } from "lucide-react";

export interface MetricWidgetProps {
  title: string;
  value: string | number;
  delta?: number;
  deltaLabel?: string;
  icon?: React.ReactNode;
  subtitle?: string;
  variant?: "default" | "ai" | "success" | "warning" | "danger";
  className?: string;
}

export function MetricWidget({
  title,
  value,
  delta,
  deltaLabel = "vs last cycle",
  icon,
  subtitle,
  variant = "default",
  className = "",
}: MetricWidgetProps) {
  const isPositive = delta !== undefined && delta > 0;
  const isNegative = delta !== undefined && delta < 0;

  return (
    <div
      className={`glass-card p-4 rounded-xl border border-[var(--border-app)] bg-[var(--bg-card)] transition-all shadow-xs flex flex-col justify-between ${className}`}
    >
      <div className="flex items-center justify-between">
        <span className="text-[11px] font-semibold tracking-wider text-[var(--text-secondary)] uppercase truncate">
          {title}
        </span>
        {icon && (
          <div className="p-1.5 rounded-lg bg-[var(--bg-surface-elevated)] text-[var(--text-secondary)] border border-[var(--border-app)] shrink-0">
            {icon}
          </div>
        )}
      </div>

      <div className="mt-2.5">
        <div className="text-xl font-bold text-[var(--text-primary)] tracking-tight font-mono">
          {value}
        </div>

        {(delta !== undefined || subtitle) && (
          <div className="flex items-center gap-1.5 mt-1 text-[11px]">
            {delta !== undefined && (
              <span
                className={`inline-flex items-center font-semibold px-1.5 py-0.5 rounded ${
                  isPositive
                    ? "text-[var(--state-success)] bg-[var(--state-success-bg)]"
                    : isNegative
                    ? "text-[var(--state-error)] bg-[var(--state-error-bg)]"
                    : "text-[var(--text-secondary)] bg-[var(--bg-hover)]"
                }`}
              >
                {isPositive ? (
                  <ArrowUpRight className="w-3 h-3 mr-0.5" />
                ) : isNegative ? (
                  <ArrowDownRight className="w-3 h-3 mr-0.5" />
                ) : (
                  <Minus className="w-3 h-3 mr-0.5" />
                )}
                {delta > 0 ? `+${delta}%` : `${delta}%`}
              </span>
            )}
            <span className="text-[var(--text-muted)] truncate">
              {subtitle || deltaLabel}
            </span>
          </div>
        )}
      </div>
    </div>
  );
}
