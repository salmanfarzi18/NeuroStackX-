import * as React from "react";

export interface GlassInputProps extends React.InputHTMLAttributes<HTMLInputElement> {
  error?: string;
  icon?: React.ReactNode;
  rightElement?: React.ReactNode;
}

export const GlassInput = React.forwardRef<HTMLInputElement, GlassInputProps>(
  ({ className = "", error, icon, rightElement, disabled, ...props }, ref) => {
    return (
      <div className="w-full">
        <div className="relative flex items-center w-full">
          {icon && (
            <div className="absolute left-3 flex items-center pointer-events-none text-[var(--text-muted)]">
              {icon}
            </div>
          )}
          <input
            ref={ref}
            disabled={disabled}
            className={`w-full h-10 text-xs text-[var(--text-primary)] placeholder:text-[var(--text-placeholder)] bg-[var(--bg-input)] border rounded-xl shadow-xs transition-all duration-150 outline-none ${
              icon ? "pl-9" : "pl-3.5"
            } ${rightElement ? "pr-9" : "pr-3.5"} ${
              error
                ? "border-rose-400 focus:border-rose-500 focus:ring-2 focus:ring-rose-500/20"
                : "border-[var(--border-app)] focus:border-[var(--border-focus)] focus:ring-2 focus:ring-[var(--border-focus)]/20"
            } disabled:bg-[var(--bg-hover)] disabled:text-[var(--text-muted)] disabled:cursor-not-allowed ${className}`}
            {...props}
          />
          {rightElement && (
            <div className="absolute right-3 flex items-center text-[var(--text-muted)]">
              {rightElement}
            </div>
          )}
        </div>
        {error && (
          <p className="mt-1 text-[11px] font-medium text-rose-500">{error}</p>
        )}
      </div>
    );
  }
);
GlassInput.displayName = "GlassInput";
