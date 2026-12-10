'use client';

import { Canvas, useFrame, useThree } from '@react-three/fiber';
import { Line } from '@react-three/drei';
import { useLayoutEffect, useRef, type RefObject } from 'react';
import { CatmullRomCurve3, MathUtils, Matrix4, Vector3, type Group, type InstancedMesh, type MeshStandardMaterial } from 'three';

type Point = [number, number, number];
type Block = { at: Point; size: Point };
type Palette = Record<string, Block[]>;
const route: Point[] = [[-13,.08,5.9],[-8.8,.08,5.9],[-8.8,.08,1],[-1.9,.08,1],[-1.9,.08,-.9],[7.7,.08,-.9],[7.7,.08,4.7],[13.1,.08,4.7]];
const phases = ['#ffba78','#69e0f7','#bba3ff','#83efd0','#96b4ff'];
const markers: Point[] = [[-11.5,.14,5.8],[-8.8,.14,-2.5],[.75,.14,.8],[10.6,.14,4.7],[11,.14,-4.1]];
const views: Point[] = [[23,24,27],[-19,12,18],[-21,17,12],[2,20,20],[19,12,12],[21,21,24]];
const targets: Point[] = [[0,0,0],[-8.6,.35,2.4],[-5,.45,-2.1],[0,.45,-.5],[7.8,.25,2.2],[1.3,.35,-.4]];
const cameraPath = new CatmullRomCurve3(views.map(view=>new Vector3(...view)), false, 'centripetal');
const targetPath = new CatmullRomCurve3(targets.map(view=>new Vector3(...view)), false, 'centripetal');

