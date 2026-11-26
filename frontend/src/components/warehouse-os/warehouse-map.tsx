'use client';

import { Canvas, useFrame } from '@react-three/fiber';
import { Line, OrbitControls } from '@react-three/drei';
import { useEffect, useRef, useState } from 'react';
import type { CanvasTexture, Group } from 'three';
import type { Overlay, Vehicle, WarehouseSnapshot, Zone } from './types';

export type MapSelection = { kind: 'vehicle' | 'rack'; id: string };
export type MapProps = {
  snapshot: WarehouseSnapshot;
  overlay: Overlay;
  onSelect: (value: MapSelection) => void;
  selected?: MapSelection | null;
};

export function overlayColor(zone: Zone, overlay: Overlay) {
  if (overlay === 'bottlenecks' && zone.blocked) return '#ef6c7a';
  if (overlay === 'utilization') return zone.utilization > 85 ? '#f98953' : zone.utilization > 50 ? '#42a3e0' : '#15827b';
  if (overlay === 'heat' && zone.vehicles) return zone.vehicles > 2 ? '#f4a74e' : '#27bfcf';
  return zone.colour;
}

function BatteryBadge({ label }: { label: string }) {
  const texture = useRef<CanvasTexture>(null);
  const [surface] = useState(() => {
    const image = document.createElement('canvas');
    image.width = 192;
    image.height = 48;
    return image;
  });
  useEffect(() => {
    const context = surface.getContext('2d');
    if (!context) return;
    context.clearRect(0, 0, 192, 48);
    context.fillStyle = '#07182f';
    context.strokeStyle = '#60c6db';
    context.lineWidth = 2;
    context.beginPath();
    context.roundRect(1, 1, 190, 46, 10);
    context.fill();
    context.stroke();
    context.fillStyle = '#d7faff';
    context.font = 'bold 25px system-ui';
    context.textAlign = 'center';
    context.textBaseline = 'middle';
    context.fillText(label, 96, 24);
    if (texture.current) texture.current.needsUpdate = true;
  }, [surface, label]);
  return <sprite position={[0, 1.12, 0]} scale={[1.6, .4, 1]}>
    <spriteMaterial transparent depthTest={false} toneMapped={false}>
      <canvasTexture ref={texture} attach="map" args={[surface]} />
    </spriteMaterial>
  </sprite>;
}

function AGV({ vehicle, width, depth, chosen, onChoose }: {
  vehicle: Vehicle; width: number; depth: number; chosen: boolean; onChoose: () => void;
}) {
  const robot = useRef<Group>(null);
  const x = vehicle.x - width / 2 + 0.5, z = vehicle.z - depth / 2 + 0.5;
  const [origin] = useState<[number, number, number]>(() => [x, 0, z]);
  const reducedMotion = useRef<MediaQueryList | null>(null);
  useFrame((_state, delta) => {
    if (!robot.current) return;
    reducedMotion.current ??= window.matchMedia('(prefers-reduced-motion: reduce)');
    if (reducedMotion.current.matches) {
      robot.current.position.set(x, 0, z);
      return;
    }
    const eased = 1 - Math.exp(-5.5 * delta);
    robot.current.position.x += (x - robot.current.position.x) * eased;
    robot.current.position.z += (z - robot.current.position.z) * eased;
  });
  const colour = vehicle.battery < 20 ? '#f89a75' : chosen ? '#ffffff' : '#67e8f9';
  return (
    <group ref={robot} position={origin} onClick={event => { event.stopPropagation(); onChoose(); }}>
      <mesh position={[0, .24, 0]} castShadow>
        <boxGeometry args={[.75, .36, .7]} /><meshStandardMaterial color={colour} emissive="#156779" emissiveIntensity={.38} />
      </mesh>
      <mesh position={[0, .45, 0]}><boxGeometry args={[.53, .09, .52]} /><meshStandardMaterial color="#13213b" /></mesh>
      {[-.37, .37].map(wheel => (
        <mesh key={wheel} position={[wheel, .12, 0]} rotation={[0, 0, Math.PI / 2]}>
          <cylinderGeometry args={[.13, .13, .11, 12]} /><meshStandardMaterial color="#090e1a" />
        </mesh>
      ))}
      {vehicle.payload > 0 && <mesh position={[0, .62, 0]}><boxGeometry args={[.39, .28, .37]} /><meshStandardMaterial color="#f2ac64" /></mesh>}
      <BatteryBadge label={vehicle.id.slice(-2) + ' · ' + Math.round(vehicle.battery) + '%'} />
    </group>
  );
}

