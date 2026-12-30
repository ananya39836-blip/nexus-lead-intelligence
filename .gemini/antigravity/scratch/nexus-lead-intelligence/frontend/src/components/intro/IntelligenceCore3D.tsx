import React, { useRef } from "react";
import { useFrame } from "@react-three/fiber";
import * as THREE from "three";

interface IntelligenceCore3DProps {
  elapsedRef: React.MutableRefObject<number>;
}

export const IntelligenceCore3D: React.FC<IntelligenceCore3DProps> = ({ elapsedRef }) => {
  const groupRef = useRef<THREE.Group>(null);
  const outerMatRef = useRef<THREE.MeshStandardMaterial>(null);
  const wireMatRef = useRef<THREE.MeshBasicMaterial>(null);
  const innerMatRef = useRef<THREE.MeshStandardMaterial>(null);

  useFrame((_, delta) => {
    if (!groupRef.current) return;
    const t = elapsedRef.current;

    // Scene 2 (3-6s): materialize; Scene 3 (6-9s): pulse; Scene 5 (12-15s): expand
    const appear = THREE.MathUtils.clamp((t - 2.2) / 2.0, 0.001, 1);
    const pulse = t >= 6.0 && t <= 9.5 ? 1 + Math.sin((t - 6.0) * 5.0) * 0.06 : 1;
    const expand = t > 12.0 ? 1 + Math.pow((t - 12.0) / 2.5, 2) * 3.5 : 1;

    groupRef.current.scale.setScalar(appear * pulse * expand);
    groupRef.current.rotation.y += delta * 0.25;
    groupRef.current.rotation.z += delta * 0.08;

    const fadeOut = t > 12.5 ? 1 - THREE.MathUtils.clamp((t - 12.5) / 2.0, 0, 1) : 1;
    if (outerMatRef.current) {
      outerMatRef.current.opacity = 0.24 * appear * fadeOut;
      outerMatRef.current.emissiveIntensity = t >= 6.0 && t <= 9.0 ? 1.4 : 0.65;
    }
    if (wireMatRef.current) {
      wireMatRef.current.opacity = 0.55 * appear * fadeOut;
    }
    if (innerMatRef.current) {
      innerMatRef.current.opacity = 0.9 * appear * fadeOut;
    }
  });

  return (
    <group ref={groupRef}>
      {/* Metallic inner core */}
      <mesh>
        <icosahedronGeometry args={[1.05, 2]} />
        <meshStandardMaterial
          ref={innerMatRef}
          color="#0f172a"
          metalness={0.92}
          roughness={0.18}
          emissive="#0284c7"
          emissiveIntensity={0.6}
          transparent
          opacity={0}
        />
      </mesh>

      {/* Holographic wireframe lattice */}
      <mesh>
        <icosahedronGeometry args={[1.48, 2]} />
        <meshBasicMaterial
          ref={wireMatRef}
          color="#38bdf8"
          wireframe
          transparent
          opacity={0}
        />
      </mesh>

      {/* Translucent volumetric outer shell */}
      <mesh>
        <sphereGeometry args={[1.68, 48, 48]} />
        <meshStandardMaterial
          ref={outerMatRef}
          color="#38bdf8"
          emissive="#0ea5e9"
          emissiveIntensity={0.65}
          roughness={0.15}
          metalness={0.5}
          transparent
          opacity={0}
          depthWrite={false}
        />
      </mesh>
    </group>
  );
};
