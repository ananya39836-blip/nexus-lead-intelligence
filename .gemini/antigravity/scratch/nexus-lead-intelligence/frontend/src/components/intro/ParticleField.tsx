import React, { useMemo, useRef } from "react";
import { useFrame } from "@react-three/fiber";
import * as THREE from "three";

interface ParticleFieldProps {
  elapsedRef: React.MutableRefObject<number>;
  count?: number;
}

export const ParticleField: React.FC<ParticleFieldProps> = ({ elapsedRef, count = 2200 }) => {
  const pointsRef = useRef<THREE.Points>(null);

  const { basePositions, targetPositions, colors } = useMemo(() => {
    const base = new Float32Array(count * 3);
    const target = new Float32Array(count * 3);
    const cols = new Float32Array(count * 3);
    const c1 = new THREE.Color("#38bdf8");
    const c2 = new THREE.Color("#3b82f6");
    const c3 = new THREE.Color("#22d3ee");

    for (let i = 0; i < count; i++) {
      // Far scattered positions
      const rFar = 8 + Math.random() * 14;
      const theta = Math.random() * Math.PI * 2;
      const phi = Math.acos(2 * Math.random() - 1);
      base[i * 3] = rFar * Math.sin(phi) * Math.cos(theta);
      base[i * 3 + 1] = rFar * Math.sin(phi) * Math.sin(theta);
      base[i * 3 + 2] = rFar * Math.cos(phi);

      // Converged shell around core
      const rNear = 2.0 + Math.random() * 3.8;
      target[i * 3] = rNear * Math.sin(phi) * Math.cos(theta);
      target[i * 3 + 1] = rNear * Math.sin(phi) * Math.sin(theta);
      target[i * 3 + 2] = rNear * Math.cos(phi);

      const pick = i % 3 === 0 ? c1 : i % 3 === 1 ? c2 : c3;
      cols[i * 3] = pick.r;
      cols[i * 3 + 1] = pick.g;
      cols[i * 3 + 2] = pick.b;
    }
    return { basePositions: base, targetPositions: target, colors: cols };
  }, [count]);

  const positions = useMemo(() => new Float32Array(basePositions), [basePositions]);

  useFrame((_, delta) => {
    if (!pointsRef.current) return;
    const t = elapsedRef.current;
    const geom = pointsRef.current.geometry;
    const posAttr = geom.getAttribute("position") as THREE.BufferAttribute;
    const arr = posAttr.array as Float32Array;

    // Scene 1 (0-3s): converge; Scene 5 (12-15s): disperse outward
    const converge = THREE.MathUtils.clamp(t / 3.0, 0, 1);
    const disperse = t > 12.0 ? THREE.MathUtils.clamp((t - 12.0) / 2.5, 0, 1) : 0;

    for (let i = 0; i < count * 3; i++) {
      const convergedVal = THREE.MathUtils.lerp(basePositions[i], targetPositions[i], converge);
      arr[i] = THREE.MathUtils.lerp(convergedVal, basePositions[i] * 1.8, disperse);
    }
    posAttr.needsUpdate = true;

    pointsRef.current.rotation.y += delta * 0.06;
    pointsRef.current.rotation.x += delta * 0.02;

    const mat = pointsRef.current.material as THREE.PointsMaterial;
    const fadeIn = THREE.MathUtils.clamp(t / 1.5, 0, 1);
    const fadeOut = t > 12.5 ? 1 - THREE.MathUtils.clamp((t - 12.5) / 2.2, 0, 1) : 1;
    mat.opacity = 0.85 * fadeIn * fadeOut;
  });

  return (
    <points ref={pointsRef}>
      <bufferGeometry>
        <bufferAttribute attach="attributes-position" count={count} array={positions} itemSize={3} />
        <bufferAttribute attach="attributes-color" count={count} array={colors} itemSize={3} />
      </bufferGeometry>
      <pointsMaterial
        size={0.045}
        vertexColors
        transparent
        opacity={0}
        depthWrite={false}
        blending={THREE.AdditiveBlending}
      />
    </points>
  );
};
