# Frontend - Website + Dashboards

Next.js 14 application with 3D marketing website and enterprise dashboards.

## 🎯 What's Here

- **Callbird 3D Website** - Cinematic scroll story (20 scenes)
- **Agent Studio** (`/`) - Configure agent persona, voices, policies
- **Live Call Center** (`/dashboard`) - Monitor active calls, simulate scenarios
- **Operator Governance** (`/operator`) - Approval desk, kill-switch, audit viewer

## 🚀 Quick Start

```bash
# Install dependencies
npm install

# Run development server
npm run dev

# Open http://localhost:3000
```

## 📁 Structure

```
frontend/
├── app/                    # Next.js 14 App Router
│   ├── layout.tsx
│   ├── page.tsx           # Main scroll website
│   ├── dashboard/         # Call Center dashboard
│   ├── operator/          # Governance desk
│   └── globals.css
├── components/
│   ├── canvas/            # 3D orb + Three.js
│   │   ├── Orb.tsx
│   │   └── OrbCanvas.tsx
│   ├── scenes/            # 20 scroll scenes
│   │   ├── Scene01Hero.tsx
│   │   ├── Scene02Ring.tsx
│   │   └── ... (Scene03-20)
│   ├── ui/                # Reusable UI components
│   │   ├── Header.tsx
│   │   ├── Preloader.tsx
│   │   └── ProgressRail.tsx
│   └── dashboards/        # Legacy dashboard code (migrate)
├── lib/
│   ├── constants.ts       # Design tokens, orb states
│   └── scroll-setup.ts    # Lenis + GSAP config
├── public/
│   └── images/           # Generated images (Midjourney)
├── package.json
└── tailwind.config.ts
```

## 🎬 The 20 Scenes

### Built (3/20)
1. ✅ **Hero** - "Every call. Answered. Governed."
2. ✅ **Ring** - Phone grid multiplying
3. ✅ **Promise** - Voice marquee scroll

### To Build (17/20)
4. ⏳ **Crack** - Prompt injection attack (red glitch)
5. ⏳ **Three Failures** - Rotating glass cards
6. ⏳ **Fragile Wrapper** - Scroll-zoom "image inside image"
7. ⏳ **The Rule** - "Policy is never in the prompt"
8-10. ⏳ **Two Minds, Four Pillars, Voice Studio**
11-12. ⏳ **The 7-Node Track** (signature scene)
13-17. ⏳ **Ladder, Boundaries, Ledger, Operator, Dashboards**
18-20. ⏳ **Proof, Montage, CTA**

## 🎨 Design System

### Colors

```tsx
// Midnight Obsidian (default)
className="bg-callbird-teal"      // #2DD4BF
className="text-signal-amber"      // #FBBF24
className="border-danger-red"      // #F43F5E
className="bg-safe-green"          // #4ADE80

// Nature Light (theme toggle)
className="bg-primary-light"       // #0F766E
```

### Typography

```tsx
className="display-text"           // Space Grotesk 700
className="font-body"              // Inter 400/500
className="mono-text"              // JetBrains Mono
```

### Glass Effects

```tsx
className="glass"                  // Glassmorphism
className="glass-light"            // Light theme variant
```

## 🧪 Testing

```bash
# Run tests
npm test

# Lint
npm run lint

# Type check
npm run type-check

# Build production
npm run build
```

## 🎯 Key Features

### 3D Orb System

Persistent orb that morphs through 20 states:

```tsx
import { OrbCanvas } from '@/components/canvas/OrbCanvas';

// Orb automatically syncs with scroll position
<OrbCanvas />
```

### Scroll Engine

Lenis + GSAP ScrollTrigger:

```tsx
import { createPinnedScene } from '@/lib/scroll-setup';

useEffect(() => {
  createPinnedScene('#my-scene', '300vh');
}, []);
```

### Theme Toggle

```tsx
import { ThemeToggle } from '@/components/ui/ThemeToggle';

// Switches between Midnight Obsidian and Nature Light
<ThemeToggle />
```

## 🚀 Deployment

### Vercel (Recommended)

```bash
# Install Vercel CLI
npm i -g vercel

# Deploy
vercel --prod
```

### Docker

```bash
docker build -t voive-frontend .
docker run -p 3000:3000 voive-frontend
```

### Static Export

```bash
# Add to next.config.mjs
output: 'export'

# Build
npm run build

# Upload /out folder to CDN
```

## ⚙️ Configuration

### Environment Variables

Create `.env.local`:

```env
NEXT_PUBLIC_API_URL=http://localhost:8000
NEXT_PUBLIC_ENABLE_SOUND=false
NEXT_PUBLIC_ENABLE_ANALYTICS=true
```

### Performance Tuning

Edit `next.config.mjs`:

```js
const nextConfig = {
  // Optimize images
  images: {
    formats: ['image/avif', 'image/webp'],
  },
  
  // Cap device pixel ratio
  experimental: {
    optimizeCss: true,
  },
};
```

## 📊 Performance Targets

| Metric | Target | Status |
|--------|--------|--------|
| Lighthouse Performance | 85+ | ⏳ TBD |
| Lighthouse Accessibility | 95+ | ⏳ TBD |
| First Contentful Paint | <1.5s | ⏳ TBD |
| Time to Interactive | <3s | ⏳ TBD |
| FPS (desktop) | 60 | ⏳ TBD |
| FPS (mobile) | 30+ | ⏳ TBD |

## 🎬 Scenes to Build Next

### Priority 1: Scenes 4-7 (The Problem)
- Scene 04: Injection attack with glitch effect
- Scene 05: Three rotating failure cards
- Scene 06: Scroll-zoom "image inside image"
- Scene 07: The thesis moment

### Priority 2: Scenes 11-12 (7-Node Track)
The signature scene - 3D roller coaster showing the agent brain.

### Priority 3: Scene 17 (Dashboard Zoom)
Recursive zoom into three dashboards.

## 🐛 Troubleshooting

### "Module not found"
```bash
rm -rf node_modules package-lock.json
npm install
```

### 3D orb not visible
Try Chrome (best WebGL support). Check: https://get.webgl.org

### Scroll not smooth
Make sure Lenis is initialized:
```tsx
import { initLenisScroll } from '@/lib/scroll-setup';
useEffect(() => { initLenisScroll(); }, []);
```

---

**Owned by:** KIRO (3D website) + Antigravity (Dashboards)  
**Status:** 30% Complete (3/20 scenes + infrastructure)
