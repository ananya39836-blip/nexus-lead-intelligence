import React, { useRef } from "react";
import { useFrame } from "@react-three/fiber";
import * as THREE from "three";

interface HolographicRingsProps {
  elapsedRef: React.MutableRefObject<number>;
}

export const HolographicRings: React.FC<HolographicRingsProps> = ({ elapsedRef }) => {
  const ring1Ref = useRef<THREE.Mesh>(null);
  const ring2Ref = useRef<THREE.Mesh>(null);
  const ring3Ref = useRef<THREE.Mesh>(null);

  useFrame((_, delta) => {
    const t = elapsedRef.current;
    const appear = THREE.MathUtils.clamp((t - 2.8) / 1.8, 0, 1);
    const fadeOut = t > 12.2 ? 1 - THREE.MathUtils.clamp((t - 12.2) / 2.0, 0, 1) : 1;
    const opacity = appear * fadeOut;

    if (ring1Ref.current) {
      ring1Ref.current.rotation.z += delta * 0.45;
      ring1Ref.current.rotation.x = Math.PI / 3;
      (ring1Ref.current.material as THREE.MeshBasicMaterial).opacity = 0.55 * opacity;
    }
    if (ring2Ref.current) {
      ring2Ref.current.rotation.z -= delta * 0.35;
      ring2Ref.current.rotation.y = Math.PI / 4;
      (ring2Ref.current.material as THREE.MeshBasicMaterial).opacity = 0.4 * opacity;
    }
    if (ring3Ref.current) {
      ring3Ref.current.rotation.x += delta * 0.28;
      ring3Ref.current.rotation.y -= delta * 0.22;
      (ring3Ref.current.material as THREE.MeshBasicMaterial).opacity = 0.35 * opacity;
    }
  });

  return (
    <group>
      <mesh ref={ring1Ref}>
        <torusGeometry args={[2.35, 0.014, 16, 120]} />
        <meshBasicMaterial color="#38bdf8" transparent opacity={0} />
      </mesh>
      <mesh ref={ring2Ref}>
        <torusGeometry args={[2.85, 0.01, 16, 120]} />
        <meshBasicMaterial color="#3b82f6" transparent opacity={0} />
      </mesh>
      <mesh ref={ring3Ref}>
        <torusGeometry args={[3.35, 0.008, 16, 120]} />
        <meshBasicMaterial color="#22d3ee" transparent opacity={0} />
      </mesh>
    </group>
  );
};
