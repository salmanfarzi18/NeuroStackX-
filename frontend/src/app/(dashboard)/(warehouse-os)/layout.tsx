import type { ReactNode } from 'react';
import { WarehouseOSProvider } from '@/components/warehouse-os/provider';
import { TopCommandBar } from '@/components/warehouse-os/top-command-bar';
import '@/components/warehouse-os/warehouse-os.css';

export default function WarehouseOSLayout({ children }: { children: ReactNode }) {
  return (
    <WarehouseOSProvider>
      <div className="nsx">
        <TopCommandBar />
        {children}
      </div>
    </WarehouseOSProvider>
  );
}