function buildWarehouse() {
  const geometry: Palette = {};
  function place(color:string, at:Point, size:Point) {
    (geometry[color] ??= []).push({at,size});
  }
  const steel = '#31649b', plank = '#263e67', edge = '#6b9ad1';
  const carton = ['#b57a46','#eeb46a','#8f6f68','#87adca','#213d65'];
  place('#081227',[0,-.84,0],[30.1,.4,19]);
  place('#123761',[0,-.53,0],[30.3,.17,19.2]);
  place('#253c65',[0,-.26,0],[30,.36,19]);
  place('#1b2c49',[0,-.055,0],[29.6,.09,18.65]);
  for (const side of [-1,1]) {
    place('#5d9add',[side*14.95,-.47,0],[.06,.055,18.9]);
    place('#487ab6',[0,-.47,side*9.43],[29.9,.055,.06]);
  }
  for (const zone of [
    {x:-11.4,z:4.7,w:5.8,d:6.8,color:'#523b35'},
    {x:-9.3,z:-4.6,w:6.3,d:6.4,color:'#1e4c64'},
    {x:0,z:-3.8,w:12,d:7.9,color:'#263b61'},
    {x:1,z:4.2,w:11,d:5.7,color:'#383554'},
    {x:10.6,z:3.8,w:6,d:6,color:'#24534f'},
    {x:11,z:-4.8,w:5.2,d:4.2,color:'#29456e'},
  ]) {
    place(zone.color,[zone.x,-.004,zone.z],[zone.w,.035,zone.d]);
    for(const sign of [-1,1]) {
      place('#527293',[zone.x,.025,zone.z+sign*zone.d/2],[zone.w,.014,.04]);
      place('#527293',[zone.x+sign*zone.w/2,.025,zone.z],[.04,.014,zone.d]);
    }
  }
  // The cutaway keeps the loading side open and retains the building structure at the rear.
  place('#1c3654',[0,1.04,-9.04],[29.6,2.04,.22]);
  place('#254567',[0,2.07,-9.06],[29.8,.14,.32]);
  for(let x=-14;x<=14;x+=4) {
    place(edge,[x,1.18,-8.92],[.13,2.32,.17]);
    place('#2d709a',[x+.8,1.67,-8.91],[1.54,.54,.065]);
    place('#4e91c1',[x+.8,1.36,-8.89],[1.66,.06,.08]);
  }
  place('#284762',[14.69,.85,-4.2],[.18,1.7,9.6]);
  for(let z=-8.8;z<=.4;z+=3) place(edge,[14.62,.95,z],[.12,1.96,.16]);

  function rack(x:number,z:number,seed:number,cold=false) {
    const height = cold ? 2.45 : 2.94;
    for(const dx of [-1.08,1.08]) for(const dz of [-.47,.47]) {
      place(cold ? '#58a7c6' : steel,[x+dx,height/2,z+dz],[.105,height,.12]);
      place(edge,[x+dx,.065,z+dz],[.22,.10,.22]);
    }
    for(let level=0;level<3;level++) {
      const y = .35 + level*(cold ? .72 : .86);
      place(plank,[x,y,z],[2.29,.11,1.03]);
      place(cold ? '#4eaccf' : '#598fca',[x,y-.012,z+.53],[2.28,.135,.045]);
      for(let bin=0;bin<3;bin++) {
        const offset = -.72 + bin*.72;
        if((seed+bin+2*level)%8===0) continue;
        const h = .34 + ((seed+bin+level)%3)*.08;
        const shade = cold ? ['#72b4c8','#b6d5e6','#3d7a9f'][(bin+seed)%3] : carton[(seed+bin+level)%carton.length];
        place(shade,[x+offset,y+h/2+.055,z],[.56,h,.73]);
        place('#d7dde2',[x+offset+.14,y+.17,z+.372],[.12,.07,.012]);
      }
    }
    place(cold ? '#477d9d' : '#264d7a',[x,height-.06,z],[2.27,.10,1.06]);
  }

  for(const x of [-11,-8.15]) for(const z of [-6.8,-3.9]) rack(x,z,Math.round(x+14),true);
  for(const x of [-5.4,-1.85,1.7,5.25]) for(const z of [-6,-3.68,2.38,4.7]) rack(x,z,Math.round(x-z+24));

  for(const x of [-12.6,-10.45,-8.3]) {
    place('#486386',[x,.12,7.72],[1.44,.32,2.25]);
    place('#7994ad',[x,.295,7.6],[1.34,.05,2]);
    place('#23354b',[x,.082,8.96],[1.37,.24,.19]);
    place('#9f6749',[x,.21,3.3],[1.27,.37,.82]);
    place('#e4ad69',[x,.54,3.25],[.93,.36,.73]);
    place('#ebc080',[x+.16,.84,3.27],[.55,.25,.52]);
  }
  // Scanner gate, conveyors and dispatch bays.
  for(const dx of [-.9,.9]) place('#68a8cb',[-10.6+dx,.88,5.65],[.14,1.78,.21]);
  place('#66c9e3',[-10.6,1.82,5.65],[2,.15,.24]);
  for(const x of [9.2,11.5,13.3]) {
    place('#40788d',[x,.44,3.15],[1.48,.74,1.38]);
    place('#accce0',[x,.83,3.15],[1.53,.12,1.42]);
    place('#e0a46a',[x,.99,3.29],[.51,.26,.52]);
    place('#41818c',[x,.15,6.8],[1.49,.24,1.6]);
  }
  for(let z=-.5;z<=2.5;z+=.25) place('#62889f',[12.35,.45,z],[1.15,.11,.13]);
  for(const z of [-6,-3.9]) {
    place('#274e79',[10.7,.13,z],[3.5,.27,1.58]);
    for (const x of [9.8,10.7,11.6]) {
      place('#325d91',[x,.68,z],[.76,1.11,.72]);
      place('#75c3ee',[x,.87,z+.369],[.52,.12,.03]);
    }
  }
  for(let x=-13.5;x<=13.5;x+=1.5) {
    place('#3e5771',[x,.033,7.8],[.56,.025,.09]);
    place('#3e5771',[x,.033,-1.6],[.56,.025,.073]);
  }
  for(let z=-7.5;z<=7.5;z++) {
    place('#456880',[7.63,.038,z],[.08,.021,.48]);
    place('#456880',[-7.2,.038,z],[.08,.021,.48]);
  }
  return geometry;
}

