// GPGPU position pass shader
uniform sampler2D uPositions;
uniform sampler2D uVelocity;
uniform float uDelta;

void main() {
  vec2 uv = gl_FragCoord.xy / resolution.xy;
  
  vec3 pos = texture2D(uPositions, uv).xyz;
  vec3 vel = texture2D(uVelocity, uv).xyz;
  
  // Update position
  pos += vel * uDelta;
  
  gl_FragColor = vec4(pos, 1.0);
}
