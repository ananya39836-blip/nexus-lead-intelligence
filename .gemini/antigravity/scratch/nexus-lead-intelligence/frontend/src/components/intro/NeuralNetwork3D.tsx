import React, { useMemo, useRef } from "react";
import { useFrame } from "@react-three/fiber";
import * as THREE from "three";

interface NeuralNetwork3DProps {
  elapsedRef: React.MutableRefObject<number>;
}

export const NeuralNetwork3D: React.FC<NeuralNetwork3DProps> = ({ elapsedRef }) => {
  const groupRef = useRef<THREE.Group>(null);
  const lineMatRef = useRef<THREE.LineBasicMaterial>(null);
  const nodesMatRef = useRef<THREE.PointsMaterial>(null);

  const { nodePositions, linePositions } = useMemo(() => {
    const nodeCount = 48;
    const nodes: THREE.Vector3[] = [];
    for (let i = 0; i < nodeCount; i++) {
      const r = 2.05 + (i % 3) * 0.38;
      const phi = Math.acos(1 - (2 * (i + 0.5)) / nodeCount);
      const theta = Math.PI * (1 + Math.sqrt(5)) * i;
      nodes.push(
        new THREE.Vector3(
          r * Math.sin(phi) * Math.cos(theta),
          r * Math.sin(phi) * Math.sin(theta),
          r * Math.cos(phi)
        )
      );
    }

    const nodeArr = new Float32Array(nodeCount * 3);
    nodes.forEach((v, idx) => {
      nodeArr[idx * 3] = v.x;
      nodeArr[idx * 3 + 1] = v.y;
      nodeArr[idx * 3 + 2] = v.z;
    });

    const segments: number[] = [];
    for (let i = 0; i < nodeCount; i++) {
      for (let j = i + 1; j < nodeCount; j++) {
        if (nodes[i].distanceTo(nodes[j]) < 1.55) {
          segments.push(nodes[i].x, nodes[i].y, nodes[i].z, nodes[j].x, nodes[j].y, nodes[j].z);
        }
      }
    }

    return {
      nodePositions: nodeArr,
      linePositions: new Float32Array(segments),
    };
  }, []);

  useFrame((_, delta) => {
    if (!groupRef.current) return;
    const t = elapsedRef.current;
    groupRef.current.rotation.y -= delta * 0.14;
    groupRef.current.rotation.x += delta * 0.05;

    const appear = THREE.MathUtils.clamp((t - 3.0) / 2.0, 0, 1);
    const pulse = t >= 6.0 && t <= 9.0 ? 0.55 + Math.sin((t - 6.0) * 6.0) * 0.45 : 0.45;
    const fadeOut = t > 12.2 ? 1 - THREE.MathUtils.clamp((t - 12.2) / 2.0, 0, 1) : 1;

    if (lineMatRef.current) {
      lineMatRef.current.opacity = pulse * appear * fadeOut;
    }
    if (nodesMatRef.current) {
      nodesMatRef.current.opacity = 0.9 * appear * fadeOut;
    }
  });

  return (
    <group ref={groupRef}>
      <lineSegments>
        <bufferGeometry>
          <bufferAttribute
            attach="attributes-position"
            count={linePositions.length / 3}
            array={linePositions}
            itemSize={3}
          />
        </bufferGeometry>
        <lineBasicMaterial
          ref={lineMatRef}
          color="#22d3ee"
          transparent
          opacity={0}
          blending={THREE.AdditiveBlending}
        />
      </lineSegments>

      <points>
        <bufferGeometry>
          <bufferAttribute
            attach="attributes-position"
            count={nodePositions.length / 3}
            array={nodePositions}
            itemSize={3}
          />
        </bufferGeometry>
        <pointsMaterial
          ref={nodesMatRef}
          color="#7dd3fc"
          size={0.09}
          transparent
          opacity={0}
          blending={THREE.AdditiveBlending}
        />
      </points>
    </group>
  );
};
