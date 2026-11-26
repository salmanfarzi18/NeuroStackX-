import * as React from "react";

export interface GlassCardProps extends React.HTMLAttributes<HTMLDivElement> {
  variant?: "default" | "primary" | "secondary" | "interactive" | "warning" | "critical" | "ai";
  elevation?: 1 | 2 | 3;
}

const variantStyles: Record<string, string> = {
  default: "border-[var(--border-app)] bg-[var(--bg-card)] hover:border-[var(--primary-purple)]",
  primary: "border-[var(--primary-purple)]/40 bg-[var(--bg-card)] shadow-sm hover:border-[var(--primary-purple)]",
  secondary: "border-[var(--border-app)]/70 bg-[var(--bg-surface-elevated)] hover:border-[var(--border-app)]",
  interactive: "border-[var(--border-app)] bg-[var(--bg-card)] hover:border-[var(--primary-purple)] hover:shadow-md hover:-translate-y-0.5 cursor-pointer",
  warning: "border-amber-500/30 bg-amber-500/10 text-amber-700 dark:text-amber-400 hover:border-amber-500/50",
  critical: "border-rose-500/30 bg-rose-500/10 text-rose-700 dark:text-rose-400 hover:border-rose-500/50",
  ai: "border-[var(--primary-purple)]/30 bg-[var(--primary-purple-subtle)] hover:border-[var(--primary-purple)]",
};

const elevationStyles: Record<number, string> = {
  1: "glass-elevation-1",
  2: "glass-elevation-2",
  3: "glass-elevation-3",
};

export const GlassCard = React.forwardRef<HTMLDivElement, GlassCardProps>(
  ({ className = "", variant = "default", elevation = 2, children, ...props }, ref) => {
    return (
      <div
        ref={ref}
        className={`rounded-2xl backdrop-blur-xl transition-all duration-200 text-[var(--text-primary)] ${elevationStyles[elevation]} ${variantStyles[variant] || variantStyles.default} ${className}`}
        {...props}
      >
        {children}
      </div>
    );
  }
);
GlassCard.displayName = "GlassCard";

export const GlassCardHeader = React.forwardRef<HTMLDivElement, React.HTMLAttributes<HTMLDivElement>>(
  ({ className = "", ...props }, ref) => (
    <div ref={ref} className={`flex flex-col space-y-1.5 p-5 pb-3 border-b border-[var(--border-subtle)] ${className}`} {...props} />
  )
);
GlassCardHeader.displayName = "GlassCardHeader";

export const GlassCardTitle = React.forwardRef<HTMLHeadingElement, React.HTMLAttributes<HTMLHeadingElement>>(
  ({ className = "", ...props }, ref) => (
    <h3 ref={ref} className={`text-sm font-semibold tracking-tight text-[var(--text-primary)] flex items-center gap-2 ${className}`} {...props} />
  )
);
GlassCardTitle.displayName = "GlassCardTitle";

export const GlassCardDescription = React.forwardRef<HTMLParagraphElement, React.HTMLAttributes<HTMLParagraphElement>>(
  ({ className = "", ...props }, ref) => (
    <p ref={ref} className={`text-xs text-[var(--text-secondary)] font-normal leading-relaxed ${className}`} {...props} />
  )
);
GlassCardDescription.displayName = "GlassCardDescription";

export const GlassCardContent = React.forwardRef<HTMLDivElement, React.HTMLAttributes<HTMLDivElement>>(
  ({ className = "", ...props }, ref) => (
    <div ref={ref} className={`p-5 ${className}`} {...props} />
  )
);
GlassCardContent.displayName = "GlassCardContent";

export const GlassCardFooter = React.forwardRef<HTMLDivElement, React.HTMLAttributes<HTMLDivElement>>(
  ({ className = "", ...props }, ref) => (
    <div ref={ref} className={`flex items-center p-5 pt-0 border-t border-[var(--border-subtle)] mt-4 ${className}`} {...props} />
  )
);
GlassCardFooter.displayName = "GlassCardFooter";
