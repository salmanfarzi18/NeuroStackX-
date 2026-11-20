import * as React from "react";
import { CheckCircle2, AlertTriangle, AlertCircle, Info, Sparkles, Wifi, WifiOff } from "lucide-react";

export type SystemStatusType =
  | "healthy"
  | "warning"
  | "critical"
  | "info"
  | "ai"
  | "connected"
  | "offline";

export interface StatusBadgeProps extends React.HTMLAttributes<HTMLDivElement> {
  status: SystemStatusType;
  label?: string;
  pulse?: boolean;
}

const statusConfig: Record<
  SystemStatusType,
  { bg: string; text: string; border: string; dot: string; icon: React.ReactNode; defaultLabel: string }
> = {
  healthy: {
    bg: "bg-[var(--state-success-bg)]",
    text: "text-[var(--state-success)]",
    border: "border-[var(--state-success-border)]",
    dot: "bg-[var(--state-success)]",
    icon: <CheckCircle2 className="w-3 h-3 shrink-0" />,
    defaultLabel: "Healthy",
  },
  warning: {
    bg: "bg-[var(--state-warning-bg)]",
    text: "text-[var(--state-warning)]",
    border: "border-[var(--state-warning-border)]",
    dot: "bg-[var(--state-warning)]",
    icon: <AlertTriangle className="w-3 h-3 shrink-0" />,
    defaultLabel: "Warning",
  },
  critical: {
    bg: "bg-[var(--state-error-bg)]",
    text: "text-[var(--state-error)]",
    border: "border-[var(--state-error-border)]",
    dot: "bg-[var(--state-error)]",
    icon: <AlertCircle className="w-3 h-3 shrink-0" />,
    defaultLabel: "Critical",
  },
  info: {
    bg: "bg-[var(--state-info-bg)]",
    text: "text-[var(--state-info)]",
    border: "border-[var(--state-info-border)]",
    dot: "bg-[var(--state-info)]",
    icon: <Info className="w-3 h-3 shrink-0" />,
    defaultLabel: "Info",
  },
  ai: {
    bg: "bg-[var(--primary-purple-subtle)]",
    text: "text-[var(--primary-purple)]",
    border: "border-[var(--primary-purple)]/30",
    dot: "bg-[var(--primary-purple)]",
    icon: <Sparkles className="w-3 h-3 shrink-0" />,
    defaultLabel: "AI Active",
  },
  connected: {
    bg: "bg-[var(--state-success-bg)]",
    text: "text-[var(--state-success)]",
    border: "border-[var(--state-success-border)]",
    dot: "bg-[var(--state-success)]",
    icon: <Wifi className="w-3 h-3 shrink-0" />,
    defaultLabel: "Connected",
  },
  offline: {
    bg: "bg-[var(--bg-surface-elevated)]",
    text: "text-[var(--text-secondary)]",
    border: "border-[var(--border-app)]",
    dot: "bg-[var(--text-muted)]",
    icon: <WifiOff className="w-3 h-3 shrink-0" />,
    defaultLabel: "Offline",
  },
};

export function StatusBadge({ status, label, pulse = false, className = "", ...props }: StatusBadgeProps) {
  const cfg = statusConfig[status] || statusConfig.info;
  const displayLabel = label || cfg.defaultLabel;

  return (
    <div
      className={`inline-flex items-center gap-1.5 px-2.5 py-1 rounded-full text-[11px] font-semibold tracking-wide border shadow-2xs select-none ${cfg.bg} ${cfg.text} ${cfg.border} ${className}`}
      {...props}
    >
      {pulse ? (
        <span className="relative flex h-2 w-2 shrink-0">
          <span
            className={`animate-ping absolute inline-flex h-full w-full rounded-full opacity-75 ${cfg.dot}`}
          />
          <span className={`relative inline-flex rounded-full h-2 w-2 ${cfg.dot}`} />
        </span>
      ) : (
        cfg.icon
      )}
      <span>{displayLabel}</span>
    </div>
  );
}
