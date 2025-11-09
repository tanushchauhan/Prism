import { Canvas, useFrame } from "@react-three/fiber";
import { OrbitControls } from "@react-three/drei";
import { useRef } from "react";
import * as THREE from "three";

const Prism = () => {
    const meshRef = useRef<THREE.Mesh>(null!);
    useFrame(() => {
        if (meshRef.current) {
            meshRef.current.rotation.x += 0.01;
            meshRef.current.rotation.y += 0.01;
        }
    });

    return (
        <mesh ref={meshRef}>
            <cylinderGeometry args={[1, 1, 2, 3]} />
            <meshPhysicalMaterial
                roughness={0}
                transmission={1}
                thickness={2}
                ior={1.7}
            />
        </mesh>
    );
};

export const PrismAnimation = () => {
    return (
        <Canvas style={{ position: "absolute", top: 0, left: 0, zIndex: -1 }}>
            <ambientLight intensity={0.5} />
            <directionalLight position={[5, 5, 5]} />
            <Prism />
            <OrbitControls />
        </Canvas>
    );
};
