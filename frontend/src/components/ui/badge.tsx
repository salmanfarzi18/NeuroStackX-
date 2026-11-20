import * as React from "react"

const badgeVariants = {
  default: "bg-[var(--primary-purple-subtle)] text-[var(--primary-purple)] border-[var(--primary-purple)]/25",
  secondary: "bg-[var(--bg-surface-elevated)] text-[var(--text-secondary)] border-[var(--border-app)]",
  destructive: "bg-[var(--state-error-bg)] text-[var(--state-error)] border-[var(--state-error-border)]",
  outline: "bg-transparent text-[var(--text-primary)] border-[var(--border-app)]",
  success: "bg-[var(--state-success-bg)] text-[var(--state-success)] border-[var(--state-success-border)]",
  warning: "bg-[var(--state-warning-bg)] text-[var(--state-warning)] border-[var(--state-warning-border)]",
  info: "bg-[var(--state-info-bg)] text-[var(--state-info)] border-[var(--state-info-border)]",
  ai: "bg-[var(--primary-purple-subtle)] text-[var(--primary-purple)] border-[var(--primary-purple)]/30 shadow-2xs",
}

export interface BadgeProps extends React.HTMLAttributes<HTMLDivElement> {
  variant?: keyof typeof badgeVariants
}

function Badge({ className = "", variant = "default", ...props }: BadgeProps) {
  return (
    <div
      className={`inline-flex items-center rounded-full border px-2.5 py-0.5 text-xs font-semibold transition-colors focus:outline-none focus:ring-2 focus:ring-[var(--primary-purple)]/30 select-none ${badgeVariants[variant as keyof typeof badgeVariants] || badgeVariants.default} ${className}`}
      {...props}
    />
  )
}

export { Badge, badgeVariants }