function Rack({ x, z, stock, cold, onChoose }: {
  x: number; z: number; stock: number; cold: boolean; onChoose: () => void;
}) {
  const steel = cold ? '#599acb' : '#385b88';
  return <group position={[x, 0, z]} onClick={event => { event.stopPropagation(); onChoose(); }}>
    {[.15, .65, 1.15].map(height => (
      <mesh key={height} position={[0, height, 0]} castShadow>
        <boxGeometry args={[.88, .11, .75]} /><meshStandardMaterial color={steel} />
      </mesh>
    ))}
    {[-.37, .37].flatMap(dx => [-.3, .3].map(dz => (
      <mesh key={String(dx) + String(dz)} position={[dx, .64, dz]}>
        <boxGeometry args={[.065, 1.23, .065]} /><meshStandardMaterial color="#a8c7eb" />
      </mesh>
    )))}
    {stock > 0 && [.32, .82].map((height, index) => (
      <mesh key={height} position={[index ? .1 : -.08, height, 0]}>
        <boxGeometry args={[.47, .25, .49]} /><meshStandardMaterial color={cold ? '#75dcee' : '#e5a361'} />
      </mesh>
    ))}
  </group>;
}

export default function WarehouseDigitalTwin3D({ snapshot, overlay, onSelect, selected }: MapProps) {
  const floor = snapshot.warehouse;
  const point = ([x, z]: [number, number], y: number): [number, number, number] => [x - floor.width / 2 + .5, y, z - floor.depth / 2 + .5];
  const stations = [floor.dock, floor.packing, floor.dispatch];
  return <Canvas
    dpr={[1, 1.25]} camera={{position:[18, 24, 24], fov:46}}
    gl={{ antialias: true, alpha: false }} fallback={<p className="nsx-empty">The browser could not open a 3D floor map.</p>}
  >
    <color attach="background" args={['#070e20']} />
    <ambientLight intensity={.95} />
    <directionalLight position={[6, 15, 8]} intensity={2.4} color="#d5eaff" />
    <directionalLight position={[-8, 7, -10]} intensity={1.05} color="#3675ef" />
    <mesh position={[0,-.32,0]} receiveShadow><boxGeometry args={[floor.width+.35,.6,floor.depth+.35]} /><meshStandardMaterial color="#142745" /></mesh>
    <gridHelper args={[floor.width, floor.width, '#33527d', '#1d365a']} position={[0, .005, 0]} />
    {snapshot.zones_heatmap.map(zone => (
      <mesh key={zone.id} position={[zone.x + zone.w / 2 - floor.width / 2, -.012, zone.z + zone.d / 2 - floor.depth / 2]}>
        <boxGeometry args={[zone.w - .12, .035, zone.d - .12]} />
        <meshStandardMaterial color={overlayColor(zone, overlay)} transparent opacity={overlay === 'routes' ? .21 : .66} />
      </mesh>
    ))}
    {snapshot.racks.map(rack => {
      const [x, , z] = point([rack.x, rack.z], 0);
      return <Rack key={rack.id} x={x} z={z} stock={rack.units} cold={rack.zone==='cold'} onChoose={() => onSelect({kind:'rack',id:rack.id})} />;
    })}
    {stations.map((cell, index) => <mesh key={index} position={point(cell,.15)}><boxGeometry args={[1.25,.26,1.3]} /><meshStandardMaterial color={index === 0 ? '#4a9ff2' : '#3ab9a7'} /></mesh>)}
    {floor.chargers.map(cell => <mesh key={cell[0]} position={point(cell,.045)}><boxGeometry args={[.9,.08,.9]} /><meshStandardMaterial color="#8b72e2" /></mesh>)}
    {snapshot.agv_fleet.map(vehicle => <AGV key={vehicle.id} vehicle={vehicle} width={floor.width} depth={floor.depth}
      chosen={selected?.kind === 'vehicle' && selected.id === vehicle.id} onChoose={() => onSelect({kind:'vehicle',id:vehicle.id})} />)}
    {overlay === 'routes' && snapshot.agv_fleet.filter(vehicle => vehicle.route.length > 1).map(vehicle => (
      <Line key={vehicle.id} points={vehicle.route.map(cell => point(cell,.1))} color="#5be3fd" lineWidth={1.6} transparent opacity={.85} />
    ))}
    <OrbitControls enableDamping enablePan target={[0, 0, 0]} minDistance={12} maxDistance={56} maxPolarAngle={Math.PI * .48} />
  </Canvas>;
}
