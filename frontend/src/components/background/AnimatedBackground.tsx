import { motion } from 'framer-motion';
import { useEffect, useRef } from 'react';

export const AnimatedBackground = () => {
  const particlesRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    // Create floating particles animation
    const particles = particlesRef.current;
    if (!particles) return;

    const particleCount = 15;
    
    for (let i = 0; i < particleCount; i++) {
      const particle = document.createElement('div');
      particle.className = 'absolute rounded-full opacity-20 pointer-events-none';
      particle.style.width = `${Math.random() * 4 + 2}px`;
      particle.style.height = particle.style.width;
      particle.style.left = `${Math.random() * 100}%`;
      particle.style.top = `${Math.random() * 100}%`;
      particle.style.background = `hsl(var(--primary) / 0.3)`;
      particle.style.animation = `float ${15 + Math.random() * 10}s ease-in-out infinite`;
      particle.style.animationDelay = `${Math.random() * 10}s`;
      particles.appendChild(particle);
    }

    return () => {
      if (particles) {
        particles.innerHTML = '';
      }
    };
  }, []);

  return (
    <div className="fixed inset-0 -z-10 overflow-hidden">
      {/* Base gradient background with rich colors */}
      <div className="absolute inset-0 bg-gradient-to-br from-background via-background to-background/95" />
      
      {/* Vibrant gradient overlays */}
      <div className="absolute inset-0 bg-gradient-to-tr from-primary/10 via-transparent to-secondary/8 opacity-60 animate-pulse" 
           style={{ animationDuration: '10s' }} />
      
      <div className="absolute inset-0 bg-gradient-to-bl from-accent/8 via-transparent to-primary/6 opacity-50 animate-pulse" 
           style={{ animationDuration: '15s', animationDelay: '2s' }} />

      <div className="absolute inset-0 bg-gradient-to-tl from-secondary/6 via-transparent to-accent/7 opacity-40 animate-pulse" 
           style={{ animationDuration: '20s', animationDelay: '5s' }} />

      {/* Large animated gradient orbs */}
      <motion.div
        className="absolute -top-[20%] -left-[10%] w-[60%] h-[60%] rounded-full bg-gradient-to-br from-primary/20 via-primary/10 to-transparent blur-3xl"
        animate={{
          x: [0, 150, -50, 0],
          y: [0, -80, 60, 0],
          scale: [1, 1.3, 0.9, 1],
          rotate: [0, 90, 180, 360],
        }}
        transition={{
          duration: 30,
          repeat: Infinity,
          ease: "easeInOut"
        }}
      />
      
      <motion.div
        className="absolute -bottom-[20%] -right-[10%] w-[70%] h-[70%] rounded-full bg-gradient-to-tl from-accent/18 via-accent/8 to-transparent blur-3xl"
        animate={{
          x: [0, -120, 80, 0],
          y: [0, 100, -70, 0],
          scale: [1.2, 0.8, 1.3, 1.2],
          rotate: [360, 270, 180, 0],
        }}
        transition={{
          duration: 35,
          repeat: Infinity,
          ease: "easeInOut",
          delay: 3
        }}
      />

      <motion.div
        className="absolute top-1/3 right-1/4 w-[50%] h-[50%] rounded-full bg-gradient-to-br from-secondary/15 via-secondary/6 to-transparent blur-3xl"
        animate={{
          x: [0, -80, 100, 0],
          y: [0, 120, -90, 0],
          scale: [1, 1.4, 0.9, 1],
          rotate: [0, 180, 360, 0],
        }}
        transition={{
          duration: 40,
          repeat: Infinity,
          ease: "easeInOut",
          delay: 7
        }}
      />

      {/* Floating geometric shapes with glow */}
      <motion.div
        className="absolute top-1/5 left-1/5 w-40 h-40 border-2 border-primary/20 rounded-2xl blur-sm shadow-[0_0_80px_rgba(99,102,241,0.3)]"
        animate={{
          rotate: [0, 360],
          x: [0, 60, -40, 0],
          y: [0, -50, 30, 0],
        }}
        transition={{
          duration: 35,
          repeat: Infinity,
          ease: "linear"
        }}
      />

      <motion.div
        className="absolute top-2/3 right-1/4 w-32 h-32 border-2 border-accent/20 rounded-full blur-sm shadow-[0_0_80px_rgba(192,132,252,0.3)]"
        animate={{
          rotate: [360, 0],
          x: [0, -50, 40, 0],
          y: [0, 60, -30, 0],
        }}
        transition={{
          duration: 30,
          repeat: Infinity,
          ease: "linear",
          delay: 4
        }}
      />

      <motion.div
        className="absolute top-1/2 left-2/3 w-28 h-28 border-2 border-secondary/20 rounded-lg blur-sm shadow-[0_0_80px_rgba(34,211,238,0.3)]"
        animate={{
          rotate: [0, -360],
          x: [0, 40, -60, 0],
          y: [0, -40, 50, 0],
        }}
        transition={{
          duration: 38,
          repeat: Infinity,
          ease: "linear",
          delay: 6
        }}
      />

      {/* Enhanced mesh gradient system */}
      <div className="absolute inset-0 opacity-50">
        <div className="absolute top-0 left-0 w-[500px] h-[500px] bg-gradient-radial from-primary/25 via-primary/8 to-transparent rounded-full blur-3xl animate-pulse" 
             style={{ animationDuration: '8s' }} />
        <div className="absolute bottom-0 right-0 w-[450px] h-[450px] bg-gradient-radial from-accent/20 via-accent/6 to-transparent rounded-full blur-3xl animate-pulse" 
             style={{ animationDuration: '10s', animationDelay: '1.5s' }} />
        <div className="absolute top-1/2 left-1/2 -translate-x-1/2 -translate-y-1/2 w-[400px] h-[400px] bg-gradient-radial from-secondary/18 via-secondary/5 to-transparent rounded-full blur-3xl animate-pulse" 
             style={{ animationDuration: '12s', animationDelay: '3s' }} />
        <div className="absolute top-1/4 right-1/3 w-[350px] h-[350px] bg-gradient-radial from-primary/15 via-primary/4 to-transparent rounded-full blur-3xl animate-pulse" 
             style={{ animationDuration: '14s', animationDelay: '5s' }} />
      </div>

      {/* Floating particles container */}
      <div ref={particlesRef} className="absolute inset-0" />

      {/* Enhanced grid overlay */}
      <div 
        className="absolute inset-0 opacity-[0.03]"
        style={{
          backgroundImage: `
            linear-gradient(to right, hsl(var(--primary)) 1px, transparent 1px),
            linear-gradient(to bottom, hsl(var(--primary)) 1px, transparent 1px)
          `,
          backgroundSize: '80px 80px'
        }}
      />

      {/* Subtle noise texture overlay */}
      <div 
        className="absolute inset-0 opacity-[0.02] mix-blend-overlay"
        style={{
          backgroundImage: `url("data:image/svg+xml,%3Csvg viewBox='0 0 400 400' xmlns='http://www.w3.org/2000/svg'%3E%3Cfilter id='noiseFilter'%3E%3CfeTurbulence type='fractalNoise' baseFrequency='0.9' numOctaves='4' stitchTiles='stitch'/%3E%3C/filter%3E%3Crect width='100%25' height='100%25' filter='url(%23noiseFilter)'/%3E%3C/svg%3E")`
        }}
      />
    </div>
  );
};