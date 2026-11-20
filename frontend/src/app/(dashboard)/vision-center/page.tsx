'use client';

import { useState, useEffect, useRef } from 'react';
import { 
  Camera, Play, Square, Scan, BrainCircuit, Activity, 
  CheckCircle2, XCircle, BarChart3, Database, AlertTriangle, Eye, Video,
  Image as ImageIcon, CheckCircle, HelpCircle, Settings,
  ScanLine, Clock, Tag, Package, Box
} from 'lucide-react';
import { api } from '@/lib/api';

const Card = ({ children, className = '' }: any) => (
  <div className={`bg-[var(--bg-card)] border border-[var(--border-app)] rounded-xl overflow-hidden shadow-xs ${className}`}>{children}</div>
);
const CardHeader = ({ children, className = '' }: any) => (
  <div className={`p-4 flex flex-col space-y-1 border-b border-[var(--border-subtle)] bg-[var(--bg-table-header)] ${className}`}>{children}</div>
);
const CardTitle = ({ children, className = '' }: any) => (
  <h3 className={`text-xs font-bold text-[var(--text-primary)] uppercase tracking-wider flex items-center gap-1.5 ${className}`}>{children}</h3>
);
const CardContent = ({ children, className = '' }: any) => <div className={`p-4 ${className}`}>{children}</div>;
const Button = ({ children, className = '', onClick, disabled = false, variant = 'default' }: any) => (
  <button 
    onClick={onClick} 
    disabled={disabled}
    className={`inline-flex items-center justify-center rounded-lg text-xs font-bold transition-all h-9 px-4 py-2 cursor-pointer gap-1.5 disabled:opacity-50 disabled:cursor-not-allowed ${
      variant === 'destructive' ? 'bg-[var(--state-error-bg)] text-[var(--state-error)] border border-[var(--state-error-border)] hover:opacity-90' : 
      variant === 'outline' ? 'bg-[var(--bg-card)] border border-[var(--border-app)] hover:bg-[var(--bg-hover)] text-[var(--text-primary)]' :
      'bg-[var(--btn-primary)] hover:bg-[var(--btn-primary-hover)] text-white shadow-xs'
    } ${className}`}
  >
    {children}
  </button>
);
const Badge = ({ children, className = '', variant = 'default' }: any) => (
  <div className={`inline-flex items-center rounded border px-1.5 py-0.5 text-[10px] font-bold tracking-wider uppercase ${
    variant === 'outline' ? 'border-[var(--border-app)] text-[var(--text-secondary)] bg-[var(--bg-surface-elevated)]' : 
    variant === 'success' ? 'border-[var(--state-success-border)] bg-[var(--state-success-bg)] text-[var(--state-success)]' :
    variant === 'destructive' ? 'border-[var(--state-error-border)] bg-[var(--state-error-bg)] text-[var(--state-error)]' :
    variant === 'warning' ? 'border-[var(--state-warning-border)] bg-[var(--state-warning-bg)] text-[var(--state-warning)]' :
    'border-[var(--primary-purple-subtle)] bg-[var(--primary-purple-subtle)] text-[var(--primary-purple)]'
  } ${className}`}>
    {children}
  </div>
);

