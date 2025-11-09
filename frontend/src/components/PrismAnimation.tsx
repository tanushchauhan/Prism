import { Canvas, useFrame } from "@react-three/fiber";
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
        <mesh ref={meshRef} scale={[0.5, 0.5, 0.5]} position={[0, -2, 0]}>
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
        <Canvas
            className="bg-transparent "
            camera={{ position: [0, 0.8, 6], fov: 50 }}
            style={{ position: "absolute", top: 0, left: 0, zIndex: 5 }}
        >
            <ambientLight intensity={0.5} />
            <directionalLight position={[5, 5, 5]} />
            <Prism />
        </Canvas>
    );
};