const warehouse = buildWarehouse();
const gridPoints: number[] = [];
for(let x=-14;x<=14;x++) gridPoints.push(x,.041,-8.5,x,.041,8.5);
for(let z=-8;z<=8;z++) gridPoints.push(-14.5,.041,z,14.5,.041,z);
const grid = new Float32Array(gridPoints);
const robotRoute = new CatmullRomCurve3(route.map(([x,,z])=>new Vector3(x,.18,z)),false,'centripetal',0.1);

function Blocks({ color, blocks }: {color:string; blocks:Block[]}) {
  const mesh = useRef<InstancedMesh>(null);
  useLayoutEffect(()=>{
    if(!mesh.current) return;
    const transform = new Matrix4();
    blocks.forEach(({at,size}, index)=>{
      transform.makeScale(...size).setPosition(...at);
      mesh.current?.setMatrixAt(index, transform);
    });
    mesh.current.instanceMatrix.needsUpdate = true;
    mesh.current.computeBoundingSphere();
  },[blocks]);
  return <instancedMesh ref={mesh} args={[undefined,undefined,blocks.length]}>
    <boxGeometry />
    <meshStandardMaterial color={color} roughness={.76} metalness={.14} />
  </instancedMesh>;
}

function Cart({ cartRef, color, at }: { cartRef: RefObject<Group|null>; color:string; at:Point }) {
  return <group ref={cartRef} position={at}>
    <mesh position={[0,-.085,0]} rotation={[-Math.PI/2,0,0]}><circleGeometry args={[.7,20]} /><meshBasicMaterial color="#071222" transparent opacity={.58} depthWrite={false} /></mesh>
    <mesh position={[0,.18,0]}><boxGeometry args={[.92,.34,.76]} /><meshStandardMaterial color={color} emissive={color} emissiveIntensity={.16} /></mesh>
    <mesh position={[0,.37,0]}><boxGeometry args={[.74,.10,.59]} /><meshStandardMaterial color="#172547" /></mesh>
    <mesh position={[0,.54,0]}><boxGeometry args={[.48,.25,.43]} /><meshStandardMaterial color="#eab27c" /></mesh>
    <mesh position={[.473,.205,0]}><boxGeometry args={[.025,.07,.55]} /><meshBasicMaterial color="#edfbff" /></mesh>
  </group>;
}

