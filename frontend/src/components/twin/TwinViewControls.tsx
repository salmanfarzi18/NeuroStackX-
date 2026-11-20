"use client";

import React from 'react';
import { TwinViewControlsProps } from './twin-types';
import { GlassButton } from '../ui/glass-button';
import { Box, Layers, RotateCcw, ZoomIn, ZoomOut } from 'lucide-react';

export const TwinViewControls: React.FC<TwinViewControlsProps> = ({
  currentView,
  onSetView,
  onZoomIn,
  onZoomOut,
  onReset,
  className = '',
}) => {
  return (
    <div
      className={`flex items-center gap-1.5 p-1.5 rounded-2xl bg-[var(--bg-card)]/90 backdrop-blur-xl border border-[var(--border-app)] shadow-md ${className}`}
    >
      <GlassButton
        variant={currentView === 'isometric' ? 'primary' : 'ghost'}
        size="sm"
        icon={<Box className="w-3.5 h-3.5" />}
        onClick={() => onSetView('isometric')}
        title="Isometric 3D Perspective"
        className="text-xs"
      >
        Isometric
      </GlassButton>

      <GlassButton
        variant={currentView === 'top' ? 'primary' : 'ghost'}
        size="sm"
        icon={<Layers className="w-3.5 h-3.5" />}
        onClick={() => onSetView('top')}
        title="Top-down Operational 2D View"
        className="text-xs"
      >
        Top View
      </GlassButton>

      <div className="w-[1px] h-4 bg-[var(--border-app)] mx-0.5" />

      <GlassButton
        variant="ghost"
        size="sm"
        icon={<ZoomIn className="w-3.5 h-3.5" />}
        onClick={onZoomIn}
        title="Zoom In"
        className="px-2"
      />

      <GlassButton
        variant="ghost"
        size="sm"
        icon={<ZoomOut className="w-3.5 h-3.5" />}
        onClick={onZoomOut}
        title="Zoom Out"
        className="px-2"
      />

      <div className="w-[1px] h-4 bg-[var(--border-app)] mx-0.5" />

      <GlassButton
        variant="ghost"
        size="sm"
        icon={<RotateCcw className="w-3.5 h-3.5" />}
        onClick={onReset}
        title="Reset Camera View"
        className="text-xs"
      >
        Reset
      </GlassButton>
    </div>
  );
};
