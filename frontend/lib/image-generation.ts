/**
 * AI Image Generation for Scene Backgrounds
 * Using FREE Puter.js Stable Diffusion API (no API key needed!)
 */

// Scene prompts for AI generation - cinematic 3D style
export const SCENE_PROMPTS = [
  {
    scene: 1,
    prompt: "cinematic 3D render, futuristic AI orb sphere, teal glowing particles, floating in dark space, volumetric lighting, hyper realistic, 8K, octane render, dramatic lighting",
  },
  {
    scene: 2,
    prompt: "abstract 3D infinite ring, teal neon glow, particles forming orbital path, dark cosmic background, sci-fi technology, cinematic lighting, photorealistic",
  },
  {
    scene: 3,
    prompt: "3D audio waveform visualization, glowing teal soundwaves, floating voice interface, holographic display, futuristic technology, ultra detailed, cinematic render",
  },
  {
    scene: 4,
    prompt: "glitch art 3D render, corrupted AI system, red error particles, digital destruction, cyberpunk aesthetic, dramatic lighting, photorealistic glitch effect",
  },
  {
    scene: 5,
    prompt: "shattered 3D fragments, broken AI pieces, crimson red warning lights, digital debris floating, dystopian technology, cinematic dark atmosphere",
  },
  {
    scene: 6,
    prompt: "mysterious 3D portal, trench coat silhouette, dark noir lighting, volumetric fog, cinematic spy thriller aesthetic, ultra realistic",
  },
  {
    scene: 7,
    prompt: "sacred 3D geometric structure, teal glowing code symbols, divine light rays, powerful resolution moment, epic cinematic lighting, photorealistic",
  },
  {
    scene: 8,
    prompt: "split screen 3D render, brain neural network on left, mechanical gears on right, yin yang composition, teal and cyan lighting, ultra detailed",
  },
  {
    scene: 9,
    prompt: "four massive 3D pillars, ancient tech monoliths, teal glowing runes, misty atmosphere, epic scale, cinematic wide angle, photorealistic",
  },
  {
    scene: 10,
    prompt: "futuristic 3D voice studio, holographic audio equipment, teal interface panels, clean modern architecture, volumetric lighting, ultra realistic",
  },
  {
    scene: 11,
    prompt: "3D conveyor belt track, glowing data nodes flowing, teal neon pathways, industrial sci-fi, cinematic overhead view, photorealistic",
  },
  {
    scene: 12,
    prompt: "complex 3D decision tree, branching pathways with checkpoints, teal glowing nodes, futuristic data visualization, cinematic depth",
  },
  {
    scene: 13,
    prompt: "ascending 3D ladder into light, gradient from dark to bright, motivational atmosphere, teal accents, cinematic upward angle, inspirational",
  },
  {
    scene: 14,
    prompt: "impenetrable 3D force field walls, red warning barriers, high tech prison, dramatic lighting, cyberpunk aesthetic, ultra realistic",
  },
  {
    scene: 15,
    prompt: "3D blockchain ledger visualization, interconnected glowing cubes, SHA-256 hash patterns, teal cryptographic symbols, futuristic database, photorealistic",
  },
  {
    scene: 16,
    prompt: "command center 3D cockpit, operator desk with holographic displays, teal interface screens, mission control aesthetic, cinematic interior",
  },
  {
    scene: 17,
    prompt: "futuristic 3D dashboard room, multiple floating screens, data visualization panels, sleek modern design, teal accents, ultra realistic",
  },
  {
    scene: 18,
    prompt: "successful 3D product showcase, glowing achievement trophy, confetti particles, triumphant lighting, teal celebration colors, photorealistic",
  },
  {
    scene: 19,
    prompt: "realistic 3D phone call visualization, sound waves emanating from device, human connection metaphor, warm lighting, cinematic close-up",
  },
  {
    scene: 20,
    prompt: "beautiful 3D nature scene, sunrise over tech landscape, green and teal harmony, hopeful atmosphere, cinematic wide vista, photorealistic transition from dark to light",
  },
];

// Generate image using Puter.js (FREE, no API key!)
export async function generateSceneImage(sceneId: number): Promise<string | null> {
  const scenePrompt = SCENE_PROMPTS.find(s => s.scene === sceneId);
  if (!scenePrompt) return null;

  try {
    // Load Puter.js dynamically
    if (typeof window === 'undefined') return null;
    
    // Check if image already exists in cache
    const cacheKey = `scene_${sceneId}_image`;
    const cached = localStorage.getItem(cacheKey);
    if (cached) return cached;

    // Generate using Puter.js Stable Diffusion (FREE!)
    const script = document.createElement('script');
    script.src = 'https://js.puter.com/v2/';
    document.head.appendChild(script);

    await new Promise((resolve) => {
      script.onload = resolve;
    });

    // @ts-ignore - Puter global
    if (typeof puter === 'undefined') return null;

    // @ts-ignore
    const imageBlob = await puter.ai.txt2img(scenePrompt.prompt);
    const imageUrl = URL.createObjectURL(imageBlob);

    // Cache the result
    const reader = new FileReader();
    reader.readAsDataURL(imageBlob);
    reader.onloadend = () => {
      const base64 = reader.result as string;
      localStorage.setItem(cacheKey, base64);
    };

    return imageUrl;
  } catch (error) {
    console.error(`Failed to generate image for scene ${sceneId}:`, error);
    return null;
  }
}

// Preload all scene images in background
export async function preloadAllSceneImages() {
  const promises = SCENE_PROMPTS.map(sp => generateSceneImage(sp.scene));
  await Promise.allSettled(promises);
}

// Get cached image or placeholder
export function getSceneImage(sceneId: number): string | null {
  const cacheKey = `scene_${sceneId}_image`;
  return localStorage.getItem(cacheKey);
}