function Warehouse({ progress, onDraw, reducedMotion }: {
  progress:RefObject<number>; onDraw:(invalidate:(()=>void)|null)=>void; reducedMotion:boolean;
}) {
  const invalidate=useThree(state=>state.invalidate);
  const cartA=useRef<Group>(null), cartB=useRef<Group>(null), cartC=useRef<Group>(null);
  const scan=useRef<Group>(null), dispatch=useRef<Group>(null);
  const beacon=useRef<Group>(null), beaconMaterial=useRef<MeshStandardMaterial>(null);
  const motionState = useRef({ smooth:0, previous:-1, camera:new Vector3(), focus:new Vector3(), waypoint:new Vector3(), direction:new Vector3() });
  useLayoutEffect(()=>{
    onDraw(invalidate);
    invalidate();
    return ()=>onDraw(null);
  },[onDraw,invalidate,reducedMotion]);

  useFrame(({camera, size},delta)=>{
    const motion=motionState.current;
    const aim=progress.current;
    motion.smooth=reducedMotion?aim:MathUtils.damp(motion.smooth,aim,8,Math.min(delta,.08));
    const t=Math.min(motion.smooth/5,1);
    cameraPath.getPoint(t,motion.camera);
    targetPath.getPoint(t,motion.focus);
    const ratio=size.width/Math.max(1,size.height);
    const overviewSpacing=1+.21*Math.max(0,1-motion.smooth);
    const narrowSpacing=Math.max(1,1.38/Math.max(ratio,1));
    motion.camera.sub(motion.focus).multiplyScalar(overviewSpacing*narrowSpacing).add(motion.focus);
    camera.position.copy(motion.camera);
    camera.lookAt(motion.focus);
    const drive=(cart:Group|null,position:number)=>{
      if(!cart) return;
      robotRoute.getPoint(position,motion.waypoint);
      robotRoute.getTangent(position,motion.direction);
      cart.position.copy(motion.waypoint);
      cart.rotation.y=-Math.atan2(motion.direction.z,motion.direction.x);
    };
    drive(cartA.current,MathUtils.clamp(t*.82+.07,.01,.96));
    drive(cartB.current,MathUtils.clamp(t*.52+.24,.01,.92));
    drive(cartC.current,MathUtils.clamp(t*.31+.59,.01,.99));
    if(scan.current) scan.current.position.z=5.6+Math.sin(t*11)*.49;
    if(dispatch.current) dispatch.current.position.z=5.3-2.2*t;
    const phase=Math.min(4,Math.max(-1,Math.round(motion.smooth)-1));
    if(beacon.current) {
      beacon.current.visible=phase>=0;
      if(phase>=0) beacon.current.position.set(...markers[phase]);
    }
    if(beaconMaterial.current && phase>=0 && phase!==motion.previous) {
      beaconMaterial.current.color.set(phases[phase]);
      beaconMaterial.current.emissive.set(phases[phase]);
    }
    motion.previous=phase;
    if(!reducedMotion && Math.abs(aim-motion.smooth)>.002) invalidate();
  });
  return <>
    <ambientLight intensity={1.25} />
    <hemisphereLight args={['#c4deff','#293151',1.55]} />
    <directionalLight position={[2,19,8]} intensity={2.45} color="#ebf4ff" />
    <directionalLight position={[-12,5,-10]} intensity={1.8} color="#3977ed" />
    <directionalLight position={[11,4,8]} intensity={.8} color="#a394f0" />
    {Object.entries(warehouse).map(([color,blocks])=><Blocks key={color} color={color} blocks={blocks} />)}
    <lineSegments>
      <bufferGeometry><bufferAttribute attach="attributes-position" args={[grid,3]} /></bufferGeometry>
      <lineBasicMaterial color="#456386" opacity={.26} transparent />
    </lineSegments>
    <Line points={route} color="#4dbefe" lineWidth={1.4} transparent opacity={.66} />
    <Line points={[[14,.068,8.65],[-14,.068,8.65],[-14,.068,-8.6],[14,.068,-8.6],[14,.068,8.65]]} color="#63a9ff" transparent opacity={.64} lineWidth={1.15} />
    <Cart cartRef={cartA} color="#ffc078" at={[-12,.18,5.9]} />
    <Cart cartRef={cartB} color="#7adef5" at={[-7,.18,1]} />
    <Cart cartRef={cartC} color="#88f6ce" at={[8,.18,-.9]} />
    <group ref={scan} position={[-10.6,0,5.6]}>
      <mesh position={[0,.83,0]}><planeGeometry args={[1.66,1.54]} /><meshBasicMaterial color="#81dafa" transparent opacity={.18} side={2} depthWrite={false} /></mesh>
    </group>
    <group ref={dispatch} position={[12.35,0,5.3]}>
      <mesh position={[0,.57,0]}><boxGeometry args={[.65,.32,.52]} /><meshStandardMaterial color="#efba7d" /></mesh>
    </group>
    <group ref={beacon} visible={false}>
      <mesh rotation={[-Math.PI/2,0,0]}>
        <ringGeometry args={[1.24,1.36,42]} /><meshStandardMaterial ref={beaconMaterial} emissiveIntensity={1.1} toneMapped={false} />
      </mesh>
      <mesh position={[0,.24,0]}>
        <octahedronGeometry args={[.24]} /><meshBasicMaterial color="#eefbff" />
      </mesh>
    </group>
  </>;
}

export default function WarehouseTourScene({progress,onDraw,reducedMotion,onReady}: {
  progress:RefObject<number>; onDraw:(invalidate:(()=>void)|null)=>void; reducedMotion:boolean; onReady:()=>void;
}) {
  return <Canvas dpr={[1,1.55]} frameloop="demand" camera={{position:views[0],fov:37,near:.1,far:180}}
    gl={{alpha:true,antialias:true,powerPreference:'low-power'}} onCreated={onReady}>
    <Warehouse progress={progress} onDraw={onDraw} reducedMotion={reducedMotion} />
  </Canvas>;
}
