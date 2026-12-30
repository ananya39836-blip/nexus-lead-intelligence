import React, { useEffect, useMemo, useRef, useState } from "react";
import { Canvas, useFrame, useThree } from "@react-three/fiber";
import * as THREE from "three";
import { SkipForward } from "lucide-react";
import { ParticleField } from "./ParticleField";
import { IntelligenceCore3D } from "./IntelligenceCore3D";
import { NeuralNetwork3D } from "./NeuralNetwork3D";
import { HolographicRings } from "./HolographicRings";
import { NexusLogoReveal } from "./NexusLogoReveal";
import { IntroTransition } from "./IntroTransition";

interface NexusIntroProps {
  onComplete: () => void;
}

const TOTAL_DURATION = 15.0;

const CameraRig: React.FC<{ elapsedRef: React.MutableRefObject<number> }> = ({ elapsedRef }) => {
  const { camera } = useThree();
  useFrame(() => {
    const t = elapsedRef.current;
    // Scene 2 (3-6s): move closer; Scene 4 (9-12s): focus toward center wordmark
    let targetZ = 10.2;
    if (t >= 3.0 && t < 9.0) {
      targetZ = THREE.MathUtils.lerp(10.2, 6.6, THREE.MathUtils.clamp((t - 3.0) / 4.0, 0, 1));
    } else if (t >= 9.0) {
      targetZ = THREE.MathUtils.lerp(6.6, 5.4, THREE.MathUtils.clamp((t - 9.0) / 3.0, 0, 1));
    }
    camera.position.z = THREE.MathUtils.lerp(camera.position.z, targetZ, 0.05);
    camera.lookAt(0, 0, 0);
  });
  return null;
};

function hasWebGL(): boolean {
  try {
    const canvas = document.createElement("canvas");
    return !!(window.WebGLRenderingContext && (canvas.getContext("webgl") || canvas.getContext("experimental-webgl")));
  } catch {
    return false;
  }
}

export const NexusIntro: React.FC<NexusIntroProps> = ({ onComplete }) => {
  const [elapsed, setElapsed] = useState(0);
  const elapsedRef = useRef(0);
  const webglSupported = useMemo(() => hasWebGL(), []);
  const reducedMotion = useMemo(
    () => typeof window !== "undefined" && window.matchMedia?.("(prefers-reduced-motion: reduce)").matches,
    []
  );

  useEffect(() => {
    if (reducedMotion) {
      const timer = setTimeout(onComplete, 2500);
      return () => clearTimeout(timer);
    }

    const start = performance.now();
    let rafId = 0;

    const tick = (now: number) => {
      const sec = (now - start) / 1000;
      elapsedRef.current = sec;
      setElapsed(sec);
      if (sec >= TOTAL_DURATION) {
        onComplete();
        return;
      }
      rafId = requestAnimationFrame(tick);
    };

    rafId = requestAnimationFrame(tick);
    return () => cancelAnimationFrame(rafId);
  }, [onComplete, reducedMotion]);

  const sceneLabel =
    elapsed < 3
      ? "01 • Emergence"
      : elapsed < 6
      ? "02 • Intelligence Activation"
      : elapsed < 9
      ? "03 • NEXUS Activation"
      : elapsed < 12
      ? "04 • Brand Reveal"
      : "05 • Entering Control Center";

  return (
    <div className="fixed inset-0 z-50 overflow-hidden bg-[#04070f]">
      {/* Subtle radial volumetric backdrop */}
      <div className="pointer-events-none absolute inset-0 bg-[radial-gradient(circle_at_50%_45%,rgba(14,165,233,0.14)_0%,rgba(4,7,15,0.98)_65%)]" />

      {reducedMotion || !webglSupported ? (
        /* Lightweight fallback for reduced-motion or non-WebGL devices */
        <div className="flex h-full flex-col items-center justify-center px-6 text-center">
          <div className="mb-3 text-xs font-bold uppercase tracking-[0.35em] text-cyan-400">
            AUTONOMOUS ENTERPRISE INTELLIGENCE
          </div>
          <h1 className="text-5xl font-extrabold tracking-[0.28em] text-white">NEXUS</h1>
          <p className="mt-2 text-xs tracking-[0.4em] text-sky-300">LEAD INTELLIGENCE</p>
          <p className="mt-6 text-sm text-slate-300">
            "From Data to Decisions. From Intelligence to Action."
          </p>
        </div>
      ) : (
        <Canvas
          dpr={[1, 1.75]}
          camera={{ position: [0, 0, 10.2], fov: 48 }}
          gl={{ antialias: true, powerPreference: "high-performance" }}
        >
          <color attach="background" args={["#04070f"]} />
          <ambientLight intensity={0.35} />
          <pointLight position={[5, 5, 5]} intensity={1.8} color="#38bdf8" />
          <pointLight position={[-5, -4, 3]} intensity={1.1} color="#2563eb" />
          <spotLight position={[0, 6, 4]} angle={0.5} penumbra={0.8} intensity={1.4} color="#22d3ee" />

          <CameraRig elapsedRef={elapsedRef} />
          <ParticleField elapsedRef={elapsedRef} count={2200} />
          <IntelligenceCore3D elapsedRef={elapsedRef} />
          <NeuralNetwork3D elapsedRef={elapsedRef} />
          <HolographicRings elapsedRef={elapsedRef} />
        </Canvas>
      )}

      <NexusLogoReveal elapsed={elapsed} />
      <IntroTransition active={elapsed >= 12.8} />

      {/* Top-right Skip Intro button */}
      <div className="absolute right-5 top-5 z-20 flex items-center gap-3">
        <span className="hidden rounded-full border border-[#1e2d4a] bg-[#0a101e]/80 px-3 py-1 text-[11px] text-slate-400 backdrop-blur sm:inline-block">
          {sceneLabel}
        </span>
        <button
          onClick={onComplete}
          className="inline-flex items-center gap-1.5 rounded-full border border-sky-500/40 bg-[#0d1424]/85 px-4 py-1.5 text-xs font-semibold text-sky-300 backdrop-blur transition hover:border-cyan-400 hover:bg-sky-500/20 hover:text-white"
        >
          <span>Skip Intro</span>
          <SkipForward className="h-3.5 w-3.5" />
        </button>
      </div>

      {/* Bottom progress bar */}
      <div className="absolute bottom-6 left-1/2 z-20 w-64 -translate-x-1/2 sm:w-80">
        <div className="h-1 w-full overflow-hidden rounded-full bg-slate-800/80">
          <div
            className="h-full bg-gradient-to-r from-sky-500 to-cyan-300 transition-all duration-100"
            style={{ width: `${Math.min(100, (elapsed / TOTAL_DURATION) * 100)}%` }}
          />
        </div>
      </div>
    </div>
  );
};
