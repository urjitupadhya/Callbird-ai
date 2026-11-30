// Particle vertex shader
uniform sampler2D uPositions;
uniform sampler2D uVelocity;
uniform float uTime;
uniform float uSize;
uniform float uTheme;
uniform vec3 uColorPrimary;
uniform vec3 uColorAccent;

varying vec3 vColor;
varying float vAlpha;

void main() {
  vec2 uv = position.xy;
  vec3 pos = texture2D(uPositions, uv).xyz;
  vec3 vel = texture2D(uVelocity, uv).xyz;
  
  // Velocity-based brightness boost
  float speed = length(vel);
  float brightness = 1.0 + speed * 2.0;
  
  // Color lerp based on theme
  vec3 darkColor = mix(uColorPrimary, uColorAccent, speed);
  vec3 lightColor = vec3(0.06, 0.46, 0.43); // Nature light teal
  vec3 color = mix(darkColor, lightColor, uTheme);
  
  vColor = color * brightness;
  vAlpha = 1.0 - speed * 0.3;
  
  // Project to screen
  vec4 mvPosition = modelViewMatrix * vec4(pos, 1.0);
  gl_Position = projectionMatrix * mvPosition;
  
  // Size attenuation by depth
  float depth = -mvPosition.z;
  gl_PointSize = uSize * (300.0 / depth);
}
