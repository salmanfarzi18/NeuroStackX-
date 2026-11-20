import * as React from "react";
import { Loader2 } from "lucide-react";

export interface GlassButtonProps extends React.ButtonHTMLAttributes<HTMLButtonElement> {
  variant?: "primary" | "secondary" | "outline" | "ghost" | "danger" | "ai";
  size?: "sm" | "md" | "lg";
  loading?: boolean;
  icon?: React.ReactNode;
}

const variantClasses: Record<string, string> = {
  primary:
    "bg-[var(--btn-primary)] text-white hover:bg-[var(--btn-primary-hover)] active:scale-[0.98] shadow-sm border border-[var(--btn-primary)]/30",
  secondary:
    "bg-[var(--bg-surface-elevated)] text-[var(--text-primary)] hover:bg-[var(--bg-hover)] active:scale-[0.98] border border-[var(--border-app)] shadow-xs",
  outline:
    "bg-[var(--bg-card)] text-[var(--text-primary)] border border-[var(--border-app)] hover:bg-[var(--bg-hover)] hover:border-[var(--primary-purple)] active:scale-[0.98] shadow-xs",
  ghost:
    "bg-transparent text-[var(--text-secondary)] hover:text-[var(--text-primary)] hover:bg-[var(--bg-hover)] border border-transparent",
  danger:
    "bg-rose-500/10 text-rose-600 dark:text-rose-400 border border-rose-500/20 hover:bg-rose-500/20 active:scale-[0.98] shadow-xs",
  ai:
    "bg-gradient-to-r from-[var(--btn-primary)] to-[#2563EB] text-white hover:opacity-95 active:scale-[0.98] shadow-sm border border-white/20",
};

const sizeClasses: Record<string, string> = {
  sm: "h-8 px-3 text-xs gap-1.5 rounded-lg",
  md: "h-9 px-4 text-xs font-semibold gap-2 rounded-xl",
  lg: "h-11 px-5 text-sm font-semibold gap-2.5 rounded-xl",
};

export const GlassButton = React.forwardRef<HTMLButtonElement, GlassButtonProps>(
  (
    {
      className = "",
      variant = "primary",
      size = "md",
      loading = false,
      disabled = false,
      icon,
      children,
      ...props
    },
    ref
  ) => {
    return (
      <button
        ref={ref}
        disabled={disabled || loading}
        className={`inline-flex items-center justify-center font-medium transition-all duration-150 cursor-pointer select-none focus:outline-none focus:ring-2 focus:ring-[var(--primary-purple)]/30 focus:ring-offset-1 disabled:opacity-40 disabled:cursor-not-allowed disabled:pointer-events-none ${sizeClasses[size]} ${variantClasses[variant] || variantClasses.primary} ${className}`}
        {...props}
      >
        {loading ? (
          <Loader2 className="h-3.5 w-3.5 animate-spin" />
        ) : icon ? (
          <span className="shrink-0">{icon}</span>
        ) : null}
        {children}
      </button>
    );
  }
);
GlassButton.displayName = "GlassButton";