export default function VisionCenterPage() {
  const [status, setStatus] = useState<any>(null);
  const [statistics, setStatistics] = useState<any>(null);
  const [detections, setDetections] = useState<any[]>([]);
  const [audits, setAudits] = useState<any[]>([]);
  const [isCameraActive, setIsCameraActive] = useState(false);
  const [loading, setLoading] = useState(true);
  
  // Debug Overlay State
  const [latestCaptureUrl, setLatestCaptureUrl] = useState<string | null>(null);
  const [totalObjects, setTotalObjects] = useState<number>(0);
  const [captureSuccess, setCaptureSuccess] = useState<boolean>(false);
  const [yoloRunning, setYoloRunning] = useState<boolean>(false);
  const [showToast, setShowToast] = useState<boolean>(false);

  const [isLiveMode, setIsLiveMode] = useState(false);
  const [latestScanDetections, setLatestScanDetections] = useState<any[]>([]);

  const videoRef = useRef<HTMLVideoElement>(null);
  const streamRef = useRef<MediaStream | null>(null);
  const canvasRef = useRef<HTMLCanvasElement>(null);
  const overlayCanvasRef = useRef<HTMLCanvasElement>(null);

  // Live Detection Loop
  useEffect(() => {
    let timeoutId: NodeJS.Timeout;
    if (isLiveMode && isCameraActive && !yoloRunning) {
      // 1 FPS for live feed to avoid crushing backend with OCR
      timeoutId = setTimeout(() => {
        handleCapture();
      }, 1000);
    }
    return () => clearTimeout(timeoutId);
  }, [isLiveMode, isCameraActive, yoloRunning]);

  const fetchData = async () => {
    try {
      const [statData, detData, auditData, statusData] = await Promise.all([
        api.vision.getStatistics(),
        api.vision.getDetections(),
        api.vision.getAudits(),
        api.vision.getStatus()
      ]);
      setStatistics(statData);
      setDetections(detData);
      setAudits(auditData);
      setStatus(statusData);
    } catch (error) {
      console.warn("Error fetching vision data", error);
    } finally {
      setLoading(false);
    }
  };

  useEffect(() => {
    fetchData();
    const interval = setInterval(fetchData, 5000);
    return () => {
      clearInterval(interval);
      stopRealCamera();
    };
  }, []);

  const startRealCamera = async () => {
    try {
      const stream = await navigator.mediaDevices.getUserMedia({ 
        video: { width: { ideal: 1280 }, height: { ideal: 720 }, facingMode: 'environment' } 
      });
      streamRef.current = stream;
      if (videoRef.current) {
        videoRef.current.srcObject = stream;
        await videoRef.current.play();
      }
      setIsCameraActive(true);
    } catch (error) {
      console.warn("Error accessing camera:", error);
      alert("Could not access the camera. Check permissions.");
    }
  };

  const stopRealCamera = () => {
    if (streamRef.current) {
      streamRef.current.getTracks().forEach(track => track.stop());
      streamRef.current = null;
    }
    if (videoRef.current) {
      videoRef.current.srcObject = null;
    }
    setIsCameraActive(false);
    setIsLiveMode(false);
  };

  const toggleCamera = () => {
    if (isCameraActive) {
      stopRealCamera();
    } else {
      startRealCamera();
    }
  };

  const drawOverlay = (detections: any[]) => {
    const video = videoRef.current;
    const canvas = overlayCanvasRef.current;
    if (!video || !canvas) return;

    canvas.width = video.videoWidth || video.clientWidth;
    canvas.height = video.videoHeight || video.clientHeight;
    
    const ctx = canvas.getContext('2d');
    if (!ctx) return;
    
    ctx.clearRect(0, 0, canvas.width, canvas.height);
    
    detections.forEach(det => {
      if (!det.bbox || det.bbox.length !== 4) return;
      const [x1, y1, x2, y2] = det.bbox;
      
      const isMatch = det.status === 'MATCH';
      const color = isMatch ? '#10b981' : '#f59e0b'; // Emerald for match, Amber for mismatch
      
      ctx.strokeStyle = color;
      ctx.lineWidth = 3;
      ctx.strokeRect(x1, y1, x2 - x1, y2 - y1);
      
      // Label Background
      ctx.fillStyle = color;
      const label = `${det.product_name.toUpperCase()} ${(det.confidence * 100).toFixed(0)}%`;
      ctx.fillRect(x1, y1 - 25, ctx.measureText(label).width + 20, 25);
      
      // Label Text
      ctx.fillStyle = '#000000';
      ctx.font = 'bold 12px Inter';
      ctx.fillText(label, x1 + 5, y1 - 8);
    });
  };

  const handleCapture = async () => {
    try {
      if (!videoRef.current || !canvasRef.current) return;
      
      const video = videoRef.current;
      const canvas = canvasRef.current;
      
      canvas.width = video.videoWidth;
      canvas.height = video.videoHeight;
      const ctx = canvas.getContext('2d');
      ctx?.drawImage(video, 0, 0, canvas.width, canvas.height);
      
      const imageData = canvas.toDataURL('image/jpeg', 0.8);
      
      setLatestCaptureUrl(imageData);
      setCaptureSuccess(false); 
      setTotalObjects(0);
      setYoloRunning(true);
      
      const res = await api.vision.capture({ image_data: imageData });
      
      if (res) {
        setTotalObjects(res.total_objects || 0);
        setLatestScanDetections(res.detections || []);
        
        if (res.detections) {
            drawOverlay(res.detections);
        }

        if (res.image_path) {
          const apiBaseUrl = typeof window !== 'undefined' ? `http://${window.location.hostname}:8000/api` : 'http://127.0.0.1:8000/api';
          setLatestCaptureUrl(`${apiBaseUrl}/vision/captures/${res.image_path}`);
        }
        
        setCaptureSuccess(true);
        if (!isLiveMode) {
          setShowToast(true);
          setTimeout(() => setShowToast(false), 3000);
        }
        fetchData();
      }
    } catch (error) {
      console.warn("Error during scan", error);
      setCaptureSuccess(false);
    } finally {
      setYoloRunning(false);
    }
  };

  const runFullAudit = async () => {
    if (!isCameraActive) {
      await startRealCamera();
      setTimeout(handleCapture, 2000); // Give camera time to start
    } else {
      handleCapture();
    }
  };

  if (loading && !statistics) return <div className="p-8 text-center text-[var(--text-muted)] text-xs font-medium">Initializing Vision Intelligence...</div>;

  // Aggregate current frame data
  const uniqueProducts = new Set(latestScanDetections.map(d => d.product_name)).size;
  const currentBarcode = latestScanDetections.find(d => d.barcode)?.barcode;
  const mismatches = latestScanDetections.filter(d => d.status !== 'MATCH');

  return (
    <div className="space-y-6 pb-12 relative animate-in fade-in duration-500">
      <canvas ref={canvasRef} className="hidden" />

      {showToast && (
        <div className="fixed top-4 right-4 z-50 bg-[var(--btn-success)] text-white px-4 py-3 rounded-lg shadow-lg flex items-center gap-3 animate-in slide-in-from-top-2">
          <CheckCircle2 size={18} />
          <span className="text-xs font-bold uppercase tracking-wider">Audit Generated Successfully</span>
        </div>
      )}

      {/* Header Panel */}
      <div className="flex flex-col md:flex-row justify-between items-start md:items-center gap-4 bg-[var(--bg-card)] p-5 rounded-xl border border-[var(--border-app)] shadow-xs">
        <div>
          <h2 className="text-xl font-bold text-[var(--text-primary)] tracking-tight flex items-center gap-2">
            <ScanLine size={22} className="text-[var(--primary-purple)]" />
            Vision Intelligence
          </h2>
          <div className="text-xs text-[var(--text-secondary)] mt-1 flex items-center gap-2">
            Multi-Agent Real-Time Analysis System
            {status?.status === 'ready' && <Badge variant="success">READY</Badge>}
          </div>
        </div>
        <div className="flex flex-wrap gap-2">
          <Button variant={isCameraActive ? "destructive" : "default"} onClick={toggleCamera}>
            <Camera size={14} />
            {isCameraActive ? 'TURN OFF SENSOR' : 'ACTIVATE SENSOR'}
          </Button>
          <Button variant={isLiveMode ? "destructive" : "outline"} onClick={() => setIsLiveMode(!isLiveMode)} disabled={!isCameraActive}>
            <Activity size={14} className={isLiveMode ? 'animate-pulse text-[var(--state-error)]' : ''} />
            {isLiveMode ? 'STOP LIVE FEED' : 'LIVE TRACKING'}
          </Button>
          <Button onClick={runFullAudit} disabled={yoloRunning}>
            <BrainCircuit size={14} className={yoloRunning ? 'animate-spin' : ''} />
            RUN FULL AUDIT
          </Button>
        </div>
      </div>

      <div className="grid grid-cols-1 lg:grid-cols-3 gap-6">
        {/* Left Column: Camera Feed */}
        <div className="lg:col-span-2 space-y-6">
          <Card className="shadow-xs">
            <CardHeader className="flex flex-row items-center justify-between">
              <CardTitle><Video size={14} className="text-[var(--primary-purple)]" /> LIVE CAMERA FEED</CardTitle>
              {isLiveMode && <Badge variant="destructive" className="animate-pulse">â— LIVE</Badge>}
            </CardHeader>
            <CardContent className="p-0 relative bg-slate-950 aspect-video flex items-center justify-center overflow-hidden group">
              {!isCameraActive && (
                <div className="absolute inset-0 flex flex-col items-center justify-center text-slate-300 bg-slate-900/70 backdrop-blur-sm z-10">
                  <Camera size={48} className="mb-4 opacity-60" />
                  <p className="text-xs uppercase tracking-widest font-bold">SENSOR OFFLINE</p>
                </div>
              )}
              
              <video 
                ref={videoRef} 
                autoPlay 
                playsInline 
                muted 
                className={`w-full h-full object-cover transition-opacity duration-300 ${!isCameraActive ? 'opacity-0' : 'opacity-100'}`}
              />
              
              <canvas 
                ref={overlayCanvasRef}
                className="absolute inset-0 w-full h-full object-cover z-20 pointer-events-none"
              />

              {yoloRunning && (
                <div className="absolute top-4 right-4 z-30">
                  <Badge variant="warning" className="animate-pulse backdrop-blur-md">
                    PROCESSING...
                  </Badge>
                </div>
              )}
              
              {isCameraActive && !isLiveMode && (
                <div className="absolute bottom-4 left-0 right-0 flex justify-center z-30 opacity-0 group-hover:opacity-100 transition-opacity">
                   <Button onClick={handleCapture} disabled={yoloRunning} className="shadow-lg">
                     <Scan size={14} />
                     MANUAL CAPTURE
                   </Button>
                </div>
              )}
            </CardContent>
          </Card>

          {/* Real-time Mismatch Board */}
          {mismatches.length > 0 && (
            <div className="bg-[var(--state-error-bg)] border border-[var(--state-error-border)] rounded-xl p-5">
              <h3 className="text-xs font-bold text-[var(--state-error)] uppercase tracking-wider flex items-center gap-2 mb-4">
                <AlertTriangle size={14} /> ACTIVE INVENTORY MISMATCHES
              </h3>
              <div className="grid grid-cols-1 md:grid-cols-2 gap-4">
                {mismatches.map((m, idx) => (
                  <div key={idx} className="bg-[var(--bg-card)] border border-[var(--state-error-border)] rounded-lg p-3">
                    <div className="flex justify-between items-center mb-2">
                      <span className="text-sm font-bold text-[var(--text-primary)] uppercase">{m.product_name}</span>
                      <Badge variant="destructive">{m.status}</Badge>
                    </div>
                    <div className="flex justify-between text-xs text-[var(--text-secondary)]">
                      <span>Detected: <strong className="text-[var(--text-primary)]">{m.count || m.detected_count || 1}</strong></span>
                      <span>System: <strong className="text-[var(--text-primary)]">{m.current_stock || 0}</strong></span>
                    </div>
                  </div>
                ))}
              </div>
            </div>
          )}
        </div>

        {/* Right Column: Intelligence Metrics */}
        <div className="space-y-6">
          <div className="grid grid-cols-2 gap-4">
            <Card>
              <CardContent className="flex flex-col items-center justify-center p-6 text-center">
                <Box size={24} className="text-[var(--state-info)] mb-2" />
                <span className="text-3xl font-black text-[var(--text-primary)]">{totalObjects}</span>
                <span className="text-[10px] text-[var(--text-secondary)] font-bold uppercase tracking-widest mt-1">TOTAL OBJECTS</span>
              </CardContent>
            </Card>
            <Card>
              <CardContent className="flex flex-col items-center justify-center p-6 text-center">
                <Package size={24} className="text-[var(--state-success)] mb-2" />
                <span className="text-3xl font-black text-[var(--text-primary)]">{uniqueProducts}</span>
                <span className="text-[10px] text-[var(--text-secondary)] font-bold uppercase tracking-widest mt-1">UNIQUE PRODUCTS</span>
              </CardContent>
            </Card>
          </div>

          <Card>
            <CardHeader>
              <CardTitle><Tag size={14} className="text-[var(--primary-purple)]" /> BARCODE INTELLIGENCE</CardTitle>
            </CardHeader>
            <CardContent>
              {currentBarcode ? (
                <div className="bg-[var(--primary-purple-subtle)] border border-[var(--border-app)] rounded-lg p-4 flex items-center gap-3">
                  <ScanLine size={24} className="text-[var(--primary-purple)]" />
                  <div>
                    <div className="text-[10px] text-[var(--text-secondary)] font-bold uppercase tracking-wider mb-0.5">Scanned Barcode</div>
                    <div className="text-sm font-mono text-[var(--text-primary)] font-bold tracking-widest">{currentBarcode}</div>
                  </div>
                </div>
              ) : (
                <div className="text-xs text-[var(--text-muted)] text-center py-4">No barcode detected in current frame.</div>
              )}
            </CardContent>
          </Card>

          <Card>
            <CardHeader>
              <CardTitle><Scan size={14} className="text-[var(--primary-purple)]" /> OCR INTELLIGENCE</CardTitle>
            </CardHeader>
            <CardContent className="space-y-3">
              {latestScanDetections.length > 0 ? (
                latestScanDetections.slice(0, 1).map((d, idx) => (
                  <div key={idx} className="space-y-3">
                    <div className="flex justify-between items-center bg-[var(--bg-surface-elevated)] p-2.5 rounded border border-[var(--border-app)]">
                      <span className="text-xs text-[var(--text-secondary)] uppercase font-bold">BATCH NO</span>
                      <span className="text-xs text-[var(--text-primary)] font-mono font-bold">{d.batch || d.batch_number || 'UNKNOWN'}</span>
                    </div>
                    <div className="flex justify-between items-center bg-[var(--bg-surface-elevated)] p-2.5 rounded border border-[var(--border-app)]">
                      <span className="text-xs text-[var(--text-secondary)] uppercase font-bold">EXPIRY DATE</span>
                      <span className="text-xs text-[var(--state-success)] font-mono font-bold">{d.expiry || d.expiry_date || 'UNKNOWN'}</span>
                    </div>
                    <div className="flex justify-between items-center bg-[var(--bg-surface-elevated)] p-2.5 rounded border border-[var(--border-app)]">
                      <span className="text-xs text-[var(--text-secondary)] uppercase font-bold">MFG DATE</span>
                      <span className="text-xs text-[var(--text-primary)] font-mono font-bold">{d.mfg_date || 'UNKNOWN'}</span>
                    </div>
                    <div className="flex justify-between items-center bg-[var(--bg-surface-elevated)] p-2.5 rounded border border-[var(--border-app)]">
                      <span className="text-xs text-[var(--text-secondary)] uppercase font-bold">MRP</span>
                      <span className="text-xs text-[var(--state-info)] font-mono font-bold">{d.mrp || 'UNKNOWN'}</span>
                    </div>
                    <div className="flex justify-between items-center bg-[var(--bg-surface-elevated)] p-2.5 rounded border border-[var(--border-app)]">
                      <span className="text-xs text-[var(--text-secondary)] uppercase font-bold">WEIGHT</span>
                      <span className="text-xs text-[var(--text-primary)] font-mono font-bold">{d.weight || 'UNKNOWN'}</span>
                    </div>
                  </div>
                ))
              ) : (
                <div className="text-xs text-[var(--text-muted)] text-center py-4">Awaiting OCR scan...</div>
              )}
            </CardContent>
          </Card>
        </div>
      </div>

      {/* Audits Table */}
      <Card>
        <CardHeader>
          <CardTitle><Database size={14} className="text-[var(--state-success)]" /> INVENTORY VERIFICATION AUDITS</CardTitle>
        </CardHeader>
        <CardContent className="p-0">
          <div className="overflow-x-auto">
            <table className="w-full text-left border-collapse">
              <thead>
                <tr className="bg-[var(--bg-table-header)] border-b border-[var(--border-app)] text-[10px] uppercase tracking-widest text-[var(--text-secondary)]">
                  <th className="p-4 font-bold">Time</th>
                  <th className="p-4 font-bold">Product</th>
                  <th className="p-4 font-bold text-center">System Qty</th>
                  <th className="p-4 font-bold text-center">Vision Qty</th>
                  <th className="p-4 font-bold text-center">Diff</th>
                  <th className="p-4 font-bold text-right">Status</th>
                </tr>
              </thead>
              <tbody className="text-xs divide-y divide-[var(--border-subtle)]">
                {audits.length === 0 ? (
                  <tr>
                    <td colSpan={6} className="p-8 text-center text-[var(--text-muted)]">No vision audits recorded yet.</td>
                  </tr>
                ) : (
                  audits.slice(0, 5).map((audit) => (
                    <tr key={audit.id} className="hover:bg-[var(--bg-table-row-hover)] transition-colors">
                      <td className="p-4 text-[var(--text-secondary)]">{new Date(audit.created_at).toLocaleTimeString([], { hour: '2-digit', minute: '2-digit', second:'2-digit' })}</td>
                      <td className="p-4 font-bold text-[var(--text-primary)] uppercase">{audit.product_name}</td>
                      <td className="p-4 text-center font-mono text-[var(--text-secondary)]">{audit.database_quantity}</td>
                      <td className="p-4 text-center font-mono text-[var(--text-secondary)]">{audit.detected_quantity}</td>
                      <td className="p-4 text-center font-mono">
                        <span className={audit.difference === 0 ? 'text-[var(--text-muted)]' : audit.difference < 0 ? 'text-[var(--state-error)] font-bold' : 'text-[var(--state-success)] font-bold'}>
                          {audit.difference > 0 ? '+' : ''}{audit.difference}
                        </span>
                      </td>
                      <td className="p-4 text-right">
                        <Badge variant={audit.status === 'MATCH' ? 'success' : audit.status === 'LOW_DETECTION' ? 'warning' : 'destructive'}>
                          {audit.status}
                        </Badge>
                      </td>
                    </tr>
                  ))
                )}
              </tbody>
            </table>
          </div>
        </CardContent>
      </Card>
      
      {/* Historical Detections */}
      <Card>
        <CardHeader>
          <CardTitle><Clock size={14} className="text-[var(--text-secondary)]" /> RECENT DETECTIONS</CardTitle>
        </CardHeader>
        <CardContent className="p-0">
          <div className="overflow-x-auto">
            <table className="w-full text-left border-collapse">
              <thead>
                <tr className="bg-[var(--bg-table-header)] border-b border-[var(--border-app)] text-[10px] uppercase tracking-widest text-[var(--text-secondary)]">
                  <th className="p-4 font-bold">Time</th>
                  <th className="p-4 font-bold">Product</th>
                  <th className="p-4 font-bold">Confidence</th>
                  <th className="p-4 font-bold">Batch</th>
                  <th className="p-4 font-bold">Expiry</th>
                  <th className="p-4 font-bold text-right">Source</th>
                </tr>
              </thead>
              <tbody className="text-xs divide-y divide-[var(--border-subtle)]">
                {detections.slice(0, 10).map((det) => (
                  <tr key={det.id} className="hover:bg-[var(--bg-table-row-hover)] transition-colors">
                    <td className="p-4 text-[var(--text-secondary)]">{new Date(det.detected_at).toLocaleTimeString()}</td>
                    <td className="p-4 font-bold text-[var(--text-primary)] uppercase">{det.product_name}</td>
                    <td className="p-4">
                      <div className="flex items-center gap-2">
                        <div className="w-16 h-1.5 bg-[var(--border-app)] rounded-full overflow-hidden">
                          <div className="h-full bg-[var(--primary-purple)]" style={{ width: `${det.confidence * 100}%` }} />
                        </div>
                        <span className="text-[10px] font-mono text-[var(--text-secondary)]">{(det.confidence * 100).toFixed(0)}%</span>
                      </div>
                    </td>
                    <td className="p-4 font-mono text-[var(--text-secondary)]">{det.batch_number || '-'}</td>
                    <td className="p-4 font-mono text-[var(--text-secondary)]">{det.expiry_date || '-'}</td>
                    <td className="p-4 text-right text-[var(--text-muted)] uppercase text-[10px] tracking-wider">{det.source}</td>
                  </tr>
                ))}
              </tbody>
            </table>
          </div>
        </CardContent>
      </Card>
    </div>
  );
}
